import base64
import json
import os
import subprocess
import unittest
import urllib.error
import urllib.request
from email import policy
from email.parser import BytesParser

ENGINE = os.environ.get('CONTAINER_ENGINE', 'podman')

PORT = int(os.environ.get('MCP_PORT', '8000'))
URL = f'http://127.0.0.1:{PORT}/mcp'
TOKEN = 'fictional-test-value'

def request(method, params, token=TOKEN, headers=None):
    body = json.dumps({'jsonrpc':'2.0', 'id':1, 'method':method, 'params':params}).encode()
    h = {'Authorization':'Bearer '+token, 'Content-Type':'application/json', 'Accept':'application/json, text/event-stream'}
    h.update(headers or {})
    with urllib.request.urlopen(urllib.request.Request(URL, body, h), timeout=10) as response:
        return json.load(response)

def send(message):
    return request('tools/call', {'name':'send_message','arguments':message})['result']

class Integration(unittest.TestCase):
    def message(self, **kw):
        return dict({'to':['test@example.invalid'], 'subject':'fixture-subject', 'body':'fixture-body'}, **kw)

    def test_auth(self):
        for token in ('', 'incorrect'):
            with self.subTest(token=token), self.assertRaises(urllib.error.HTTPError) as error:
                request('tools/list', {}, token)
            self.assertEqual(error.exception.code, 401)

    def test_discovery_and_skill_protocol(self):
        meta = {'io.modelcontextprotocol/protocolVersion':'2026-07-28','io.modelcontextprotocol/clientInfo':{'name':'test','version':'1'},'io.modelcontextprotocol/clientCapabilities':{}}
        result = request('tools/list', {'_meta':meta}, headers={'Mcp-Protocol-Version':'2026-07-28', 'Mcp-Method':'tools/list'})
        self.assertEqual([x['name'] for x in result['result']['tools']], ['send_message'])
        self.assertEqual(set(result['result']['tools'][0]['inputSchema']['properties']), {'to','cc','bcc','subject','fromName','body','htmlBody','attachments','sign','encrypt'})
        self.assertIn('tools', request('initialize', {'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'test','version':'1'}})['result']['capabilities'])

    def test_rejections(self):
        cases = [({'to':['evil@example.test.evil']},'RECIPIENT_NOT_ALLOWED'), ({'cc':['x@sub.example.test']},'RECIPIENT_NOT_ALLOWED'), ({'bcc':['x@evil.test']},'RECIPIENT_NOT_ALLOWED'), ({'to':['a,b@example.test']},'INVALID_RECIPIENT'), ({'attachments':[{'filename':'x','content':'%%%'}]},'INVALID_BASE64'), ({'to':['test@example.invalid']*11},'TOO_MANY_RECIPIENTS'), ({'attachments':[{'filename':'../x','content':''}]},'INVALID_ATTACHMENT')]
        for overrides, code in cases:
            m = self.message()
            m.update(overrides)
            with self.subTest(code=code, overrides=overrides):
                result = send(m)
                self.assertTrue(result['isError'])
                self.assertIn(code, result['content'][0]['text'])

    def test_delivery(self):
        message = self.message(cc=['copy@example.test'], bcc=['hidden@example.test'], htmlBody='<p>html</p>', attachments=[{'filename':'test.txt','content':base64.b64encode(b'hello').decode(), 'mimeType':'text/plain'}, {'filename':'data.bin','content':base64.b64encode(b'\x00\x01').decode(), 'inline':True}])
        result = send(message)
        self.assertFalse(result['isError'])
        raw = subprocess.check_output([ENGINE,'compose','--env-file','.env.test','--profile','test','exec','-T','smtp-test','cat','/messages/latest.eml'])
        mail = BytesParser(policy=policy.default).parsebytes(raw)
        self.assertIsNone(mail['Bcc'])
        self.assertEqual(mail.get_body(preferencelist=('plain',)).get_content().strip(), 'fixture-body')
        self.assertEqual(mail.get_body(preferencelist=('html',)).get_content().strip(), '<p>html</p>')
        parts = {p.get_filename():p for p in mail.walk() if p.get_filename()}
        self.assertEqual(parts['test.txt'].get_payload(decode=True), b'hello')
        self.assertEqual(parts['test.txt'].get_content_type(), 'text/plain')
        self.assertEqual(parts['data.bin'].get_payload(decode=True), b'\x00\x01')
        self.assertEqual(parts['data.bin']['Content-ID'], '<att1>')

    def test_plain_and_html_only(self):
        for content in ({'body':'plain-only'}, {'htmlBody':'<p>html-only</p>'}):
            with self.subTest(content=content):
                message = {'to':['test@example.invalid'], 'subject':'fixture-subject', **content}
                self.assertFalse(send(message)['isError'])
                raw = subprocess.check_output([ENGINE,'compose','--env-file','.env.test','--profile','test','exec','-T','smtp-test','cat','/messages/latest.eml'])
                mail = BytesParser(policy=policy.default).parsebytes(raw)
                kind = 'plain' if 'body' in content else 'html'
                self.assertEqual(mail.get_body(preferencelist=(kind,)).get_content().strip(), next(iter(content.values())))

    def test_sender_display_name(self):
        for name, expected in ((None, 'KI-Assistent'), ('Recherche-Assistent', 'Recherche-Assistent')):
            with self.subTest(name=name):
                message = self.message()
                if name is not None:
                    message['fromName'] = name
                self.assertFalse(send(message)['isError'])
                raw = subprocess.check_output([ENGINE,'compose','--env-file','.env.test','--profile','test','exec','-T','smtp-test','cat','/messages/latest.eml'])
                mail = BytesParser(policy=policy.default).parsebytes(raw)
                self.assertEqual(mail['From'].addresses[0].display_name, expected)
                self.assertEqual(mail['From'].addresses[0].addr_spec, 'sender@example.invalid')
        self.assertIn('INVALID_MESSAGE', send(self.message(fromName='Bad\r\nBcc: other@example.test'))['content'][0]['text'])

    def test_skill_file(self):
        with urllib.request.urlopen(f'http://127.0.0.1:{PORT}/skill.md') as response:
            skill = response.read()
            self.assertEqual(skill, __import__('pathlib').Path('Anforderungen/skill.md').read_bytes())
            reference = skill.split(b'```python\n', 1)[1].split(b'```', 1)[0]
            self.assertEqual(reference, __import__('pathlib').Path('tests/scripts/send_mail.py').read_bytes())

if __name__ == '__main__': unittest.main(verbosity=2)
