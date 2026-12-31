# HTML für die Sammlung und den exakten Stichtag trennen

## Purpose

Eine statische Sammlung erleichtert das Blättern. Bei Rechtsfragen müssen auch Änderungen einzelner Teile und abweichende Wechsel verlinkter Zielvorschriften berücksichtigt werden. Die Sammlung enthält Intervalle und eine Zuordnung von cite-IDs zu Ankern. archiv_html erzeugt offline die Tagesfassung unter stichtag/JJJJ-MM-TT und liest daraus. HTML-Fragmente ergänzen die weiterhin verwendeten Markdown-Arbeitsdateien.

[ADR 0004](../../../docs/adr/0004-lesefassungen.md)

## Requirements

### Requirement: Tagesfassung

archiv_html SHALL den exakten Tag und die zugehörigen Kennungen verwenden.

#### Scenario: Einzelteil

- **WHEN** eine eindeutige cite-ID zu einem Teil mit Wortlaut angefragt wird
- **THEN** stammt der ausgegebene Artikel aus der Tagesfassung.

#### Scenario: Keine eindeutige Übersicht

- **WHEN** die lokale Zuordnung für den Stichtag nicht gelingt
- **THEN** wird ein Fehler gemeldet und kein benachbarter Stand eingesetzt.

#### Scenario: Leere Quelle

- **WHEN** die ausgewählte Quellseite keinen geprüften Wortlaut enthält
- **THEN** wird die Lücke mit Begründung sichtbar gemacht.

### Requirement: Sammlung

Die HTML-Ausgabe SHALL Struktur und Nachweise erhalten.

#### Scenario: Tabellen und Fußnoten

- **WHEN** ein Teil erkannte Tabellen und Fußnoten enthält
- **THEN** bleiben die Strukturen in HTML auswertbar.

#### Scenario: Verweis im Schwerpunkt

- **WHEN** ein lokaler Zielstand über die cite-ID eindeutig bestimmbar ist
- **THEN** kann der Verweis auf die passende lokale Fassung zeigen.

#### Scenario: PDF-Anlage

- **WHEN** der Medienhost nicht freigegeben ist
- **THEN** unterbleibt ein automatischer Download von diesem Host.
