import asyncio
import ssl
from pathlib import Path


async def handle(reader, writer):
    port = writer.get_extra_info('sockname')[1]
    with open(f'/messages/connections-{port}', 'a') as counter:
        counter.write('connection\n')
    if port == 2530:
        await asyncio.sleep(4)
        writer.close()
        return
    writer.write(b'220 smtp-test ESMTP\r\n')
    await writer.drain()
    while line := await reader.readline():
        command = line.decode(errors='replace').strip().upper()
        if command.startswith(('EHLO', 'HELO')):
            if port == 2526:
                writer.write(b'250 smtp-test\r\n')
            else:
                writer.write(b'250-smtp-test\r\n250-STARTTLS\r\n250 AUTH PLAIN\r\n')
        elif command == 'STARTTLS' and port == 2526:
            writer.write(b'502 STARTTLS unavailable\r\n')
        elif command == 'STARTTLS':
            writer.write(b'220 Ready\r\n')
            await writer.drain()
            await writer.start_tls(context)
            continue
        elif command.startswith('AUTH '):
            writer.write(b'535 Authentication failed\r\n' if port == 2527 else b'235 Authentication successful\r\n')
        elif command.startswith('MAIL FROM:'):
            writer.write(b'550 Rejected\r\n' if port == 2531 else b'250 OK\r\n')
        elif command.startswith('RCPT TO:'):
            writer.write(b'550 Rejected\r\n' if port == 2528 and b'REJECT@' in line.upper() else b'250 OK\r\n')
        elif command == 'DATA':
            writer.write(b'354 End with dot\r\n')
            await writer.drain()
            message = bytearray()
            while (part := await reader.readline()) != b'.\r\n':
                if not part:
                    return
                message.extend(part)
            Path('/messages/latest.eml').write_bytes(message)
            if port == 2529:
                writer.close()
                return
            writer.write(b'250 Accepted\r\n')
        elif command == 'QUIT':
            writer.write(b'221 Bye\r\n')
            await writer.drain()
            break
        else:
            writer.write(b'250 OK\r\n')
        await writer.drain()
    writer.close()
    await writer.wait_closed()


context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
context.load_cert_chain('/fixtures/public/smtp-cert.pem', '/fixtures/private/smtp-key.pem')


async def main():
    servers = [await asyncio.start_server(handle, '0.0.0.0', port, ssl=context if port == 2532 else None) for port in range(2525, 2533)]
    try:
        await asyncio.gather(*(server.serve_forever() for server in servers))
    finally:
        for server in servers:
            server.close()


asyncio.run(main())
