# Maildienste – Aufgaben und Abnahme

[Versand](simple-mail-sender/) und [Empfang](simple-mail-receiver/) bleiben eigenständige Go-Module und Container, jeweils für ein Konto. Podman ist der Standard, Docker bleibt unterstützt. Für Kryptografie etablierte Implementierungen verwenden. Gemeinsamen Code erst später bewerten. Der öffentliche Zugang bleibt optional.

## 1. Versanddienst umbenennen

- [x] Projekt, lokale Images, Quadlet, Arcane und GitHub-Workflow auf `simple-mail-sender` umstellen.
- [x] Pfad im Receiver-Workflow und im gemeinsamen Integrationstest anpassen. MCP-Aufruf und Konfigurationsnamen beibehalten.

- [x] Lokal geprüft am 31.12.2026 mit Podman. Vier Go-Tests, 21 Python-Tests und der gemeinsame Test mit dem Receiver bestanden. Quadlet, Arcane und beide Workflow-Pfade geprüft. Bestehende Installationen und GHCR bleiben bis zur gesonderten Umstellung unverändert.

## 2. Sender um S/MIME und Betriebsschutz erweitern

- [x] Signieren und Verschlüsseln unabhängig mit off, optional und required steuern. Bei beiden zuerst signieren. Keine automatische Rückkehr zu Klartext. Ziel sind weiterhin null externe Go-Module und OpenSSL für CMS.
- [x] Eigene Zertifikate lokal erzeugen, importieren, wechseln und verschlüsselt sichern. Optional beim ersten Dienststart erzeugen und das öffentliche Zertifikat über HTTP mit konfigurierbarem Token-Schutz bereitstellen.

- [x] Empfängerzertifikate für mehrere Geräte verwalten. Adresse, Laufzeit und Eignung für To, CC und BCC prüfen. BCC vertraulich halten. Empfängerfreigaben weiter erzwingen.
- [x] Podman Secrets, Ressourcenlimits und Sicherheitsprüfung vor Veröffentlichung ergänzen. Skill, Konfigurationsbeispiele und [Implementierungsplan](simple-mail-sender/Implementierung/Implementierungsplan.md) aktualisieren.

### S/MIME-Schnittstellen für Sender und Receiver

| Funktion | MCP | HTTP außerhalb von MCP | Lokal |
|---|---|---|---|
| Nachrichten senden/empfangen | Beide Dienste | Nur Receiver | Receiver: `fetch` je nach Ausgabemodus |
| Verschlüsselungsstatus je Nachricht | Versandresultat bzw. empfangene Nachricht | Receiver: Nachrichtenobjekt | Receiver: `metadata.json` |
| Eigenes öffentliches Zertifikat abrufen | Nein | Optional `GET /certificate.cer`, öffentlich bei `CERTIFICATE_REQUIRE_AUTH=false` | `public/certificate.cer` oder `certificate export` |
| Vertrauenswürdige Zertifikate verwalten | Nein | Nein | Adressordner, weiterhin Sender-Importe und Receiver-Fingerabdrücke |
| Private Schlüssel verwalten | Nein | Nein | Lokale Zertifikatsbefehle und geschütztes Datenverzeichnis |

Für die Erstausstellung `SMIME_AUTO_CREATE_CERTIFICATE=true` und `SMIME_CERTIFICATE_VALIDITY_DAYS=730` setzen. Das Datenverzeichnis muss dauerhaft und beim Erstellen beschreibbar sein. Bei explizitem `SMIME_TRUSTED_DIR=/data/certificates/trusted` den Ordner vor dem Start anlegen. Einzelheiten: [Sender](simple-mail-sender/SMIME.md) und [Receiver](simple-mail-receiver/README.md).

## 3. Gemeinsame Tests

- [x] Signatur und Verschlüsselung im Sender erzeugen. Testserver soll die regulären MIME-Nachrichten unverändert zustellen. Alle vier Kombinationen bis zum Receiver prüfen. Anhänge bei signiertem sowie signiertem und verschlüsseltem Versand bytegenau vergleichen.
- [x] Manipulationen, unbekannte, fehlende und abgelaufene Zertifikate, mehrere Geräte und blockierte Empfänger testen. Bei Fehlern darf kein unbeabsichtigter Klartextversand erfolgen.
- [x] Beide Veröffentlichungen an erfolgreiche Tests und Sicherheitsprüfungen binden.

## 4. Abhängigkeiten

- [ ] Wartung, Versionen und Sicherheitslage der fünf direkten Receiver-Module prüfen. IMAP-Betaversion und stabile Alternativen bewerten. Dependabot für Go, Container und Actions einrichten.

## 5. Freigabe und Praxis

- [ ] Dokumentation und öffentliche Git-Vorschau vor Veröffentlichung prüfen. Neues GHCR-Paket nach dem ersten Build verifizieren.
- [ ] Mit freigegebenem Testkonto FairEmail, Thunderbird und Outlook Classic prüfen. Weitere Betriebsabnahme siehe [Receiver-TODO](simple-mail-receiver/TODO.md).
