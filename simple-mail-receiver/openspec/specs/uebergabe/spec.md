# Übergabe und Löschfristen pro Nachricht speichern

## Purpose

Lokale Ablage, aktive Zustellung und spätere Abholung haben unterschiedliche Erfolgszeitpunkte. Eine Netzunterbrechung kann eine bereits erfolgte Zustellung verdecken. OUTPUT_MODE wählt genau ein Ziel. Der Receiver speichert Zustand und Löschfristen in state.db. Lokale und entfernte Löschregeln sind unabhängig. Fehlermeldungen können optional an den Sender delegiert werden.

[ADR 0003](../../../docs/adr/0003-uebergabe.md)

## Requirements

### Requirement: Erfolgszeitpunkt

Der Dienst SHALL die Übergabe abhängig vom konfigurierten Ziel abschließen.

#### Scenario: Lokale Ablage

- **WHEN** local eingestellt ist
- **THEN** gilt erst die fertige Ablage mit Metadaten und Anhängen als Übernahme.

#### Scenario: HTTP oder MCP

- **WHEN** der Client eine bereitstehende Nachricht liest
- **THEN** bleibt sie bis zum ack im Abrufbestand.

#### Scenario: Vollständiger Webhook

- **WHEN** das Ziel für full keine erfolgreiche HTTP-Antwort liefert
- **THEN** wird keine erfolgreiche Übergabe verbucht.

#### Scenario: Benachrichtigung

- **WHEN** das Ziel die notification akzeptiert
- **THEN** bleibt die HTTP-Abholung mit ack erforderlich.

### Requirement: Fristen

Die Instanz SHALL Löschfristen ab erfolgreicher Übergabe speichern und beim Start mit never die Fristen des betroffenen Ziels dauerhaft aufheben.

#### Scenario: Verzögert

- **WHEN** nach bestätigter Übergabe die eingestellte Stundenzahl vergeht
- **THEN** ist die Löschung bei der nächsten Bereinigung fällig.

#### Scenario: Neukonfiguration

- **WHEN** nach der Übergabe der Dienst mit IMAP_DELETE_MODE=never neu gestartet wird
- **THEN** entfällt die IMAP-Frist dauerhaft, während eine weiterhin aktive lokale Frist erhalten bleibt.

### Requirement: Fehler

Ein fehlgeschlagener Abruf SHALL über den Status und die Fehlerabfrage nachvollziehbar sein.

#### Scenario: Verarbeitungsfehler

- **WHEN** die Übernahme einer erlaubten Nachricht scheitert
- **THEN** bleibt das IMAP-Original erhalten und der Fehler ist abrufbar.
