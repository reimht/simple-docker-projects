"""Offline-Test aus dem ZIP. Unter Windows läuft die mitgelieferte Python-Version."""
import http.client
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import tempfile
import zipfile

from build import NAME, ROOT


def test(pkg):
    cfg = pkg / "data/config/.env"
    cfg.parent.mkdir(parents=True)
    token = secrets.token_hex(32)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    template = (ROOT / ".env.example").read_text(encoding="utf-8")
    cfg.write_text(template.replace("TOKEN=", "TOKEN=" + token, 1).replace(
        "NI_RECHT_BASIS_URL=", "NI_RECHT_BASIS_URL=https://quelle.invalid", 1)
        + f"\nMCP_PORT={port}\n", encoding="utf-8-sig")
    python = pkg / "runtime/python.exe" if sys.platform == "win32" else sys.executable
    proc = subprocess.Popen([python, "-X", "utf8", "-B", "app/start.py"], cwd=pkg,
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    try:
        assert proc.stdout.readline().split() == [str(port).encode(), str(template.count("\nVORSCHRIFT_")).encode()]
        for path, auth, code in [("/gesund", False, 200), ("/mcp", False, 401), ("/", True, 200)]:
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
            conn.request("GET", path, headers={"Authorization": "Bearer " + token} if auth else {})
            response = conn.getresponse()
            assert response.status == code, (path, response.status)
            response.read()
            conn.close()
    finally:
        proc.stdin.close()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
            raise
    assert proc.returncode == 0


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        with zipfile.ZipFile(ROOT.parent / "dist" / (NAME + "-windows-amd64.zip")) as z:
            assert not any(n.startswith(NAME + "/data/") or n.endswith("/.env") for n in z.namelist())
            z.extractall(tmp)
        test(Path(tmp) / NAME)
