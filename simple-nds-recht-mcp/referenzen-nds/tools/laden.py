"""Landes-PDFs aus dem Katalog beziehen und seitenweise als Text erschließen."""
import argparse
import hashlib
import tempfile
import json
import os
import re
from pathlib import Path
import subprocess
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[1] / "html"


KATALOG = json.loads((ROOT / "katalog.json").read_text(encoding="utf-8"))


def pdf_name(nummer):
    return KATALOG["pdfs"][nummer]["datei"]


def pruefen(pfad, dok):
    daten = pfad.read_bytes()
    if not daten.startswith(b"%PDF-") or hashlib.sha256(daten).hexdigest() != dok["sha256"]:
        raise ValueError(f"{pfad.name}: PDF weicht vom Katalog ab")


def beziehen(dok, pdf, quelle):
    fehler = []
    for fund in dok["quellen"]:
        if quelle and fund["herkunft"] != quelle:
            continue
        try:
            with tempfile.TemporaryDirectory(dir=pdf.parent) as tmp:
                neu = Path(tmp) / "download.pdf"
                with urllib.request.urlopen(fund["url"], timeout=45) as antwort:
                    if not antwort.geturl().startswith("https://"):
                        raise ValueError("Unsichere Weiterleitung")
                    neu.write_bytes(antwort.read())
                pruefen(neu, dok)
                neu.replace(pdf)
                return
        except (OSError, ValueError) as exc:
            fehler.append(f"{fund['herkunft']}: {exc}")
    raise ValueError("; ".join(fehler) or "Keine passende Quelle")


def laden(dok, offline=False, quelle=None):
    pdf = ROOT / dok["datei"]
    pdf.parent.mkdir(parents=True, exist_ok=True)
    if not pdf.exists() and "bisher" in dok:
        for alt in (ROOT / dok["bisher"], ROOT / (dok["id"] + ".pdf")):
            if alt.is_file():
                pruefen(alt, dok)
                alt.rename(pdf)
                txt = alt.with_suffix(".txt")
                if txt.is_file() and not pdf.with_suffix(".txt").exists():
                    txt.rename(pdf.with_suffix(".txt"))
                break
    if not pdf.exists() and not offline:
        beziehen(dok, pdf, quelle)
    pruefen(pdf, dok)
    ziel = pdf.with_suffix(".txt")
    if dok["id"] == "226234":
        spalten = [bereinigen(s, i // 2 + 1).strip() for i, s in enumerate(schulpflicht(pdf))]
        text = "".join("\n\n".join(spalten[i:i+2]) + "\f"
                       for i in range(0, len(spalten), 2)).encode()
    elif dok["art"] == "Scan" and ziel.exists():
        text = ziel.read_bytes()
    elif dok["art"] == "Scan":
        seiten = []
        for nr in range(1, dok["seiten"] + 1):
            bild = subprocess.check_output(["pdftoppm", "-singlefile", "-f", str(nr), "-r", "240", "-gray", pdf])
            seiten.append(subprocess.check_output(["tesseract", "stdin", "stdout", "-l", "deu"], input=bild,
                                                  env=os.environ | {"OMP_THREAD_LIMIT": "1"}))
        text = b"\f".join(seiten) + b"\f"
    else:
        text = subprocess.check_output(["pdftotext", "-layout", "-enc", "UTF-8", pdf, "-"])
    if not text.strip() or text.count(b"\f") != dok["seiten"]:
        raise ValueError("Text oder Seitenzahl prüfen")
    ziel.write_bytes(text)


# Letzte Seite mit zwei Spalten und erste Seite der Anlagen zum Erlass.
ANLAGEN = {
    "136513": (29, 35), "64007": (31, 37), "110377": (31, 37),
    "136515": (49, 59), "64008": (49, 59), "110382": (50, 60),
}


def spalte(pdf, links, erste, letzte):
    """Die Spaltengrenze liegt in diesen A4-PDFs bei 298 Punkten."""
    text = subprocess.check_output([
        "pdftotext", "-layout", "-enc", "UTF-8", "-f", str(erste), "-l", str(letzte),
        "-x", "0" if links else "298", "-W", "298", "-H", "842", pdf, "-"
    ]).decode()
    seiten = text.split("\f")[:-1]
    if len(seiten) != letzte - erste + 1:
        raise ValueError(f"{pdf.name}: unvollständiger Spaltenauszug")
    return seiten


def getrennt(pdf, seiten, erlass):
    letzte, anlage = ANLAGEN[pdf.stem.split("_", 1)[0]]
    kopf = re.split(r"(?m)^[ \t]*Fassung ab ", seiten[0])
    if len(kopf) != 3 or "Ergänzende Bestimmungen" not in kopf[2]:
        raise ValueError(f"{pdf.name}: Titelblatt prüfen")
    text = spalte(pdf, not erlass, 2, letzte)
    if not re.search(r"Dieser Erlass tritt" if erlass else r"Diese Verordnung tritt", text[-1]):
        raise ValueError(f"{pdf.name}: Spalte oder Schlussbestimmung prüfen")
    if "Nr." not in seiten[anlage - 1][:350] or "§" not in seiten[letzte][:350]:
        raise ValueError(f"{pdf.name}: Anlagen prüfen")
    anlagen = seiten[anlage - 1:] if erlass else seiten[letzte:anlage - 1]
    return ["Fassung ab " + kopf[2 if erlass else 1], *text, *anlagen]


def schulpflicht(pdf):
    links = spalte(pdf, True, 1, 6)
    rechts = spalte(pdf, False, 1, 5)
    ende = re.search(r"31\.12\.2031 außer Kraft\.", links[-1])
    if not ende:
        raise ValueError("Ende des Schulpflicht-Erlasses prüfen")
    return [s for paar in zip(links, rechts) for s in paar] + [links[-1][:ende.end()]]


def bereinigen(seite, nr):
    """Entfernt Seitenköpfe, Seitenzahlen und technische Angaben."""
    seite = re.sub(r"[\x00-\x08\x0b\x0e-\x1f\u00ad]", "", seite)
    zeilen = [z.rstrip() for z in seite.splitlines() if z.strip()]
    if not zeilen:
        return ""
    if re.fullmatch(r"(?:Verordnung|Ergänzende Bestimmungen|(?:\[S\] )?Amtlicher Teil)", zeilen[0].strip()):
        zeilen.pop(0)
    if zeilen and re.fullmatch(rf"[-– ]*{nr}[-– ]*", zeilen[0]):
        zeilen.pop(0)
    if zeilen and re.fullmatch(rf"[-– ]*{nr}[-– ]*", zeilen[-1]):
        zeilen.pop()
    zeilen = [z for z in zeilen if not re.search(
        r"^\s*(?:Nicht ?amtliche Lesefassung|gespeichert:|© |\d+ / \d+\s*$|"
        r"- Seite \d+ von \d+ -|.*SVBl[I.]? 1/202[36].*$|.*\.docx?\b)", z, re.I)]
    return re.sub(r"\b[A-Z]{5}(?=\s+\d{5}\b)", "Gliederungsnummer", "\n".join(zeilen))


def wortlaut(pdf, kuerzel):
    nummer = pdf.stem.split("_", 1)[0]
    seiten = pdf.with_suffix(".txt").read_text().split("\f")[:-1]
    if nummer in ANLAGEN:
        seiten = getrennt(pdf, seiten, kuerzel.startswith("EB-"))
    elif nummer == "226234":
        seiten = schulpflicht(pdf)
    texte = []
    for i, seite in enumerate(seiten, 1):
        nr = i
        if nummer in ANLAGEN and i > ANLAGEN[nummer][0] and kuerzel.startswith("EB-"):
            nr += ANLAGEN[nummer][1] - ANLAGEN[nummer][0] - 1
        texte.append(bereinigen(seite, nr))
    text = "\n\n".join(texte)
    if nummer in ("220431", "220432", "162476", "187026", "182741", "162477"):
        titel = "Verordnung über berufsbildende Schulen" if kuerzel == "BbS-VO" else "Ergänzende Bestimmungen für das berufsbildende Schulwesen"
        start = text.rindex(titel, 0, text.index("Inhaltsübersicht"))
        text = text[start:]
    if kuerzel in ("NSchG", "BbS-VO", "EB-BbS"):
        anfang = text.index("Inhaltsübersicht")
        if nummer in ("162477", "182741"):
            anfang = text.index("Inhaltsübersicht", anfang + 1)
        marke = {"220431": "§§ 1 - 32, Erster Teil", "220432": "Erster Abschnitt EB-BbS - Allgemeines"}.get(
            nummer, "Erster Abschnitt" if kuerzel == "EB-BbS" else "Erster Teil")
        if nummer in ("220431", "220432"):
            ende = text.index(marke, anfang)
        else:
            ende = text.index(marke, text.index(marke, anfang) + len(marke))
        text = text[:anfang] + text[ende:]
    if nummer == "151500":
        zweiter_kopf = text.index("Niedersächsisches Schulgesetz", 60)
        text = text[:zweiter_kopf] + text[text.index("Erster Teil", zweiter_kopf):]

    if nummer == "176979":
        text = re.sub(r"(?m)^(?:SVBI 1/2023|\||\[8\]|BEE _+U+|ER \.\..*|9|10|11)\s*$", "", text)
    return text.strip()


def markdown(text):
    """Abschnitte als Überschriften, Tabellen und Formulare in fester Breite."""
    muster = re.compile(
        r"§\s*\d+(?:\s*[a-z])?(?:\s+BbS-VO - .*)?|\d+\s*[-–]\s*Zu §\s*\d+.*|"
        r"(?:Erster|Zweiter|Dritter|Vierter|Fünfter|Sechster|Siebenter|Siebter|Achter) Abschnitt.*|"
        r"[„]?A\s*n\s*l\s*a\s*g\s*e\s+\d+(?:\s*[a-z])?(?:\s*\(zu .*)?|\d+\.\s+Zu §.*"
    )
    teile, block = [], []
    for zeile in text.splitlines():
        kopf = zeile.strip()
        if len(kopf) <= 95 and muster.fullmatch(kopf):
            if block:
                teile.append("~~~text\n" + "\n".join(block).strip("\n") + "\n~~~")
                block.clear()
            teile.append("## " + kopf)
        else:
            block.append(zeile)
    if block:
        teile.append("~~~text\n" + "\n".join(block).strip("\n") + "\n~~~")
    return "\n\n".join(teile)


def schreiben(dok):
    pfad = ROOT / dok["datei"]
    texte = [wortlaut(ROOT / pdf_name(i), dok["kuerzel"]) for i in dok["pdf_ids"]]
    # Das ältere Titelblatt endet mit einem überzähligen „und“.
    if len(texte) == 2 and dok["kuerzel"] == "VO-GO":
        texte[1] = re.sub(r"und\s+(?=Aufgrund des § 11)", "\n\n", texte[1], count=1)
    if any(re.sub(r"\s+", "", t) != re.sub(r"\s+", "", texte[0]) for t in texte[1:]):
        raise ValueError(f"{pfad.name}: Fassungen unterscheiden sich")
    if not texte[0] or re.search(r"(?m)^\s*(?:©|Quelle: https?://|gespeichert:)", texte[0]):
        raise ValueError(f"{pfad.name}: Text prüfen")
    pfad.parent.mkdir(exist_ok=True)
    pfad.write_text(f"# {dok['kuerzel']} · {dok['dokumentdatum']}\n\n{markdown(texte[0])}\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kuerzel", nargs="*", help="z. B. NSchG BbS-VO")
    parser.add_argument("--quelle", choices=("mk", "nibis"), help="Anbieter eingrenzen")
    parser.add_argument("--offline", action="store_true", help="kein Netzwerkzugriff")
    parser.add_argument("--liste", action="store_true", help="Dateien und URLs anzeigen")
    parser.add_argument("--nur-lesefassungen", action="store_true", help="nur als Lesefassung bezeichnete Quellen")
    parser.add_argument("--mit-material", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    kuerzel = {k.casefold() for k in args.kuerzel}
    auswahl = {}
    for i, pdf in KATALOG["pdfs"].items():
        if kuerzel and kuerzel.isdisjoint(k.casefold() for k in pdf["vorschriften"]):
            continue
        quellen = [q for q in pdf["quellen"] if (not args.quelle or args.quelle == q["herkunft"])
                   and (not args.nur_lesefassungen or "lesefassung" in q.get("art", pdf["art"]).lower())]
        if quellen:
            auswahl[i] = pdf | {"quellen": quellen}
    fehlt = kuerzel - {k.casefold() for p in auswahl.values() for k in p["vorschriften"]}
    if fehlt or not auswahl:
        parser.error("Keine passenden PDFs für " + (", ".join(sorted(fehlt)) or "diese Auswahl"))
    if args.liste:
        for pdf in auswahl.values():
            print(pdf["datei"], *(q["url"] for q in pdf["quellen"]))
        return 0
    fehler = 0
    for pdf in auswahl.values():
        try:
            laden(pdf, offline=args.offline, quelle=args.quelle)
            print(pdf["datei"], "geprüft")
        except (OSError, ValueError, subprocess.CalledProcessError) as exc:
            print(pdf["id"], exc, file=sys.stderr)
            fehler += 1
    if fehler:
        return 1
    texte = [d for d in KATALOG["dokumente"] if set(d["pdf_ids"]) <= auswahl.keys()
             and (not kuerzel or d["kuerzel"].casefold() in kuerzel)
             and args.quelle != "nibis"]
    for dok in texte:
        try:
            schreiben(dok)
        except (OSError, ValueError, subprocess.CalledProcessError) as exc:
            print(dok["datei"], exc, file=sys.stderr)
            fehler += 1
    from docling_html import index
    index(KATALOG)
    print(len(auswahl), "PDFs,", len(texte) - fehler, "Markdown-Dateien bereit,", fehler, "Fehler")
    return int(bool(fehler))


if __name__ == "__main__":
    sys.exit(main())
