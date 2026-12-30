"""Archiv und Lesefassungen mit der Serverlogik erzeugen."""
import argparse
import asyncio
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def konfigurieren():
    os.chdir(ROOT)
    env = ROOT / "data/config/.env"
    if not env.exists() and not os.getenv("NI_RECHT_BASIS_URL"):
        raise SystemExit("data/config/.env oder Serverumgebung fehlt")
    for line in env.read_text(encoding="utf-8").splitlines() if env.exists() else []:
        if line.strip() and not line.lstrip().startswith("#") and "=" in line:
            k,v = line.split("=",1)
            os.environ.setdefault(k.strip(), v.strip().strip("\"'"))
    if not env.exists():
        return
    os.environ.setdefault("DATEN", os.environ.get("NI_RECHT_DATEN") or "data/nds-recht")
    os.environ.setdefault("NI_RECHT_SAMMLUNG", "data/lesefassungen")


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("auswahl", nargs="*")
    modus = parser.add_mutually_exclusive_group()
    modus.add_argument("--abgleich",action="store_true",help="Übersichten live prüfen und bei unveränderter Übersicht nur Lücken nachladen")
    modus.add_argument("--offline", action="store_true")
    modus.add_argument("--html", action="store_true",help="Nur aus dem Archiv erzeugen, ohne Netz")
    args = parser.parse_args()
    konfigurieren()
    import server as s
    auswahl = [s.kuerzel(x) for x in args.auswahl] or list(s.VORSCHRIFTEN)
    s._nur_cache.set(args.offline or args.html)
    if args.html:
        for k in auswahl:
            print("Aus Archiv:",k,flush=True)
            s.fragmente(k)
            s.ablage.zeitraeume(s.DATEN,k)
        for k in auswahl:
            s.ablage.zeitraeume(s.DATEN,k,stichtage=False)
        return 0
    s.ARCHIV.update(status="läuft", auswahl=auswahl, neu=0, luecken=[])
    await s._archivieren(auswahl,abgleich=args.abgleich)
    print(s.ARCHIV["status"], s.ARCHIV["fehlende_texte"], "fehlende Texte")
    print(*s.ARCHIV["luecken"], sep="\n")
    return int(s.ARCHIV["status"]!="abgeschlossen" or bool(s.ARCHIV["fehlende_texte"]))


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
