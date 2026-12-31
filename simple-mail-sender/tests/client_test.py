import importlib.util
import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('send_mail', Path(__file__).parent / 'scripts/send_mail.py')
client = importlib.util.module_from_spec(spec)
spec.loader.exec_module(client)

class Response(io.BytesIO):
    def __enter__(self): return self
    def __exit__(self, *args): self.close()

class ClientTests(unittest.TestCase):
    def run_client(self, arguments, result):
        captured = {}
        class Opener:
            def open(self, request, timeout):
                captured['request'] = request
                return Response(json.dumps(result).encode())
        with patch.dict(os.environ, {'SMTP_MCP_URL':'https://example.test/mcp', 'SMTP_MCP_TOKEN':'dummy'}), patch('sys.argv', ['send_mail.py']+arguments), patch.object(client.urllib.request, 'build_opener', return_value=Opener()), redirect_stdout(io.StringIO()):
            status = client.main()
        return status, json.loads(captured['request'].data)

    def test_describe(self):
        status, body = self.run_client(['--describe'], {'id':1,'result':{'tools':[]}})
        self.assertEqual(status, 0)
        self.assertEqual(body['method'], 'tools/list')

    def test_from_name(self):
        status, body = self.run_client(['--to','x@example.test','--subject','s','--body','b','--from-name','Agent'], {'id':1,'result':{'isError':False,'content':[{'type':'text','text':'accepted'}]}})
        self.assertEqual(status, 0)
        self.assertEqual(body['params']['arguments']['fromName'], 'Agent')

    def test_attachments_and_error(self):
        with tempfile.TemporaryDirectory() as directory:
            first, second = Path(directory)/'a.txt', Path(directory)/'b.bin'
            first.write_bytes(b'one'); second.write_bytes(b'two')
            status, body = self.run_client(['--to','x@example.test','--subject','s','--body','b','--attach',str(first),'--attach',str(second),'--mime-type','application/custom'], {'id':1,'result':{'isError':True,'content':[{'type':'text','text':'failure'}]}})
        self.assertEqual(status, 1)
        files = body['params']['arguments']['attachments']
        self.assertEqual([f['mimeType'] for f in files], ['text/plain','application/custom'])
        self.assertEqual([f['content'] for f in files], ['b25l','dHdv'])

if __name__ == '__main__': unittest.main()
