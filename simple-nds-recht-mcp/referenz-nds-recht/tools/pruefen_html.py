"""Prüft auch ohne die lokal aufbewahrten Originale alle Sprungziele."""
import json
from hashlib import sha256
from pathlib import Path
from urllib.parse import unquote
import re
from lxml import html

BASIS = Path(__file__).resolve().parents[1]
ROOT = BASIS / "html"


def pruefen():
    css = (ROOT / "recht.css").read_text(encoding="utf-8")
    if not css.strip() or re.search(r"@import|url\s*\(", css, re.I):
        raise ValueError("Stylesheet fehlt oder benötigt weitere Ressourcen")
    katalog = json.loads((ROOT/"katalog.json").read_text())["dokumente"]
    dateien = [(ROOT/"index.html", {})] + [(ROOT/m["datei"], m) for m in katalog]
    ziele = {}
    links = []
    originale = {sha256(p.read_bytes()).hexdigest(): p for p in (BASIS/"lokal").glob("*.html")}
    for p, meta in dateien:
        doc = html.fromstring(p.read_bytes())
        ids = doc.xpath('//*[@id]/@id')
        if len(set(ids)) != len(ids):
            raise ValueError(f"{p}: doppelte ID")
        ziele[p] = set(ids)
        if doc.xpath('//script|//*[@src]'):
            raise ValueError(f"{p}: externe Ressource")
        links.extend((p, a) for a in doc.xpath('//a/@href'))
        if not meta:
            continue
        if doc.xpath("//style") or doc.xpath("//link[@rel='stylesheet']/@href") != ["../recht.css"]:
            raise ValueError(f"{p}: gemeinsames Stylesheet prüfen")
        for pdf in meta["pdf"]:
            f = p.parent/pdf["datei"]
            if sha256(f.read_bytes()).hexdigest() != pdf["sha256"]:
                raise ValueError(f)
            ziele[f] = set()
        if originale:
            alt = html.fromstring(originale[meta["original_sha256"]].read_bytes())
            def teile(d):
                return [" ".join(x.text_content().split()) for x in d.xpath("//article")]
            soll = [re.sub(r"\b[A-Z]{5}(?= \d{5}\b)", "Gliederungsnummer", s) for s in teile(alt)]
            if soll != teile(doc):
                raise ValueError(f"{p}: Artikeltext weicht ab")
            for tag in ("table", "tr", "td", "th", "sup", "sub", "li", "ol", "ul"):
                if len(doc.xpath(f"//article//{tag}")) != len(alt.xpath(f"//article//{tag}")):
                    raise ValueError(f"{p}: {tag}")
    for p, href in links:
        datei, _, fragment = href.partition("#")
        ziel = (p.parent/unquote(datei)).resolve() if datei else p
        if ziel not in ziele or (fragment and fragment not in ziele[ziel]):
            raise ValueError(f"{p}: {href}")
    print(len(katalog), "Vorschriften,", len(links), "lokale Links geprüft,", len(originale), "Originale")


if __name__ == "__main__":
    pruefen()
