# Mailversand mit Claude Web auf einem Linux-vServer

Für eine Person und kleine Nachrichten empfehle ich **1 vCPU, 1 GiB RAM und 10 GiB SSD** einschließlich schlankem Linux und Caddy. Bei Anhängen oder weiteren Diensten mit 2 GiB RAM starten. Lokal gemessen wurden rund 11 MB RAM im Leerlauf und 32 MB Imagegröße. Das ist keine Lastmessung. Das Quadlet begrenzt den Sender auf 512 MiB, eine CPU und 64 Tasks. Claude läuft bei Anthropic.

## 1. Sender installieren

Vorausgesetzt sind ein Linux-Host mit rootlosem Podman und Quadlet, systemd, Python 3, OpenSSL, Git, curl und Caddy als Hostdienst. Eine eigene Subdomain auf den Server richten. TCP 80 und 443 für Caddy freigeben, Port 8002 nur lokal belassen. Ausgehendes SMTP über 465/TLS oder 587/STARTTLS beim Hoster prüfen.

Im GitHub-Repository die HTTPS-URL unter **Code** kopieren. Als normaler Benutzer in Bash ausführen.

```bash
umask 077
read -rp 'Git-URL: ' repo
git clone --depth 1 --sparse "$repo" mail-stack
cd mail-stack
git sparse-checkout set simple-mail-sender
cd simple-mail-sender
owner=$(printf '%s' "$repo" | cut -d/ -f4 | tr '[:upper:]' '[:lower:]')
podman pull "ghcr.io/$owner/simple-mail-sender:latest"
podman tag "ghcr.io/$owner/simple-mail-sender:latest" localhost/simple-mail-sender:latest
cp .env.example .env
nano .env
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
python3 ../quadlet.py simple-mail-sender
systemctl --user daemon-reload
systemctl --user start simple-mail-sender
curl -fsS http://127.0.0.1:8002/skill.md >/dev/null
```

Für Betrieb nach der Abmeldung und beim Booten einmal `sudo loginctl enable-linger "$USER"` ausführen. Für optionale Signatur und Verschlüsselung siehe [S/MIME](SMIME.md).

## 2. Nur den MCP-Pfad veröffentlichen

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
curl -sS -o /dev/null -w '%{http_code}\\n' https://mail.example.org/mcp
```

Ohne Token muss der Test **401** liefern. Bei einem anderen Ergebnis erst die Konfiguration prüfen. Das Stundenlimit zählt Versandversuche pro Prozess. Für öffentliche Zugriffe zusätzlich Anfragen am vorgeschalteten Gateway begrenzen. Der Beispielblock begrenzt nur die Größe.

## 3. Claude Web verbinden

Unter **Customize → Connectors → Add → Custom → Web** die URL `https://mail.example.org/mcp` eintragen. Als Anmeldemethode **API key** wählen. Nur das MCP-Token einfügen und unter **Send as** die Option **Authorization: Bearer** auswählen. Claude ergänzt das Präfix. Das SMTP-Passwort bleibt auf dem Server. Je nach Organisation muss ein Administrator den Connector freigeben.

Zunächst nur die Werkzeugliste prüfen. Es soll genau `send_message` erscheinen. Für den ersten Versand eine Nachricht an die eigene freigegebene Adresse anfordern und den Aufruf einzeln bestätigen. Wer das Token verwenden kann, kann an alle erlaubten Adressen senden.

Details bei [Anthropic zur Einrichtung](https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp) und [Caddy zur Größenbegrenzung](https://caddyserver.com/docs/caddyfile/directives/request_body).
