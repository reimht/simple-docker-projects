# AGENTS.md – SMTP-MCP-Server

## Verbindliche Planungsgrundlagen

Lies vor der Planung und Implementierung beide Dateien im Verzeichnis `Anforderungen/` vollständig:

- `Anforderungen/SMTP-MCP-Anforderungen.md` – fachliche und technische Anforderungen, Sicherheitsregeln und Abnahmekriterien.
- `Anforderungen/skill.md` – Vorgaben zur Integration für Coding-Agenten ohne native MCP-Unterstützung.

Berücksichtige beide Dateien bei der Planung, Implementierung, Dokumentation und den Abnahmetests.

Der [Implementierungsplan](Implementierung/Implementierungsplan.md) beschreibt die Umsetzung in Go, die vorgesehenen Arbeitsschritte und die Abnahmetests. Berücksichtige ihn bei der Implementierung. Die verbindlichen Anforderungen haben Vorrang.

## Projektauftrag

Implementiere einen schlanken, selbst gehosteten SMTP-MCP-Server gemäß `Anforderungen/SMTP-MCP-Anforderungen.md`. Die dort beschriebenen Funktionen, Sicherheitsregeln und Abnahmekriterien sind verbindlich. `Anforderungen/skill.md` beschreibt die Integration für Coding-Agenten ohne native MCP-Unterstützung.

- Genau ein MCP-Tool: `send_message`.
- Standardkonforme MCP-Schnittstelle; keine zusätzliche REST-Versand-API.
- Halte Abhängigkeiten, Image-Größe und Toolbeschreibung möglichst klein.
- Wähle eine geeignete, gepflegte Implementierung und dokumentiere die Entscheidung kurz. Keine unnötigen Zusatzfunktionen.

## Vorgehen

Prüfe zuerst den vorhandenen Projektstand und die Anforderungen. Implementiere die notwendigen Dateien, führe die Tests selbst aus und behebe gefundene Fehler. Der Auftrag ist nicht bereits mit der Erstellung des Quellcodes abgeschlossen.

## Docker

- Lege sämtliche zum Bau des Docker-Images benötigten Dateien im Unterverzeichnis `image/` ab, insbesondere `image/Dockerfile`, die Anwendungsquellen, Abhängigkeitsdateien und gegebenenfalls benötigte Build-Skripte.
- Lege `compose.yaml` im Projektverzeichnis ab. Verwende für den Image-Build ausschließlich `./image` als Build-Kontext und `Dockerfile` als Dockerfile:

  ```yaml
  build:
    context: ./image
    dockerfile: Dockerfile
  ```

- Die Planungsdateien unter `Anforderungen/`, die ENV-Dateien und die README verbleiben außerhalb des Build-Kontexts.
- Verwende ein schlankes, gepflegtes Basisimage und führe den Anwendungsprozess ohne Root-Rechte aus.
- Konfiguriere den Dienst vollständig über Umgebungsvariablen.
- Erstelle eine `image/.dockerignore`, die insbesondere alle geheimen ENV-Dateien, Git-Daten und nicht benötigten lokalen Dateien vom Build-Kontext ausschließt.
- Baue das Docker-Image tatsächlich lokal (z. B. `docker compose build`).
- Starte anschließend den gebauten Container mit der Testkonfiguration und prüfe seine Funktionsfähigkeit. Teste nicht nur den Quellcode außerhalb des Containers.

## ENV-Dateien und Git

Erstelle folgende Dateien im Projektverzeichnis:

| Datei | Inhalt | Git |
|---|---|---|
| `.env.example` | Vollständige Konfigurationsvorlage mit kommentierten Parametern, sinnvollen Standardwerten und Platzhaltern für Geheimnisse. | Einchecken |
| `.env.test` | Vollständig ausgefüllte, direkt verwendbare Testkonfiguration mit ausschließlich fiktiven Zugangsdaten, einem lokalen SMTP-Testserver und Testempfängern. | Einchecken, solange ausschließlich unkritische Testwerte enthalten sind |
| `.env` | Lokale Konfiguration für den späteren produktiven Betrieb mit realen Werten. Aus der Vorlage erstellen bzw. vom Betreiber befüllen lassen. | Niemals einchecken |

- Erfinde keine echten Zugangsdaten. Falls reale Werte fehlen, belasse sichere Platzhalter in der lokalen Produktivkonfiguration.
- Ergänze die `.gitignore` so, dass private ENV-Dateien standardmäßig ausgeschlossen sind. Beispiel:

  ```gitignore
  .env
  .env.*
  !.env.example
  !.env.test
  ```

- `.env.test` darf ausschließlich künstliche, öffentlich unkritische Testdaten enthalten. Sobald reale Zugangsdaten benötigt werden, gehören sie in eine ignorierte lokale Datei, nicht in `.env.test`.
- Prüfe mit `git check-ignore`, dass `.env` und private ENV-Varianten ignoriert werden und die beiden öffentlichen Vorlagen nicht.
- Stelle sicher, dass keine realen Geheimnisse bereits von Git verfolgt werden. Bei einem Fund nicht eigenständig die Git-Historie umschreiben; melde ihn dem Betreiber.
- Keine SMTP-Passwörter oder Zugriffstokens in Quellcode, Dockerfile, Image-Layern, Build-Argumenten, Git oder Logs.
- ENV-Dateien zur Laufzeit an den Container übergeben, nicht in das Image kopieren.
- Dokumentiere die konkreten Startbefehle für Test- und Produktivbetrieb. Beispiel: `docker compose --env-file .env.test --profile test up -d --build` (an die tatsächliche Compose-Konfiguration anpassen).

## Testumgebung

Verwende einen lokalen SMTP-Testdienst oder einen gleichwertigen isolierten SMTP-Testserver, vorzugsweise als eigener Testcontainer. Keine Testnachrichten über einen realen SMTP-Anbieter oder an reale externe Empfänger senden.

- Die Testumgebung muss mit `.env.test` startbar und reproduzierbar sein.
- Teste STARTTLS bzw. TLS und Zertifikatsprüfung mit einer geeigneten Test-CA und einem passenden Hostnamen. Keine Sicherheitsprüfung im produktiven Code für die Tests deaktivieren.
- Falls der SMTP-Testdienst eine Nachrichtenabfrage ermöglicht, prüfe die tatsächlich empfangenen E-Mails und Anhänge.
- Erstelle automatisierte Unit- und Integrations-/End-to-End-Tests, die ohne echte Zugangsdaten laufen.

## Verbindliche Abnahmetests

1. Docker-Image erfolgreich bauen, Container starten und MCP-Endpunkt erreichen.
2. MCP-Verbindungsablauf und `tools/list` prüfen: genau ein Tool `send_message`, vollständiges Eingabeschema.
3. `tools/call` über einen kompatiblen MCP-Client oder direkte HTTP-/JSON-RPC-Aufrufe testen. Zusätzlich die in `Anforderungen/skill.md` dokumentierten Protokollaufrufe ohne MCP-SDK überprüfen.
4. Klartext, HTML, mehrere Empfänger, CC/BCC und mehrere Anhänge versenden; Dateiinhalt und MIME-Typ prüfen.
5. Einzeladressen und Domain-Wildcards testen, einschließlich ähnlicher Domains, nicht erlaubter Subdomains sowie gemischter erlaubter und unerlaubter Empfänger.
6. Fehlende oder falsche Authentifizierung, leere Allowlist, ungültiges Base64 und ungültige Adressen abweisen.
7. Empfänger-, Versand-, Anhangs- und Größenlimits sowie TLS-/SMTP-Fehler testen.
8. Bei SMTP-Teilannahme oder unklarem Status keine automatische Wiederholung; verständliche MCP-Fehler und getrennte Docker-Logs prüfen.
9. Keine Zugangsdaten oder Nachrichteninhalte in Logs und Fehlerrückgaben. Prüfen, dass private ENV-Dateien nicht in Git und nicht im Image landen.

## Abschluss und Dokumentation

- Führe die Tests tatsächlich aus und behebe Fehler. Wiederhole Build und Tests nach relevanten Änderungen.
- Erstelle bzw. aktualisiere die README mit Build-, Test- und Startbefehlen, ENV-Konfiguration, MCP-Endpunkt und Skill-Nutzung.
- Beende nur die für diese Arbeiten gestarteten Testcontainer, soweit sie nicht für weitere Prüfung benötigt werden.
- Berichte am Ende kurz: umgesetzte Dateien, Docker-Build-Ergebnis, getestete Funktionen, Anzahl der erfolgreichen bzw. fehlgeschlagenen Tests und offene Punkte.
- Falls Docker oder eine andere Voraussetzung in der Arbeitsumgebung nicht verfügbar ist, sage ausdrücklich, welche Prüfungen nicht ausgeführt werden konnten. Behaupte keine erfolgreichen Builds oder Tests ohne tatsächlichen Nachweis.
- Echte Testmails über einen produktiven SMTP-Server erst nach ausdrücklicher Freigabe und mit dafür vorgesehenen Empfängern.
