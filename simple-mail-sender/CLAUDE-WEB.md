# Mailversand mit Claude Web auf einem Linux-vServer

Für zwei Container ohne Host-Port am Sender siehe [Podman Compose mit Caddy](CADDY.md). Die folgende Variante nutzt Caddy auf dem Host.

Für eine Person und kleine Nachrichten empfehle ich **1 vCPU, 1 GiB RAM und 10 GiB SSD** einschließlich schlankem Linux und Caddy. Bei Anhängen oder weiteren Diensten mit 2 GiB RAM starten. Lokal gemessen wurden rund 11 MB RAM im Leerlauf und 32 MB Imagegröße. Das ist keine Lastmessung. Das Quadlet begrenzt den Sender auf 512 MiB, eine CPU und 64 Tasks. Claude läuft bei Anthropic.

## 1. Sender installieren

Vorausgesetzt sind ein Linux-Host mit rootlosem Podman und Quadlet, systemd, OpenSSL, curl und Caddy als Hostdienst. Eine eigene Subdomain auf den Server richten. TCP 80 und 443 für Caddy freigeben, Port 8002 nur lokal belassen. Ausgehendes SMTP über 465/TLS oder 587/STARTTLS beim Hoster prüfen.

Das öffentliche GHCR-Image lässt sich ohne Git und ohne Anmeldung installieren. Als normaler Benutzer in Bash ausführen. Für `owner` den GitHub-Namen vor `/simple-docker-projects` in Kleinbuchstaben eingeben. Alle Schritte in derselben Shell ausführen.

```bash
umask 077
read -rp 'GitHub-Owner: ' owner
image="ghcr.io/$owner/simple-mail-sender:latest"
podman pull "$image"
mkdir -p ~/.config/simple-mail-sender
cd ~/.config/simple-mail-sender
curl -fsSLo .env.example \
  "https://raw.githubusercontent.com/$owner/simple-docker-projects/main/simple-mail-sender/.env.example" &&
  cp -n .env.example .env && nano .env
```

Die vorhandenen Zeilen in `.env` ersetzen. Die Beispieladressen und den Server anpassen. Für den ersten Test nur eine eigene Zieladresse erlauben.

```dotenv
SMTP_HOST=smtp.example.org
SMTP_PORT=465
SMTP_SECURITY=ssl
SMTP_USER=agent@example.org
MAIL_FROM=agent@example.org
ALLOWED_TO=test@example.org
MAX_MAILS_PER_HOUR=10
MCP_PORT=8002
SMTP_PASSWORD=
SMTP_PASSWORD_FILE=/run/secrets/sender_password
MCP_AUTH_TOKEN=
MCP_AUTH_TOKEN_FILE=/run/secrets/sender_token
```

Ein eigenes Token mit `openssl rand -hex 32` erzeugen und im Passwortmanager speichern. Für die Ersteinrichtung beide Werte verdeckt eingeben.

```bash
read -rsp 'SMTP-Passwort: ' pw; echo
printf %s "$pw" | podman secret create sender_password -
unset pw
read -rsp 'MCP-Token: ' token; echo
printf %s "$token" | podman secret create sender_token -
unset token
```

Für die Erstinstallation das Quadlet direkt anlegen. Port 8002 muss mit `MCP_PORT` übereinstimmen. Eine vorhandene Unit gleichen Namens vorab prüfen.

```bash
units="${XDG_CONFIG_HOME:-$HOME/.config}/containers/systemd"
mkdir -p "$units"
cat > "$units/simple-mail-sender.container" <<EOF
[Unit]
Description=SMTP-MCP-Server

[Container]
Secret=sender_token,uid=65532,gid=65532,mode=0400
Secret=sender_password,uid=65532,gid=65532,mode=0400
Image=${image:?}
Pull=never
ContainerName=simple-mail-sender
EnvironmentFile=$PWD/.env
PublishPort=127.0.0.1:8002:8002
ReadOnly=true
Tmpfs=/run/secrets:rw,mode=0755
DropCapability=all
NoNewPrivileges=true

[Service]
MemoryMax=512M
CPUQuota=100%
TasksMax=64
Restart=on-failure
RestartSec=5

[Install]
WantedBy=default.target
EOF
systemctl --user daemon-reload
systemctl --user start simple-mail-sender
curl --retry 5 --retry-connrefused -fsS http://127.0.0.1:8002/skill.md >/dev/null
```

Für Betrieb nach der Abmeldung und beim Booten einmal `sudo loginctl enable-linger "$USER"` ausführen. Für Updates erneut `podman pull "$image"` ausführen und nach Abschluss laufender Sendungen mit `systemctl --user restart simple-mail-sender` neu starten. In einer neuen Shell zuerst `image` wie oben setzen. Für S/MIME muss zusätzlich das Datenverzeichnis eingebunden werden. Details unter [S/MIME](SMIME.md).

## 2. Nur den MCP-Pfad veröffentlichen

Bei Caddy auf dem Host gilt der folgende Block mit localhost. Die separate Caddyfile.example ist für Container vorgesehen.

In `/etc/caddy/Caddyfile` diesen Block mit eigener Domain ergänzen. Bestehende Sites erhalten. Caddy reicht den Authorization-Header durch. Keine Zugangsdaten in URL oder Caddyfile schreiben.

```caddyfile
mail.example.org {
    handle /mcp {
        request_body {
            max_size 32MiB
        }
        reverse_proxy 127.0.0.1:8002
    }
    handle {
        respond 404
    }
}
```

```bash
sudo caddy validate --config /etc/caddy/Caddyfile && sudo systemctl reload caddy
curl -sS -o /dev/null -w '%{http_code}\n' https://mail.example.org/mcp
```

Ohne Token muss der Test **401** liefern. Bei einem anderen Ergebnis erst die Konfiguration prüfen. Das Stundenlimit zählt Versandversuche pro Prozess. Für öffentliche Zugriffe zusätzlich Anfragen am vorgeschalteten Gateway begrenzen. Der Beispielblock begrenzt nur die Größe.

### Alternative mit Traefik und Compose

Wer bereits Traefik mit Docker-Provider nutzt, kann statt der Host-Variante die [Compose-Datei](compose.yaml) oder [Arcane](arcane/compose.yaml) verwenden. Unter Podman muss Traefik den kompatiblen Podman-Dienst erreichen. Der Sender braucht keinen Socket.

Beide markierten Blöcke in der gewählten Datei aktivieren. Domain, externes Netzwerk `proxy` (auch im Label), HTTPS-Entrypoint `websecure` und Zertifikatsresolver `letsencrypt` an die bestehende Installation anpassen. Traefik muss im selben externen Netzwerk sein. Den Sender neu erstellen und den HTTPS-Test oben wiederholen. Die Labels begrenzen Anfragen auf 32 MiB. Das MCP-Token bleibt beim Sender.

## 3. Claude Web verbinden

Unter **Customize → Connectors → Add → Custom → Web** die URL `https://mail.example.org/mcp` eintragen. Als Anmeldemethode **API key** wählen. Nur das MCP-Token einfügen und unter **Send as** die Option **Authorization: Bearer** auswählen. Claude ergänzt das Präfix. Das SMTP-Passwort bleibt auf dem Server. Je nach Organisation muss ein Administrator den Connector freigeben.

Zunächst nur die Werkzeugliste prüfen. Es soll genau `send_message` erscheinen. Für den ersten Versand eine Nachricht an die eigene freigegebene Adresse anfordern und den Aufruf einzeln bestätigen. Wer das Token verwenden kann, kann an alle erlaubten Adressen senden.

Details bei [Anthropic zur Einrichtung](https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp) und [Caddy zur Größenbegrenzung](https://caddyserver.com/docs/caddyfile/directives/request_body).
