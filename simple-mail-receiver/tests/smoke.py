"""Laufzeitprüfung eines isolierten Testcontainers ohne echtes Postfach."""
import hashlib
import json
import os
import secrets
import subprocess
import sys
import time
import urllib.error
import urllib.request

engine, image = sys.argv[1:]
token = secrets.token_hex(32)
settings = dict(API_TOKEN=token, IMAP_HOST="mail.invalid", IMAP_USER="test@example.invalid",
                IMAP_PASSWORD=secrets.token_hex(24), OUTPUT_MODE="mcp",
                SMIME_AUTO_CREATE_CERTIFICATE="true", CERTIFICATE_ENDPOINT="true", CERTIFICATE_REQUIRE_AUTH="false", API_PORT="8003")
def run(*args):
    return subprocess.check_output([engine, *args], env=dict(os.environ, **settings))

args = [part for k in settings for part in ("-e", k)]
cid = run("run", "-d", "--rm", "--read-only", "--tmpfs", "/tmp",
          "--tmpfs", "/data:rw,mode=1777",
          "--cap-drop=ALL", "--security-opt=no-new-privileges",
          "-p", "127.0.0.1::8003", *args, image).decode().strip()
try:
    port = run("port", cid, "8003/tcp").decode().strip().rsplit(":", 1)[1]
    def api(path, body=None, auth=True):
        headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
        if auth:
            headers["Authorization"] = "Bearer " + token
        req = urllib.request.Request("http://127.0.0.1:" + port + path,
            data=json.dumps(body).encode() if body else None, headers=headers)
        with urllib.request.urlopen(req, timeout=5) as response:
            return response.read()
    for _ in range(50):
        try:
            if api("/health", auth=False).strip() == b"ok":
                break
        except OSError:
            pass
        time.sleep(.2)
    else:
        raise RuntimeError("Start fehlgeschlagen")
    assert b"receiver.py" in api("/skill.md", auth=False)
    assert run("exec", cid, "id", "-u").strip() != b"0"
    try:
        api("/status", auth=False)
        raise AssertionError("Ungeschützter Zugriff")
    except urllib.error.HTTPError as error:
        assert error.code == 401
    def rpc(method, **params):
        return json.loads(api("/mcp", dict(jsonrpc="2.0",id=1,method=method,params=params)))["result"]
    assert "tools" in rpc("initialize", protocolVersion="2025-11-25")["capabilities"]
    assert {"ack","attachment","fetch","errors"} <= {x["name"] for x in rpc("tools/list")["tools"]}
    cert = api("/certificate.cer", auth=False)
    assert cert == run("exec", cid, "cat", "/data/certificates/public/certificate.cer")
    assert "certificate" not in {x["name"] for x in rpc("tools/list")["tools"]}
    assert hashlib.sha256(cert).hexdigest().encode() in run("exec",cid,"mail-receiver","certificate","list")
    assert b"PRIVATE KEY" not in cert
    logs = subprocess.check_output([engine,"logs",cid],stderr=subprocess.STDOUT)
    assert token.encode() not in logs and settings["IMAP_PASSWORD"].encode() not in logs
    print("OK: non-root, health, skill, Bearer, MCP, DER, logs")
finally:
    run("stop","-t","2",cid)
