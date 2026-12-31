# Versand über ein einzelnes MCP-Werkzeug

## Purpose

Ein Agent soll Nachrichten versenden können, ohne SMTP-Zugangsdaten zu erhalten. Eine zweite Versand-API würde dieselben Berechtigungsprüfungen benötigen. Der Sender bietet send_message über MCP an. Er prüft die Empfänger vor der SMTP-Übergabe und nutzt für optionales S/MIME OpenSSL.

[Architekturentscheidung 0001](../../../docs/adr/0001-smtp-versand.md)

## Requirements

### Requirement: MCP-Zugriff

Der Sender SHALL nur authentifizierten Clients den Versand über send_message erlauben.

#### Scenario: Werkzeugliste

- **WHEN** ein autorisierter Client tools/list abruft
- **THEN** enthält die Liste genau send_message.

#### Scenario: Token fehlt

- **WHEN** ein Client ohne Token einen Versand anfordert
- **THEN** bleibt jede SMTP-Übergabe aus.

### Requirement: Empfängerfreigabe

Der Sender SHALL sämtliche Empfänger vor dem Versand gegen ALLOWED_TO prüfen.

#### Scenario: Gemischte Empfängerliste

- **WHEN** To erlaubt ist und eine BCC-Adresse keine Freigabe hat
- **THEN** wird der gesamte Auftrag abgewiesen.

#### Scenario: Leere Freigabe

- **WHEN** ALLOWED_TO leer ist
- **THEN** kann kein Empfänger beliefert werden.
