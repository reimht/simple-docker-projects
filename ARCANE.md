# Drei MCP-Server in Arcane

Ein Git-Repository, drei unabhängig aktualisierbare Arcane-Projekte. Jede Zeile verwendet eine eigene Konfiguration und ein eigenes Bearer-Token.

| Projekt und Anleitung | Compose File Path | Environment Variables | MCP auf dem Host |
|---|---|---|---|
| [Empfang](simple-mail-receiver/arcane/README.md) | `simple-mail-receiver/arcane/compose.yaml` | [Vorlage](simple-mail-receiver/arcane/.env.example) | `http://127.0.0.1:8003/mcp` |
| [Mail-Versand](simple-mail-sender/arcane/README.md) | `simple-mail-sender/arcane/compose.yaml` | [Vorlage](simple-mail-sender/arcane/.env.example) | `http://127.0.0.1:8002/mcp` |
| [Schulrecht](simple-nds-recht-mcp/arcane/README.md) | `simple-nds-recht-mcp/arcane/compose.yaml` | [Vorlage](simple-nds-recht-mcp/arcane/.env.example) | `http://127.0.0.1:8000/mcp` |

## 1. Images bereitstellen

Die Beispiele verwenden GHCR-Images für Linux auf x86-64. Der Host benötigt keine lokale Kopie des Quellcodes. Vor dem ersten Deployment auf dem Standardbranch unter **GitHub → Actions** den jeweiligen Workflow starten und das Ergebnis unter **Packages** prüfen.

- [Mail-Empfang](.github/workflows/simple-mail-receiver.yml) baut und testet bei Änderungen, monatlich und manuell.
- [Build and publish simple-mail-sender](.github/workflows/simple-mail-sender.yml) läuft außerdem bei passenden Änderungen und planmäßig.
- [Build and publish simple-nds-recht-mcp](.github/workflows/simple-nds-recht-mcp.yml) startet bei einem Push auf den Standardbranch mit Änderungen unter `simple-nds-recht-mcp/` oder an der Workflow-Datei. Er läuft außerdem am ersten Tag jedes Monats um 03:51 Uhr UTC und kann zusätzlich manuell über **Run workflow** gestartet werden. Die Tests müssen erfolgreich sein, bevor das Image veröffentlicht wird.

`GHCR_OWNER` ist der GitHub-Konto- oder Organisationsname in Kleinbuchstaben, ohne URL. Private Pakete benötigen in Arcane einen Registry-Zugang für `ghcr.io` mit Leserecht. Registry-Zugangsdaten ausschließlich in der Registry-Verwaltung hinterlegen.

## 2. Drei Pull-Projekte anlegen

1. Das Git-Repository in Arcane eintragen. Im Ziel-Environment **Projects → From Git Repo** wählen. Die [Arcane-Anleitung zu Git Sync](https://getarcane.app/docs/docker/git-sync) beschreibt die Felder.
2. **Pull** und **Project** auswählen. Für jede Tabellenzeile ein neues Projekt mit eigenem Namen anlegen. Branch `main` und den vollständigen relativen Compose-Pfad aus der Tabelle eintragen.
3. Den Inhalt der jeweiligen Vorlage unter **Environment Variables** einfügen. Die Werte anhand der Projektanleitung ersetzen. Für jedes Projekt separat mit `openssl rand -hex 32` ein Token erzeugen. Die fertigen Werte bleiben in Arcane. Keine Geheimnisse in Git, Screenshots oder Support-Ausgaben übernehmen. Zugriff auf Arcane und den Container-Host beschränken.
4. Über **Add Sync** speichern, synchronisieren und bereitstellen. Für den ersten Lauf manuelle Updates wählen. Auf demselben Port darf kein bereits laufendes Quadlet oder anderes Compose-Projekt lauschen.
5. Status und Healthcheck prüfen. Die angegebenen URLs sind nur auf dem Container-Host erreichbar. Für entfernte Clients einen abgesicherten TLS-Proxy oder SSH-Tunnel verwenden. Ein Proxy in einem anderen Container erreicht den Host nicht über sein eigenes `127.0.0.1`.

## 3. Anmeldung testen, ohne Daten zu ändern

In Bash auf dem Host ausführen. Für Schulrecht auf Port 8000 wechseln und das zugehörige Token verwenden. Der Aufruf listet Werkzeuge auf und sendet keine E-Mail.

```bash
port=8002
read -rsp 'MCP-Token: ' token
echo
printf 'Authorization: Bearer %s\n' "$token" |
  curl -fsS --header @- -H 'Content-Type: application/json' \
    -H 'Accept: application/json, text/event-stream' \
    --data '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}' \
    "http://127.0.0.1:$port/mcp"
unset token
```

## 4. Aktualisieren und zurückrollen

Vor Updates die bisherigen Image-Tags und die lokale Konfiguration sichern. Für Schulrecht zusätzlich die Datenordner sichern. Bei `latest` das Image in Arcane erneut abrufen und das Projekt neu bereitstellen. Ein Git-Sync allein ersetzt kein laufendes Image. Für einen reproduzierbaren Stand in **Packages** das konkrete Tag `sha-<Commit>-<Lauf-ID>-<Versuch>` übernehmen und als `IMAGE_TAG` eintragen. Zum Zurückrollen das vorherige Tag einstellen und erneut bereitstellen. Die Kompatibilität der Daten mit der früheren Version prüfen.
