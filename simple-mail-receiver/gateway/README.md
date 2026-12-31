# Optionaler Zugang von außen

Der interne Betrieb benötigt diesen Stack nicht. Die eigenständige Compose-Datei betreibt denselben Receiver im MCP-Modus hinter Caddy und [mcp-auth-proxy 2.10.0](https://github.com/babs/mcp-auth-proxy/tree/v2.10.0). Redis speichert verbrauchte Codes und Sitzungszustände gegen Wiederverwendung. Der OAuth-Proxy ist ein Drittanbieterprojekt. Die [Konfiguration der verwendeten Version](https://github.com/babs/mcp-auth-proxy/blob/v2.10.0/docs/configuration.md) und Sicherheitsupdates vor Freigabe prüfen. Die Anmeldung erfolgt über einen eigenen OIDC-Anbieter.

## Vorbereitung

1. Im Projekt die lokale .env mit den IMAP-Zugangsdaten vorbereiten. Im Unterordner gateway die .env.example privat als .env speichern und mit Modus 0600 schützen. Der Gateway-Stack erwartet die IMAP-Zugangsdaten in der Receiver-Konfiguration. Für Dateisecrets die passenden Mounts ergänzen. Das Datenverzeichnis darf nur von einer Instanz verwendet werden. Vor dem Wechsel sichern und den bisherigen Receiver stoppen.
2. MCP_DOMAIN als reinen DNS-Namen eintragen. Im Identitätsdienst einen eigenen vertraulichen Client anlegen, dessen Callback unter https://DEINE-DOMAIN/callback erreichbar ist. Issuer einschließlich etwaigem abschließenden Schrägstrich, Client-ID und Secret übernehmen. Beim Anbieter Mehrfaktorauthentifizierung und Zugang nur für die vorgesehenen Benutzer aktivieren.
3. ALLOWED_GROUPS auf die dedizierte Gruppe im groups-Claim setzen. REDIRECT_URIS_ALLOWLIST enthält die vom jeweiligen MCP-Client bestätigten Rücksprungadressen, durch Komma getrennt. Das sind andere URLs als der OIDC-Callback. Keine Platzhalter oder Wildcards freigeben. PKCE und die Schutzvorgaben des Proxys aktiviert lassen. Clients, die diesen Ablauf nicht beherrschen, bleiben ausgeschlossen.
4. RECEIVER_TOKEN mit openssl rand -hex 32 und TOKEN_SIGNING_SECRET getrennt mit openssl rand -base64 48 erzeugen. Das erste Geheimnis wird ausschließlich zwischen Proxy und Receiver verwendet. Der Proxy übergibt keine Client-Tokens an den Receiver. Alle autorisierten Nutzer erhalten die Rechte dieses einen Postfachs einschließlich ack. Für verschiedene Agenten getrennte Instanzen verwenden.
5. Aus gateway mit dem zusätzlichen Podman-Overlay prüfen. Die Ausgabe von config ohne -q kann Geheimnisse enthalten.

```sh
podman compose -f compose.yaml -f compose.podman.yaml config -q
```

Unter Docker nur compose.yaml verwenden. Die Vorlage bindet zunächst ausschließlich 127.0.0.1:8443. Der öffentliche Hostname muss später über HTTPS auf Port 443 erreichbar sein. Bei rootlosem Podman einen vorgeschalteten TCP-Portforward von 443 auf 8443 einrichten. Für TLS-ALPN-01 muss die Verbindung Caddy unverändert erreichen. Alternativ einen vorhandenen TLS-Eingang passend konfigurieren. Die Zertifikatsausstellung erfordert eine funktionierende Domain und Erreichbarkeit. Erst nach Freigabe starten.

```sh
podman compose -f compose.yaml -f compose.podman.yaml up -d
```

## Abnahme vor Freigabe

- Nur Caddy erhält einen Host-Port. Receiver, Redis und OAuth-Proxy bleiben intern. Das Backend braucht ausgehende IMAPS-Verbindungen. Auf dem Host keine weiteren Container in die privaten Netze aufnehmen.
- Fehlende, ungültige und abgelaufene Tokens müssen abgewiesen werden. Auch einen Benutzer außerhalb der freigegebenen Gruppe testen. Mit berechtigtem Testbenutzer initialize, tools/list und status prüfen. Die öffentliche REST-Verwaltung muss unerreichbar bleiben.
- Die interne Anfragenbegrenzung des Receivers und die externen Proxy-Limits wirken unabhängig. Ohne explizit vertrauenswürdige Proxy-CIDRs kann der OAuth-Proxy alle Nutzer unter der gemeinsamen Caddy-IP zählen. Nur eine fest zugewiesene Caddy-Adresse als vertrauenswürdig konfigurieren, falls das später pro Client unterschieden werden muss.
- Das Weitergeben von Nachrichten und Anhängen an externe KI-Dienste separat freigeben. Für die Abnahme ausschließlich ein Testkonto verwenden.
