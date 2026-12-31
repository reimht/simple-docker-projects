# Verfügbarkeit, Zugriff und Ressourcen getrennt überwachen

## Purpose

Große Postfächer und parallele Agentenanfragen konkurrieren um Speicher. Eine vorübergehende IMAP-Störung soll keinen Neustartzyklus auslösen. Die Instanz trennt den öffentlichen Erreichbarkeitstest vom geschützten Betriebsstatus. Anfragen teilen sich ein Kontingent. Listen, Anhänge und lokale Ablage werden begrenzt.

[ADR 0006](../../../docs/adr/0006-ressourcen.md)

## Requirements

### Requirement: Status und Kontingent

Der Receiver SHALL Betriebsdetails schützen und den Erreichbarkeitstest vom Kontingent ausnehmen.

#### Scenario: Überlast

- **WHEN** das Ratenlimit erschöpft ist
- **THEN** erhalten auch Anfragen ohne gültigen Token vor der Authentifizierung 429 mit Retry-After und /health bleibt erreichbar.

#### Scenario: Ablaufwarnung

- **WHEN** ein bekanntes Zertifikat die konfigurierte Warngrenze erreicht
- **THEN** erscheint die Warnung im geschützten Betriebsstatus.

### Requirement: Abrufgröße

Der Receiver SHALL Listen auf 20 Einträge voreinstellen und limit von 1 bis 100 zulassen.

#### Scenario: Ungültige Seite

- **WHEN** limit 101 oder ein negativer offset übergeben wird
- **THEN** wird die Anfrage als ungültig abgewiesen.

#### Scenario: Kombination

- **WHEN** Absender, Empfangsdatum und trusted angegeben sind
- **THEN** werden die Filter gemeinsam angewendet.

#### Scenario: Einzelabruf

- **WHEN** ein bestimmter Anhang abgefragt wird
- **THEN** werden keine weiteren Anhänge für die Antwort eingelesen.

### Requirement: Speicher

Der Dienst SHALL die konfigurierte Platzreserve vor dem vollständigen Abruf beachten.

#### Scenario: Zu wenig Platz

- **WHEN** die gemeldete Größe die verfügbare Reserve überschreitet
- **THEN** bleibt die Nachricht mit STORAGE_LIMIT im Postfach.
