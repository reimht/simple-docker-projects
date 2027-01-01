# Implementierungsplan – SMTP-MCP-Server

Stand: 19.12.2026

## Grundlagen und Ziel

Maßgeblich sind [SMTP-MCP-Anforderungen.md](../Anforderungen/SMTP-MCP-Anforderungen.md), [skill.md](../Anforderungen/skill.md) und [AGENTS.md](../AGENTS.md). Die Anforderungen haben Vorrang. Dieser Plan beschreibt den aktuellen Stand, nachgewiesene Prüfungen und offene Arbeiten.

Der Dienst stellt über `/mcp` genau das Tool `send_message` bereit. SMTP-Zugangsdaten, Absenderadresse, Allowlist und Limits werden serverseitig konfiguriert. `fromName` ist ein optionaler Anzeigename pro Nachricht. Ohne Feld gilt `MAIL_FROM_NAME`. Die Absenderadresse aus `MAIL_FROM` bleibt unverändert. Alle authentifizierten Aufrufer können den Anzeigenamen setzen. Steuerzeichen werden abgewiesen.

## Umsetzung und Projektstruktur

- Go-Prozess mit Standardbibliothek für HTTP, JSON, TLS, SMTP, MIME und Limits. Die aktuelle Implementierung verwendet keine externen Go-Bibliotheken. Die MCP-Kompatibilität ist unabhängig zu überprüfen.
- `image/main.go`, `image/main_test.go`, `image/skill.md`, `image/go.mod`, `image/Dockerfile` und `image/.dockerignore` enthalten Anwendungs- und Build-Dateien.
- `compose.yaml` baut ausschließlich mit `./image` als Kontext. Der MCP-Port wird lokal gebunden. Der Anwendungsprozess läuft als Benutzer 65532.
- `.env.example` und `.env.test` enthalten Vorlagen beziehungsweise fiktive Testwerte. `.env` ist lokale Konfiguration und wird ignoriert.
- `tests/smtp_server.py` stellt einen isolierten SMTP-Testdienst mit Fehlerfällen bereit. `tests/setup-test-tls.sh` erzeugt das Testzertifikat und den privaten Testschlüssel lokal. Beide Ausgabeverzeichnisse sind durch `.gitignore` ausgeschlossen. Der Anwendungscontainer erhält nur das öffentliche Zertifikat.
- `tests/scripts/send_mail.py` ist der Referenzclient ohne MCP-SDK. Er unterstützt `--from-name`, `--describe`, Empfänger, Nachrichteninhalte und mehrere Anhänge. `GET /skill.md` liefert die Anleitung einschließlich des vollständigen Referenzclients als Python-Codeblock für die lokale Einrichtung.
- `tests/client_test.py`, `tests/integration_test.py` und `tests/extended_test.py` prüfen Client und Container. `README.md` beschreibt die Bedienung.

## Nachgewiesener Stand

- [x] Docker-Image lokal gebaut und Testcontainer gestartet. Das Image war bei der früheren Messung rund 15,2 MB groß. Bei einem neuen Build erneut messen.
- [x] MCP-Aufrufe für Initialisierung, `notifications/initialized`, `tools/list` und `tools/call` über direkte HTTP-Anfragen geprüft. Der Referenzclient wurde über HTTPS gegen den Container getestet.
- [x] Genau ein Tool mit Schema veröffentlicht. `fromName` und der Rückfall auf `MAIL_FROM_NAME` wurden anhand empfangener Nachrichten geprüft. Ein Anzeigename mit Steuerzeichen wurde abgewiesen.
- [x] Klartext, HTML, kombinierte Inhalte, To, CC, BCC und mehrere Anhänge anhand empfangener MIME-Nachrichten geprüft. Die Absenderadresse und das Fehlen eines BCC-Headers wurden kontrolliert.
- [x] Allowlist, falsche und fehlende Authentifizierung, leere Allowlist, ungültige Daten und eine Auswahl an Empfänger-, Versand-, Anhangs-, MIME- und HTTP-Größenlimits geprüft.
- [x] STARTTLS und implizites TLS mit Testzertifikat geprüft. Fremde CA, abweichender Hostname und fehlendes STARTTLS wurden abgewiesen.
- [x] SMTP-Anmeldefehler, Ablehnung, Verbindungsfehler, Timeout, Teilannahme und unklarer Status simuliert. Für Teilannahme und unklaren Status wurde je eine SMTP-Verbindung festgestellt.
- [x] Die Tests kontrollierten SMTP-Statuscodes sowie ausgewählte vertrauliche Testwerte in Logs. Die Image-Prüfung fand keine privaten ENV-Dateien oder konfigurierten Geheimniswerte.
- [x] Zuletzt bestanden 21 Python-Testfunktionen nach Umstellung auf lokal erzeugte Testzertifikate. Zuvor bestanden vier Go-Testfunktionen. Der Race Detector wurde dabei nicht ausgeführt.
- [x] Eine ausdrücklich freigegebene produktive Testmail an den vorgesehenen Empfänger wurde vom SMTP-Server angenommen. Daraus folgt keine bestätigte Zustellung im Postfach. Der Test betraf den damaligen Stand vor der Ergänzung von `fromName`.
- [x] Ignore-Regeln mit einem temporären Git-Repository geprüft. `.env`, private ENV-Varianten und lokale TLS-Testdaten sind ausgeschlossen. `.env.example` und `.env.test` sind freigegeben.

## Offene Arbeiten

- [ ] `LOG_LEVEL` auswerten und die vorgesehenen Level testen. Die Variable steht in der Vorlage, wird aktuell aber nicht eingelesen.
- [ ] MCP-Implementierung mit einem verbreiteten nativen MCP-Client oder SDK und der maßgeblichen Spezifikation unabhängig prüfen. Insbesondere Protokollversionen, Versionsaushandlung, JSON-RPC-Validierung, Notifications und Streamable HTTP prüfen. Die bisherigen direkten HTTP- und Referenzclienttests belegen die dabei ausgeführten Aufrufe.
- [ ] Validierung gegen das vollständige Schema prüfen, einschließlich `null`, fehlender und unbekannter Felder sowie ungültiger Typen. Die bestehenden Tests decken ausgewählte Fälle ab.
- [ ] Administratorlogs für alle Verbindungs-, TLS-, Authentifizierungs-, Timeout- und DATA-Fehler auf ausreichende Fehlerklassifizierung und bereinigte SMTP-Statuscodes prüfen. Keine Providerantworten oder Inhalte ausgeben.
- [ ] Einbindung einer betreiberspezifischen CA im Produktivbetrieb über Compose prüfen und dokumentieren. Die bestehende Compose-Datei bindet das lokale öffentliche Testverzeichnis in den Anwendungscontainer ein.
- [ ] Tests für Limitgrenzen und Fehlerrückgaben vervollständigen. SMTP-Envelope-Empfänger einschließlich BCC, HTTP-Anfragen mit und ohne Content-Length und der Race Detector sind dabei gesondert nachzuweisen.
- [ ] In einem verwendbaren Git-Repository prüfen, welche Dateien und Geheimnisse bereits verfolgt werden. Git-Historie und GitHub-Inhalt gesondert prüfen. Ignore-Regeln wirken nicht rückwirkend auf verfolgte Dateien. Bei einem Fund die Historie nicht eigenständig umschreiben.
- [ ] Dokumentation und Konfigurationsvorlagen nach den Änderungen erneut gegen die Implementierung prüfen. Nur bestätigte Kompatibilität und tatsächlich ausgeführte Tests als Ergebnis ausweisen.

## Reproduzierbare Prüfungen

```sh
./tests/setup-test-tls.sh
docker compose --env-file .env.test --profile test up -d --build
python3 -m unittest discover -s tests -p '*test.py' -v
docker run --rm -v "$PWD/image:/src:ro" -w /src golang:1.26-alpine go test -v ./...
docker compose --env-file .env.test --profile test down
```

Das Testskript benötigt OpenSSL. Die Python-Tests starten zusätzlich kurzlebige Container und benötigen Docker und Python 3. Das Docker-Volume `smtp-messages` bleibt nach `down` bestehen und enthält Testnachrichten. Das Skript erzeugt die TLS-Dateien unter `tests/fixtures/private/` und `tests/fixtures/public/`. Die Verzeichnisse werden nicht eingecheckt.

Nach produktiven Codeänderungen Image und betroffene Tests erneut ausführen. Für reale Testmails sind eine ausdrückliche Freigabe und ein dafür vorgesehener Empfänger erforderlich. Bei Teilannahme oder unklarem Status erfolgt keine automatische Wiederholung.

## Fertigstellung

Die Abnahme ist abgeschlossen, wenn alle verbindlichen Kriterien der Anforderungen anhand geeigneter Tests nachgewiesen sind. Offene oder technisch blockierte Prüfungen sind mit konkretem Grund im Ergebnis zu nennen. Testcontainer, die für die Prüfung gestartet wurden, nach Abschluss beenden.

## S/MIME und Betriebsschutz am 31.12.2026

1. Der Sender bleibt ein eigenständiges Go-Modul ohne externe Go-Pakete. OpenSSL übernimmt CMS und PKCS#12. Die CLI verwaltet Schlüssel und Empfängerzertifikate. Der Dienst legt das öffentliche Zertifikat lokal ab. Für den optionalen HTTP-Abruf ist der Token-Schutz konfigurierbar.
2. Die bestehende Freigabeliste wird vor der Schutzverarbeitung angewendet. Der Sender bereitet alle verschlüsselten Kopien vor dem ersten SMTP-Versuch vor. BCC-Kopien erhalten eigene Empfängerlisten im CMS-Umschlag. Der Skill und sein Referenzclient unterstützen sign und encrypt.
3. Der lokale Testserver übernimmt die regulären SMTP-Nachrichten unverändert. Der gemeinsame Test verwendet vier Schutzkombinationen und zusätzliche Negativfälle. Zwei Geräte für eine Adresse, getrennte BCC-Schlüssel und die passwortgeschützte Sicherung sind Teil der Go-Tests.
4. Quadlet erzeugt die Secret-Mounts für UID 65532. Der Test mit deaktiviertem Netzwerk und schreibgeschütztem Datenordner lieferte das öffentliche Zertifikat über den authentifizierten Endpunkt. Die Betriebsgrenzen sind 512 MiB, eine CPU und 64 Tasks. Details stehen in [SMIME.md](../SMIME.md).
5. Lokal bestanden sechs Go-Tests inklusive Prüfung auf Datenrennen, go vet und 21 Python-Tests. Der erneute Drei-Container-Test mit dem fertig gebauten Sender f1bbdf86d928 und dem lokalen Receiver bestand. Trivy 0.77.0 meldete für Alpine und die ausführbare Datei keine hohen oder kritischen Schwachstellen. Die Prüfung erfolgte mit Podman, ohne externe Zustellung. Docker in GitHub Actions und echte Mailclients sind gesondert abzunehmen.
