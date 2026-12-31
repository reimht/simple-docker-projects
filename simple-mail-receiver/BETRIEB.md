# Betrieb und Wiederherstellung

## Überwachung und Limits

Der öffentliche Pfad GET /health prüft, ob der HTTP-Dienst antwortet. Er verbraucht kein Abrufkontingent. GET /status und das MCP-Werkzeug status liefern mit Token den Betriebszustand. Ein Fehler im Postfach soll keinen Neustartzyklus auslösen. In Arcane zeigt der Container-Healthcheck die Erreichbarkeit. Für fachliche Alarme den JSON-Wert status separat überwachen.

| Feld | Bedeutung |
|---|---|
| status | degraded bei Fehlern, Speicherproblemen oder Zertifikatswarnungen, sonst ok |
| imap_connected | Aktuell bestehende IMAP-Sitzung. Zwischen Abrufen ohne IDLE normalerweise false |
| last_successful_fetch | Letzte fehlerfreie Abfrage mit aktivem Absenderfilter in UTC, anfangs null |
| pending_messages / failed_messages | Zur Abholung bereit / Nachrichten mit Fehler. errors schließt Verbindungsfehler ein |
| disk_free_mb / storage_used_mb | Freier Platz im Dateisystem und Summe regulärer Dateien im Datenordner in MiB |
| storage_blocked | Grenze erreicht oder Messung fehlgeschlagen. Auch bei false kann eine einzelne Nachricht zu groß sein |
| certificate_expires_in_days | Restlaufzeit des aktiven Empfängerzertifikats, sonst null |
| certificate_warnings | receiver, receiver_missing oder SHA-256-Fingerabdrücke betroffener Absender |
| signer_expirations | Bekannte Ablaufdaten der konfigurierten Fingerabdrücke aus bereits verarbeiteten Nachrichten |

CERTIFICATE_WARNING_DAYS=30 gilt für vorhandene Zertifikate. Ein unbekanntes Ablaufdatum eines reinen Fingerabdrucks lässt sich erst nach einer Signaturprüfung ermitteln. Das Fehlen eines eigenen Zertifikats wird gemeldet, wenn Verschlüsselung vorgeschrieben oder der Zertifikatsabruf aktiviert ist.

Die Instanz erlaubt standardmäßig 60 Anfragen pro Minute mit einem Vorrat von 10 sofort verfügbaren Anfragen und höchstens 4 parallelen Zugriffen. Alle Clients teilen sich das Kontingent. Nach 429 zunächst Retry-After Sekunden warten. RATE_LIMIT_REQUESTS_PER_MINUTE, RATE_LIMIT_BURST und MAX_CONCURRENT_REQUESTS ändern diese Werte. Das gemeinsame Ratenlimit greift vor der Authentifizierung. Auch ungültige Token und /skill.md verbrauchen Kontingent. Nur /health bleibt ausgenommen. Ein vorgeschalteter Proxy kann zusätzlich je Client begrenzen.

Compose, Arcane und Quadlet begrenzen den Receiver auf 512 MiB, eine CPU und 64 Tasks. Bei rootlosem Podman müssen die entsprechenden cgroup-Controller verfügbar sein. Im Einmalbetrieb die Parameter --memory=512m --cpus=1 --pids-limit=64 beim Aufruf ergänzen. Große parallele Anhänge mit realistischen Größen testen.

MIN_FREE_DISK_MB=500 reserviert freien Platz. MAX_STORAGE_MB=5000 begrenzt die regulären Dateien im Datenordner. Null deaktiviert die jeweilige Grenze. Vor dem vollständigen IMAP-Download wird die gemeldete Größe geprüft, vor der Ablage die tatsächliche Dateisumme inklusive optionalem Original. Die Prüfung umfasst keine fremden gleichzeitigen Schreibvorgänge oder künftiges Datenbankwachstum. Für eine harte Grenze ein eigenes Dateisystem mit Quota verwenden. Die Datenbank braucht stets freien Platz für Fehler und Zustandsänderungen. Bei STORAGE_LIMIT Platz schaffen, danach retry und fetch verwenden. Beim Start mit never werden die geplanten Löschungen des jeweiligen Ziels aufgehoben. Vor dem Wechsel den alten Prozess stoppen und die Instanz mit der neuen Konfiguration neu erstellen. Bereits gelöschte Nachrichten lassen sich dadurch nicht zurückholen.

## Abfragen

GET /messages liefert ein Array mit höchstens 20 Einträgen als Standard. Das MCP-Werkzeug messages verwendet dieselben Namen als typisierte Argumente. Alle Filter werden kombiniert. Filter auf das Datum beziehen sich auf das IMAP-Empfangsdatum.

```text
/messages?limit=20&offset=0&from=alice%40example.org&since=2026-01-01&until=2026-12-31&encrypted=true&signed=true&trusted=true&has_attachments=true
```

limit 1–100, offset ab 0, Datumstage einschließlich in UTC. trusted=true setzt signature=valid voraus. Die Reihenfolge folgt den gespeicherten Schlüsseln. Bei Änderungen der Warteschlange kann sich eine Seite verschieben. Nach Bestätigungen wieder vorne beginnen. Ein Anhangsabruf öffnet nur die Metadaten und den angeforderten Anhang.

## Secrets für Podman

Für die rootlose Quadlet-Installation unter demselben Benutzer wie der Dienst ausführen. Die folgenden Befehle setzen Bash voraus. Das API-Token vorher sicher im Passwortmanager ablegen.

```bash
read -rsp 'IMAP-Passwort ' pw
printf '%s' "$pw" | podman secret create receiver_imap -
unset pw
read -rsp 'API-Token ' token
printf '%s' "$token" | podman secret create receiver_token -
unset token
```

In .env die direkten Werte IMAP_PASSWORD und API_TOKEN leer lassen und die Dateipfade eintragen.

```dotenv
IMAP_PASSWORD_FILE=/run/secrets/receiver_imap
API_TOKEN_FILE=/run/secrets/receiver_token
```

Der Quadlet-Installer erzeugt dafür Secret-Einträge mit UID 1000 und Modus 0400. Nach Änderungen den Installer erneut mit --update ausführen, systemd neu laden und den Container neu starten. WEBHOOK_TOKEN_FILE und MAIL_MCP_TOKEN_FILE funktionieren analog. Bei Compose die Dateien secrets/receiver_imap und secrets/receiver_token für die Container-UID lesbar und vor anderen Benutzern geschützt anlegen. Mit Docker das zusätzliche Compose-Overlay verwenden, bei rootlosem Podman außerdem compose.podman.yaml. In Arcane müssen Secret-Pfade explizit in den Container eingebunden werden.

```sh
docker compose -f compose.yaml -f compose.secrets.yaml up -d
```

## Backup und Restore

Offline arbeiten. Dienst anhalten, Zeitsteuerung pausieren und während der Sicherung keine Schlüssel wechseln. Das Archiv enthält die Zustandsdatenbank und das Zertifikatsverzeichnis einschließlich privater Schlüssel. Nachrichten sind optional. Bei wartenden Übergaben ist --with-messages erforderlich. Ohne Nachrichten fehlen nach einem Restore auch lokal archivierte Inhalte. Die .env und Secret-Dateien separat sichern. Für das Passwort einen eigenen langen Zufallswert verwenden, außerhalb des Servers verwahren und nur als Datei einbinden.

Beispiel mit Bash im Projektordner und der Stoppreihenfolge für Quadlet. Den Platzhalter für die Passwortdatei vorab durch eine private Datei mit mindestens 16 Zeichen ersetzen.

```bash
systemctl --user stop simple-mail-receiver
umask 077
mkdir -p backup
mkdir restore-data
opts=(--rm --network none --userns=keep-id:uid=1000,gid=1000
  --read-only --tmpfs /run/secrets:rw,mode=0755 --cap-drop=ALL
  -v "$PWD/secrets/backup_password:/run/secrets/backup:ro"
  -e BACKUP_PASSWORD_FILE=/run/secrets/backup
  -e BACKUP_PATH=/backup/receiver.tar.age)
image=localhost/simple-mail-receiver:latest
podman run "${opts[@]}" -v "$PWD/data:/data:ro" -v "$PWD/backup:/backup" "$image" backup --with-messages
podman run "${opts[@]}" -v "$PWD/restore-data:/data" -v "$PWD/backup:/backup:ro" "$image" restore
```

Ein vorhandenes Archiv wird nicht überschrieben. Für jede weitere Sicherung BACKUP_PATH ändern. Die age-Verschlüsselung umfasst das gesamte Archiv. Die Wiederherstellung verlangt ein leeres Ziel und prüft Archiv und Datenbank vor der Übernahme. Bei einer Störung den ursprünglichen Datenordner behalten. Erst nach Prüfung des neuen Ordners die Einbindung umstellen und mit unveränderter Postfach- und Zielkonfiguration starten. Beim reinen Probelauf den bisherigen Dienst wieder starten.

Der Marker .initialized schützt bei fehlender oder leerer state.db vor einem unbemerkten Neustart als neue Instanz. Ein komplett verlorenes Volume ist von einer Erstinstallation nicht unterscheidbar. Nach Restore können seit der Sicherung verarbeitete Nachrichten erneut angeboten werden. Vor dem Neustart die nachgelagerten Systeme abgleichen, insbesondere vor Webhook-Zustellung und Löschungen.
