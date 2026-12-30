"""Lokaler Plausibilitätsvergleich der erzeugten Markdown-Lesefassungen."""
import argparse
import struktur
from collections import Counter
from hashlib import sha256
import html
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
STAND = re.compile(r"^\*\*(.+?) · Stand ab (\d{4}-\d\d-\d\d) bis (offen|\d{4}-\d\d-\d\d)\*\*", re.M)
KRITISCH = re.compile(r"\d+(?:[.,]\d+)?|nicht|kein\w*|nur|muss|müssen|darf|dürfen|kann|soll|mindestens|höchstens|oder|und|ausser|bis")


def woerter(text):
    text = html.unescape(re.sub(r"<[^>\n]+>", " ", text)).replace("\xad", "")
    text = re.sub(r"(?<=\w)-[ \t]*\n\s*(?=[a-zäöü])", "", text)
    return re.findall(r"\d+(?:[.,]\d+)?|[^\W\d_]+|§|%", text.casefold())


def folgen(w):
    return Counter(zip(w, w[1:], w[2:], w[3:]))


def anteil(a, b):
    return round(100 * (a & b).total() / max(1, a.total()), 2)


def kontexte(w):
    fund = {}
    for i in range(4, len(w)-4):
        key = tuple(w[i-4:i] + w[i+1:i+5])
        fund.setdefault(key, set()).add(w[i])
    return fund


def warnungen(a, b):
    # Gleicher eindeutiger Kontext mit geändertem oder ausgelassenem Schlüsselwort.
    links, rechts = kontexte(a), kontexte(b)
    luecken = {tuple(b[i-4:i+4]) for i in range(4, len(b)-3)}
    ebenfalls = {tuple(a[i-4:i+4]) for i in range(4, len(a)-3)}
    for k, alt in links.items():
        neu = rechts.get(k, set())
        # Bei parallelen Formulierungen können im selben Text beide Varianten vorkommen.
        if not neu and k in ebenfalls:
            continue
        if len(alt) != 1 or len(neu) > 1 or alt == neu or (not neu and k not in luecken):
            continue
        if any(KRITISCH.fullmatch(x) for x in alt | neu):
            yield f"{' '.join(k[:4])} [{' '.join(alt)} → {''.join(neu) or '∅'}] {' '.join(k[4:])}"


def vergleichen(soll, ist):
    a, b = woerter(soll), woerter(ist)
    x, y = folgen(a), folgen(b)
    luecken = []
    lang = []
    serie = 0
    for i in range(0, len(a)-39, 40):
        block = a[i:i+40]
        if anteil(folgen(block), y) < 30:
            luecken.append(" ".join(block[:12]))
            serie += 1
            if serie >= 3 and (serie == 3 or i == 200) and i >= 200:
                lang.append(" ".join(a[i-80:i-65]))
        else:
            serie = 0
    hinweise = list(warnungen(a, b))
    for h in warnungen(b, a):
        if " → ∅" in h and not re.search(r"\[\d+ →", h):
            hinweise.append("Zusatz im Download " + h.replace(" → ∅", ""))
    return dict(abdeckung=anteil(x, y), rueckvergleich=anteil(y, x),
                auffaellig=hinweise, lange_luecken=lang,
                relevante_aenderungen=[h for h in hinweise if not re.search(r"\[\d+ → ∅\]", h)], schwache_bloecke=luecken)


def passend(ordner, kuerzel, tag):
    treffer = []
    for p in ordner.glob("????-??-??.md"):
        text = p.read_text()
        m = STAND.search(text)
        if m and m[1] == kuerzel and m[2] <= tag and (m[3] == "offen" or tag <= m[3]):
            treffer.append((p, text))
    return treffer


def folgepruefung(fall, ordner):
    tag = fall["folgetag"]
    k = fall["kuerzel"]
    pfad = ROOT / "nschg-2027.json"
    if not pfad.exists() or sha256(pfad.read_bytes()).hexdigest() != fall["folge_sha256"]:
        return {"tag": tag, "status": "offen", "grund": "Änderungstexte prüfen"}
    treffer = passend(ordner, k, tag)
    if len(treffer) != 1:
        return {"tag": tag, "status": "offen", "grund": "Keine eindeutige Lesefassung"}
    _, text = treffer[0]
    fund = struktur.download(k, text)
    teile = struktur.abschnitte(text, fund)
    befund = {}
    for name, soll in json.loads(pfad.read_text()).items():
        ist = teile.get(name, "")
        wert = vergleichen(soll, ist)
        wert["absatzfolge"] = struktur.merkmale(soll)["Absätze"] == struktur.merkmale(ist)["Absätze"]
        wert["eindeutig"] = sum(n == name for n, _ in fund) == 1
        befund[name] = wert
    ok = len(befund) == 7 and all(w["eindeutig"] and w["abdeckung"] >= 75 and w["absatzfolge"]
                                   and not w["relevante_aenderungen"] for w in befund.values())
    return {"tag": tag, "status": "plausibel" if ok else "prüfen", "teile": befund}


def pruefen(fall, ordner):
    tag, kuerzel = fall["prueftag"], fall["kuerzel"]
    result = dict(referenz=fall["datei"], tag=tag, status="offen")
    texte = []
    for q in fall["quellen"]:
        datei = ROOT / fall["datei"] if q["pfad"] == fall["basis"] else ROOT.parent / q["pfad"]
        erwartet = fall["sha256"] if q["pfad"] == fall["basis"] else q["sha256"]
        if not datei.exists() or sha256(datei.read_bytes()).hexdigest() != erwartet:
            return dict(result, grund=f"Referenz fehlt oder geändert: {datei.name}")
        if datei.suffix == ".html":
            from lxml import html as dom
            artikel = dom.fromstring(datei.read_bytes().decode()).xpath("//article")
            if len(artikel) != 1:
                return dict(result, grund=f"Artikel nicht eindeutig: {datei.name}")
            texte.append(" ".join(artikel[0].itertext()))
        else:
            texte.append(datei.read_text())
    if len(texte) == 2:
        result["quellenvergleich"] = vergleichen(*texte)
    referenz = texte[next(i for i, q in enumerate(fall["quellen"]) if q["pfad"] == fall["basis"])]
    fund = struktur.gliederung(kuerzel, referenz)
    soll = struktur.soll(kuerzel, int(fall["dokumentdatum"][:4]))
    fehlt, extra = struktur.differenz(soll, fund)
    if fehlt or extra:
        return dict(result, status="prüfen", grund="Referenzgliederung", fehlt=fehlt, extra=extra)
    verzeichnis = ordner / Path(fall["datei"]).parent
    if "folgetag" in fall:
        result["folge"] = folgepruefung(fall, verzeichnis)
    treffer = passend(verzeichnis, kuerzel, tag)
    if len(treffer) != 1:
        return dict(result, grund=f"{len(treffer)} passende Lesefassungen")
    p, text = treffer[0]
    teile = re.split(r'^<a id="teil-\d+"></a>', text, flags=re.M)[1:]
    status = re.search(r"(\d+) mit Text · (\d+) fehlend · (\d+) nicht gültig", text)
    if not teile or not status or int(status[1]) > len(teile) or int(status[2]):
        return dict(result, status="prüfen", grund="Teil fehlt oder Gliederung unklar")
    ist = re.sub(r"^Gültig .*|\[[^\n]*?\]\(.*?\)", "", "\n".join(teile), flags=re.M)
    ist = re.sub(r"^Red\. Hinweis zur Geltungsdauer\nAußer Kraft am .*", "", ist, flags=re.M)
    gl = struktur.vergleich(fall, referenz, text)
    gl["stichtag"] = struktur.stichtagsbefund(fall, text)
    werte = [dict(quelle=q["pfad"], **vergleichen(t.split("## Anhang 1")[0], ist))
             for q, t in zip(fall["quellen"], texte)]
    basis = next(w for w in werte if w["quelle"] == fall["basis"])
    gruende = list(gl["stichtag"])
    if "folge" in result and result["folge"]["status"] != "plausibel":
        gruende.append("Folgestand prüfen")
    if gl["fehlt"] or gl["zusaetzlich"] or gl["reihenfolge_abweichend"]:
        gruende.append("Gliederung weicht ab")
    if any("Inhalt" in d or "Absätze" in d for d in gl["einzelfragen"].values()):
        gruende.append("Inhalt oder Absatzfolge prüfen")
    if any("Tabellenzeilen" in d for d in gl["einzelfragen"].values()):
        gruende.append("Tabellenabgleich offen")
    if basis["abdeckung"] < 75 or basis["rueckvergleich"] < 65:
        gruende.append("geringe Textdeckung")
    if re.search(r"^Anlage als pdf", ist, re.M | re.I):
        gruende.append("Anlage nur als PDF-Verweis")
    if basis["relevante_aenderungen"]:
        gruende.append("Schlüsselwort oder Zahl abweichend")
    if basis["lange_luecken"]:
        gruende.append("längere Passage nicht erkannt")
    return dict(result, status="prüfen" if gruende else "plausibel", download=p.name,
                grund=", ".join(gruende), vergleich=werte, struktur=gl)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ordner", type=Path, default=ROOT.parent / "data/lesefassungen")
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()
    faelle = json.loads((ROOT / "katalog.json").read_text())
    bericht = [pruefen(f, args.ordner) for f in faelle]
    if args.json:
        args.json.write_text(json.dumps(bericht, ensure_ascii=False, indent=2) + "\n")
    for r in bericht:
        print(r["referenz"], r["status"], r.get("grund", ""), *(
            f"{w['abdeckung']}/{w['rueckvergleich']}% {len(w['auffaellig'])} Hinweise "
            f"{len(w['schwache_bloecke'])} Blöcke" for w in r.get("vergleich", [])))
    print(dict(Counter(r["status"] for r in bericht)))
    return int(not bericht or any(r["status"] != "plausibel" for r in bericht))


if __name__ == "__main__":
    raise SystemExit(main())
