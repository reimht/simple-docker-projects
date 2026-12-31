#!/usr/bin/env python3
import argparse
import base64
import json
import mimetypes
import os
import pathlib
import sys
import urllib.error
import urllib.parse
import urllib.request

class Attachment(argparse.Action):
    def __call__(self, parser, namespace, value, option_string=None):
        attachments = getattr(namespace, self.dest) or []
        attachments.append({'path': value})
        setattr(namespace, self.dest, attachments)

class MimeType(argparse.Action):
    def __call__(self, parser, namespace, value, option_string=None):
        attachments = namespace.attachments or []
        if not attachments or 'mimeType' in attachments[-1]:
            parser.error('--mime-type requires a preceding attachment without a MIME type')
        attachments[-1]['mimeType'] = value

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--sign', action='store_true')
    parser.add_argument('--encrypt', action='store_true')
    parser.add_argument('--describe', action='store_true')
    for flag in ('to', 'cc', 'bcc'):
        parser.add_argument('--' + flag, action='append', default=[])
    parser.add_argument('--subject')
    parser.add_argument('--from-name')
    parser.add_argument('--body')
    parser.add_argument('--html-body')
    parser.add_argument('--attach', dest='attachments', action=Attachment)
    parser.add_argument('--mime-type', action=MimeType)
    args = parser.parse_args()
    url, token = os.environ.get('SMTP_MCP_URL', ''), os.environ.get('SMTP_MCP_TOKEN', '')
    if urllib.parse.urlsplit(url).scheme != 'https' or not token:
        parser.error('SMTP_MCP_URL must be HTTPS and SMTP_MCP_TOKEN must be set')
    method = 'tools/list' if args.describe else 'tools/call'
    meta = {'io.modelcontextprotocol/protocolVersion': '2026-07-28', 'io.modelcontextprotocol/clientInfo': {'name':'smtp-mail-skill','version':'1.0'}, 'io.modelcontextprotocol/clientCapabilities': {}}
    params = {'_meta': meta}
    if not args.describe:
        if not args.to or args.subject is None or (args.body is None and args.html_body is None):
            parser.error('to, subject and body or html-body are required')
        message = {'to':args.to, 'cc':args.cc, 'bcc':args.bcc, 'subject':args.subject, 'attachments':[]}
        if args.sign: message['sign'] = True
        if args.encrypt: message['encrypt'] = True
        if args.from_name is not None: message['fromName'] = args.from_name
        if args.body is not None: message['body'] = args.body
        if args.html_body is not None: message['htmlBody'] = args.html_body
        for attachment in args.attachments or []:
            path = pathlib.Path(attachment['path'])
            message['attachments'].append({'filename':path.name, 'mimeType':attachment.get('mimeType') or mimetypes.guess_type(path.name)[0] or 'application/octet-stream', 'content':base64.b64encode(path.read_bytes()).decode('ascii')})
        params.update({'name':'send_message', 'arguments':message})
    headers = {'Authorization':'Bearer '+token, 'Content-Type':'application/json', 'Accept':'application/json, text/event-stream', 'Mcp-Protocol-Version':'2026-07-28', 'Mcp-Method':method}
    if not args.describe: headers['Mcp-Name'] = 'send_message'
    request = urllib.request.Request(url, json.dumps({'jsonrpc':'2.0','id':1,'method':method,'params':params}).encode(), headers)
    with urllib.request.build_opener(NoRedirect).open(request, timeout=60) as response:
        result = json.load(response)
    if result.get('id') != 1 or 'error' in result or not isinstance(result.get('result'), dict):
        raise ValueError('Invalid JSON-RPC response')
    result = result['result']
    if args.describe:
        print(json.dumps(result.get('tools', []), ensure_ascii=False, indent=2))
    else:
        text = result.get('content', [{}])[0].get('text', 'Invalid tool response')
        print(text)
        if result.get('isError') is not False: return 1
    return 0

if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, urllib.error.URLError):
        print('Request or local file failed', file=sys.stderr)
        sys.exit(1)
