# Struktur und Text getrennt mit Referenzen vergleichen

## Purpose

Lesefassungen unterschiedlicher Herkunft können abweichende Stichtage, Formatierungen oder zusammengefasste Vorschriften enthalten. Die lokalen Prüfskripte prüfen Archivstruktur und Referenzabgleich getrennt. Zeiträume, Anker und Teilkennungen bilden die Basis. Text-, Tabellen- und PDF-Vergleiche ergänzen sie.

[ADR 0006](../../../docs/adr/0006-referenzpruefung.md)

## Requirements

### Requirement: Integrität

Die Archivprüfung SHALL Zeiträume, Zuordnungen und interne Linkziele kontrollieren.

#### Scenario: Defekter Anker

- **WHEN** ein lokales Linkziel den benannten Anker nicht enthält
- **THEN** führt der Bericht den Verweis als Befund auf.

#### Scenario: Nicht belegter Teil

- **WHEN** eine Dokument-ID keinem archivierten Teil zugeordnet werden kann
- **THEN** wird die unbekannte ID gemeldet.

#### Scenario: Lücke

- **WHEN** die HTML-Datei eine explizite Fehlstelle oder einen Klartextersatz enthält
- **THEN** wird der Stand zur Nachprüfung ausgewiesen.

### Requirement: Referenzen

Die Vergleichswerkzeuge SHALL ihre Berichte getrennt von den Referenzen speichern.

#### Scenario: Abweichender Text

- **WHEN** die Gegenprobe Unterschiede findet
- **THEN** bleibt die Referenzdatei unverändert.
