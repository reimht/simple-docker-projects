"""Portable x64 package. Only explicitly selected files enter the archive."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
URL = "https://repo.msys2.org/mingw/ucrt64/mingw-w64-ucrt-x86_64-openssl-4.1.1-3-any.pkg.tar.zst"
SHA = "1359ca71bb15cabd8104a0421eaf88af72e3fbaec56c8789fcb28678908e9a12"


def bundle_ssl(pkg, archive):
    if hashlib.sha256(archive.read_bytes()).hexdigest() != SHA:
        raise ValueError("OpenSSL SHA256")
    dest = pkg / "openssl"
    dest.mkdir()
    wanted = {"ucrt64/bin/" + name: dest / name for name in
              ("openssl.exe", "libcrypto-4-x64.dll", "libssl-4-x64.dll")}
    wanted["ucrt64/share/licenses/openssl/LICENSE"] = pkg / "licenses/OpenSSL.txt"
    if sys.version_info < (3, 14):
        archive.with_suffix(".tar").write_bytes(subprocess.check_output(["zstd", "-dc", archive]))
        archive = archive.with_suffix(".tar")
    with tarfile.open(archive, "r:*") as tar:
        for member in tar:
            if member.name in wanted and member.isfile():
                wanted.pop(member.name).write_bytes(tar.extractfile(member).read())
    if wanted:
        raise ValueError(wanted)
    (dest / "openssl.cnf").write_text("# Default provider\n", encoding="ascii")


def build(args, tmp):
    name = "simple-mail-" + args.service
    project = ROOT / name
    pkg = tmp / name
    licenses = pkg / "licenses"
    licenses.mkdir(parents=True)
    archive = tmp / "ssl.zst"
    if args.openssl:
        shutil.copyfile(args.openssl, archive)
    else:
        urllib.request.urlretrieve(URL, archive)
    bundle_ssl(pkg, archive)
    src = tmp / "src"
    src.mkdir()
    for folder in (project / "image", ROOT / "windows"):
        for file in folder.iterdir():
            if file.suffix == ".go" or file.name in ("go.mod", "go.sum", "skill.md"):
                shutil.copyfile(file, src / file.name)
    config = (project / ".env.example").read_text(encoding="utf-8")
    config = config.replace("MCP_PORT=8000", "MCP_PORT=8002").replace(
        "MCP_AUTH_TOKEN=REPLACE_ME", "MCP_AUTH_TOKEN=GENERATE_TOKEN").replace(
        "\nAPI_TOKEN=\n", "\nAPI_TOKEN=GENERATE_TOKEN\n").replace(
        "/backup/receiver.tar.age", "receiver.tar.age")
    if config.count("GENERATE_TOKEN") != 1:
        raise ValueError("Token template")
    for path in (src / "template.env", pkg / ".env.example"):
        path.write_text(config, encoding="utf-8")
    env = dict(os.environ, GOOS="windows", GOARCH="amd64", CGO_ENABLED="0", GOWORK="off")

    def go(*cmd):
        return subprocess.check_output(["go", *cmd], cwd=src, env=env, text=True).strip()

    go("build", "-mod=readonly", "-trimpath", "-buildvcs=false", "-ldflags=-H=windowsgui -s -w",
       "-o", str(pkg / (name + ".exe")), ".")
    deps = go("list", "-buildvcs=false", "-deps", "-f", "{{with .Module}}{{if not .Main}}{{.Dir}}{{end}}{{end}}", ".")
    for folder in {Path(p) for p in deps.splitlines() if p} | {Path(go("env", "GOROOT"))}:
        files = list(folder.glob("LICENSE*"))
        if not files:
            raise ValueError(folder)
        for file in files + list(folder.glob("NOTICE*")):
            shutil.copyfile(file, licenses / (folder.name + "-" + file.name))
    go("test", "-buildvcs=false", "-trimpath", "-c", "-o", str(tmp / "check.exe"))
    if sys.platform == "win32":
        subprocess.run([pkg / "openssl/openssl.exe", "version"], check=True,
                       env=dict(os.environ, OPENSSL_CONF=str(pkg / "openssl/openssl.cnf")))
        shutil.move(tmp / "check.exe", pkg / "check.exe")
        subprocess.run([pkg / "check.exe", "-test.v", "-test.run=^(TestProtection|TestSMIME|TestWindows)$"],
                       cwd=tmp, timeout=180, check=True)
        (pkg / "check.exe").unlink()
    shutil.copyfile(ROOT / "windows/README.md", pkg / "README.md")
    dist = ROOT / "dist"
    dist.mkdir(exist_ok=True)
    out = dist / (name + "-windows-amd64.zip")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for file in sorted(pkg.rglob("*")):
            if file.is_file():
                z.write(file, file.relative_to(tmp))
    digest = hashlib.sha256(out.read_bytes()).hexdigest()
    out.with_suffix(".zip.sha256").write_text(f"{digest}  {out.name}\n", encoding="ascii")
    print(out, digest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("service", choices=["sender", "receiver"])
    parser.add_argument("--openssl", type=Path)
    with tempfile.TemporaryDirectory() as work:
        build(parser.parse_args(), Path(work))
