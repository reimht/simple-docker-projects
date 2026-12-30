# Prüfbestand für niedersächsische Vorschriften

41 Dokumentstände zu 21 Vorschriften (`index.md`) · Strukturprüfung (`vollstaendigkeit.md`) · [Prüfprotokoll je Vorschrift](pruefprotokoll.md) · [Katalog und Prüfsummen](katalog.json) · [Erster Textvergleich vor der Überarbeitung](erstpruefung.md)

## Lokales HTML-Paket

HTML-Startseite (`html/index.html`) · Katalog der Gliederungsteile (`html/katalog.json`) · Anleitung zur Auswertung (`html/README.md`) · [Arbeitsprotokoll](ARBEITSPROTOKOLL.md)

Die Volltexte, die zusätzlichen Textbausteine und das HTML-Paket bleiben lokal. Die folgenden Prüfschritte setzen diesen Bestand voraus. Vor einer separaten Veröffentlichung sind die Rechte für die jeweilige Fassung zu klären. Die Markdown-Vorlagen, Arbeitsprotokolle, Prüfer und lokalen Rohquellen gehören nicht zum Paket. Die Sammlung funktioniert über relative Links ohne JavaScript oder Server. Der normale GitHub-Dateibetrachter zeigt bei HTML den Quelltext.

Die geprüften Markdown-Dateien bleiben als unveränderte Textgrundlage erhalten. Der HTML-Bau lädt keine Daten und liest keine Serverantworten. Python ab 3.10, für die Prüfungen zusätzlich lxml. Der Browserlauf benötigt Playwright und Chromium.

```sh
python3 -B referenz-git/html_bauen.py
python3 -B referenz-git/html_pruefen.py --paket
python3 -B referenz-git/browser_test.py
```

Der erste Befehl erzeugt aus dem Arbeitskatalog, den kuratierten Texten, `kurztitel.json` und `AUSGABE.md` die statischen Seiten. `html/recht.css` ist die gemeinsame Stilvorlage. Der Paketprüfer verwirft unerwartete Dateien und prüft Wortlaut, Reihenfolge, Zellinhalte, Spannweiten, Satznummern, Gliederung, Anker und Links. Erst dann schreibt er `lokal/referenz-git-html.zip` mit SHA256SUMS. Das ZIP wird von Git ignoriert.

## Geplante Arbeitsgrundlage

Künftig soll die Referenz direkt aus den strukturierten HTML-Dateien und dem JSON-Katalog gepflegt und geprüft werden. Bis die Prüfwerkzeuge ohne Markdown arbeiten und der verlustfreie Übergang für alle Stände belegt ist, bleiben die kuratierten Markdown-Dateien die Grundlage. Die [Formatentscheidung und Prüfkriterien](../LIESMICH.md#9-html-als-arbeitsgrundlage) gelten auch für den MCP-Server.

## Lokal prüfen

Im Projektverzeichnis mit Python ab 3.10 ausführen. Die Befehle arbeiten offline. Die Quellenprüfung benötigt die benachbarten Referenzordner, der Downloadvergleich zusätzlich die lokalen Lesefassungen.

```sh
python3 referenz-git/bestand.py --json /tmp/nds-inventar.json
python3 referenz-git/pruefen.py --json /tmp/nds-vergleich.json
python3 -m unittest discover -s referenz-git
```

- `bestand.py` prüft die Vereinigung der beiden Kataloge, Dateipfade, Prüfsummen, Gliederungsnummern und einfache Auszeichnungsfehler. Der JSON-Bericht nennt pro Teil Startzeile, Prüfsumme, erkannte Absätze, Nummerierungen, Hochstellungen, mögliche Fußnoten und HTML-Tabellen. Bei abweichendem Bestand endet der Lauf mit einem Fehler.
- `pruefen.py` liest die heruntergeladenen Markdown-Fassungen unter `data/lesefassungen`. Mit `--ordner` lässt sich ein anderes Verzeichnis prüfen. Der Bericht enthält Fundstellen, Zahlen- und Wortänderungen, Unterschiede in der Gliederung und einen Vergleich der zweiten Quelle, soweit vorhanden. Exitcode 1 bedeutet, dass mindestens ein Fall offen oder prüfbedürftig ist. Die Prüfung umfasst keine MCP-Endpunkte.
- `python3 referenz-git/pdf_pruefen.py` prüft die 29 lokalen PDF-Originale aus beiden Quellen und erzeugt die 28 Landesfassungen in einem temporären Verzeichnis neu. Benötigt werden die PDFs aus `referenzen-nds/html/`, Poppler und für den Scan Tesseract mit deutschen Sprachdaten. Die Extraktion nutzt dieselben Spaltengrenzen wie die Landessammlung. Identische Ergebnisse bestätigen die Reproduzierbarkeit. Fehler im Extraktionsverfahren können dabei erneut auftreten.
- `erstellen.py` dokumentiert den historischen Import. Seit die früheren Markdown-Quellen durch HTML ersetzt wurden, ist dieser Import deaktiviert. Zum Bauen der HTML-Ausgabe dient `html_bauen.py`.

## Auswahl und Unabhängigkeit

Pro Kürzel und Dokumentdatum gibt es einen Basistext. Bei zwei Quellen hat die Landesfassung Vorrang, bei erkennbarem Portalexport die andere Sammlung. Portalexporte können dieselben Fehler wie der Download enthalten. Auch Quellen mit gleichem Datum können unterschiedliche Änderungsstände enthalten. Der Status bezieht sich auf den Basistext.

Das Dokumentdatum bezeichnet die letzte angeführte Änderung. Maßgeblich für die Auswahl der örtlichen Lesefassung ist der Prüftag im Katalog. Stichproben sind vorläufige Zuordnungen. Der Stand muss den Tag einschließlich beider Grenzen abdecken. Bei keinem oder mehreren Treffern bleibt der Fall offen.

Die Nummernfolgen wurden aus den Gliederungen der Vorlagen und, soweit verfügbar, der örtlichen Lesefassungen abgeleitet. Sie eignen sich zum Auffinden fehlender oder doppelter Teile und als Schutz vor späteren Veränderungen. Keine dieser Kontrollen kann einen gemeinsamen Fehler aller verwendeten Quellen ausschließen.

## Nachvollziehbare Änderungen

- Bei EB-AVO-GOBAK widersprechen sich Kopf und Schlussbestimmung. Das [Schulverwaltungsblatt 4/2025](https://www.mk.niedersachsen.de/download/216676/MK_SVBl_4_25_Amtl._Teil_S.209-218_.pdf) bestätigt den 15.03.2025 für beide Änderungserlasse. Nr. 26 und 28 sowie Nr. 7 im Schulpflichterlass erhielten eigene Überschriften.
- Beim NBG fehlte die zweite Änderung vom 06.11.2024. [Nds. GVBl. 2024 Nr. 93, Art. 1 und 2](https://www.verkuendung-niedersachsen.de/api/ndsgvbl/2024/93/0/nds-gvbl-2024-93.pdf) belegt die Ergänzungen der §§ 19a, 120b und 133 sowie die Änderungen der §§ 25, 80, 108, 117 und 118. Die Grenze in § 80 Abs. 3 Satz 2 beträgt zum Prüftag 22 000 Euro. Die acht konsolidierten Texte mit Dokument-IDs in `nbg-aenderungen.json` stammen aus dem örtlichen Archiv. Für diese Teile ist ein Texttreffer kein unabhängiger Nachweis.
- Die [Landesfassung des NSchG 2025, S. 53](https://www.mk.niedersachsen.de/download/151500/Nds._Schulgesetz_Lesefassung_zuletzt_geaendert_durch_Gesetz_vom_25.06.2025.pdf#page=53) bestätigt „oder“ in § 61 Abs. 2. Die örtlichen Lesefassungen enthalten unter § 191 zusätzlich einen Absatz über Tagesbildungsstätten. [Nds. GVBl. 2026 Nr. 48, Art. 2](https://www.verkuendung-niedersachsen.de/api/ndsgvbl/2026/48/0/nds-gvbl-2026-48.pdf#page=14) ordnet ihn § 191a zu. Der Prüfer meldet diesen Konflikt ausdrücklich.
- Der Landesstand des NSchG 2026 zeigt teilweise alten und künftigen Wortlaut im selben PDF. Die Markdown-Datei ist für den 01.08.2026 aufbereitet. [schulgesetz.py](schulgesetz.py) trennt die erst ab 01.01.2027 wirksamen Änderungen nach Art. 4. Für §§ 1 und 16 wurde der fortgeltende Wortlaut aus der früheren Referenz herangezogen. Die sieben Folgetexte (`nschg-2027.json`) werden separat mit der Lesefassung vom 01.01.2027 verglichen. Historische Anhänge sind im Bestand enthalten und vom Vergleich mit dem geltenden Text ausgenommen.
- Die ältere BbS-VO führt den Berufsschulabschluss in Anlage 1 ohne Paragraphennummer. Die Gliederung folgt hier der lokalen Lesefassung. In Anlage 4 von 2014 wurde die isolierte 7 als § 7 gekennzeichnet. Bei Anlage 1 von 2025 bleibt der Streichungsvermerk zu § 2 erhalten. Der nachfolgende frühere Text fehlt auch im [Landesexport](https://www.mk.niedersachsen.de/download/220431) und wurde im Vergleich ausgeklammert.
- Weitere Korrekturen betreffen die doppelten Nr. 14 des Schulfahrten-Erlasses, Absatzmarken im NBG, NDSG, NPersVG und NSchG, Wegfallvermerke zu §§ 5a bis 5c NVwVfG sowie die Eingangsformel der Arbeitszeitverordnung. [listen.json](listen.json) enthält die aus den lokalen HTML-Listen rekonstruierten Nummern mit Zeilenpositionen und Prüfsummen der Ausgangstexte.

## Bewertung

„Plausibel“ bedeutet, dass die festgelegten Warnschwellen nicht ausgelöst wurden. „Prüfen“ kennzeichnet einen Befund zur Sichtung. „Offen“ bezeichnet fehlende oder uneindeutige Vergleichsdaten. Die vier Wörter umfassenden Folgen zählen einschließlich ihrer Häufigkeit. Die Abdeckung misst den Anteil der Referenz im Download, der Rückvergleich den Anteil des Downloads in der Referenz. Grenzwerte sind 75 und 65 Prozent.

Zusätzlich prüft das Programm die Reihenfolge der Gliederung, Absatzmarken, PDF-Verweise statt Anlagentexten, HTML-Tabellenzeilen und ausgewählte Änderungen in jeweils vier Wörtern Kontext. Fehlende ganze Zahlen bleiben wegen Satznummern als Hinweise sichtbar. Drei aufeinanderfolgende Blöcke von 40 Wörtern mit weniger als 30 Prozent Abdeckung lösen nach dem Vorspann eine Warnung aus. Hinweise zu Listen, Unterpunkten und möglichen Fußnoten stehen im JSON unter `struktur.einzelfragen`. Sie lösen allein keinen Fehler aus.

Die Tabellenprüfung vergleicht die Blattzeilen von HTML-Tabellen mit durch senkrechte Striche getrennten Downloadzeilen. Verbundene Zellen, verschachtelte Tabellen, PDF-Tabellen in fester Breite und OCR lassen sich so nur teilweise prüfen. Auch Fußnoten und kurze Auslassungen erfordern bei Zweifeln eine Sichtprüfung. Eine rechtlich gesicherte Vollständigkeit jeder Fassung folgt aus diesen Tests nicht.
