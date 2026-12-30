# Schulrechts-MCP in Arcane

[Gemeinsame Einrichtung und Anmeldung](../../ARCANE.md) · [Compose](compose.yaml) · [Variablen](.env.example)

Für das Projekt `simple-nds-recht-mcp` den Pfad `simple-nds-recht-mcp/arcane/compose.yaml` verwenden. Die Vorlage enthält alle 21 Vorschriften einschließlich Dokument-IDs und die beiden Klassenlisten.

## 1. Daten auf dem Zielhost

Zwei getrennte Verzeichnisse auf dem tatsächlichen Container-Host vorbereiten. Das Beispiel gilt für Docker ohne Benutzerzuordnung und einen Containerbenutzer mit UID und GID 1000. Bei anderen IDs die Verzeichnisse und die Variablen entsprechend anpassen.

```sh
sudo install -d -m 0700 -o 1000 -g 1000 /srv/simple-nds-recht-mcp/archiv
sudo install -d -m 0700 -o 1000 -g 1000 /srv/simple-nds-recht-mcp/lesefassungen
```

| Variable | Verwendung |
|---|---|
| `NI_RECHT_DATEN` | Absoluter Hostpfad für das Archiv, im Container unter `/daten/recht` |
| `NI_RECHT_HTML` | Absoluter Hostpfad für Lesefassungen und Anlagen, im Container unter `/daten/lesefassungen` |
| `NI_RECHT_UID`, `NI_RECHT_GID` | Numerische IDs mit Schreibrechten auf beide Ordner |
| `MCP_PORT` | Hostport, standardmäßig 8000. Der Container lauscht intern auf 8000 |
| `TOKEN` | Eigenes zufälliges Token mit mindestens 24 Zeichen |
| `NI_RECHT_BASIS_URL` | HTTPS-Basisadresse der Quelle ohne abschließenden Schrägstrich |
| `NI_RECHT_PDF_HOST` | Für PDF-Anlagen den erlaubten Hostnamen ohne Schema und Pfad eintragen |
| `AB_DATUM`, `PAUSE` | Frühester Abfragetag und Abstand zwischen Portalabrufen in Sekunden |

Bei einem vorhandenen Archiv die bisherigen Pfade eintragen. Vor dem Wechsel sichern und den bisherigen Dienst anhalten. Zwei Instanzen dürfen nicht gleichzeitig in denselben Bestand schreiben.

## 2. Start und erster Import

Nach dem Deployment auf dem Host `curl -fsS http://127.0.0.1:8000/gesund` aufrufen. Erwartet wird `ok`. Der Healthcheck bestätigt die Erreichbarkeit, auch wenn das Archiv noch leer ist.

Für den ersten Import in Arcane die Konsole des Containers `ni-recht-mcp` öffnen. Zuerst eine einzelne Vorschrift laden, beispielsweise mit `python aktualisieren.py BbS-VO`. Für den anschließenden Abgleich aller aktivierten Vorschriften `python aktualisieren.py --abgleich` ausführen. Nur einen Import zur Zeit starten. Die Ausgabe auf Lücken prüfen. Nach einem externen Import den Dienst neu starten, damit er den aktuellen Stand einliest.

Die [Projektanleitung](../LIESMICH.md) beschreibt Stichtage, Archiv und HTML-Lesefassungen. Bei Variablenänderungen in Arcane das Projekt neu bereitstellen. Die beiden Datenordner unabhängig vom Git-Repository sichern.
