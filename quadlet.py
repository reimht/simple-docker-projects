"""Installiert eine rootlose Quadlet-Vorlage, ohne den Dienst zu starten."""
import argparse
import os
from pathlib import Path
import tempfile


def pfad(p):
    # Keine zusätzlichen systemd-Spezifizierer oder Volume-Optionen zulassen.
    if not p.is_absolute() or " " in str(p) or any(c in str(p) for c in '%:$"\'\\\r\n\t'):
        raise SystemExit("Absoluten Pfad ohne Leer- oder Sonderzeichen verwenden.")
    return str(p)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("projekt", choices=["simple-opencode2-cli", "simple-mail-sender", "simple-mail-receiver"])
    parser.add_argument("--update", action="store_true", help="vorhandene Vorlage ersetzen")
    args = parser.parse_args()
    if os.getuid() == 0:
        parser.error("Als normaler Benutzer ausführen.")
    projekt = Path(__file__).resolve().parent / args.projekt
    env = projekt / ".env"
    if not env.is_file():
        parser.error(f"{args.projekt}/.env aus .env.example anlegen und ausfüllen.")
    werte = {}
    for zeile in env.read_text().splitlines():
        if not zeile.strip() or zeile.lstrip().startswith("#"):
            continue
        key, sep, wert = zeile.partition("=")
        if not sep or not key.isidentifier() or key in werte:
            parser.error("In .env jeden Schlüssel genau einmal als NAME=WERT angeben.")
        werte[key] = wert
    name = args.projekt + ".container"
    text = (projekt / name).read_text().replace("@ENV@", pfad(env))
    if args.projekt == "simple-opencode2-cli":
        for key in ("PROJECTS_PATH", "OPENCODE_HOME_PATH"):
            ort = Path(werte.get(key, ""))
            if not ort.is_absolute() or not ort.is_dir() or not os.access(ort, os.W_OK):
                parser.error(f"{key} muss ein absoluter, beschreibbarer Ordner sein.")
            text = text.replace("@" + key + "@", pfad(ort.resolve()))
    elif args.projekt == "simple-mail-receiver":
        port = werte.get("API_PORT", "8003")
        if not port.isascii() or not port.isdigit() or not 1024 <= int(port) <= 65535:
            parser.error("API_PORT zwischen 1024 und 65535 wählen.")
        for key in ("API_TOKEN", "IMAP_PASSWORD", "MAIL_MCP_TOKEN", "WEBHOOK_TOKEN", "SMIME_PASSWORD", "BACKUP_PASSWORD"):
            datei = werte.get(key + "_FILE", "")
            if not datei:
                continue
            name_secret = datei[len("/run/secrets/"):] if datei.startswith("/run/secrets/") else ""
            if not name_secret or not name_secret.replace("-", "_").isidentifier() or werte.get(key):
                parser.error(f"{key}_FILE erfordert /run/secrets/NAME und einen leeren Direktwert.")
            text = text.replace("[Container]", "[Container]\nSecret=" + name_secret + ",uid=1000,gid=1000,mode=0400")
        if not werte.get("API_TOKEN_FILE") and len(werte.get("API_TOKEN", "")) < 24:
            parser.error("API_TOKEN mit mindestens 24 Zeichen konfigurieren.")
        for key in ("IMAP_HOST", "IMAP_USER", "IMAP_PASSWORD"):
            if not werte.get(key) and not (key == "IMAP_PASSWORD" and werte.get("IMAP_PASSWORD_FILE")):
                parser.error(f"{key} in .env konfigurieren.")
        daten = projekt / "data"
        daten.mkdir(mode=0o700, exist_ok=True)
        text = text.replace("@API_PORT@", str(int(port))).replace("@RECEIVER_DATA@", pfad(daten.resolve()))
    else:
        port = werte.get("MCP_PORT", "8000")
        if not port.isascii() or not port.isdigit() or not 1024 <= int(port) <= 65535:
            parser.error("MCP_PORT zwischen 1024 und 65535 wählen.")
        text = text.replace("@MCP_PORT@", str(int(port)))
        for key in ("MCP_AUTH_TOKEN", "SMTP_PASSWORD"):
            datei = werte.get(key + "_FILE", "")
            if datei:
                secret = datei[len("/run/secrets/"):] if datei.startswith("/run/secrets/") else ""
                if not secret.replace("-", "_").isidentifier() or werte.get(key):
                    parser.error(f"{key}_FILE erfordert /run/secrets/NAME und einen leeren Direktwert.")
                text = text.replace("[Container]", "[Container]\nSecret=" + secret + ",uid=65532,gid=65532,mode=0400")
            elif werte.get(key) == "REPLACE_ME" or (key == "MCP_AUTH_TOKEN" and not werte.get(key)):
                parser.error(f"{key} in .env konfigurieren.")
        auto = werte.get("SMIME_AUTO_CREATE_CERTIFICATE") == "true"
        if auto or any(werte.get(k, "off") != "off" for k in ("SMIME_SIGN_MODE", "SMIME_ENCRYPT_MODE")) or werte.get("CERTIFICATE_ENDPOINT") == "true":
            daten = projekt / "data"
            daten.mkdir(mode=0o700, exist_ok=True)
            text = text.replace("[Container]", "[Container]\nUserNS=keep-id:uid=65532,gid=65532\nVolume=" + pfad(daten.resolve()) + (":/data:rw" if auto else ":/data:ro"))
    basis = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    ziel = basis / "containers/systemd" / name
    ziel.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=ziel.parent, delete=False) as tmp:
        tmp.write(text)
    try:
        if args.update:
            os.replace(tmp.name, ziel)
        else:
            os.link(tmp.name, ziel)
    except FileExistsError:
        parser.error("Quadlet existiert bereits. Zum Ersetzen --update verwenden.")
    finally:
        Path(tmp.name).unlink(missing_ok=True)
    print(f"Installiert in {ziel}")
    print(f"systemctl --user daemon-reload && systemctl --user restart {args.projekt}")


if __name__ == "__main__":
    main()
