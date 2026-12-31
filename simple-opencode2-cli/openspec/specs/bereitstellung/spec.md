# Lokale Entwicklung und verwaltete Installation trennen

## Purpose

Interaktive Sitzungen sollen einen Shell-Wechsel überstehen. Arcane verwendet ein bereitgestelltes Image, während lokal direkt aus dem Projekt gebaut werden kann. Die rootlose Quadlet-Vorlage bindet Projekte und Home ein. Arcane verwendet ein Registry-Image mit zusätzlichem SSH-Pfad. Compose kann die Benutzerzuordnung über eine Podman-Erweiterung anpassen.

[ADR 0003](../../../docs/adr/0003-bereitstellung.md)

## Requirements

### Requirement: Sitzung

Die Standardinstallation SHALL den Hintergrundprozess unabhängig von interaktiven Shells betreiben.

#### Scenario: Shell verlassen

- **WHEN** eine über exec gestartete Shell endet
- **THEN** bleibt der Hauptprozess des Containers aktiv.

#### Scenario: Standardports

- **WHEN** der Container mit der ausgelieferten Vorlage startet
- **THEN** wird kein Netzwerkport für eingehende Verbindungen veröffentlicht.

### Requirement: Vorlagen

Die Installation SHALL Host-Pfade entsprechend der gewählten Vorlage einbinden.

#### Scenario: Quadlet

- **WHEN** die Standardvorlage erzeugt wird
- **THEN** sind Projekte und Home eingebunden und es gibt keine zusätzliche SSH-Einbindung.

#### Scenario: Arcane

- **WHEN** SSH_PATH in der Arcane-Vorlage fehlt
- **THEN** verlangt Compose einen Pfad vor dem Start.

#### Scenario: SSH-Zugriff

- **WHEN** ein Prozess über die Arcane-Einbindung eine SSH-Datei ändern will
- **THEN** verhindert das schreibgeschützte Dateisystem die Änderung.

#### Scenario: Lokale Konfiguration

- **WHEN** QWEN_API_KEY in der lokalen Compose-Vorlage leer ist
- **THEN** scheitert die Variablenauflösung vor dem Containerstart.
