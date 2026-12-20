# Simple Docker Projects

Eine Sammlung eigener Docker-Images. Jedes Projekt liegt in einem eigenen Verzeichnis und enthält seine Dokumentation, Konfiguration und Dateien zum Bauen des Images.

## Projekte

| Projekt | Beschreibung |
| --- | --- |
| [simple-mail-mcp](simple-mail-mcp/) | MCP-Server zum kontrollierten Versand von E-Mails über SMTP. |

## Nutzung

Die Voraussetzungen sowie Anleitungen zum Bauen, Konfigurieren, Starten und Testen stehen in der README des jeweiligen Projekts. Befehle werden, sofern dort nicht anders angegeben, im jeweiligen Projektverzeichnis ausgeführt.

Lokale Konfigurationen und Zugangsdaten gehören nicht ins Repository. Für den Einstieg dienen die jeweiligen `.env.example`-Dateien; `.env.test` enthält ausschließlich öffentlich unkritische Testwerte.

Für die Verwaltung in Arcane stellt jedes entsprechend vorbereitete Projekt eine eigene Compose-Datei bereit. Bei `simple-mail-mcp` ist dies `simple-mail-mcp/arcane/compose.yaml`; Einrichtung, GitHub-Image und Aktualisierung sind in der Projekt-README beschrieben.
