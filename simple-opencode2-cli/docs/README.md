# simple-opencode2-cli – Architektur und Verhalten

Stand 31.12.2026. Die ADRs halten bereits umgesetzte Entscheidungen fest. Die Szenarien beschreiben das erwartete Verhalten. Eine erfolgreiche Strukturprüfung von OpenSpec belegt keine vollständige Testabdeckung.

| ADR | Entscheidung | OpenSpec | Szenarien |
| --- | --- | --- | ---: |
| [0001](adr/0001-arbeitsumgebung.md) | Projektdateien und persönliche CLI-Daten getrennt einbinden | [arbeitsumgebung](../openspec/specs/arbeitsumgebung/spec.md) | 3 |
| [0002](adr/0002-benutzer.md) | Numerische Benutzer ohne Root-Rechte unterstützen | [benutzer](../openspec/specs/benutzer/spec.md) | 3 |
| [0003](adr/0003-bereitstellung.md) | Lokale Entwicklung und verwaltete Installation trennen | [bereitstellung](../openspec/specs/bereitstellung/spec.md) | 6 |
| [0004](adr/0004-werkzeuge.md) | CLI und Entwicklungswerkzeuge im Image bündeln | [werkzeuge](../openspec/specs/werkzeuge/spec.md) | 3 |
| [0005](adr/0005-geraete.md) | Board, seriellen Anschluss und Kamera einzeln freigeben | [geraete](../openspec/specs/geraete/spec.md) | 5 |

## Pflege

Im Projektordner mit `openspec validate --all --strict` prüfen. Änderungen zuerst unter `openspec/changes/` beschreiben. Bei abweichendem Verhalten die betroffenen Tests und die Spezifikation gemeinsam aktualisieren. Für eine neue Architekturentscheidung die nächste freie ADR-Nummer verwenden und abgelöste Entscheidungen verlinken.

## Prüfprotokoll vom 31.12.2026

1. Dockerfile, Startskript, Quadlet, lokale Compose-Datei und die Arcane-Vorlagen nebeneinander geprüft. Die verschiedenen Berechtigungen und Pflichtvariablen sind je Betriebsart dokumentiert.
2. Hardwarezugriffe und das Beispielprogramm anhand der Erweiterungen, des Foto-Skripts und der Tests abgeglichen. Die fünf Spezifikationen mit OpenSpec 2.5.0 streng validiert.
3. make test bestand mit vier Unit-Tests, der Python-Syntaxprüfung der Beispiele und der Shell-Syntaxprüfung des Foto-Skripts.
4. Der Podman-Image-Test mit UID und GID 12345 bestand. Beide CLI-Befehle meldeten Version 2.6.7. Ein separater Start mit UID 0 wurde wie erwartet abgelehnt. Das Testbild war synthetisch. Kamera, serieller Anschluss und Board wurden nicht physisch getestet.

### Zufallsbefunde

- Die lokale Compose-Datei verlangt QWEN_API_KEY bereits beim Einlesen der Konfiguration. Die Quadlet-Vorlage bindet die Umgebungsdatei ein. Arcane übergibt in seiner Basisvorlage nur HOME als explizite Umgebungsvariable.
- Beim Standard-Quadlet gibt es keine separate SSH-Einbindung. Arcane verlangt sie und bindet sie jetzt schreibgeschützt ein. Ein eingebundenes persönliches Home kann ebenfalls SSH-Daten enthalten.
- CLI-Version und SHA-256 des Installers sind jetzt festgelegt. Die Debian-Paketstände bleiben variabel. Für spätere Fehlervergleiche die tatsächlich gemeldeten CLI-Versionen heranziehen.
- Das Foto-Skript verwendet die Überschreiboption von FFmpeg. Vor einer zweiten Aufnahme einen anderen Ausgabepfad setzen, wenn das erste Bild erhalten bleiben soll.

### Nachprüfung

Mit festgelegter Version 2.6.7 lief der Image-Test einschließlich beider CLI-Aufrufe erfolgreich. Die aufgelöste Arcane-Vorlage bindet nur den SSH-Pfad schreibgeschützt ein. In einem separaten Podman-Test war eine fiktive known_hosts lesbar und die Neuanlage einer Datei im SSH-Verzeichnis wurde abgewiesen.
