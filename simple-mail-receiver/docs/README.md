# simple-mail-receiver – Architektur und Verhalten

Stand 31.12.2026. Die ADRs halten bereits umgesetzte Entscheidungen fest. Die Szenarien beschreiben das erwartete Verhalten. Eine erfolgreiche Strukturprüfung von OpenSpec belegt keine vollständige Testabdeckung.

| ADR | Entscheidung | OpenSpec | Szenarien |
| --- | --- | --- | ---: |
| [0001](adr/0001-imap-empfang.md) | Ein IMAP-Postfach je Instanz | [imap-empfang](../openspec/specs/imap-empfang/spec.md) | 4 |
| [0002](adr/0002-abruf.md) | IMAP-Abrufe serialisieren und Ereignisse kombinieren | [abruf](../openspec/specs/abruf/spec.md) | 4 |
| [0003](adr/0003-uebergabe.md) | Übergabe und Löschfristen pro Nachricht speichern | [uebergabe](../openspec/specs/uebergabe/spec.md) | 7 |
| [0004](adr/0004-signatur.md) | Entschlüsselung, Signatur und Vertrauen trennen | [signatur](../openspec/specs/signatur/spec.md) | 6 |
| [0005](adr/0005-betrieb.md) | Container als Standard und optionales Windows-Paket | [betrieb](../openspec/specs/betrieb/spec.md) | 3 |
| [0006](adr/0006-ressourcen.md) | Verfügbarkeit, Zugriff und Ressourcen getrennt überwachen | [ressourcen](../openspec/specs/ressourcen/spec.md) | 6 |
| [0007](adr/0007-wiederherstellung.md) | Zustand und Schlüssel gemeinsam verschlüsselt sichern | [wiederherstellung](../openspec/specs/wiederherstellung/spec.md) | 4 |
| [0008](adr/0008-fehlerbehandlung.md) | Fehler speichern und gezielte Wiederholungen ermöglichen | [fehlerbehandlung](../openspec/specs/fehlerbehandlung/spec.md) | 6 |

## Pflege

Im Projektordner mit `openspec validate --all --strict` prüfen. Änderungen zuerst unter `openspec/changes/` beschreiben. Bei abweichendem Verhalten die betroffenen Tests und die Spezifikation gemeinsam aktualisieren. Für eine neue Architekturentscheidung die nächste freie ADR-Nummer verwenden und abgelöste Entscheidungen verlinken.

## Prüfprotokoll vom 31.12.2026

1. Vom IMAP-Ereignis über Filter und Signaturprüfung bis zur Übergabe und den getrennten Löschfristen den Ablauf in den Quelldateien nachvollzogen.
2. Zusätzlich Zugriff, Grenzen, Backup und Wiederanlauf abgeglichen. Alle acht Spezifikationen mit OpenSpec 2.5.0 streng validiert.
3. Im Ordner image bestanden 24 Go-Tests. Der separate Pipeline-Test wird ohne Test-Mailserver übersprungen. go vet meldete keine Befunde.
4. Podman-Image und Starttest bestanden. Geprüft wurden unprivilegierter Betrieb, Erreichbarkeit, Skill, Token, MCP, DER und Protokolle. Der separate Test mit dem Sender und isoliertem SMTP-/IMAP-Server bestand einschließlich TLS, S/MIME, Text, HTML, Anhängen, Filterung, Bestätigung und Löschung.

### Zufallsbefunde

- Der Wartungstimer prüft auch ohne regelmäßigen Postfachabruf alle 30 Sekunden, ob Wiederholungen oder Aufräumarbeiten fällig sind. Nach der Korrektur hebt never beim Start auch bereits gespeicherte Löschfristen des jeweiligen Ziels auf.
- Der HTTP-Code 429 kann sowohl das Kontingent als auch die maximale Parallelität betreffen. Das Ratenlimit greift jetzt vor der Anmeldung, die Parallelitätsgrenze danach. Für externe Anfragen den vorgeschalteten Schutz einplanen.
- Die Reihenfolge einer Ergebnisseite folgt den gespeicherten Schlüsseln. Nach einem ack kann ein erhöhter Offset Einträge überspringen. Wieder bei null beginnen.
- Beim Signaturvertrauen kann system auch eine private, lokal installierte CA bedeuten. Für eine ausdrückliche Zuordnung zu einem Absender zusätzlich den Fingerabdruck prüfen.

### Nachprüfung

25 lokale Go-Tests und go vet bestanden. TestDeadlinesAcrossRestart prüft beide Ziele über mehrere Neustarts und die spätere Reaktivierung des Löschmodus. TestUnauthenticatedRateLimit prüft 401, anschließend 429 mit Retry-After und die Erreichbarkeit von /health.

Der Podman-Starttest und der isolierte SMTP-IMAP-Test mit dem korrigierten Sender bestanden einschließlich TLS, S/MIME, Filterung, Bestätigung und Löschung.
