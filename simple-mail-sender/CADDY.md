# Caddy und Mail-Sender mit rootlosem Podman Compose

Beide Anwendungen laufen unter demselben Linux-Benutzer in getrennten Compose-Projekten. Nur Caddy veröffentlicht TCP 80 und 443. Über das externe Netzwerk `proxy` erreicht er den Sender unter `simple-mail-sender:8002`. Nur vertrauenswürdige Container an dieses Netzwerk anschließen.

## Dateien ohne Git installieren

Für die Erstinstallation in leeren, beschreibbaren Verzeichnissen unter `/opt/docker/apps`. Vorher DNS, Firewall und freie Ports prüfen. Bei `sysctl net.ipv4.ip_unprivileged_port_start` über 80 braucht rootless Podman eine vom Administrator eingerichtete Portweiterleitung oder die [Host-Variante](CLAUDE-WEB.md). Keine globalen Einstellungen ungeprüft ändern.

In Bash den Namen vor `/simple-docker-projects` in Kleinbuchstaben eingeben.

```bash
umask 077
read -rp 'GitHub-Owner: ' owner
base="https://raw.githubusercontent.com/$owner/simple-docker-projects/main/simple-mail-sender"
cd /opt/docker/apps/caddy
mkdir -p data config
curl -fsSLo compose.yaml "$base/compose.caddy.example.yaml"
curl -fsSLo Caddyfile "$base/Caddyfile.example"
nano Caddyfile
cd /opt/docker/apps/simple-mail-sender
curl -fsSLo compose.yaml "$base/compose.sender.example.yaml"
printf 'GHCR_OWNER=%s\\n' "$owner" > .env
nano .env
```

In der [Caddyfile](Caddyfile.example) die Domain ersetzen. Das Ziel `reverse_proxy simple-mail-sender:8002` beibehalten. Nur der genaue Pfad `/mcp` wird weitergeleitet. Das Beispiel begrenzt die Anfragegröße auf 32 MiB. Für öffentliche Zugriffe zusätzlich die Anfragerate am Gateway begrenzen. Caddy speichert Zertifikate und Schlüssel unter `data/`. Beide Caddy-Verzeichnisse geschützt sichern.

Die Sender-Datei `.env` um folgende Werte ergänzen und Adressen anpassen. Für STARTTLS auf Port 587 auch `SMTP_SECURITY=starttls` setzen.

```dotenv
SMTP_HOST=smtp.example.org
SMTP_PORT=465
SMTP_SECURITY=ssl
SMTP_USER=agent@example.org
MAIL_FROM=agent@example.org
ALLOWED_TO=test@example.org
MAX_MAILS_PER_HOUR=10
```

## Externe Secrets und Start

Ein zufälliges MCP-Token mit 32 Byte im Passwortmanager erzeugen und dort aufbewahren. Beide Secrets einmalig unter demselben Podman-Benutzer erstellen. Keine Direktwerte in die Umgebung schreiben. Das [Sender-Beispiel](compose.sender.example.yaml) bindet beide Dateien unter `/run/secrets/` mit UID/GID **65532:65532** und Modus **0400** ein. Externe Secrets überstehen ein Compose-Down.

```bash
read -rsp 'SMTP-Passwort: ' pw; echo
printf %s "$pw" | podman secret create sender_password -
unset pw
read -rsp 'MCP-Token: ' token; echo
printf %s "$token" | podman secret create sender_token -
unset token
podman network exists proxy || podman network create proxy
cd /opt/docker/apps/simple-mail-sender
podman-compose --podman-run-args=--pids-limit=64 up -d
podman inspect --format '{{.HostConfig.Memory}} {{.HostConfig.CpuQuota}} {{.HostConfig.PidsLimit}} {{.HostConfig.PortBindings}}' "$(podman-compose ps -q)"
cd /opt/docker/apps/caddy
podman-compose up -d
curl -sS -o /dev/null -w '%{http_code}\\n' https://mail.example.org/mcp
```

Beim Test die eigene Domain verwenden. Nach Zertifikatsausstellung muss ohne Token **401** erscheinen, für `/skill.md` **404**. Anschließend [Claude Web verbinden](CLAUDE-WEB.md#3-claude-web-verbinden).

Der Sender erhält 512 MiB RAM, eine CPU und 64 Tasks. Lokal mit Podman 5.4.2 und podman-compose 1.3.0 ergab die Prüfung `536870912 100000 64 map[]` bei 100000 µs CPU-Periode. Diese Compose-Version ignorierte das YAML-Feld `pids_limit` allein. Das zusätzliche Startargument auch bei Neuerstellung verwenden. Die leere Portzuordnung bestätigt, dass der Sender keinen Host-Port hat. Nach einem Neustart beide Dienste prüfen. Für rootlosen Autostart Benutzer-Linger und den systemd-Benutzerdienst podman-restart.service auf dem Host prüfen.

## Optionales S/MIME

Im Senderordner `mkdir -p data/certificates/trusted` ausführen. In der Sender-Compose-Datei die kommentierten Zeilen für userns_mode und volumes samt Mount aktivieren. Für die Erstausstellung `rw`, danach `ro` verwenden. Die [.env-Einstellungen](SMIME.md#automatische-erstausstellung-und-mehrere-geräte) übernehmen und den Sender mit dem oben genannten Prozesslimit und `up -d --force-recreate` neu erstellen. Die externen Secrets bleiben bestehen.

Caddy sperrt standardmäßig auch den Zertifikatsexport. Falls extern benötigt, vor dem allgemeinen 404-Block ergänzen und Caddy neu laden. Das Sender-Token berechtigt auch zum Versand. Für Dritte CERTIFICATE_REQUIRE_AUTH=false setzen oder nur die exportierte Datei weitergeben.

```caddyfile
handle /certificate.cer {
    reverse_proxy simple-mail-sender:8002
}
```
