"""Prüft die Referenz unabhängig vom aktuellen Download und erstellt den Befund."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import struktur

ROOT = Path(__file__).resolve().parent


def merkliste(text):
    return [int(x) for x in re.findall(r"(?m)^[ \t]*(\d{1,2})\)[ \t]+(?=\D)", text)]


def inventar(fall):
    p = ROOT / fall["datei"]
    text = p.read_text()
    k = fall["kuerzel"]
    fund = struktur.gliederung(k, text)
    erwartet = struktur.soll(k, int(fall["dokumentdatum"][:4]))
    fehlt, extra = struktur.differenz(erwartet, fund)
    fehler = []
    if fehlt or extra:
        fehler.append(f"fehlend {fehlt}, zusätzlich {extra}")
    if sha256(p.read_bytes()).hexdigest() != fall["sha256"]:
        fehler.append("Prüfsumme")
    for q in fall["quellen"]:
        datei = ROOT.parent / q["pfad"]
        if not datei.exists() or sha256(datei.read_bytes()).hexdigest() != q["sha256"]:
            fehler.append(q["pfad"])
    if "folgetag" in fall:
        folge = ROOT / "nschg-2027.json"
        if not folge.exists() or sha256(folge.read_bytes()).hexdigest() != fall["folge_sha256"]:
            fehler.append("Folgestand")
    if text.count("~~~") != 2 * text.count("~~~text"):
        fehler.append("Textblock")
    for tag in ("table", "tr", "td", "th", "sup"):
        if len(re.findall("<" + tag + r"\b", text)) != text.count("</" + tag + ">"):
            fehler.append(tag)
    teile = {}
    fundstellen = dict(fund)
    for name, s in struktur.abschnitte(text, fund).items():
        body = re.sub(r"(?m)^##.*|~~~(?:text)?", "", s).strip()
        if not body and not name.startswith("Anhang "):
            fehler.append(name + " leer")
        teile[name] = dict(zeile=fundstellen[name], **struktur.merkmale(s),
                           tabellen=s.count("<table"), zeilen=s.count("<tr"), zellen=s.count("<td"),
                           hochstellungen=s.count("<sup>"), notenmarker=merkliste(s),
                           sha256=sha256(s.encode()).hexdigest())
    return dict(datei=fall["datei"], fehler=fehler, teile=teile)


def pruefe():
    faelle = json.loads((ROOT / "katalog.json").read_text())
    erwartet = {str(Path(q["datei"]).with_suffix(".md")) for ordner in ("referenzen-extern/html", "referenzen-nds/html")
                for q in json.loads((ROOT.parent / ordner / "katalog.json").read_text())["dokumente"]}
    ist = {str(p.relative_to(ROOT)) for p in ROOT.glob("*/*.md") if p != ROOT / "html/README.md"}
    if not erwartet == ist == {f["datei"] for f in faelle} or len(faelle) != len(ist):
        raise ValueError("Katalog und Dateibestand stimmen nicht überein")
    return [inventar(f) for f in faelle]


def bericht(daten, lauf):
    ergebnisse = {d["referenz"]: d for d in lauf}
    if set(ergebnisse) != {d["datei"] for d in daten}:
        raise ValueError("Downloadbericht passt nicht zum Bestand")
    t = ["# Strukturprüfung vom 29.12.2026", "",
         "Die Spalten zählen Hauptparagraphen oder Erlassnummern, Anlagen und Anhänge einschließlich Unteranlagen sowie darin enthaltene Paragraphen. Unter HTML stehen Tabellen, Zeilen und Datenzellen. Ein Strich bedeutet, dass keine HTML-Tabelle erkannt wurde. PDF-Tabellen stehen als Text im Dokument.", "",
         "Die letzte Spalte zeigt den Vergleich mit den örtlichen Lesefassungen. Die Detailzahl zählt Teile mit abweichenden Markern oder Tabellenzeilen. Sie ist keine Fehlerzahl. Zusätzliche historische Anhänge und Wegfallvermerke ohne Download-Gegenstück werden gesondert behandelt.", "",
         "| Dokument | Hauptteile | Anlagen / Anhänge | § darin | HTML | Download | Details |",
         "|---|---:|---:|---:|---|---|---:|"]
    gesamt = Counter()
    for d in daten:
        pfad = d["datei"]
        r = ergebnisse[pfad]
        teile = d["teile"]
        haupt = sum(n.startswith(("§", "Nr ")) for n in teile)
        innen = sum("/§" in n for n in teile)
        anlagen = len(teile)-haupt-innen
        werte = [sum(w[q] for w in teile.values()) for q in ("tabellen", "zeilen", "zellen")]
        gesamt.update(Hauptteile=haupt, Anlagen=anlagen, Innen=innen, Tabellen=werte[0], Zeilen=werte[1], Zellen=werte[2])
        gl = r.get("struktur")
        zustand = "offen" if gl is None else "zugeordnet"
        if gl and (gl["fehlt"] or gl["zusaetzlich"]):
            zustand = "abweichend " + ", ".join(gl["fehlt"] + gl["zusaetzlich"])
        if gl and gl["pdf_verweise"]:
            zustand += f", {len(gl['pdf_verweise'])} PDF-Verweis(e)"
        if gl and gl["reihenfolge_abweichend"]:
            zustand += ", Reihenfolge"
        if gl and gl["stichtag"]:
            zustand += ", § 191 prüfen"
        detail = len(gl["einzelfragen"]) if gl else "–"
        html = " / ".join(map(str, werte)) if werte[0] else "–"
        t.append(f"| [{pfad[:-3]}]({pfad}) | {haupt} | {anlagen} | {innen} | {html} | {zustand} | {detail} |")
    print(dict(gesamt))
    t.extend(["", "## Grenzen", "",
              "Sechs Strichvermerke in den drei Fassungen der EB-AVO-GOBAK zu Nr. 4 und 22 sind im PDF so enthalten. Die drei NSchG-Anhänge dokumentieren früheres Recht. Bei den NPersVG-Aufhebungen werden gemeinsam bezeichnete Paragraphen einzeln erfasst. Eine fehlende Archivfassung bleibt offen.", "",
              "Die Nummernfolgen sind im Prüfprogramm hinterlegt. Strukturtreffer belegen keine vollständige inhaltliche Übereinstimmung. Für OCR, Tabellen in fester Breite, Fußnoten und historische Geltung bleiben die Originale maßgeblich. [Einzelbefunde und Prüfverfahren](README.md)."])
    (ROOT / "vollstaendigkeit.md").write_text("\n".join(t)+"\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", type=Path)
    parser.add_argument("--bericht-aus", type=Path)
    args = parser.parse_args()
    daten = pruefe()
    if args.json:
        args.json.write_text(json.dumps(daten, ensure_ascii=False, indent=2)+"\n")
    for d in daten:
        if d["fehler"]:
            print(d["datei"], d["fehler"])
    print(len(daten), "Dokumente,", sum(len(d["teile"]) for d in daten), "Teile")
    if any(d["fehler"] for d in daten):
        raise SystemExit(1)
    if args.bericht_aus:
        bericht(daten, json.loads(args.bericht_aus.read_text()))
