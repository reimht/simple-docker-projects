# IMAP-Abrufe serialisieren und Ereignisse kombinieren

## Purpose

IDLE kann unterbrochen werden. Ein Zeitplan oder eine manuelle Anforderung kann mit dem nächsten Ereignis zusammenfallen. Startabruf, IDLE und Intervall sind getrennt konfigurierbar. Hintergrundereignisse lösen denselben gesperrten Abruf aus wie HTTP und MCP. Der Dienst arbeitet über IMAP mit TLS und prüft beim Zugriff den Postfachzustand.

[ADR 0002](../../../docs/adr/0002-abruf.md)

## Requirements

### Requirement: Auslöser

Der Receiver SHALL IDLE und Intervall zusammen unterstützen und parallele Verarbeitung verhindern.

#### Scenario: Manueller Start

- **WHEN** Startabruf, IDLE und Intervall deaktiviert sind und keine Arbeit aussteht
- **THEN** wartet der Dienst auf einen Auftrag.

#### Scenario: Gleichzeitige Aufträge

- **WHEN** ein direkter zweiter Abruf während eines laufenden Abrufs beginnt
- **THEN** erhält er BUSY.

#### Scenario: Datum

- **WHEN** eine Nachricht vor FETCH_FROM_DATE um 00 Uhr UTC einging
- **THEN** bleibt die Nachricht von der Übernahme ausgeschlossen.

### Requirement: Sichere Zuordnung

Der Dienst SHALL vor der Verarbeitung gespeicherter UIDs die Gültigkeitskennung des Postfachs beachten.

#### Scenario: Andere UIDVALIDITY

- **WHEN** die gespeicherte Kennung vom aktuellen Postfach abweicht
- **THEN** scheitert die Verarbeitung der alten Zuordnung mit UIDVALIDITY_CHANGED.
