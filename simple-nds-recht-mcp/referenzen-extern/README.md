# Historische HTML-Vergleichstexte

Der Ordner `html/` enthält die eigenständig nutzbare Sammlung mit Anlage, Stylesheet, Katalog und Quellzuordnung. Unter `tools/` liegen die Skripte für Aufbereitung, Prüfung und Vergleich. Die Originale in `lokal/` bleiben von Git ausgeschlossen.

Im Browser öffnen (`html/index.html`) · Prüfung je Dokument (`stand.md`) · [Katalog und offene Verweise](html/katalog.json) · [Quellzuordnung](html/quellen.json)

## Bestand vom 29.12.2026

23 HTML-Dateien zu 21 Vorschriften. Von AVO-GOBAK und EB-BbS liegen je zwei Stände vor. Das Dokumentdatum bezeichnet den Erlass oder die im Kopf genannte letzte Änderung. Die Vergleichstage sind Vorschläge für Stichproben. Übergangsregeln, rückwirkende Änderungen und die Geltung einzelner Teile müssen gesondert geprüft werden.

Je Vorschrift gibt es einen Ordner mit einer HTML-Datei pro Dokumentdatum. Die Anlagen 3 bis 5 der EB-VO-GO (`html/EB-VO-GO/anlagen/3-5.pdf`) liegen zusammen in der sieben Seiten umfassenden Original-PDF. Das Stylesheet [recht.css](html/recht.css) wird lokal geladen. Für die Weitergabe müssen die Ordnerstruktur und die relativen Pfade erhalten bleiben.

## Erzeugung und Prüfung

Im Projektstamm mit Python 3.10 oder höher und lxml ausführen. Für die Erzeugung werden die Originale benötigt.

```sh
python3 -B referenzen-extern/tools/aufbereiten.py
python3 -B referenzen-extern/tools/pruefen_html.py
```

- [aufbereiten.py](tools/aufbereiten.py) liest die Zuordnung von Originaldateien, Kürzeln, Datumsangaben und SHA-256-Prüfsummen aus [quellen.json](html/quellen.json). Die Klassen entsprechen den Listen in `data/config/.env`, ersatzweise `.env.example`. Die Normalisierung der Kürzel nutzt das gemeinsame Modul `ablage.py`. Alle Verarbeitungsschritte laufen lokal.
- Der Import liest die Originalseiten als Windows-1252 und schreibt UTF-8. Die zwölf zusätzlichen Übersichts- und Informationsseiten bleiben im ignorierten Ordner `lokal/`. Dort liegen auch die 23 unveränderten HTML-Quellen und die PDF. Diese Originale sind separat zu sichern. Ein Git-Klon allein enthält sie nicht.
- Die Aufbereitung entfernt die Seitennavigation, Fußzeilen, Skripte und Ereignisattribute. Sie vereinheitlicht die Bezeichnung vor Gliederungsnummern und korrigiert ältere Zeichenreferenzen. Tabellenköpfe aus Grafiken werden durch ihre Alternativtexte ersetzt, Ankreuzfelder durch Kästchen und Navigationspfeile durch ↑. Tabellen, Zellverbindungen, Listen, Hochstellungen, Inhaltsübersichten und redaktionelle Hinweise bleiben erhalten.
- [pruefen_html.py](tools/pruefen_html.py) prüft vor der Übernahme die temporäre Ausgabe. Verglichen werden der normalisierte Text und die Struktur einschließlich der Tabellenzellen, Listen und Satznummern. Das Skript kontrolliert außerdem IDs, Links, Prüfsummen und den Seitenbestand. Ohne Originale bleibt der Abgleich mit den Quellen aus. Ein zweiter Lauf erzeugte dieselben HTML-, PDF-, Katalog- und Berichtsdateien.
- Für neue Dokumentstände die Originale in `lokal/` ablegen, die Zuordnung und Prüfsummen in `html/quellen.json` ergänzen und die Datumsangaben sowie die Linkziele prüfen. Die Klassenlisten bestimmen die Verlinkung. Der Import richtet keinen MCP-Abruf ein.

Der optionale [Browsertest](tools/pruefen_browser.py) benötigt Playwright für Python und Chromium. Er prüft offline alle 24 Seiten bei 390 und 1.200 Pixeln Breite auf horizontales Überlaufen der Seite, interne Sprungziele und das geladene Stylesheet. Breite Tabellen können separat gescrollt werden.

```sh
python3 -B referenzen-extern/tools/pruefen_browser.py
```

## Verlinkung und Befunde

Der erste Durchlauf erfasst alle vorhandenen Anker. Im zweiten Durchlauf werden ursprüngliche Dateiverweise über die zugeordnete Quelldatei auf lokale Stände abgebildet. Nur Schwerpunktvorschriften erhalten Querverweise. Die ursprüngliche Verlinkung belegt keine gleichzeitige Gültigkeit. Verweise ohne passendes Ziel bleiben Text.

- 801 geprüfte lokale Links umfassen 697 interne Sprünge, 56 Querverweise, zwei Verweise auf die gemeinsame PDF und 46 Navigationslinks.
- 75 Fundstellen bleiben offen. 73 verweisen auf externe oder nicht vorhandene Dateien. Im NSchG (`html/NSchG/2025-06-25.html`) verweist die Übersicht auf §§ 12 a und 12 b, während der Haupttext direkt von § 12 zu § 13 übergeht. Die beiden Ziele wurden nicht ergänzt. Bei Nebenverordnungen wurden 34 ausgehende Links bewusst nicht verfolgt.
- Die Ankerkorrekturen betreffen NSchG (§§ 1, 26 und 55), die ältere EB-BbS (Hinweise und Stundentafeln), NPersVG (doppelt benannter Abschnitt), VerKultRdErl (Fußnote 9) und EB-VO-GO (Nr. 7.1 und Anlage 3). Bei der NDSG-Seite ist der Titel im alten HTML-Kopf irreführend. Für die Zuordnung wurde die Überschrift des Gesetzestextes verwendet.

## Abgrenzung

Die 23 bisherigen Markdown-Vergleichstexte wurden durch HTML ersetzt. Die getrennte Sammlung `referenz-git/` enthält noch Verweise, Prüfsummen und Erzeugungsregeln für die früheren Markdown-Dateien. Ihre vorhandenen Vergleichstexte bleiben erhalten. Vor einem Neuaufbau oder einer vollständigen Quellenprüfung dort müssen diese Abhängigkeiten aktualisiert werden.

## Vergleich mit den Gesamtexporten

Bericht zu Stand, Struktur und Inhalt (`vergleich.md`). Aktualisieren mit `python3 -B referenzen-extern/tools/vergleich.py` aus dem Projektstamm. Der Lauf liest beide lokalen HTML-Sammlungen und ersetzt nur den Bericht. Die datierten Einzelbefunde sind manuelle Anmerkungen.
