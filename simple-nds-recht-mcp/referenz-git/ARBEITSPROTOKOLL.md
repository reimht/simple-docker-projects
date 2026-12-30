# Arbeitsprotokoll der HTML-Ausgabe

## 30.12.2026 · Eingangskontrolle

41 kuratierte Dokumente zu 21 Vorschriften, 2.074 Gliederungsschlüssel. Die Prüfsummen aller Basisdateien und ihre Sollgliederungen stimmen. 23 Herkunftspfade im alten Katalog verweisen nach der Umstellung der historischen Sammlung auf HTML auf entfernte Markdown-Dateien. Der bisherige Bestandsprüfer bricht deshalb vor der Einzelprüfung ab.

Der HTML-Bestand soll ohne MCP-Download reproduzierbar bleiben. Als Textquelle dienen die geprüften, bereits konsolidierten Fassungen. Die aktuellen Quellen werden als Herkunftsnachweis separat geprüft. Das Dokumentdatum ist kein allgemeiner Nachweis des Inkrafttretens. Der Prüftag bleibt ein eigener Wert.

## Quellenbereinigung

Die 23 neuen HTML-Pfade und ihre SHA-256-Werte sind im Arbeitskatalog erfasst. Unter `vorlage_md` stehen die ursprünglichen Prüfsummen. Eine frühere Markdown-Vorlage kann mit der heutigen HTML-Datei nicht byteweise gleichgesetzt werden. Deshalb bleibt der kontrollierte Basistext je Stand unverändert. Der alte Import stoppt vor jedem Schreibzugriff bei umgestellten Quellformaten.

Der reparierte Bestandsprüfer und die bisherigen 13 Tests laufen erfolgreich. Beim Vergleich mit den Serverdateien lösten 8 von 41 Fällen keine Warnschwelle aus, 29 benötigen eine Sichtung, 4 haben keinen passenden Download. Die Werte entscheiden nicht darüber, welcher Text in die Referenz gelangt.

## Auswahl und Abgrenzung

Die erste Prüfung rechnete mit acht Archivübernahmen im NBG. Der Arbeitskatalog belegt zusätzlich die Wegfallvermerke zu §§ 5a, 5b und 5c NVwVfG. Alle elf sind jetzt direkt am Text und im JSON als Archivübernahme markiert. Ebenfalls getrennt sind zehn Schlüssel historischer Anhänge und 239 Schlüssel aus drei Landes-PDFs mit gemeinsamer Portalherkunft. 1.424 Schlüssel liegen in bearbeiteten Dokumentständen und 390 in der Kategorie Vergleichstext. Die Einteilung ist konservativ, ein Bearbeitungsvermerk zum gesamten Stand beweist keine Änderung jedes Teils.

Der HTML-Bau übernimmt die kuratierten Texte ohne nachträgliche Ergänzung aus dem MCP. Im Katalog sind die Quellblöcke über ihre SHA-256-Werte und Zeilennummern zugeordnet. Gruppen aufgehobener Paragraphen verwenden gemeinsame Textblöcke. Der Leser kann jede Nummer getrennt anspringen. Layouttabellen aus PDF werden nicht durch erratene Zellen ersetzt.

## Abschlusstest

- 41 Dokumentdateien und eine Übersichtsseite mit 4.553 geprüften Links. 2.074 Schlüssel in 2.068 Textblöcken. Alle Blöcke einschließlich Vorspann stimmen nach Entfernung von Markup und Leerraum in Text und Reihenfolge mit der jeweiligen Vorlage überein.
- 384 HTML-Tabellen, 3.309 Zeilen, 7.592 Zellen und 3.550 hochgestellte Elemente. Die Prüfung kontrolliert die Inhalte und Zellspannweiten. Fehler der Vorlage oder der früheren Texterkennung können fortbestehen.
- Alle 42 Seiten in Chromium offline mit 390 und 1.280 Pixeln Breite geprüft. Keine fehlenden Anker, ungewollte Seitenüberbreite oder fehlende CSS-Dateien. Die Prüfung sagt nichts über die fachliche Korrektheit der Vorlage aus.
- Die neue Paket-README wurde vom alten Prüfer zunächst als weitere Fassung gezählt. Nach gezieltem Ausschluss dieser Datei bestehen alle 16 Tests.
- ZIP separat entpackt, alle Prüfsummen und lokalen Dateiziele geprüft. 47 Dateien einschließlich SHA256SUMS. Wiederholter Bau ergab denselben SHA-256-Wert `6cdc7a01eae4ce35c53ab7696944ebaccc0430768e1bcbd425af25ae736d5c3d`.

Die Veröffentlichung wurde vorbereitet. Es wurde nichts extern hochgeladen. Die übrigen Referenzordner und das Serverarchiv wurden nur gelesen.
