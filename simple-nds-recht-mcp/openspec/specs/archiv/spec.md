# Auswahl und Archiv anhand stabiler Kennungen aufbauen

## Purpose

Die Gliederungsnummer kann von mehreren Vorschriften verwendet werden. Auch die Bezeichnung einer Anlage kann sich ändern. VORSCHRIFT_XX aktiviert eine Vorschrift mit einer Übersichts-ID. Die Gliederungsnummer strukturiert die Ablage, die cite-ID verbindet Fassungen eines Teils und die Dokument-ID identifiziert die einzelne Fassung. Der Import protokolliert seinen Stand in import.json.

[ADR 0003](../../../docs/adr/0003-archiv.md)

## Requirements

### Requirement: Umfang

Das Archiv SHALL die aktive Vorschriftenauswahl und die konfigurierten Zeitgrenzen beachten.

#### Scenario: Nur klassifiziert

- **WHEN** ein Kürzel lediglich in der Liste der Nebenverordnungen vorkommt
- **THEN** wird es dadurch nicht in die Importauswahl aufgenommen.

#### Scenario: Übergreifender Zeitraum

- **WHEN** eine Fassung vor dem Ab-Datum beginnt und danach noch gilt
- **THEN** bleibt ihr tatsächliches Anfangsdatum erhalten.

#### Scenario: Zu frühe Anfrage

- **WHEN** der Stichtag vor der Erfassungsgrenze liegt
- **THEN** wird die Grenze erläutert und keine Textlücke behauptet.

### Requirement: Teilidentität

Der Import SHALL Gliederungszeilen und tatsächliche Teile unterscheiden.

#### Scenario: Bereich

- **WHEN** eine Übersicht nur einen Nummernbereich nennt
- **THEN** wird der Bereich nicht als einzelner Paragraph archiviert.

#### Scenario: Andere Bezeichnung

- **WHEN** Anlage und Anlage 1 dieselbe cite-ID haben
- **THEN** bleibt die Zuordnung zum selben Teil erhalten.

### Requirement: Fortsetzung

Der Status SHALL einen unterbrochenen Import kenntlich machen.

#### Scenario: Neustart

- **WHEN** der gespeicherte Status läuft lautet und keine Aufgabe aktiv ist
- **THEN** meldet die erste Statusabfrage den Import als unterbrochen.
