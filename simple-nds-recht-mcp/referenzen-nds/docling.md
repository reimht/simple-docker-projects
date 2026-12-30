# HTML-Arbeitsfassungen aus Landes- und NiBiS-PDFs

[docling_html.py](tools/docling_html.py) nutzt Docling zur lokalen Layout- und Tabellenerkennung. Im Katalog gibt es 23 PDFs mit einer Vorschrift und sechs gemeinsame PDFs. Die Auswahl erfolgt über die Anzahl der Kürzel in `vorschriften`. Mehrere Dateien derselben Vorschrift bleiben getrennt.

## Start im Projektstamm

Standardmäßig verwendet das Skript Podman. Für Docker die Engine beim Aufruf angeben, beispielsweise mit `CONTAINER_ENGINE=docker ./referenzen-nds/tools/docling.sh 91534`.

```sh
# Auswahl ohne Installation oder Modell-Download prüfen
python3 referenzen-nds/tools/docling_html.py --liste

# Ein PDF, anschließend gezielt zwei Vorschriften oder die ganze Auswahl
./referenzen-nds/tools/docling.sh 91534
./referenzen-nds/tools/docling.sh BbS-VO EB-BbS
./referenzen-nds/tools/docling.sh
```

[docling.sh](tools/docling.sh) baut beim ersten Start ein separates CPU-Image mit Docling, Tesseract und deutschen Sprachdaten. Der Build benötigt Internetzugang und mehrere GB freien Speicher. Nur der Unterordner `docling-container/` ist Build-Kontext. [modelle.py](tools/docling-container/modelle.py) lädt festgelegte Versionen von Heron und TableFormer und prüft die SHA-256-Werte. Bei Änderungen am Container das Image neu bauen.

```sh
podman build -t localhost/nds-docling:2.159.2-2 referenzen-nds/tools/docling-container
```

Der Container läuft ohne Netzwerk. Er liest die vorhandenen PDFs aus `referenzen-nds/html/`. Fehlende PDFs vorher mit `python3 referenzen-nds/tools/laden.py` bereitstellen. Für den Konverter ist nur `html/` beschreibbar. Die MCP-Installation bleibt unverändert.

## Ergebnis und Kontrolle

- Die lokale Übersicht liegt unter `referenzen-nds/html/index.html`. Je PDF entstehen im Unterordner ihres Kürzels eine HTML-Datei und ein JSON-Protokoll. Die gemeinsame Basis des Dateinamens erhält die Quellenkennung. Ein Link führt zurück zum Original.
- Der Lauf prüft die PDF-Prüfsumme, den Docling-Status, die Seitenzahl und das Vorhandensein von Text. Der markierte Scan 176979 wird mit deutscher OCR verarbeitet. Die anderen Dokumente verwenden die vorhandene Textebene.
- Bereits erfolgreich erzeugte Dateien werden anhand der Prüfsummen und Docling-Version wiedererkannt. `--neu` erzwingt die Wiederholung. `--threads 1` ist die Voreinstellung. Beim Abbruch bleiben bereits geschriebene Ergebnisse erhalten. Fehlgeschlagene Dateien führen zum Rückgabewert 1.
- Beim Waffenerlass von 2019 stehen die Nummern 1 bis 9 im CSS der Listenelemente (`list-style-type`). Beim Auslesen als reiner Text oder Entfernen der Stile gehen solche Nummern verloren. Für spätere Vergleiche die Nummern vorher übernehmen.
- Die Ausgabe ist eine Arbeitsfassung. Reihenfolge von Spalten, Fußnotenbezüge, Satznummern, Tabellen und Anlagen müssen vor Verwendung als Referenz kontrolliert werden. Bildbereiche können als Platzhalter erscheinen. Die Anzahl erkannter Bilder und Tabellen steht im JSON-Protokoll. Die bisherigen Vergleichstexte werden nicht ersetzt.

## Direkter Python-Aufruf

Bei vorhandener Python-Umgebung mit den im [Dockerfile](tools/docling-container/Dockerfile) genannten Paketen und Tesseract lassen sich die Modelle auch in einem lokalen Verzeichnis speichern.

```sh
python3 referenzen-nds/tools/docling-container/modelle.py /pfad/zu/modellen
python3 referenzen-nds/tools/docling_html.py --modelle /pfad/zu/modellen 91534
```

## Schulpflicht-Erlass 226234

Für diese PDF verwenden TXT und HTML die feste Spaltentrennung aus `laden.py` mit Poppler (`pdftotext`). Auf den Seiten 1 bis 5 folgt jeweils die rechte Spalte auf die linke. Seite 6 endet links bei „31.12.2031 außer Kraft.“. Der anschließende Erlass entfällt. Die elf HTML-Abschnitte sind über Anker wie `#seite-2-rechts` erreichbar. Der Zeilenumbruch der Druckfassung bleibt erhalten.
