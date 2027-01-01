"""Isolated SMTP→IMAP test. Only the test container can reach both loopback endpoints."""
import os
import secrets
import subprocess
import sys
import tempfile
import time
from pathlib import Path

engine, receiver, *tested = sys.argv[1:]
token = secrets.token_hex(32)
name = "localhost/mail-test-" + secrets.token_hex(6)
images, containers = [], []

def run(*args, **env):
    return subprocess.check_output([engine, *args], env=dict(os.environ, **env), timeout=600).decode().strip()

def start(image, args, **env):
    cid = run("run", "-d", *args, *(x for k in env for x in ("-e", k)), image, **env)
    containers.append(cid)
    return cid

with tempfile.TemporaryDirectory() as work:
    try:
        for tag, flags in [("smtp", ["../simple-mail-sender/image"]), ("pipeline", ["--target", "pipeline", "./image"])]:
            if tag == "smtp" and tested:
                continue
            image = name + ":" + tag
            run("build", "-t", image, *flags)
            images.append(image)
        srv = start(images[-1], ["--network", "none"], MAIL_PIPELINE_TEST="1", TEST_TOKEN=token)
        for _ in range(90):
            if run("exec", srv, "sh", "-c", "test ! -f /tmp/ready || cat /tmp/ready"):
                break
            time.sleep(.25)
        port = run("exec", srv, "cat", "/tmp/ready")
        for kind in ("smtp", "imap"):
            path = Path(work, kind + ".crt")
            path.write_text(run("exec", srv, "cat", "/tmp/" + path.name) + "\n")
            path.chmod(0o644)
        args = ["--network", "container:" + srv, "-v", work + ":/ca:ro,z"]
        os.chmod(work, 0o755)
        sender = start(tested[0] if tested else images[0], args + ["--tmpfs", "/data:rw,mode=1777"], SMIME_AUTO_CREATE_CERTIFICATE="true", SMIME_SIGN_MODE="optional",
              SMIME_ENCRYPT_MODE="optional", CERTIFICATE_ENDPOINT="true", SMTP_HOST="127.0.0.1", SMTP_PORT="1465", SMTP_SECURITY="ssl",
              SMTP_USER="", SMTP_PASSWORD="", SMTP_CA_FILE="/ca/smtp.crt", MAIL_FROM="alice@example.org",
              ALLOWED_TO="receiver@example.org", MCP_AUTH_TOKEN=token, MCP_PORT="8000")
        for _ in range(120):
            if run("exec",sender,"sh","-c","test ! -s /data/certificates/current || echo ready"):
                break
            time.sleep(.25)
        trusted = Path(work,"trusted","alice@example.org")
        trusted.mkdir(parents=True)
        trusted.parent.chmod(0o755)
        trusted.chmod(0o755)
        signer = trusted / "sender.pem"
        signer.write_text(run("exec", sender, "smtp-mcp", "certificate", "export", "--format", "pem") + "\n")
        signer.chmod(0o644)
        cid = start(receiver, args + ["--tmpfs", "/data:rw,mode=1777"], IMAP_HOST="127.0.0.1",
                    IMAP_PORT=port, IMAP_USER="test", IMAP_PASSWORD="dummy", IMAP_CA_FILE="/ca/imap.crt",
                    API_TOKEN=token, OUTPUT_MODE="http", IMAP_DELETE_MODE="immediate", ALLOWED_FROM="alice@example.org",
                    CERTIFICATE_ENDPOINT="true", MIN_FREE_DISK_MB="1", RATE_LIMIT_BURST="100", SMIME_SIGNATURE_MODE="report",
                    SMIME_TRUSTED_DIR="/ca/trusted")
        run("exec", cid, "mail-receiver", "certificate", "create", "--email", "receiver@example.org")
        public = Path(work, "recipient.pem")
        public.write_text(run("exec", cid, "mail-receiver", "certificate", "export", "--format", "pem") + "\n")
        public.chmod(0o644)
        run("exec", sender, "smtp-mcp", "recipient", "import", "receiver@example.org", "/ca/recipient.pem")
        run("exec", srv, "touch", "/tmp/go")
        if run("wait", srv) != "0":
            raise RuntimeError("Integration failed")
        print("OK SMTP/TLS → IMAP/TLS, text, HTML, attachments, S/MIME, filtering, ACK and deletion")
    except Exception:
        for cid in containers:
            subprocess.run([engine, "logs", "--tail", "12", cid])
        raise
    finally:
        for cid in reversed(containers):
            subprocess.run([engine, "rm", "-f", cid], stdout=subprocess.DEVNULL)
        for tag in images:
            subprocess.run([engine, "image", "rm", tag], stdout=subprocess.DEVNULL)
