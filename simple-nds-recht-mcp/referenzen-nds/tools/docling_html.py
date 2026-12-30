"""Erzeugt lokale HTML-Arbeitsfassungen der Einzel-PDFs im Landesbestand."""
import argparse
from hashlib import sha256
from html import escape
from importlib.metadata import version
import json
from pathlib import Path
import tempfile
import sys

ROOT = Path(__file__).resolve().parents[1] / "html"
ZIEL = ROOT


def auswahl(katalog, filterwerte):
    gesucht = {wert.casefold() for wert in filterwerte}
    gefunden = set()
    for pdf in katalog["pdfs"].values():
        if len(pdf["vorschriften"]) != 1:
            continue
        treffer = gesucht.intersection(x.casefold() for x in [pdf["id"], *pdf["vorschriften"]])
        if not gesucht or treffer:
            gefunden.update(treffer)
            yield pdf
    if gesucht - gefunden:
        raise ValueError("Keine Einzel-PDF für " + ", ".join(sorted(gesucht - gefunden)))


def konverter(scan, args):
    import torch
    # Auf älteren x86-CPUs ist der oneDNN-Fallback sehr langsam.
    if torch.backends.cpu.get_cpu_capability() == "DEFAULT":
        torch.backends.mkldnn.enabled = False
    from docling.datamodel.accelerator_options import AcceleratorOptions
    from docling.datamodel.base_models import InputFormat
    from docling.datamodel.pipeline_options import PdfPipelineOptions, TesseractCliOcrOptions
    from docling.document_converter import DocumentConverter, PdfFormatOption

    optionen = PdfPipelineOptions(
        artifacts_path=args.modelle,
        accelerator_options=AcceleratorOptions(device="cpu", num_threads=args.threads),
        do_table_structure=True, do_ocr=scan, enable_remote_services=False,
    )
    if scan:
        optionen.ocr_options = TesseractCliOcrOptions(lang=["deu"], force_full_page_ocr=True)
    return DocumentConverter(
        allowed_formats=[InputFormat.PDF],
        format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=optionen)},
    )


def speichern(pfad, text):
    pfad.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=pfad.parent, encoding="utf-8", delete=False) as tmp:
        tmp.write(text)
    Path(tmp.name).replace(pfad)


def zielpfad(pdf):
    return (ZIEL / pdf["datei"]).with_suffix(".html")


def schulpflicht_html(quelle):
    from laden import schulpflicht, bereinigen

    teile = ['<!doctype html><html lang="de"><meta charset="utf-8">',
             '<title>EB-SchPflRdErl · 01.01.2026</title>',
             '<style>body{max-width:72ch;margin:auto;padding:1em;font:18px/1.5 system-ui}'
             'section{white-space:pre-wrap;margin:1em 0}</style><body>']
    for i, roh in enumerate(schulpflicht(quelle)):
        text = bereinigen(roh, i // 2 + 1).strip()
        if not text:
            raise ValueError("Leere Spalte")
        seite = i // 2 + 1
        spalte = "rechts" if i % 2 else "links"
        teile.append(f'<section id="seite-{seite}-{spalte}">{escape(text)}</section>')
    return "\n".join(teile + ["</body></html>"])


def umwandeln(pdf, args, modelle):

    quelle = ROOT / pdf["datei"]
    ziel = zielpfad(pdf)
    if sha256(quelle.read_bytes()).hexdigest() != pdf["sha256"]:
        raise ValueError("Prüfsumme der PDF stimmt nicht mit katalog.json überein")
    scan = pdf["art"] == "Scan"
    info = {"pdf": pdf["datei"], "sha256": pdf["sha256"], "seiten": pdf["seiten"],
            "docling": version("docling"), "ocr": scan}
    if pdf["id"] == "226234":
        info.update(methode="pdftotext-spalten", spalten=11)
        del info["docling"]
    protokoll = ziel.with_suffix(".json")
    if not args.neu and ziel.is_file() and protokoll.is_file():
        alt = json.loads(protokoll.read_text(encoding="utf-8"))
        if all(alt.get(k) == v for k,v in info.items()) and alt.get("html_sha256") == sha256(ziel.read_bytes()).hexdigest():
            return "vorhanden und geprüft"
    if pdf["id"] == "226234":
        text = schulpflicht_html(quelle)
        bericht = "6 Seiten, 11 Spalten"
    else:
        from docling.datamodel.base_models import ConversionStatus
        if scan not in modelle:
            modelle[scan] = konverter(scan, args)
        ergebnis = modelle[scan].convert(quelle)
        if ergebnis.status != ConversionStatus.SUCCESS:
            raise ValueError(f"{ergebnis.status}: {ergebnis.errors}")
        doc = ergebnis.document
        if len(doc.pages) != pdf["seiten"] or not any(t.text.strip() for t in doc.texts):
            raise ValueError(f"Seitenzahl oder Inhalt prüfen ({len(doc.pages)}/{pdf['seiten']})")
        text = doc.export_to_html(html_lang="de").replace("<html>", '<html lang="de">', 1)
        info.update(tabellen=len(doc.tables), bilder=len(doc.pictures))
        bericht = f"{len(doc.pages)} Seiten, {len(doc.tables)} Tabellen, {len(doc.pictures)} Bildbereiche"
    if "<body>" not in text:
        raise ValueError("HTML ohne body")
    nav = ('<nav><a href="../index.html">Übersicht</a> · '
           f'<a href="{escape(quelle.name)}">Original-PDF</a> · '
           f'<a href="{escape(quelle.stem)}.txt">TXT</a> · '
           'Automatische Arbeitsfassung, fachlich ungeprüft</nav>')
    text = text.replace("<body>", "<body>" + nav, 1)
    info["html_sha256"] = sha256(text.encode()).hexdigest()
    speichern(ziel, text)
    speichern(protokoll, json.dumps(info, ensure_ascii=False, indent=2) + "\n")
    return bericht


def index(katalog):
    liste = ['<!doctype html><html lang="de"><meta charset="utf-8">',
             '<title>PDF-Arbeitsfassungen</title><h1>PDF-Arbeitsfassungen</h1>',
             '<p>Automatisch konvertiert. Wortlaut und Gliederung am Original prüfen.</p><ul>']
    if (ROOT / "QUELLEN-UND-RECHTE.md").is_file():
        liste.insert(-1, '<p><a href="QUELLEN-UND-RECHTE.md">Quellen und Nutzungsrechte (Markdown)</a></p>')
    for pdf in sorted(katalog["pdfs"].values(), key=lambda p: p["datei"]):
        quelle = ROOT / pdf["datei"]
        links = []
        for suffix, titel in [(".pdf", "PDF"), (".txt", "TXT"), (".html", "HTML")]:
            p = quelle.with_suffix(suffix)
            if p.is_file():
                links.append(f'<a href="{escape(p.relative_to(ROOT).as_posix())}">{titel}</a>')
        if links:
            liste.append(f'<li>{escape(quelle.stem)} · {" · ".join(links)}</li>')
    liste.append("</ul><h2>Vergleichstexte nach Vorschrift</h2><ul>")
    for doc in katalog["dokumente"]:
        if (ROOT / doc["datei"]).is_file():
            name = escape(doc["datei"])
            liste.append(f'<li><a href="{name}">{name}</a></li>')
    speichern(ZIEL / "index.html", "\n".join(liste + ["</ul></html>"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("auswahl", nargs="*", help="Kürzel oder Katalog-ID, ohne Auswahl alle Einzel-PDFs")
    parser.add_argument("--liste", action="store_true", help="Auswahl ohne Docling anzeigen")
    parser.add_argument("--neu", action="store_true", help="auch geprüfte Ausgaben neu erzeugen")
    parser.add_argument("--modelle", type=Path, help="lokales Docling-Modellverzeichnis")
    parser.add_argument("--threads", type=int, default=1, help="CPU-Threads pro Verarbeitung")
    args = parser.parse_args()
    if args.threads < 1:
        parser.error("--threads muss positiv sein")
    katalog = json.loads((ROOT / "katalog.json").read_text(encoding="utf-8"))
    try:
        dateien = list(auswahl(katalog, args.auswahl))
    except ValueError as exc:
        parser.error(str(exc))
    if args.liste:
        for pdf in dateien:
            print(pdf["id"], pdf["datei"], "OCR" if pdf["art"] == "Scan" else "")
        return 0
    fehler = 0
    modelle = {}
    for nr, pdf in enumerate(dateien, 1):
        print(f"[{nr}/{len(dateien)}] {pdf['datei']}", flush=True)
        try:
            print(umwandeln(pdf, args, modelle), flush=True)
            index(katalog)
        except ImportError as exc:
            print(f"Docling-Installation prüfen: {exc}", file=sys.stderr)
            return 1
        except Exception as exc:
            print(f"Fehler bei {pdf['id']}: {exc}", file=sys.stderr)
            fehler += 1
    print(f"{len(dateien) - fehler} bereit, {fehler} Fehler")
    return int(bool(fehler))


if __name__ == "__main__":
    sys.exit(main())
