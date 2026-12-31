# simple-mail-sender – Architektur und Verhalten

Stand 31.12.2026. Die ADRs halten bereits umgesetzte Entscheidungen fest. Die Szenarien beschreiben das erwartete Verhalten. Eine erfolgreiche Strukturprüfung von OpenSpec belegt keine vollständige Testabdeckung.

| ADR | Entscheidung | OpenSpec | Szenarien |
| --- | --- | --- | ---: |
| [0001](adr/0001-smtp-versand.md) | Versand über ein einzelnes MCP-Werkzeug | [smtp-versand](../openspec/specs/smtp-versand/spec.md) | 4 |
| [0002](adr/0002-auftragspruefung.md) | Aufträge vor der SMTP-Verbindung prüfen | [auftragspruefung](../openspec/specs/auftragspruefung/spec.md) | 8 |
| [0003](adr/0003-smime.md) | S/MIME vor dem Versand vollständig vorbereiten | [smime](../openspec/specs/smime/spec.md) | 5 |
| [0004](adr/0004-zustellung.md) | SMTP-Ergebnisse ohne automatische Wiederholung melden | [zustellung](../openspec/specs/zustellung/spec.md) | 4 |
| [0005](adr/0005-betrieb.md) | Container als Standard und optionales Windows-Paket | [betrieb](../openspec/specs/betrieb/spec.md) | 3 |
| [0006](adr/0006-zertifikate.md) | Schlüssel lokal verwalten und nur öffentliche Zertifikate ausgeben | [zertifikate](../openspec/specs/zertifikate/spec.md) | 4 |

## Pflege

Im Projektordner mit `openspec validate --all --strict` prüfen. Änderungen zuerst unter `openspec/changes/` beschreiben. Bei abweichendem Verhalten die betroffenen Tests und die Spezifikation gemeinsam aktualisieren. Für eine neue Architekturentscheidung die nächste freie ADR-Nummer verwenden und abgelöste Entscheidungen verlinken.

## Prüfprotokoll vom 31.12.2026

1. Die ursprünglichen Versand- und Skill-Anforderungen mit den HTTP-Routen, dem MCP-Schema und dem Ablauf bis zum SMTP-DATA-Kommando abgeglichen.
2. S/MIME, Fehlerfälle und Plattformgrenzen getrennt erfasst. Alle sechs Spezifikationen mit OpenSpec 2.5.0 streng validiert.
3. Im Ordner image liefen sechs Go-Tests erfolgreich. go vet meldete keine Befunde.
4. Der gemeinsame Test mit dem Receiver bestätigte die Übergabe über SMTP/TLS und IMAP/TLS einschließlich S/MIME, Text, HTML, Anhängen, Filterung, Bestätigung und Löschung. Der Test-Mailserver war vom externen Netz getrennt.

### Zufallsbefunde

- Das Stundenlimit zählt einen vorbereiteten Auftrag auch bei mehreren verschlüsselten BCC-Kopien nur einmal. Die Reservierung liegt jetzt vor dem Nachrichtenschutz. Das gilt auch bei fehlendem Signaturzertifikat. Bei externer Erreichbarkeit daher auch die eingehenden Anfragen begrenzen.
- SMTP_PARTIAL_ACCEPTANCE hat zwei mögliche Ursachen. Innerhalb einer Transaktion kann die Prüfung bereits vor DATA abbrechen. Bei getrennten Kopien kann eine vorherige Kopie schon versendet sein. Kein pauschaler Wiederholungsversuch.
- Der lokale Teil einer Empfängeradresse wird exakt verglichen, die Domain ohne Beachtung der Großschreibung. Eine Domainregel umfasst keine Subdomains.
- Podman 5.4.2 hat das Image gebaut. Alle 21 Integrations- und Clienttests bestanden. Für diese Prüfung wurde die Zuweisung des Tags latest in einer temporären Kopie ausgelassen. Die anschließende Entfernung des einzigen Image-Tags scheiterte bei noch laufendem Testcontainer. Nach dem automatischen Compose-Abbau ließ sich das Testimage ohne Zwang entfernen. Korrektur im Testskript. Zuerst wird Compose beendet, danach das temporäre Image entfernt.

### Nachprüfung

Sieben lokale Go-Tests und go vet bestanden. TestRateBeforeSMIME belegt, dass ein fehlendes Signaturzertifikat den ersten Versuch verbraucht und der nächste Auftrag am Stundenlimit scheitert.

Der wiederholte Podman-Lauf ohne zweiten Image-Tag bestand mit 21 Tests. Nach dem Ende waren weder die Testcontainer noch das temporäre Senderimage vorhanden.
