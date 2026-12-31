"""Portable Windows-Installation. Das Tray-Programm hält stdin offen."""
import os
import re
import sys
import threading
from pathlib import Path
from urllib.parse import urlsplit

if sys.platform == "win32":
    import site
    site.addsitedir(str(Path(sys.executable).parent / "libs"))

import uvicorn


def konfigurieren(root):
    os.chdir(root)
    erlaubt = re.compile(r"TOKEN|NI_RECHT_(BASIS_URL|DATEN|PDF_HOST|SAMMLUNG)|AB_DATUM(_EINZELN)?|PAUSE|VORSCHRIFT_[0-9]+|SCHWERPUNKTVERORDNUNGEN|NEBENVERORDNUNGEN|MCP_PORT")
    for key in list(os.environ):
        if erlaubt.fullmatch(key):
            del os.environ[key]
    env = root / "data/config/.env"
    for nr, line in enumerate(env.read_text(encoding="utf-8-sig").splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        key, sep, value = line.partition("=")
        key = key.strip()
        if not sep or not erlaubt.fullmatch(key) or key in os.environ:
            raise SystemExit(f".env Zeile {nr} prüfen")
        os.environ[key] = value.strip().strip("\"'")
    url = urlsplit(os.getenv("NI_RECHT_BASIS_URL", ""))
    if url.scheme != "https" or not url.hostname or url.username is not None:
        raise SystemExit("NI_RECHT_BASIS_URL als HTTPS-Adresse eintragen.")
    os.environ["DATEN"] = os.getenv("NI_RECHT_DATEN") or "data/nds-recht"
    os.environ.setdefault("NI_RECHT_SAMMLUNG", "data/lesefassungen")
    port = int(os.getenv("MCP_PORT", "8004"))
    if not 1 <= port <= 65535:
        raise SystemExit("MCP_PORT prüfen")
    return port


def main():
    port = konfigurieren(Path(__file__).resolve().parent.parent)
    import server
    class Dienst(uvicorn.Server):
        async def startup(self, sockets=None):
            await super().startup(sockets)
            if self.started:
                print(port, len(server.VORSCHRIFTEN), flush=True)
                sys.stdout = sys.stderr

    dienst = Dienst(uvicorn.Config(server.baue_app(), host="127.0.0.1",
                            port=port, access_log=False, server_header=False, use_colors=False))

    def steuerung():
        # Auch beim Absturz des Starters schließt Windows die Pipe.
        os.read(0, 1)
        dienst.should_exit = True

    threading.Thread(target=steuerung, daemon=True).start()
    dienst.run()
    if not dienst.started:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
