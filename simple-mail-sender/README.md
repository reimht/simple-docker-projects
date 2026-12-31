# simple-mail-sender

[Podman Compose mit Caddy im gemeinsamen Netzwerk](CADDY.md)

[Kurzanleitung für vServer und Claude Web](CLAUDE-WEB.md)

[Architektur, OpenSpec und Prüfprotokoll](docs/README.md)

Für Arcane gibt es eine [eigene Einrichtung](arcane/README.md) und eine [Variablenvorlage](arcane/.env.example) mit Port 8002.

Der Dienst stellt das MCP-Tool `send_message` unter `/mcp` bereit. SMTP-Absender, Zugangsdaten, Allowlist und Limits werden serverseitig konfiguriert. Der Go-Code verwendet ausschließlich die Standardbibliothek. Für die optionale S/MIME-Verarbeitung enthält das Image OpenSSL. Die Implementierung unterstützt die in `Anforderungen/skill.md` beschriebene zustandslose Schnittstelle und den klassischen Initialisierungsablauf.

[S/MIME, Zertifikate und Podman Secrets](SMIME.md) · [Aufgaben](../MAIL-TODO.md)

Die GitHub-Prüfung scannt das gebaute Sender-Image mit Trivy auf hohe und kritische Befunde und prüft das Zusammenspiel mit dem Receiver vor der Veröffentlichung. Für den gemeinsamen Test mit lokal gebauten Images im Verzeichnis simple-mail-receiver ausführen.

```sh
python3 -B tests/pipeline.py podman localhost/simple-mail-receiver:latest localhost/simple-mail-sender:latest
```

## Wechsel auf den neuen Projektnamen

Bei bestehenden Installationen private Konfiguration sichern und den bisherigen Dienst vor der Umstellung stoppen. Alte Quadlet-Vorlage außerhalb des systemd-Suchpfads aufbewahren. Anschließend die neue Vorlage installieren und den Dienst starten. In Arcane den Git-Pfad und die Image-Referenz erst umstellen, sobald das neue GHCR-Paket verfügbar ist. Den bisherigen Port und Token beibehalten. Der Compose-Dienst heißt weiterhin `smtp-mcp`.

## Rootloser Betrieb mit Podman Quadlet

Im Projektordner die private `.env` aus `.env.example` anlegen. SMTP-Zugang, Absender, Empfängerliste und einen langen zufälligen `MCP_AUTH_TOKEN` eintragen. Für den Parallelbetrieb mit dem Schulrechtsserver auf Port 8000 beispielsweise `MCP_PORT=8002` setzen. Der Dienst bindet den gewählten Port ausschließlich an 127.0.0.1. Die Vorlage verwendet die öffentlichen CA-Zertifikate des Images. Für eine private CA muss zusätzlich das Zertifikat schreibgeschützt in den Container eingebunden werden.

```sh
chmod 600 .env
./build-test.sh
python3 ../quadlet.py simple-mail-sender
systemctl --user daemon-reload
systemctl --user start simple-mail-sender
systemctl --user status simple-mail-sender
```

Bei Port 8002 lautet der MCP-Endpunkt `http://127.0.0.1:8002/mcp`. Für Portänderungen `python3 ../quadlet.py simple-mail-sender --update` und `systemctl --user daemon-reload` ausführen. Nach Änderungen an Zugangsdaten oder Image genügt `systemctl --user restart simple-mail-sender`. Keine laufende Zustellung unterbrechen. [Autostart, Protokolle und Deinstallation](../README.md#rootlose-quadlets)

## Testbetrieb

Das Go-Binary wird in einem Container gebaut. Auf dem Host muss Go nicht installiert sein.

Das Dockerfile verwendet dafür einen mehrstufigen Build. Zuerst kompiliert ein Go-Image die Anwendung. Anschließend wird das Binary in ein schlankes Laufzeitimage kopiert.

Auch `./build-test.sh` führt den Go-Build und die Go-Tests in einem Container aus. Auf dem Host benötigt das Skript Podman mit `podman-compose`, Python 3 und OpenSSL. Für Docker mit Compose: `CONTAINER_ENGINE=docker ./build-test.sh`.

Für Go-Build, Unit-Tests, Container-Build und Integrationstests in einer isolierten Compose-Umgebung genügt `./build-test.sh`. Das fertige Image heißt `simple-mail-sender:latest`. Das Skript entfernt seine Testcontainer nach Abschluss.

```sh
./tests/setup-test-tls.sh
podman-compose --env-file .env.test --profile test up -d --build
PODMAN_COMPOSE_PROVIDER=podman-compose python3 -m unittest discover -s tests -p '*test.py' -v
podman run --rm -v "$PWD/image:/src:ro" -w /src docker.io/library/golang:1.26-alpine go test -v ./...
podman-compose --env-file .env.test --profile test down
```

Der SMTP-Testdienst nimmt Nachrichten ausschließlich im Docker-Netz an und simuliert TLS- und SMTP-Fehler auf separaten Ports. Der erweiterte Testlauf startet kurzlebige Servercontainer und benötigt Podman, Python 3 und OpenSSL. Das Skript erzeugt Zertifikat und privaten Schlüssel lokal für die Testumgebung. Die erzeugten Dateien sind über `.gitignore` ausgeschlossen. Der Dienst speichert die zuletzt empfangene Nachricht im Docker-Volume `smtp-messages`.

## GitHub-Image und Arcane

Der Workflow `.github/workflows/simple-mail-sender.yml` baut und testet das Image bei Änderungen am Projekt auf dem Standardbranch, manuell über **Actions → Build and publish simple-mail-sender → Run workflow** sowie monatlich am ersten Tag um 03:23 UTC. Er lädt die aktuellen Basisimages, führt `./build-test.sh` aus und veröffentlicht nur bei erfolgreichen Tests nach `ghcr.io/<owner>/simple-mail-sender:latest`. Zusätzlich erhält jeder erfolgreiche Lauf ein eindeutiges Tag `sha-<commit>-<run-id>-<attempt>`. Gebaut wird derzeit für `linux/amd64`.

Der Workflow muss zunächst auf dem GitHub-Standardbranch liegen; zeitgesteuerte Läufe können sich verzögern. GitHub Actions und Package-Veröffentlichung müssen für das Repository erlaubt sein. Der Workflow verwendet `GITHUB_TOKEN` mit `packages: write`; ein eigenes Passwort als GitHub-Secret ist nicht nötig. GHCR-Pakete können zunächst privat sein: entweder die Sichtbarkeit in GitHub Packages auf öffentlich stellen oder die Registry in Arcane mit einem zum Lesen des Pakets berechtigten GitHub-Token anmelden. Bei einem Fork `GHCR_OWNER` in den Arcane-Projektvariablen anpassen.

Die [gemeinsame Arcane-Anleitung](../ARCANE.md) beschreibt Git-Sync und den Anmeldetest. Der Arcane-Endpunkt lautet standardmäßig `http://127.0.0.1:8002/mcp`. Die lokale Compose-Konfiguration außerhalb von Arcane verwendet weiterhin standardmäßig Port 8000.

Arcane lädt beim Deployment das Image. Ein monatlich neu veröffentlichtes `latest` aktualisiert einen laufenden Container nicht von selbst: In Arcane das Image erneut abrufen und das Projekt neu bereitstellen oder dort eine passende automatische Image-Aktualisierung konfigurieren. Ein eindeutiges Lauf-Tag statt `latest` erlaubt eine gezielte Version; ein neues Basisimage erfordert dann eine bewusste Anpassung des Tags. Die Arcane-Datei bindet keine zusätzliche CA ein: Bei eigener SMTP-CA muss diese im Container lesbar eingebunden und `SMTP_CA_FILE` entsprechend gesetzt werden.

## Produktivbetrieb

`.env` anhand von `.env.example` mit eigenen Werten befüllen. `CONFIG_FILE` kann auf eine andere Laufzeitdatei zeigen. Anschließend den Dienst starten.

```sh
podman-compose --env-file .env up -d --build
```

Der Port ist auf localhost gebunden. Fernzugriff benötigt einen TLS-terminierenden Reverse-Proxy oder eine abgesicherte Verbindung. Den Bearer-Token ausschließlich über eine gesicherte Verbindung übertragen. Die SMTP-Zertifikats- und Hostnamenprüfung ist aktiv. Mit `SMTP_CA_FILE` lässt sich ein zusätzlicher CA-Zertifikatspfad im Container konfigurieren.

## Konfiguration

Die Datei `.env.example` enthält eine Vorlage für die Serverkonfiguration. Werte für Zugangsdaten und Adressen müssen passend zum SMTP-Anbieter gesetzt werden. Größenangaben in MB entsprechen jeweils 1.048.576 Bytes.

| Umgebungsvariable | Standardwert | Bedeutung |
|---|---|---|
| `SMTP_HOST` | erforderlich | Hostname des SMTP-Servers. |
| `SMTP_PORT` | `587` | Port des SMTP-Servers. |
| `SMTP_SECURITY` | erforderlich | `starttls` für STARTTLS oder `ssl` für implizites TLS, üblicherweise auf Port 465. |
| `SMTP_USER` | leer | Benutzername für die SMTP-Anmeldung. Bei leerem Wert wird keine Anmeldung versucht. |
| `SMTP_PASSWORD` | leer | Passwort für die SMTP-Anmeldung. |
| `SMTP_CA_FILE` | leer | Pfad zu zusätzlichen vertrauenswürdigen CA-Zertifikaten im Container. |
| `SMTP_TIMEOUT` | `30` | Zeitlimit für Verbindung und SMTP-Dialog in Sekunden. |
| `MAIL_FROM` | erforderlich | Feste Absenderadresse der Nachricht und des SMTP-Envelopes. |
| `MAIL_FROM_NAME` | leer | Voreingestellter Anzeigename des Absenders. |
| `ALLOWED_TO` | leer | Kommagetrennte Freigabe für einzelne Adressen und Domain-Wildcards wie `*@example.com`. Eine leere Liste blockiert den Versand. |
| `MCP_PORT` | `8000` | HTTP-Port des MCP-Dienstes. Compose bindet ihn an `127.0.0.1`. |
| `MCP_AUTH_TOKEN` | erforderlich | Bearer-Token für den MCP-Endpunkt. Ein leerer Wert verhindert den Serverstart. |
| `MAX_MAILS_PER_HOUR` | `20` | Höchstzahl der Versandversuche pro Instanz und Stunde. Nach der Nachrichtenprüfung wird vor S/MIME reserviert. Auch fehlgeschlagene Schutzversuche zählen. Der Zähler wird beim Neustart zurückgesetzt. |
| `MAX_RECIPIENTS` | `10` | Höchstzahl aller To-, CC- und BCC-Empfänger pro Nachricht. |
| `MAX_ATTACHMENTS` | `10` | Höchstzahl der Anhänge pro Nachricht. |
| `MAX_ATTACHMENT_SIZE_MB` | `10` | Höchstgröße eines dekodierten Anhangs in MB. |
| `MAX_TOTAL_ATTACHMENT_SIZE_MB` | `20` | Höchstgröße aller dekodierten Anhänge zusammen in MB. |
| `MAX_HTTP_REQUEST_SIZE_MB` | `32` | Höchstgröße der HTTP-Anfrage in MB. |
| `MAX_MESSAGE_SIZE_MB` | `32` | Höchstgröße der erzeugten MIME-Nachricht einschließlich Headern und Kodierung in MB. |
| `LOG_LEVEL` | `INFO` in der Vorlage | Vorgesehene Einstellung für das Log-Level. Sie wird derzeit vom Server noch nicht ausgewertet. |
| `CONFIG_FILE` | `.env` | Compose-Variable für die Laufzeitdatei des Containers, beispielsweise `.env.test`. |

Domain-Wildcards erfassen genau die angegebene Domain. Bei Einzeladressen wird der lokale Teil unter Beachtung der Großschreibung verglichen.

### Toolargumente für `send_message`

| Argument | Pflicht | Bedeutung | Python-Client |
|---|---|---|---|
| `to` | ja | Liste mit mindestens einer Hauptempfängeradresse. | `--to`, mehrfach möglich |
| `cc` | nein | Liste der Kopieempfänger. | `--cc`, mehrfach möglich |
| `bcc` | nein | Liste der Blindkopieempfänger. Sie stehen im SMTP-Envelope und nicht im BCC-Header. | `--bcc`, mehrfach möglich |
| `subject` | ja | Betreff der Nachricht. | `--subject` |
| `fromName` | nein | Anzeigename für diese Nachricht. Ohne Angabe gilt `MAIL_FROM_NAME`. Die Absenderadresse bleibt `MAIL_FROM`. | `--from-name` |
| `body` | bedingt | Klartextinhalt. Mindestens `body` oder `htmlBody` ist erforderlich. | `--body` |
| `htmlBody` | bedingt | HTML-Inhalt. Zusammen mit `body` wird er als MIME-Alternative versendet. | `--html-body` |
| `attachments` | nein | Liste mit Anhängen. | `--attach`, mehrfach möglich |
| `sign` / `encrypt` | nein | S/MIME-Signatur bzw. Verschlüsselung anfordern. | `--sign` / `--encrypt` |
| `attachments[].filename` | bei Anhang | Dateiname des Anhangs, ohne lokalen Pfad. | Wird aus dem Pfad von `--attach` bestimmt. |
| `attachments[].content` | bei Anhang | Base64-kodierter Dateiinhalt. | Wird vom Client aus der Datei erzeugt. |
| `attachments[].mimeType` | nein | MIME-Typ des Anhangs. | `--mime-type` direkt nach `--attach`, sonst automatische Erkennung. |
| `attachments[].inline` | nein | Bei `true` eingebetteter Anhang mit Content-ID `attN`. Standard ist `false`. | Im Referenzclient nicht als Option verfügbar. |

Eine erfolgreiche Antwort bestätigt die SMTP-Annahme.

## Skill

`GET /skill.md` liefert die Anleitung für Agenten ohne MCP-SDK einschließlich des vollständigen Python-Referenzclients als Codeblock. Der Agent speichert den Codeblock als `scripts/send_mail.py`. Der identische Referenzclient im Projekt liegt unter `tests/scripts/send_mail.py`. Die Anleitung ist bei lokal gestartetem Dienst über `curl http://127.0.0.1:8000/skill.md` abrufbar. Setze `SMTP_MCP_URL` auf die vollständige HTTPS-Adresse einschließlich `/mcp` und `SMTP_MCP_TOKEN` auf den Zugriffstoken. Beispiele stehen in der Skill-Anleitung.

```sh
python3 tests/scripts/send_mail.py --describe
python3 tests/scripts/send_mail.py --to test@example.com --subject Bericht --body 'Im Anhang' --attach ./bericht.pdf
```
