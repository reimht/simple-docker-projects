"""Portables Windows-x64-Paket aus einer expliziten Dateiliste."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
NAME = "simple-nds-recht-mcp"
URL = "https://www.python.org/ftp/python/3.13.17/python-3.13.17-embed-amd64.zip"
SHA = "9e35319bffedab8b36ad44d8f377cb4f1733bcec257a0b6d04d94f01486ddb38"


def build(tmp):
    pkg = tmp / NAME
    app = pkg / "app"
    app.mkdir(parents=True)
    for file in ("server.py", "ablage.py", "lesehtml.py", "windows/start.py"):
        shutil.copy(ROOT / file, app)
    shutil.copy(ROOT / "windows/README.md", pkg)
    shutil.copy(ROOT / "LIESMICH.md", pkg)
    template = (ROOT / ".env.example").read_text(encoding="utf-8")
    if template.splitlines()[1] != "TOKEN=":
        raise ValueError("Token-Vorlage prüfen")
    (tmp / "template.env").write_text(template.split("\n", 2)[2], encoding="utf-8")
    for source in (ROOT / "windows/main_windows.go", ROOT.parent / "windows/tray_windows.go"):
        shutil.copy(source, tmp)
    go = os.environ.get("GO", "go")
    shutil.copy(Path(subprocess.check_output([go, "env", "GOROOT"], text=True).strip()) / "LICENSE",
                pkg / "Go-LICENSE.txt")
    subprocess.run([go, "build", "-trimpath", "-buildvcs=false", "-ldflags=-H=windowsgui -s -w",
                    "-o", str(pkg / (NAME + ".exe")), "main_windows.go", "tray_windows.go"],
                   cwd=tmp, check=True, env=dict(os.environ, GOOS="windows", GOARCH="amd64", CGO_ENABLED="0"))
    archive = tmp / "python.zip"
    urllib.request.urlretrieve(URL, archive)
    if hashlib.sha256(archive.read_bytes()).hexdigest() != SHA:
        raise ValueError("Python SHA-256")
    runtime = pkg / "runtime"
    with zipfile.ZipFile(archive) as z:
        z.extractall(runtime)
    (runtime / "python313._pth").write_text("python313.zip\n.\n../app\nlibs\n", encoding="ascii")
    subprocess.run([sys.executable, "-m", "pip", "install", "--no-compile", "--only-binary=:all:",
                    "--platform", "win_amd64", "--python-version", "3.13", "--target", str(runtime / "libs"),
                    "-r", str(ROOT / "requirements.txt"), "tzdata", "colorama", "pywin32>=311"], check=True)
    shutil.rmtree(runtime / "libs/bin", ignore_errors=True)
    shutil.rmtree(runtime / "libs/Scripts", ignore_errors=True)
    dist = ROOT.parent / "dist"
    dist.mkdir(exist_ok=True)
    out = Path(shutil.make_archive(str(dist / (NAME + "-windows-amd64")), "zip", tmp, NAME))
    digest = hashlib.sha256(out.read_bytes()).hexdigest()
    out.with_suffix(".zip.sha256").write_text(f"{digest}  {out.name}\n", encoding="ascii")
    print(out, digest)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as work:
        build(Path(work))
