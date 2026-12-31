# Empfang in Arcane

1. Nach der ersten Veröffentlichung ein Git-Projekt mit `simple-mail-receiver/arcane/compose.yaml` anlegen. Für reproduzierbare Updates IMAGE_TAG auf das getestete sha-Tag setzen.
2. Auf dem Host ein privates Verzeichnis anlegen. RECEIVER_DATA enthält den absoluten Pfad. Container-UID 1000 benötigt Schreibrechte. Bei rootlosem Podman das UID-Mapping beachten.
3. [Vorlage](.env.example) als private .env des Projekts hinterlegen. GHCR_OWNER in Kleinbuchstaben, IMAP_HOST, IMAP_USER und IMAP_PASSWORD ausfüllen. Für API_TOKEN einen eigenen Wert mit `openssl rand -hex 32` erzeugen. Keine Zugangsdaten ins Git-Repository schreiben.
4. Zum Test eine konkrete Adresse als ALLOWED_FROM eintragen, FETCH_FROM_DATE begrenzen, beide Löschmodi auf never lassen und OUTPUT_MODE=http wählen. Automatik zunächst deaktiviert lassen.
5. Starten und auf dem Host `curl -fsS http://127.0.0.1:8003/health` prüfen. Über /skill.md den Client einrichten. Zertifikat im Container erzeugen, Testmail senden, /fetch auslösen, /errors und /messages prüfen. Erst nach erfolgreichem Test IDLE und Intervall aktivieren.

Für weitere Postfächer getrennte Projekte mit eigenen Datenpfaden, Tokens und Ports anlegen. Der Host-Port ist nur über Loopback erreichbar. Bei Zugriff aus anderen Containern ein gemeinsames privates Netzwerk mit eindeutigem Dienstnamen oder einen abgesicherten HTTPS-Proxy verwenden. [Betriebsanleitung](../README.md)

## Betrieb

Die Compose-Datei begrenzt den Dienst auf 512 MiB, eine CPU und 64 Tasks. Der Healthcheck überwacht die Erreichbarkeit. Für Fehler, Zertifikatsablauf und Speicherschutz zusätzlich das authentifizierte /status überwachen. Die Variablen stehen in .env.example. Bei Verwendung von Secret-Dateien die entsprechenden Pfade im Container schreibgeschützt bereitstellen und den direkten Wert leer lassen. [Status, Sicherung und Wiederherstellung](../BETRIEB.md)
