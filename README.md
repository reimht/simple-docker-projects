# Simple Container Projects

Die drei portablen Windows-Programme und ihre SHA-256-Prüfsummen stehen auf GitHub unter **Releases**.

[Aufgaben für Versand und Empfang](MAIL-TODO.md)

[Portable Windows-Versionen für Sender und Receiver](windows/README.md)

Eine Sammlung eigener Container-Images für Podman und Docker. Jedes Projekt liegt in einem eigenen Verzeichnis und enthält seine Dokumentation, Konfiguration und Dateien zum Bauen des Images.

## Projekte

| Projekt | Beschreibung |
| --- | --- |
| [simple-nds-recht-mcp](simple-nds-recht-mcp/LIESMICH.md) | MCP-Server für niedersächsisches Schulrecht mit lokalen Lesefassungen. |
| [simple-mail-receiver](simple-mail-receiver/) | IMAP-Empfang mit S/MIME, HTTP, MCP und Webhook. |
| [simple-mail-sender](simple-mail-sender/) | MCP-Server zum kontrollierten Versand von E-Mails über SMTP. |
| [simple-opencode2-cli](simple-opencode2-cli/) | OpenCode 2 und Entwicklungswerkzeuge für mehrere Projekte. |

## Architektur und OpenSpec

Jedes Projekt führt eigene Architekturentscheidungen in `docs/adr/` und eigene Spezifikationen in `openspec/specs/`. Die ADRs erklären die Entscheidung und ihre Folgen. Die Spezifikationen beschreiben das erwartete Verhalten anhand von Beispielen.

| Projekt und Prüfprotokoll | Entscheidungen | OpenSpec | Szenarien |
| --- | --- | --- | ---: |
| [simple-mail-receiver](simple-mail-receiver/docs/README.md) | [8 ADRs](simple-mail-receiver/docs/adr/) | [8 Spezifikationen](simple-mail-receiver/openspec/specs/) | 40 |
| [simple-mail-sender](simple-mail-sender/docs/README.md) | [6 ADRs](simple-mail-sender/docs/adr/) | [6 Spezifikationen](simple-mail-sender/openspec/specs/) | 28 |
| [simple-nds-recht-mcp](simple-nds-recht-mcp/docs/README.md) | [6 ADRs](simple-nds-recht-mcp/docs/adr/) | [6 Spezifikationen](simple-nds-recht-mcp/openspec/specs/) | 29 |
| [simple-opencode2-cli](simple-opencode2-cli/docs/README.md) | [5 ADRs](simple-opencode2-cli/docs/adr/) | [5 Spezifikationen](simple-opencode2-cli/openspec/specs/) | 20 |

OpenSpec im jeweiligen Projektordner ausführen. Mit `openspec list --specs` die Spezifikationen anzeigen und mit `openspec validate --all --strict` prüfen. Änderungen liegen unter `openspec/changes/`. Neue ADRs pro Projekt fortlaufend nummerieren. Bei einer Ablösung die bisherige Entscheidung verlinken.

## Öffentlicher Umfang

[Checkliste für den öffentlichen GitHub-Upload](GITHUB-UPLOAD.md)

Alle Projekte gehören zu diesem gemeinsamen Repository. Lokale Daten, Zugangsdaten, Sitzungen und Arbeitsverzeichnisse gehören nicht in Git. Vor dem Commit die vorgemerkten Dateien mit `git diff --cached --stat` und `git diff --cached` prüfen. Für die Schulrechtsreferenzen gelten die [Hinweise zu Quellen und Nutzungsrechten](simple-nds-recht-mcp/referenzen-nds/html/QUELLEN-UND-RECHTE.md). Die lokalen Volltextsammlungen sind nicht Bestandteil des öffentlichen Quellcodes.

## Nutzung

Podman ist der Standard. Die Build-Skripte unterstützen Docker mit `CONTAINER_ENGINE=docker`. Für Compose unter Podman wird `podman-compose` benötigt. GitHub Actions verwendet weiterhin Docker.

Die Voraussetzungen sowie Anleitungen zum Bauen, Konfigurieren, Starten und Testen stehen in der README des jeweiligen Projekts. Befehle werden, sofern dort nicht anders angegeben, im jeweiligen Projektverzeichnis ausgeführt.

Lokale Konfigurationen und Zugangsdaten gehören nicht ins Repository. Für den Einstieg dienen die jeweiligen `.env.example`-Dateien; `.env.test` enthält ausschließlich öffentlich unkritische Testwerte.

Die [Arcane-Anleitung](ARCANE.md) zeigt die Einrichtung von [Mail-Empfang](simple-mail-receiver/arcane/README.md), [Mail-Versand](simple-mail-sender/arcane/README.md) und [Schulrechts-MCP](simple-nds-recht-mcp/arcane/README.md) als getrennte Projekte mit eigenen Variablen, Healthchecks und Updates.

## Rootlose Quadlets

[OpenCode](simple-opencode2-cli/README.md#rootloser-betrieb-mit-podman-quadlet), [Mail-Empfang](simple-mail-receiver/) und [Mail-Versand](simple-mail-sender/README.md#rootloser-betrieb-mit-podman-quadlet) haben eigene Quadlet-Vorlagen. Für [Schulrecht](simple-nds-recht-mcp/LIESMICH.md) gilt die dort beschriebene Installation. Compose bleibt verfügbar. Für dieselbe Instanz nur eine Betriebsart verwenden.

Der [Installer](quadlet.py) für OpenCode und Mail benötigt Python ab 3.8, rootloses Podman mit Quadlet und eine systemd-Benutzersitzung. Er liest die jeweilige Projektdatei `.env` als einfache Zeilen `NAME=WERT` ohne Shell-Auswertung oder Anführungszeichen. Die generierte Datei enthält den Pfad zur privaten Konfiguration. Podman übergibt deren Variablen beim Start an den Container. Dort nur die für das jeweilige Projekt benötigten Werte speichern.

Die Installation erfolgt im Benutzer-Konfigurationsordner unter `containers/systemd/`, standardmäßig `~/.config/containers/systemd/`. Bei einem Umzug des Repositorys die Installation mit `--update` wiederholen. Dabei werden eigene Änderungen an der erzeugten Vorlage überschrieben. Vor dem Start prüfen, dass kein anderer Container den gleichen Namen trägt. Quadlet kann gleichnamige Container ersetzen.

Die Dienste starten über `WantedBy=default.target` mit dem Benutzermanager. Für den Start schon beim Hochfahren und den Betrieb nach der Abmeldung den Status mit `loginctl show-user "$USER" -p Linger` prüfen. Falls gewünscht, mit `loginctl enable-linger "$USER"` aktivieren. Je nach System ist dazu eine Freigabe durch die Administration erforderlich.

Beispiel für Protokolle, Stoppen und Entfernen eines Dienstes

```sh
dienst=simple-opencode2-cli   # oder simple-mail-sender oder simple-mail-receiver
journalctl --user -u "$dienst" -n 50
systemctl --user stop "$dienst"
# Nur zur Deinstallation
rm -- "${XDG_CONFIG_HOME:-$HOME/.config}/containers/systemd/$dienst.container"
systemctl --user daemon-reload
```
