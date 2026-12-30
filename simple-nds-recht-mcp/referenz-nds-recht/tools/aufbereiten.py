"""Lokale Gesamtexporte aufbereiten und Verweisziele kontrollieren (lxml)."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import sys
import json
import re
from lxml import html
from vereinfachen import vereinfachen, bericht

BASIS = Path(__file__).resolve().parents[1]
ROOT = BASIS / "html"
sys.path.insert(0, str(BASIS.parent))
import ablage

DATEN = {
    "Verf": "2026-12-14", "NKomVG": "2026-10-07", "LForstAnstG": "2013-12-16",
    "NVwVG": "2025-01-29", "NRiG": "2026-05-27", "NVerfSchG": "2025-12-16",
    "NArchG": "2025-03-27", "NRKVO": "2024-12-09", "Nds-ArbZVO": "2026-11-17",
    "NDiszG": "2026-05-27", "LHO": "2025-11-18", "AllGO": "2026-06-24",
    "NVwKostG": "2016-12-15", "NHG": "2026-09-10", "NGöGD": "2024-12-13",
    "NBildUG": "1999-12-17", "NBQFG": "2022-03-23", "NBeamtVG": "2026-05-27",
    "NBesG": "2026-05-27",
    "AVO-Sek-I": "2023-09-13", "BB-GVO": "2017-01-13", "EB-VO-AK": "2025-04-03",
    "EB-VO-GO": "2025-02-23", "NVwVfG": "2022-09-22", "SchFRdErl": "2024-04-01",
    "SchrARdErl": "2025-11-20", "VO-AK": "2025-04-03", "VO-GO": "2022-01-25",
    "AVO-GOBAK": "2025-03-03", "BbSFStRdErl": "2024-11-01", "BbSZVRdErl": "2022-05-23",
    "EB-AVO-GOBAK": "2025-02-23", "EB-BbS": "2025-05-27", "EB-SchPflRdErl": "2025-12-08",
    "KAM-BBSRdErl": "2022-02-16", "NBG": "2026-12-14", "NDSG": "2026-05-27",
    "NPersVG": "2023-06-21", "Nds-ArbZVO-Schule": "2017-07-06", "NSchG": "2026-06-23",
    "VerKultRdErl": "2011-06-22", "BbS-VO": "2025-05-26", "WaffVRdErl": "2021-10-27",
}
ZAHL = "Erster Zweiter Dritter Vierter Fünfter Sechster Siebenter Achter".split()


def klar(e):
    return " ".join(e.text_content().split())


def anker(artikel, nr):
    if not nr:
        return "uebersicht"
    titel = klar(artikel.find("header"))
    if m := re.match(r"(§|Art\.|Anlage|Abschnitt)\s*(\d+(?: *[a-z])?)\b", titel):
        return {"§": "paragraf", "Art.": "artikel", "Anlage": "anlage", "Abschnitt": "abschnitt"}[m[1]] + "-" + m[2].replace(" ", "")
    if titel.startswith("Anlage "):
        return "anlage"
    if titel.split()[0] in ZAHL:
        return "abschnitt-" + str(ZAHL.index(titel.split()[0])+1)
    raise ValueError(titel)


def vorbereiten(p, ids, ziele):
    doc = html.fromstring(p.read_bytes())
    k = klar(doc.xpath('//div[@class="bibliography"]//td[@class="value"]')[1])
    k = k.removesuffix(",NI").replace(". ", "-").replace("AVO - Sek I", "AVO-Sek-I")
    datum = DATEN[k]
    zeit = klar(doc.xpath('//*[@class="exported-date"]')[0]).split(": ",1)[1]
    meta = dict(kuerzel=k, datei=f"{k}/{datum}.html", dokumentdatum=datum, export=zeit,
                original_sha256=sha256(p.read_bytes()).hexdigest(), pdf=[], offen=[])
    for e in doc.xpath('//div[@class="page-header print" or @class="page-footer" or contains(@class,"exported-information")]'):
        e.drop_tree()
    for e in doc.xpath('//style'):
        e.text = re.sub(r"url\([^)]*\)", "none", e.text)
    # Der Herausgeber verwendet einen gleichlautenden Nummernpräfix in Fundstellen.
    for e in doc.xpath('//body//*'):
        for feld in ("text", "tail"):
            s = getattr(e, feld)
            if s:
                setattr(e, feld, re.sub(r"\b[A-Z]{5}(?=\s+\d{5}\b)", "Gliederungsnummer", s))
        for name in list(e.attrib):
            if name in ("about", "resource", "target", "name", "content") or name.startswith("on"):
                del e.attrib[name]
    titel = f"{k} · {datum}"
    html.etree.SubElement(doc.find("head"), "title").text = titel
    nav = html.Element("nav")
    html.etree.SubElement(nav, "a", href="../index.html").text = "Alle Vorschriften"
    html.etree.SubElement(nav, "span").text = f" · {titel} · Export vom {zeit}"
    doc.find("body").insert(0, nav)
    for i, art in enumerate(doc.xpath("//article")):
        uid = art.get("id").split("_")[0]
        slug = anker(art, i)
        art.set("id", slug)
        for key in (uid, ids.get(uid)):
            if key:
                if key in ziele:
                    raise ValueError(key)
                ziele[key] = (k, slug)
        for absatz in art.xpath('.//div[@class="jurabsatz"]'):
            if m := re.match(r"\((\d+ *[a-z]?)\)", klar(absatz)):
                absatz.set("id", slug + "-absatz-" + m[1].replace(" ", ""))
    counts = Counter()
    for e in doc.xpath('//*[@id]'):
        key = e.get("id")
        counts[key] += 1
        if counts[key] > 1:
            e.set("id", f"{key}-kopie-{counts[key]}")
    return doc, meta


def verlinken(doc, meta, ziele, alle):
    k = meta["kuerzel"]
    statistik = Counter()
    for a in doc.xpath('//a[@href]'):
        href = a.get("href")
        label = klar(a)
        if href == "../index.html":
            continue
        if href.startswith("#"):
            if href[1:] in alle[k]:
                statistik["intern"] += 1
                continue
            if href == "#id":
                a.drop_tag()
                continue
        if href.endswith(".pdf"):
            slug = a.xpath('ancestor::article')[0].get("id")
            pdf = f"anlagen/{slug.removeprefix('anlage-')}.pdf"
            daten = (ROOT/k/pdf).read_bytes()
            if not daten.startswith(b"%PDF"):
                raise ValueError(pdf)
            meta["pdf"].append(dict(datei=pdf, sha256=sha256(daten).hexdigest()))
            a.set("href", pdf)
            continue
        uid = href.rsplit("/", 1)[-1]
        if meta["klasse"] == "Nebenverordnung" and not href.startswith("#") and (
            uid not in ziele or ziele[uid][0] != k
        ):
            statistik["nicht_verfolgt"] += 1
            a.drop_tag()
            continue
        if uid not in ziele:
            art = a.xpath("ancestor::article")
            meta["offen"].append(dict(teil=art[0].get("id") if art else "uebersicht", text=label, ziel=uid))
            a.drop_tag()
            continue
        ziel, slug = ziele[uid]
        if m := re.search(r"Abs(?:atz|\.) *(\d+(?: *[a-z])?)\b", label):
            absatz = slug + "-absatz-" + m[1].replace(" ", "")
            if absatz in alle[ziel]:
                slug = absatz
        prefix = "" if ziel == k else f"../{ziel}/{DATEN[ziel]}.html"
        a.set("href", prefix + "#" + slug)
        statistik["intern" if k == ziel else "quer"] += 1
    meta["links"] = dict(statistik)


def main(ziel=ROOT):
    config = BASIS.parent / "data/config/.env"
    if not config.exists():
        config = BASIS.parent / ".env.example"
    env = {}
    for line in config.read_text().splitlines():
        key, _, value = line.partition("=")
        if key.strip() in {"SCHWERPUNKTVERORDNUNGEN", "NEBENVERORDNUNGEN"}:
            env[key.strip()] = value.strip().strip(chr(34) + chr(39))
    klassen = ablage.vorschriftsklassen(env)
    ids = json.loads((ROOT/"kennungen.json").read_text())
    ziele = {}
    docs = [vorbereiten(p, ids, ziele) for p in sorted((BASIS/"lokal").glob("*.html"))]
    alle = {m["kuerzel"]: set(d.xpath('//*[@id]/@id')) for d,m in docs}
    if set(alle) != set(DATEN) or len(docs) != len(DATEN):
        raise ValueError("Originalbestand in lokal/ prüfen")
    index = html.fromstring('<html lang="de"><head><meta charset="utf-8"><title>Landesrecht</title></head><body><h1>Niedersächsisches Landesrecht</h1><p>Gesamtexporte vom 29.12.2026 · Datum der letzten genannten Änderung</p><ul></ul></body></html>')
    css = docs[0][0].find(".//style").text
    zeilen = []
    dateien = {}
    for doc, meta in docs:
        meta["klasse"] = ablage.klasse(klassen, meta["kuerzel"])
        verlinken(doc, meta, ziele, alle)
        daten, zeile = vereinfachen(doc, meta, css)
        zeilen.append(zeile)
        dateien[meta["datei"]] = daten
        li = html.etree.SubElement(index.find(".//ul"), "li")
        html.etree.SubElement(li, "a", href=meta["datei"]).text = meta["kuerzel"] + " · " + meta["dokumentdatum"] + " · " + meta["klasse"]
        print(meta["kuerzel"],meta["links"],len(meta["offen"]),len(meta["pdf"]))
    for pfad, daten in dateien.items():
        p = ziel/pfad
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(daten)
    (ziel/"recht.css").write_bytes(css.encode())
    ((BASIS if ziel == ROOT else ziel) / "stand.md").write_text(bericht(zeilen, css.encode()), encoding="utf-8")
    (ziel/"index.html").write_bytes(html.tostring(index, encoding="utf-8", doctype="<!doctype html>"))
    (ziel/"katalog.json").write_text(json.dumps({"dokumente":[m for _,m in docs]},ensure_ascii=False,indent=2)+"\n")


if __name__ == "__main__":
    main()
