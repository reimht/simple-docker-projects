# Rechtsstand aus den Fassungen der einzelnen Teile bilden

## Purpose

Übersicht und einzelne Teile einer Vorschrift können zu unterschiedlichen Zeitpunkten wechseln. Die Datumssuche kann den letzten Gültigkeitstag auslassen. Der Server wählt die am Stichtag gültige Übersicht und ordnet die Teile über die cite-ID zu. Für jeden Teil bestimmt der Versionsverlauf die Dokument-ID der gültigen Fassung.

[Architekturentscheidung 0001](../../../docs/adr/0001-stichtag.md)

## Requirements

### Requirement: Inklusive Gültigkeitsgrenzen

Der Server SHALL bei erfassten Stichtagen den Beginn und den letzten Gültigkeitstag einschließen.

#### Scenario: Letzter Tag

- **WHEN** bei AB_DATUM=alle § 61 NSchG zum 31.07.2015 abgefragt wird
- **THEN** gilt die Dokument-ID 895936af-cc9b-3519-a0b1-3533d87ea596.

#### Scenario: Erster Tag

- **WHEN** § 61 NSchG zum 01.08.2015 abgefragt wird
- **THEN** gilt die Dokument-ID bab9471e-e12b-3358-acfc-206067171ba8.

### Requirement: Fehlende und nicht geltende Teile

Der Server SHALL nachgewiesene Gültigkeitsgrenzen von fehlenden Texten unterscheiden.

#### Scenario: Vor Inkrafttreten

- **WHEN** bei AB_DATUM=alle § 119 NBG zum 01.04.2009 geprüft wird
- **THEN** erscheint der Gültigkeitsbeginn 01.07.2009 ohne FEHLT.

#### Scenario: Text fehlt

- **WHEN** der Wortlaut eines am Stichtag erforderlichen Teils nicht ermittelt werden kann
- **THEN** kennzeichnet die Lesefassung die Lücke mit FEHLT und einem Grund.
