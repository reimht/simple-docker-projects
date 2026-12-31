# Ein IMAP-Postfach je Instanz

## Purpose

Ein Agent verarbeitet Nachrichten mit Anhängen. Bei Verbindungsabbrüchen muss er die Verarbeitung fortsetzen können, ohne vorschnell Originale zu löschen. Jede Instanz verwendet ein IMAP-Postfach, einen gemeinsamen API-Token und eine persistente Zustandsdatenbank. Im Abrufmodus bestätigt der Client die Verarbeitung ausdrücklich.

[Architekturentscheidung 0001](../../../docs/adr/0001-imap-empfang.md)

## Requirements

### Requirement: Absenderfilter

Der Receiver SHALL nur Nachrichten freigegebener Absender verarbeiten.

#### Scenario: Keine Freigabe

- **WHEN** ALLOWED_FROM leer ist
- **THEN** bleiben die Nachrichten im Postfach und werden nicht ausgeliefert.

#### Scenario: Explizite Freigabe

- **WHEN** ALLOWED_FROM genau * enthält
- **THEN** schließt der Absenderfilter keine Adresse aus. Weitere Prüfungen bleiben aktiv.

### Requirement: Löschzeitpunkt

Der Receiver SHALL die IMAP-Löschregel im Abrufmodus erst nach erfolgreicher Bestätigung anwenden.

#### Scenario: Abruf unterbrochen

- **WHEN** ein Abruf ohne Bestätigung endet und immediate eingestellt ist
- **THEN** bleibt das IMAP-Original erhalten.

#### Scenario: Aufbewahrung

- **WHEN** der Client bestätigt und IMAP_DELETE_MODE auf never steht
- **THEN** bleibt das IMAP-Original erhalten.
