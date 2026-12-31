# Container als Standard und optionales Windows-Paket

## Purpose

Der Dienst soll auf einem Server und in einer einzelnen Windows-Sitzung laufen. Zwei getrennte Implementierungen der Fachlogik müssten unabhängig geprüft werden. Das Go-Programm bleibt identisch in seiner Fachlogik. Podman nutzt das Image, Docker denselben Build-Kontext. Der Windows-Build ergänzt die gemeinsame Tray-Steuerung und ein geprüftes OpenSSL-Paket.

[ADR 0005](../../../docs/adr/0005-betrieb.md)

## Requirements

### Requirement: Lokaler Zugriff

Der Windows-Start SHALL den HTTP-Dienst an die IPv4-Loopback-Adresse binden.

#### Scenario: Lokale Nutzung

- **WHEN** ein konfigurierter Dienst im Tray startet
- **THEN** lauscht er auf 127.0.0.1 am konfigurierten Port.

#### Scenario: Erster Start

- **WHEN** die Datei .env fehlt
- **THEN** wird eine Vorlage mit Zufallstoken erzeugt und die Einrichtung vor dem Dienststart beendet.

### Requirement: Geheimnisse

Der Dienst SHALL direkte und dateibasierte Angaben für dasselbe Zugangstoken als Konflikt behandeln.

#### Scenario: Doppelte Angabe

- **WHEN** Token und zugehöriger Dateipfad sind beide gesetzt
- **THEN** scheitert die Konfiguration.
