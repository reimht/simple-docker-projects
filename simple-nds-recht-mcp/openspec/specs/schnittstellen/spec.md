# Browser und MCP aus derselben Anwendung bedienen

## Purpose

Menschen und Agenten brauchen denselben Stichtagsbestand. Ein Verfügbarkeitstest soll ohne Zugriff auf Inhalte funktionieren. Die Python-Anwendung bedient Browser und MCP. Der Container verwendet den internen Port 8000. Das optionale Windows-Paket startet dieselbe Anwendung mit lokal gebundenem HTTP-Port und eigener Laufzeit.

[ADR 0005](../../../docs/adr/0005-schnittstellen.md)

## Requirements

### Requirement: Zugang

Die Anwendung SHALL MCP-Zugriff durch das konfigurierte Token schützen.

#### Scenario: Anonyme Statusabfrage

- **WHEN** GET /gesund ohne Token eintrifft
- **THEN** antwortet der Server mit ok.

#### Scenario: Fehlendes Token

- **WHEN** ein Client ohne Berechtigung /mcp abruft
- **THEN** antwortet der Dienst mit HTTP 401.

#### Scenario: Kurzes Token

- **WHEN** das konfigurierte Token weniger als 24 Zeichen enthält
- **THEN** startet die HTTP-Anwendung nicht.

### Requirement: Windows

Das Windows-Paket SHALL lokale Konfiguration und Laufzeit getrennt halten.

#### Scenario: Ersteinrichtung

- **WHEN** data/config/.env fehlt
- **THEN** erzeugt der Starter ein Token und öffnet die Konfiguration.

#### Scenario: Start

- **WHEN** eine gültige Konfiguration ohne Portänderung vorliegt
- **THEN** ist der Dienst an 127.0.0.1 auf Port 8004 gebunden.
