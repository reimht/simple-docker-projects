# SMTP-Ergebnisse ohne automatische Wiederholung melden

## Purpose

Ein Verbindungsabbruch während DATA lässt offen, ob die Gegenstelle die Nachricht gespeichert hat. Der Dienst verwendet TLS ab Version 1.2 mit Zertifikatsprüfung. Er unterscheidet Ablehnung, Teilannahme und unklaren Ausgang. Eine Warteschlange für automatische Wiederholungen gibt es nicht.

[ADR 0004](../../../docs/adr/0004-zustellung.md)

## Requirements

### Requirement: Transport

Der Dienst SHALL implizites TLS oder STARTTLS mit Prüfung des Zielhosts nutzen.

#### Scenario: Zertifikatsfehler

- **WHEN** der SMTP-Host nicht zum Zertifikat passt
- **THEN** wird die Verbindung ohne Versand abgebrochen.

### Requirement: Versandstatus

Der Sender SHALL bei unklarer oder teilweiser Annahme ohne automatischen Neuversand abbrechen.

#### Scenario: Teilannahme vor DATA

- **WHEN** nur ein Teil der RCPT-Kommandos einer Transaktion akzeptiert wird
- **THEN** wird für diese Transaktion kein DATA gesendet und SMTP_PARTIAL_ACCEPTANCE gemeldet.

#### Scenario: Abbruch beim Schreiben

- **WHEN** die erste Übertragung während des Schreibens der Nachricht scheitert
- **THEN** wird SMTP_DELIVERY_UNKNOWN gemeldet.

#### Scenario: Spätere Kopie scheitert

- **WHEN** eine vorherige Kopie bereits angenommen wurde
- **THEN** meldet der Dienst SMTP_PARTIAL_ACCEPTANCE und beendet den Auftrag.
