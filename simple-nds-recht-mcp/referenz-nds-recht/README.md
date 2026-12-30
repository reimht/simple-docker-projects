# Manuelle Gesamtexporte

Im Browser öffnen (`html/index.html`) · [Katalog und offene Verweise](html/katalog.json) · [Weitere Referenzsammlung](../referenzen-extern/README.md) · [Alle 43 Vorschriften und MCP-Abrufstatus](auswahl.md) · [Prüfbericht](vereinfachung.md) · [Stand je Vorschrift](stand.md)

Der Ordner `html/` enthält die gesamte lesbare Sammlung einschließlich Anlagen, Stylesheet, Katalog und Kennungen. Er kann separat kopiert werden. Die Skripte in `tools/` erzeugen und prüfen die Sammlung.

## Bestand und Geltung

Die [Klassenliste](auswahl.md) zeigt für jede Vorschrift, wie sie in `data/config/.env` erfasst ist. 23 Schwerpunktverordnungen und 20 Nebenverordnungen liegen als HTML vor. Davon sind 19 beziehungsweise 2 für den MCP-Abruf eingerichtet. Die historische Vergleichssammlung (`../referenz-git/index.md`) enthält separat 41 Dokumentstände zu 21 Vorschriften mit eigenen Prüftagen.

Die 43 Gesamtexporte stammen vom 29.12.2026. Der Dateiname bezeichnet das Datum der letzten im Dokumentkopf genannten Änderung oder des Erlasses. Der Exportzeitpunkt steht getrennt im Katalog. Aus den Dateien allein lässt sich kein einheitlicher Geltungsbeginn aller Teile ableiten.

## Vom Original zum vereinfachten HTML

1. [aufbereiten.py](tools/aufbereiten.py) liest die unveränderten Gesamtexporte aus `lokal/`. Kürzel, Exportzeit und SHA-256-Prüfsumme werden erfasst. Das aus dem Dokumentkopf geprüfte Datum steht in `DATEN`.
2. Der erste Durchlauf entfernt Druckköpfe, Seitenfüße, technische Exporthinweise und ausgewählte Attribute. Er deaktiviert Ressourcenadressen im CSS, vereinheitlicht den Präfix vor Gliederungsnummern und ergänzt Titel und Navigation.
3. Das Skript legt für alle Dokumente die Sprungziele an. Erst danach schreibt es die Links um. Dadurch können Verweise auch auf später eingelesene Dateien zeigen.
4. [vereinfachen.py](tools/vereinfachen.py) lagert das gemeinsame Stylesheet nach recht.css (`html/recht.css`) aus, entfernt bekannte technische Metadaten und Exportkommentare und löst attributlose `span`-Elemente innerhalb von Artikeln auf. Der Inhalt bleibt an derselben Stelle. Die Darstellung von Tabellen, Listen, Satznummern und Fußnoten bleibt über die übrigen Elemente und CSS-Regeln erhalten.
5. Vor der Ausgabe vergleicht das Skript Text und Struktur je Vorschrift. [stand.md](stand.md) dokumentiert die Größen und Prüfwerte. Die 43 HTML-Dateien einschließlich des gemeinsamen CSS wurden um 37 % kleiner. Details und Grenzen des Browser- und Druckvergleichs stehen im [Prüfbericht](vereinfachung.md).

## Wie lokale Verweise entstehen

Die Dokument-ID bezeichnet die einzelne Fassung. Die cite-ID bezeichnet den Teil über Fassungen hinweg. [kennungen.json](html/kennungen.json) verbindet beide Kennungen anhand der archivierten Versionsdaten, verlinkter Inhaltsübersichten und einzeln geprüfter Dokumentseiten. Beim erneuten Erzeugen wird diese Datei lokal gelesen. Die Zuordnung wird dabei nicht neu aus dem Netz geladen.

- Jeder Artikel erhält einen lesbaren Anker, etwa `paragraf-61` oder `artikel-4`. Nummerierte Absätze erhalten zusätzliche IDs. Doppelte IDs bekommen einen eindeutigen Zusatz. Die Zuordnung von Dokument-ID oder cite-ID zu einem Artikel muss eindeutig sein.
- Bestehende gültige Sprungziele wie Fußnoten bleiben erhalten. Innerhalb der Datei genügt ein Fragment wie `#paragraf-61-absatz-2`. Aus einer anderen Vorschrift führt der relative Pfad `../NSchG/2026-06-23.html#paragraf-61-absatz-2` zu § 61 Abs. 2 NSchG (`html/NSchG/2026-06-23.html#paragraf-61-absatz-2`). Fehlt der im Linktext genannte Absatzanker, führt der Link zum zugeordneten Artikel.
- Schwerpunktverordnungen verlinken auch andere vorhandene Vorschriften. Diese Links führen zur jeweiligen Exportfassung. Eine historische Stichtagsauswahl findet dabei nicht statt. Nicht zuordenbare Verweise behalten ihren Text und erscheinen mit Fundstelle und Zielkennung unter `offen` im [Katalog](html/katalog.json).
- Bei Nebenverordnungen bleiben interne Sprungziele und Anlagen aktiv. Ausgehende Verweise auf andere Vorschriften bleiben als Text stehen. Der Katalog zählt sie unter `nicht_verfolgt`. Redaktionelle Platzhalter ohne Ziel werden als Text übernommen.
- PDF-Links führen in den jeweiligen Ordner `anlagen/`. Das Skript erwartet die Dateien dort bereits und erfasst ihre SHA-256-Prüfsummen.

Am 29.12.2026 wurden 9.737 interne Links, 370 Verweise zwischen Vorschriften, 31 PDF-Links und 86 Navigationslinks geprüft. Zusammen sind das 10.224 lokale Links. Sechs offene Fundstellen und 531 bewusst nicht verfolgte Verweise sind getrennt erfasst.

## Anlagen und Wiederholung

Die 13 verlinkten Anlagen der EB-AVO-GOBAK und die Anlage des KAM-BBSRdErl liegen unter dem jeweiligen Kürzel in `anlagen/`. Diese 14 PDF-Dateien entsprechen den [einzeln geprüften Anhängen](../referenz-git/anlagenpruefung.md). Im Gesamtexport der EB-AVO-GOBAK stehen bei Anlage 3a und 3b Wegfallvermerke. Die historischen Varianten der Landessammlung werden hier nicht eingefügt.

Die EB-VO-AK enthalten die Anlagen 1 und 2 als PDF, die EB-VO-GO die Anlagen 3 bis 5. Die fünf Scans sind unverändert lokal verlinkt. Anlage 6 der EB-VO-GO und Anlage 4 der VO-GO sind im Export als weggefallen gekennzeichnet. Bei Nebenverordnungen werden nur interne Ziele und Anlagen verlinkt. Verweise auf andere Vorschriften bleiben als Text erhalten.

Die AllGO enthält den Kostentarif als PDF mit 400 Seiten (`html/AllGO/anlagen/anlage.pdf`). Die elf verlinkten PDFs des NBesG betreffen Anlagen 5, 7, 8, 10, 12 bis 17 und 19. Auf einzelnen amtlichen Seiten stehen mehrere Anlagen zusammen (10 und 13 sowie 14 bis 16). Alle 19 Anlagen des NBesG sind als Artikel im Export vorhanden.

Der Export des NBildUG (`html/NBildUG/1999-12-17.html`) enthält einen redaktionellen Hinweis zum Außerkrafttreten am 1. Januar 2027.

Die Niedersächsische Verfassung verwendet das Kürzel des Exports `Verf`. Ihre Artikel sind direkt erreichbar, z. B. Art. 4 (`html/Verf/2026-12-14.html#artikel-4`). Auch Buchstabenzusätze mit Leerzeichen wie § 6 a NVwVG (`html/NVwVG/2025-01-29.html#paragraf-6a`) erhalten eigene Anker. Im NKomVG verweisen Bereichsangaben im Inhaltsverzeichnis auf den jeweiligen Anfang des Bereichs.

Die Originale liegen unverändert unter `lokal/` und sind von Git ausgeschlossen. Für die Git-Fassung wurden technische Herkunftsangaben und externe Ressourcen entfernt und die Bezeichnung vor den Gliederungsnummern vereinheitlicht. Die 43 Vorschriften teilen sich das lokale Stylesheet `recht.css`. Beim Kopieren der Sammlung die Ordnerstruktur und dieses Stylesheet beibehalten.

Mit Python und lxml prüft `python3 referenz-nds-recht/tools/pruefen_html.py` alle lokalen Ziele, eindeutige IDs und PDF-Prüfsummen. Sind die Originale vorhanden, vergleicht es zusätzlich die Artikeltexte und die Anzahl von Tabellen, Zeilen, Zellen, Hochstellungen und Listeneinträgen. Der Befehl `python3 referenz-nds-recht/tools/aufbereiten.py` erzeugt diese konkrete Sammlung aus den Originalen und den lokalen PDFs erneut. Für neue Stände müssen Datum, Kennungen und die Zuordnung der Anhänge erneut geprüft werden.
