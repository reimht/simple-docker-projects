"""Erzeugt den festen Prüfbestand aus den Quellsammlungen und dokumentierten Ergänzungen."""
import json
from hashlib import sha256
from pathlib import Path
import schulgesetz

ZIEL = Path(__file__).resolve().parent
BELEG = "https://www.mk.niedersachsen.de/download/216676/MK_SVBl_4_25_Amtl._Teil_S.209-218_.pdf"
# Stichproben innerhalb des vermuteten Zeitraums, keine Gültigkeitsaussage.
PROBEN = {"2014": "2015-08-01", "2017": "2017-08-01", "2019": "2019-08-01",
          "2023": "2023-08-01", "2025": "2025-08-18"}


def einmal(text, alt, neu):
    if text.count(alt) != 1:
        raise ValueError(f"Fundstelle erneut prüfen: {alt}")
    return text.replace(alt, neu)


def ergaenzen(fall, text):
    pfad = fall["datei"]
    listen = json.loads((ZIEL / "listen.json").read_text()).get(pfad)
    if listen:
        if sha256(text.encode()).hexdigest() != listen["sha256"]:
            raise ValueError(f"{pfad}: Zuordnung der Listennummern prüfen")
        zeilen = text.splitlines(keepends=True)
        for nr, label in listen["zeilen"].items():
            j = int(nr) - 1
            if not zeilen[j].startswith(label + " "):
                zeilen[j] = label + " " + zeilen[j]
        text = "".join(zeilen)
        fall["listenpositionen"] = len(listen["zeilen"])
    if pfad == "NBG/2024-11-06.md":
        # Der Ausgangstext endet bei Nr. 91. Nr. 93 ist vom selben Tag.
        teile = json.loads((ZIEL / "nbg-aenderungen.json").read_text())
        fall.update(beleg="https://www.verkuendung-niedersachsen.de/api/ndsgvbl/2024/93/0/nds-gvbl-2024-93.pdf",
                    korrektur="Nds. GVBl. 2024 Nr. 93, Art. 1 und 2, Stand 01.02.2025",
                    archivteile=list(teile))
        for nr, ziel in {"25": "§ 26", "80": "§ 80 a", "108": "§ 108 a",
                         "117": "§ 118", "118": "Siebenter Teil"}.items():
            start = text.index(f"\n§ {nr}\n") + len(nr) + 4
            ende = text.index("\n" + ziel + "\n", start)
            text = text[:start] + teile[nr]["text"] + "\n" + text[ende:]
        for nr, ziel in {"19a": "§ 20", "120b": "§ 121", "133": "_______________________"}.items():
            marker = f"\n{ziel}\n"
            text = einmal(text, marker, f"\n§ {nr}\n{teile[nr]['text']}\n" + marker)
        text = text.replace("zuletzt geändert durch Art. 4 des Gesetzes v. 6.11.2024",
                            "geändert durch Art. 4 des Gesetzes v. 6.11.2024")
        text = einmal(text, "- Gliederungsnummer 20411", "und Gesetz vom 6.11.2024 (Nds. GVBl. 2024 Nr. 93) – Gliederungsnummer 20411")
    if pfad.startswith("NVwVfG/"):
        fall.update(archivteile=["5a", "5b", "5c"], korrektur="Wegfallvermerke laut Lesefassung 01.08.2015")
        text = einmal(text, "\n§ 6\n", "".join(f"\n§ 5{c}\n\n(weggefallen)\n" for c in "abc") + "\n§ 6\n")
    if pfad == "BbS-VO/2014-06-23.md":
        fall.update(korrektur="Anlage 4, § 7, Überschrift anhand der Lesefassung 01.08.2015 ergänzt")
        text = einmal(text, " " * 57 + "7\n" + " " * 45 + "Schriftliche Prüfungen",
                      "~~~\n\n## § 7\n\n~~~text\nSchriftliche Prüfungen")
    if pfad.startswith("EB-AVO-GOBAK/"):
        for nr in ("26 - Zu den Anlagen", "Nr. 28 – Zu § 28"):
            text = einmal(text, f"\n{nr}\n", f"\n~~~\n\n## {nr}\n\n~~~text\n")
    if pfad.startswith("EB-SchPflRdErl/"):
        text = einmal(text, "\n   7. Schlussbestimmungen\n", "\n~~~\n\n## 7. Schlussbestimmungen\n\n~~~text\n")
    if pfad.startswith("VO-GO/"):
        text = einmal(text, "## „A n l a g e 1", "## Anlage 1")
    if pfad.startswith("NSchG/2026"):
        for n in "123":
            text = einmal(text, " " * 32 + f"ANHANG {n}\n~~~", f"~~~\n\n## Anhang {n}")
    if pfad.startswith("BbS-VO/") and pfad[7:11] in ("2014", "2017", "2019"):
        import re
        text, anzahl = re.subn(r"(?m)^ +Berufsschulabschluss$", "~~~\n\n## § 1\n\n~~~text\nBerufsschulabschluss", text)
        if anzahl != 1:
            raise ValueError(pfad)
        fall["strukturhinweis"] = "Anlage 1, § 1 nach Gliederung der örtlichen Lesefassung"
    if pfad == "BbS-VO/2025-05-26.md":
        marke = "\n§ 2\n- gestrichen -\n"
        start = text.index(marke) + len(marke)
        text = text[:start] + text[text.index("\nAnlage 2\n", start):]
        fall["korrektur"] = "Anlage 1, überholten Text nach Streichungsvermerk zu § 2 ausgeklammert, Landes-PDF 220431"
    if pfad == "SchFRdErl/2024-04-01.md":
        text = einmal(text, "\n14. Schlussbestimmungen", "\n15. Schlussbestimmungen")
        fall["korrektur"] = "Nr. 15 laut Landesfassung 2023 und Lesefassung 2024, doppelte 14 berichtigt"
    if pfad == "EB-BbS/2022-08-01.md":
        text = einmal(text, "Sechstter Abschnitt", "Sechster Abschnitt")
    if pfad.startswith("Nds-ArbZVO-Schule/"):
        fall["korrektur"] = "Eingangsformel aus der lokalen HTML-Fassung vor der Inhaltsübersicht"
        text = einmal(text, "\nErster Abschnitt\n", "\nAufgrund des § 60 Abs. 5 Satz 1 und des § 63 Abs. 2 des Niedersächsischen Beamtengesetzes (NBG) vom 25. März 2009 (Nds.GVBl. S.72), zuletzt geändert durch Artikel 2 des Gesetzes vom 17. November 2011 (Nds.GVBl. S.422), wird verordnet:\n\nErster Abschnitt\n")
    if pfad.startswith("NDSG/"):
        text = einmal(text, " (\n\n4) Personenbezogene", "\n\n(4) Personenbezogene")
    if pfad.startswith("NBG/"):
        text = einmal(text, "Dienstbehörde. (3) Die personalverwaltende", "Dienstbehörde.\n\n(3) Die personalverwaltende")
    marker = {"NBG/2024-11-06.md": "Neben dem Anspruch der Beamtinnen",
              "NPersVG/2023-06-21.md": "Für Streitigkeiten aus diesem Gesetz",
              "NSchG/2025-06-25.md": "Der Schulvorstand hat\n"}
    if pfad in marker:
        anfang = "\n<sup>1</sup>" + marker[pfad]
        text = einmal(text, anfang, "\n(1) " + anfang[1:])
        fall["absatzhinweis"] = "Absatzmarke (1) anhand der Gliederung und der lokalen Lesefassung ergänzt"
    if pfad.startswith("NSchG/2026"):
        text, januar = schulgesetz.teilen(text, (ZIEL / "NSchG/2025-06-25.md").read_text())
        delta = json.dumps(januar, ensure_ascii=False, indent=2) + "\n"
        (ZIEL / "nschg-2027.json").write_text(delta)
        fall.update(beleg=schulgesetz.BELEG, folgetag="2027-01-01",
                    folge_sha256=sha256(delta.encode()).hexdigest(),
                    korrektur="Art. 4, sieben Änderungen getrennt, Vorwortlaut in §§ 1 und 16 aus der Fassung 2025")
    if pfad == "SchFRdErl/2023-01-01.md":
        fall["korrektur"] = "OCR-Zeichen und Nummerierung nach Scan, Parallelstellen 2024 und Lesefassung 2023"
        for alt, neu in [
            ("4.2Bei", "4.2 Bei"), ("5.2Im", "5.2 Im"), ("71 Jede Schule", "7.1 Jede Schule"),
            ("(8 32 Abs.", "(§ 32 Abs."), ("8 62 Abs.", "§ 62 Abs."), ("$ 113", "§ 113"),
            ("88 7 Abs.", "§§ 7 Abs."), ("diegemäß 8 23", "die gemäß § 23"),
            ("8 7 Abs. 1NRKVO", "§ 7 Abs. 1 NRKVO"), ("8 7 Abs. 3", "§ 7 Abs. 3"),
            ("8 8 Abs. 1 Satz INRKVO", "§ 8 Abs. 1 Satz 1 NRKVO"),
            ("$ 9 NRK-\nVO", "§ 9 NRKVO"), ("8 42 Abs. 1S.", "§ 42 Abs. 1 S."),
            ("8 49 NBG", "§ 49 NBG"), ("$ 331", "§ 331"), ("838 a", "§ 38 a"),
        ]:
            text = einmal(text, alt, neu)
        text = text.replace(" Il ", " II ").replace(" Il.", " II.").replace("RaErl.", "RdErl.")
    if pfad == "EB-BbS/2022-08-01.md":
        text = einmal(text, "Gesundheit fördern und präventiv handeln</td> <td>180</td>",
                      "Gesundheit fördern und präventiv handeln</td> <td>160</td>")
        fall["korrektur"] = "Lernfeld 4, 160 statt 180 nach Landes-PDF 187026"
    if pfad.startswith("NPersVG/"):
        text = einmal(text, "'Stimmenthaltung gilt als Ablehnung. <sup>2</sup>Bei",
                      "<sup>2</sup>Stimmenthaltung gilt als Ablehnung. <sup>3</sup>Bei")
        fall["korrektur"] = "Satznummern in § 31 Abs. 2 laut örtlicher Lesefassung"
    if pfad.startswith("VerKultRdErl/"):
        anlagen = (ZIEL / "verkult-2011.txt").read_text()
        fall.update(beleg="https://www.niedersachsen.de/download/66550/Nds._MBl._Nr._28_2011_vom_10.08.2011_S._517-540.pdf#page=7",
                    pdf_sha256="419f9fda4a9eb218450f7c470f84655dccb083d0f194e14e97694632baeec94a",
                    korrektur="Erlass vom 22.06.2011, Nds. MBl. S. 523–529, Nr. 2 und 3 und Anlagen 2 und 3 ab 01.08.2011")
        text = text[:text.index("\n2. Vereinbarung über Berufsoberschulen")] + (
            "\n2. Rahmenvereinbarung über die Berufsoberschule (Beschluss vom 25.11.1976 i. d. F. vom 3.12.2010) – Anlage 2 –.\n\n"
            "3. Rahmenvereinbarung über die Zertifizierung von Fremdsprachenkenntnissen in der beruflichen Bildung "
            "(Beschluss vom 20.11.1998 i. d. F. vom 27.6.2008) – Anlage 3 –.\n"
        ) + text[text.index("\n4. Rahmenvereinbarung über Fachschulen"):]
        text = einmal(text, "(Nds.MBl. Nr.19/2010 S.516)", "(Nds.MBl. Nr.19/2010 S.516) und vom 22.06.2011 (Nds. MBl. S. 523)")
        text = text[:text.index("\nAnlage 2\n")] + "\n" + anlagen + text[text.index("\nAnlage 4\n"):]
    if pfad.startswith("VO-GO/"):
        parallel = ZIEL.parent / "referenzen-extern/VO-GO/2022-01-25.md"
        tabelle, = [z for z in parallel.read_text().splitlines() if z.startswith("<table>") and "absehbarer Zeit" in z]
        start = text.index("\n sehr gut =", text.index("## §7\n"))
        ende = text.index("\n(3) In jedem Schulhalbjahr", start)
        if text[start:ende].count("nicht behoben") != 1 or tabelle.count("<tr>") != 6:
            raise ValueError("Notentabelle prüfen")
        text = text[:start] + "\n~~~\n\n" + tabelle + "\n\n~~~text" + text[ende:]
        fall["korrektur"] = "§ 7 Abs. 2, sechs Tabellenzeilen anhand der HTML-Parallelfassung 2022 wiederhergestellt"
    if pfad.startswith("KAM-BBSRdErl/"):
        text = text.replace("Ressourcen verwalten”", "Ressourcen managen”")
        text = einmal(text, "Ergebnisse und Erfolge beachten”", "Ergebnisse und Erfolge bewerten”")
        fall["korrektur"] = "Tabellenköpfe R und E laut Anlage, SVBl. 7/2022, S. 403–408"
    return text


def erstellen():
    if any((ZIEL.parent/"referenzen-extern/html").glob("*/*.html")):
        raise SystemExit("Historischer Import gesperrt: Die alten Markdown-Quellen wurden durch HTML ersetzt. "
                         "Für die aktuelle Sammlung html_bauen.py verwenden.")
    gruppen = {}
    for ordner in ("referenzen-extern/html", "referenzen-nds/html"):
        katalog = json.loads((ZIEL.parent / ordner / "katalog.json").read_text())
        for d in katalog["dokumente"]:
            pfad = d["datei"]
            pdfs = [katalog["pdfs"][i] for i in d.get("pdf_ids", [])]
            quelle = dict(d, pfad=f"{ordner}/{pfad}",
                          portalexport=any(p["portalexport_erkennbar"] for p in pdfs))
            gruppen.setdefault(pfad, []).append(quelle)

    faelle = []
    index = ["| Vorschrift | Dokument | Prüftag | Grundlage | Quellen |",
             "|---|---|---|---|---|"]
    for pfad, quellen in sorted(gruppen.items()):
        land = quellen[-1]
        basis = quellen[0] if land["portalexport"] else land
        tag = quellen[0].get("vergleichstag") or land.get("stand_ab")
        grund = "Stand laut Land" if tag and tag == land.get("stand_ab") else "Stichprobe"
        if not tag:
            tag = PROBEN[basis["dokumentdatum"][:4]]
        fall = dict(datei=pfad, kuerzel=basis["kuerzel"], dokumentdatum=basis["dokumentdatum"],
                    prueftag=tag, grund=grund, basis=basis["pfad"], quellen=quellen)
        if pfad in ("EB-AVO-GOBAK/2025-02-23.md", "EB-VO-GO/2025-02-23.md"):
            fall.update(grund="SVBl. 4/2025", beleg=BELEG, prueftag="2025-03-15")
        if land.get("stand_bis") and tag > land["stand_bis"]:
            raise ValueError(pfad)
        for q in quellen:
            text = (ZIEL.parent / q["pfad"]).read_bytes()
            q["sha256"] = sha256(text).hexdigest()
            if q == basis:
                (ZIEL / pfad).parent.mkdir(exist_ok=True)
                text = ergaenzen(fall, text.decode()).encode()
                if pfad == "NSchG/2025-06-25.md":
                    alt = "Ordnungsmaßnahmen sind zulässig, wenn Schülerinnen und Schüler"
                    neu = alt.replace(" und ", " oder ")
                    if text.decode().count(alt) != 1:
                        raise ValueError("§ 61 Abs. 2 erneut prüfen")
                    text = text.decode().replace(alt, neu).encode()
                    fall.update(korrektur="§ 61 Abs. 2, und durch oder ersetzt",
                                beleg="https://www.mk.niedersachsen.de/download/151500/"
                                      "Nds._Schulgesetz_Lesefassung_zuletzt_geaendert_durch_Gesetz_vom_25.06.2025.pdf#page=53")
                fall["sha256"] = sha256(text).hexdigest()
                (ZIEL / pfad).write_bytes(text)
        faelle.append(fall)
        links = " · ".join(f"[{q['pfad'].split('/')[0]}](../{q['pfad']})"
                           + (" (Portalexport)" if q["portalexport"] else "") for q in quellen)
        index.append(f"| {basis['kuerzel']} | [{basis['dokumentdatum']}]({pfad}) | "
                     f"{fall['prueftag']} | {fall['grund']} | {links} |")
    (ZIEL / "katalog.json").write_text(json.dumps(faelle, ensure_ascii=False, indent=2) + "\n")
    (ZIEL / "index.md").write_text("# Vergleichsstände\n\n" + "\n".join(index) + "\n")


if __name__ == "__main__":
    erstellen()
