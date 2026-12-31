import base64
import contextlib
import http.client
import json
import os
import pathlib
import socket
import ssl
import subprocess
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ENGINE = os.environ.get('CONTAINER_ENGINE', 'podman')

ROOT = pathlib.Path(__file__).resolve().parent.parent
PROJECT = os.environ.get('COMPOSE_PROJECT_NAME', 'simple-mail-sender')
IMAGE = os.environ.get('SMTP_TEST_IMAGE', 'simple-mail-sender:latest')
MCP_PORT = int(os.environ.get('MCP_PORT', '8000'))
TOKEN = 'fictional-test-value'


def docker(*args):
    return subprocess.check_output([ENGINE, *args], cwd=ROOT, text=True, stderr=subprocess.PIPE).strip()


def service_id(service):
    ids = docker('ps', '-q', '--filter', f'label=com.docker.compose.project={PROJECT}',
                 '--filter', f'label=com.docker.compose.service={service}').splitlines()
    if len(ids) != 1:
        raise RuntimeError(f'Expected one running {service} test container')
    return ids[0]


@contextlib.contextmanager
def app(*, with_id=False, **config):
    args = ['run', '-d', '--rm', '--network', f'{PROJECT}_default', '--env-file', str(ROOT / '.env.test'), '-p', '127.0.0.1::8000', '-v', f'{ROOT}/tests/fixtures/public/smtp-cert.pem:/test-ca/smtp-cert.pem:ro']
    for key, value in config.items():
        args.extend(['-e', f'{key}={value}'])
    ident = docker(*args, IMAGE)
    try:
        port = int(docker('port', ident, '8000/tcp').rsplit(':', 1)[1])
        for attempt in range(50):
            try:
                with socket.create_connection(('127.0.0.1', port), timeout=.2):
                    break
            except OSError:
                time.sleep(.1)
        else:
            raise RuntimeError('Test container did not start')
        yield (port, ident) if with_id else port
    finally:
        subprocess.run([ENGINE, 'stop', '-t', '1', ident], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)


def rpc(port, method, params, headers=None):
    body = json.dumps({'jsonrpc':'2.0', 'id':1, 'method':method, 'params':params}).encode()
    h = {'Authorization':'Bearer '+TOKEN, 'Content-Type':'application/json', 'Accept':'application/json, text/event-stream'}
    h.update(headers or {})
    with urllib.request.urlopen(urllib.request.Request(f'http://127.0.0.1:{port}/mcp', body, h), timeout=12) as response:
        return json.load(response)


def send(port, **overrides):
    message = {'to':['test@example.invalid'], 'subject':'fixture-subject', 'body':'fixture-body'}
    message.update(overrides)
    return rpc(port, 'tools/call', {'name':'send_message', 'arguments':message})['result']


def connections(port):
    result = subprocess.run([ENGINE,'compose','--env-file','.env.test','--profile','test','exec','-T','smtp-test','cat',f'/messages/connections-{port}'], cwd=ROOT, text=True, capture_output=True)
    return len(result.stdout.splitlines())


class Extended(unittest.TestCase):
    def test_smtp_failures_and_no_retry(self):
        cases = [(2526, 'SMTP_CONNECTION_FAILED'), (2527, 'SMTP_AUTH_FAILED'), (2528, 'SMTP_PARTIAL_ACCEPTANCE'), (2529, 'SMTP_DELIVERY_UNKNOWN'), (2530, 'SMTP_CONNECTION_FAILED'), (2531, 'SMTP_REJECTED')]
        for smtp_port, expected in cases:
            with self.subTest(smtp_port=smtp_port):
                before = connections(smtp_port)
                with app(with_id=True, SMTP_PORT=smtp_port, SMTP_TIMEOUT=2) as (port, ident):
                    message = {'cc':['reject@example.test']} if smtp_port == 2528 else {}
                    result = send(port, **message)
                    if smtp_port in (2527, 2528, 2531):
                        logs = subprocess.check_output([ENGINE,'logs',ident], stderr=subprocess.STDOUT, text=True)
                        status = '535' if smtp_port == 2527 else '550'
                        self.assertIn('smtp_status='+status, logs)
                        self.assertNotIn('Authentication failed', logs)
                self.assertTrue(result['isError'])
                self.assertIn(expected, result['content'][0]['text'])
                if smtp_port in (2528, 2529):
                    self.assertIn('Do not automatically retry', result['content'][0]['text'])
                self.assertEqual(connections(smtp_port) - before, 1)

    def test_tls_validation_and_ssl(self):
        smtp_container = service_id('smtp-test')
        smtp_ip = docker('inspect', '-f', '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}', smtp_container)
        for config in ({'SMTP_CA_FILE':''}, {'SMTP_HOST':smtp_ip}):
            with self.subTest(config=config), app(**config) as port:
                before = connections(2525)
                result = send(port)
                self.assertIn('SMTP_CONNECTION_FAILED', result['content'][0]['text'])
                self.assertEqual(connections(2525) - before, 1)
        with app(SMTP_PORT=2532, SMTP_SECURITY='ssl') as port:
            self.assertFalse(send(port)['isError'])

    def test_unreachable_smtp_server(self):
        with app(SMTP_PORT=2999, SMTP_TIMEOUT=2) as port:
            self.assertIn('SMTP_CONNECTION_FAILED', send(port)['content'][0]['text'])

    def test_empty_allowlist_and_rate_limit(self):
        with app(ALLOWED_TO='') as port:
            self.assertIn('RECIPIENT_NOT_ALLOWED', send(port)['content'][0]['text'])
        with app(MAX_MAILS_PER_HOUR=1) as port:
            self.assertFalse(send(port)['isError'])
            self.assertIn('RATE_LIMIT_EXCEEDED', send(port)['content'][0]['text'])

    def test_attachment_and_message_limits(self):
        data = base64.b64encode(b'a' * (1024*1024+1)).decode()
        small = base64.b64encode(b'a' * (600*1024)).decode()
        with app(MAX_ATTACHMENT_SIZE_MB=1, MAX_TOTAL_ATTACHMENT_SIZE_MB=1, MAX_ATTACHMENTS=1) as port:
            self.assertIn('ATTACHMENT_TOO_LARGE', send(port, attachments=[{'filename':'x','content':data}])['content'][0]['text'])
            self.assertIn('ATTACHMENTS_LIMIT_EXCEEDED', send(port, attachments=[{'filename':'x','content':''},{'filename':'y','content':''}])['content'][0]['text'])
        with app(MAX_ATTACHMENT_SIZE_MB=1, MAX_TOTAL_ATTACHMENT_SIZE_MB=1, MAX_ATTACHMENTS=2) as port:
            self.assertIn('ATTACHMENTS_LIMIT_EXCEEDED', send(port, attachments=[{'filename':'x','content':small},{'filename':'y','content':small}])['content'][0]['text'])
        with app(MAX_MESSAGE_SIZE_MB=1) as port:
            self.assertIn('MESSAGE_TOO_LARGE', send(port, body='a' * (1024*1024))['content'][0]['text'])

    def test_attachment_size_at_limit(self):
        data = base64.b64encode(b'a' * (1024*1024)).decode()
        with app(MAX_ATTACHMENT_SIZE_MB=1, MAX_TOTAL_ATTACHMENT_SIZE_MB=1) as port:
            self.assertFalse(send(port, attachments=[{'filename':'one.bin','content':data}])['isError'])

    def test_chunked_request_limit(self):
        with app(MAX_HTTP_REQUEST_SIZE_MB=1) as port:
            conn = http.client.HTTPConnection('127.0.0.1', port, timeout=10)
            conn.request('POST', '/mcp', body=iter([b'x' * (1024*1024+1)]), headers={'Authorization':'Bearer '+TOKEN, 'Content-Type':'application/json'}, encode_chunked=True)
            self.assertEqual(conn.getresponse().status, 413)
            conn.close()

    def test_empty_token_blocks_start(self):
        result = subprocess.run([ENGINE,'run','--rm','--env-file',str(ROOT / '.env.test'),'-e','MCP_AUTH_TOKEN=',IMAGE], cwd=ROOT, capture_output=True, timeout=15)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b'INVALID_CONFIG', result.stderr)

    def test_no_message_content_in_server_logs(self):
        result = send(MCP_PORT, subject='private-subject-831', body='private-body-831', attachments=[{'filename':'fixture.txt','content':'c2VjcmV0LWF0dGFjaG1lbnQtODMx'}])
        self.assertFalse(result['isError'])
        logs = subprocess.check_output([ENGINE, 'logs', service_id('smtp-mcp')], cwd=ROOT, stderr=subprocess.STDOUT)
        for secret in (b'private-subject-831', b'private-body-831', b'c2VjcmV0LWF0dGFjaG1lbnQtODMx', TOKEN.encode()):
            self.assertNotIn(secret, logs)

    def test_stateless_call(self):
        meta = {'io.modelcontextprotocol/protocolVersion':'2026-07-28','io.modelcontextprotocol/clientInfo':{'name':'test','version':'1'},'io.modelcontextprotocol/clientCapabilities':{}}
        result = rpc(MCP_PORT, 'tools/call', {'name':'send_message','arguments':{'to':['test@example.invalid'],'subject':'s','body':'b'},'_meta':meta}, {'Mcp-Protocol-Version':'2026-07-28','Mcp-Method':'tools/call','Mcp-Name':'send_message'})
        self.assertFalse(result['result']['isError'])

    def test_https_client(self):
        class Proxy(BaseHTTPRequestHandler):
            def do_POST(self):
                data = self.rfile.read(int(self.headers['Content-Length']))
                request = urllib.request.Request(f'http://127.0.0.1:{MCP_PORT}/mcp', data, dict(self.headers))
                with urllib.request.urlopen(request) as upstream:
                    body = upstream.read()
                    self.send_response(upstream.status)
                    self.send_header('Content-Type','application/json')
                    self.end_headers()
                    self.wfile.write(body)
            def log_message(self, *args): pass
        with tempfile.TemporaryDirectory() as directory:
            cert, key = pathlib.Path(directory)/'cert.pem', pathlib.Path(directory)/'key.pem'
            subprocess.run(['openssl','req','-x509','-newkey','rsa:2048','-nodes','-keyout',str(key),'-out',str(cert),'-days','1','-subj','/CN=localhost','-addext','subjectAltName=DNS:localhost'], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            proxy = ThreadingHTTPServer(('127.0.0.1',0), Proxy)
            ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            ctx.load_cert_chain(cert, key)
            proxy.socket = ctx.wrap_socket(proxy.socket, server_side=True)
            thread = threading.Thread(target=proxy.serve_forever, daemon=True)
            thread.start()
            try:
                env = dict(os.environ, SMTP_MCP_URL=f'https://localhost:{proxy.server_port}/mcp', SMTP_MCP_TOKEN=TOKEN, SSL_CERT_FILE=str(cert))
                with urllib.request.urlopen(f'http://127.0.0.1:{MCP_PORT}/skill.md') as response:
                    skill = response.read()
                source = skill.split(b'```python\n', 1)[1].split(b'```', 1)[0]
                self.assertEqual(source, (ROOT/'tests/scripts/send_mail.py').read_bytes())
                script_path = pathlib.Path(directory)/'send_mail.py'
                script_path.write_bytes(source)
                script = str(script_path)
                subprocess.run(['python3',script,'--describe'], env=env, check=True, stdout=subprocess.DEVNULL)
                one, two = pathlib.Path(directory)/'one.txt', pathlib.Path(directory)/'two.bin'
                one.write_bytes(b'one'); two.write_bytes(b'two')
                subprocess.run(['python3',script,'--to','test@example.invalid','--subject','test','--body','test','--attach',str(one),'--attach',str(two),'--mime-type','application/custom'], env=env, check=True, stdout=subprocess.DEVNULL)
                from email import policy
                from email.parser import BytesParser
                raw = subprocess.check_output([ENGINE,'compose','--env-file','.env.test','--profile','test','exec','-T','smtp-test','cat','/messages/latest.eml'], cwd=ROOT)
                mail = BytesParser(policy=policy.default).parsebytes(raw)
                parts = {p.get_filename(): p for p in mail.walk() if p.get_filename()}
                self.assertEqual(parts['one.txt'].get_payload(decode=True), b'one')
                self.assertEqual(parts['two.bin'].get_content_type(), 'application/custom')
                self.assertEqual(parts['two.bin'].get_payload(decode=True), b'two')
            finally:
                proxy.shutdown(); thread.join(); proxy.server_close()

if __name__ == '__main__': unittest.main(verbosity=2)
