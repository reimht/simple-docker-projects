# HTML-Vereinfachung vom 29.12.2026

[Einzelergebnisse für alle 43 Vorschriften](stand.md) · HTML-Übersicht (`html/index.html`)

## Ergebnis

Die HTML-Dateien einschließlich des gemeinsamen Stylesheets belegen 7.516.662 statt 11.933.429 Byte (37,0 % weniger). Index, Katalog, PDF-Anlagen und Originale sind in dieser Rechnung nicht enthalten.

Die Erzeugung läuft lokal mit Python und lxml. `aufbereiten.py` ruft `vereinfachen.py` für jede Vorschrift einzeln auf. Das gemeinsame Stylesheet liegt einmal als `recht.css` vor. Die Bereinigung entfernt technische Metadaten bekannter Namensräume, zwei Arten von Exportkommentaren und attributlose span-Hüllen in Artikeln. Inhalte und Anker bleiben erhalten.

## Prüfung und Befunde

- Alle 43 gespeicherten Fassungen wurden vor und nach der Bereinigung verglichen. Die Elementfolge berücksichtigt verschachtelte Tabellen, Zeilen, Zellen, Zellverbindungen, Listen, Hoch- und Tiefstellungen, Fußnoten, IDs und Linkziele. Der Vergleich erfolgt nach dem erneuten Einlesen beider HTML-Fassungen, damit die URL-Kodierung von NGöGD nicht als inhaltliche Änderung erscheint.
- Der Abgleich mit 43 Originalen, 10.224 lokalen Links und 31 PDF-Prüfsummen war erfolgreich. Die sechs [offenen Verweise](auswahl.md) sind weiterhin als Text vorhanden.
- Chromium 156 hat bei 1152 × 800 Pixeln alle 43 Dokumente mit Bildschirm- und Druckstilen verglichen. Der sichtbare Text war jeweils gleich. Bei NBesG und VO-GO gab es Abweichungen einzelner Tabellenzellen um einen Pixel, beim NHG betraf dies eine Hochstellung. Die anderen 40 Dokumente hatten identische Messwerte für die geprüften Elemente.
- Zusätzliche Bildschirm- und Druckproben betrafen NSchG § 61, eine Tabelle der BbS-VO, Fußnoten im NBG, NBesG Anlage 5, Verf Art. 4 und NVwVG § 6 a. Beim NVwVG wich die Pixeldarstellung innerhalb einer Textzeile ab. Die Sichtprüfung zeigte denselben Wortlaut und Umbruch. Der mit `pdftotext -layout` extrahierte Text der sechs A4-Druckproben war jeweils identisch.
- Der zweite Erzeugungslauf lieferte 47 bytegleiche Dateien (43 Vorschriften, Index, Katalog, Stylesheet und Einzelprotokoll).

## Wiederholen

Im Projektstamm mit `python3 -B referenz-nds-recht/tools/aufbereiten.py` aus den lokalen Originalen und Anlagen neu erzeugen. Danach mit `python3 -B referenz-nds-recht/tools/pruefen_html.py` prüfen. Das Einzelprotokoll wird neu erstellt. Der Browservergleich war eine gesonderte Prüfung mit einer temporären Kopie des alten Bestands.

## Vorstudie

Der lokale Prüflauf mit `python3 -B referenz-nds-recht/tools/pruefen_html.py` war erfolgreich. Er erfasste 43 Gesamtexporte, 43 Originale und 10.224 lokale Links. Die 31 PDF-Anlagen bleiben unverändert. Die sechs [offenen Verweise](auswahl.md) sind getrennt dokumentiert.

Python und lxml haben die 43 aufbereiteten HTML-Dateien probeweise im Arbeitsspeicher vereinfacht. Die Messung umfasst die Vorschriftendateien und ab Schritt 1 eine gemeinsame CSS-Datei mit 73.868 Byte. Index, PDFs und die noch einzufügenden Stylesheet-Links sind ausgenommen.

| Stufe, jeweils auf der vorherigen aufbauend | Größe |
|---|---:|
| Heutige HTML-Dateien | 11,93 MB |
| 1. Das in allen Dateien identische Stylesheet einmal ablegen | 8,83 MB |
| 2. Technische Metadaten wie `property`, `typeof` und `rel` probeweise entfernen | 8,00 MB |
| 3. Inhalt von 18.881 attributlosen `span`-Elementen direkt übernehmen | 7,76 MB |

Die mögliche Einsparung beträgt rund 35 %. Die Simulation misst die Größe. Die Darstellung und semantische Gleichwertigkeit der vereinfachten Fassung sind noch zu prüfen.
