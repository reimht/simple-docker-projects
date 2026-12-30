# Hinweise für KI-Agenten in simple-nds-recht-mcp

Lies vor der Planung und vor Änderungen alle drei Dateien vollständig. Nutze sie als fachliche Grundlage für Code, Tests und Dokumentation.

1. [quelle-aufbau.md](quelle-aufbau.md) beschreibt die beobachtete Struktur des Portals, die Kennungen, die Fundstellen und die Ausnahmen bei der Suche nach historischen Fassungen.
2. [archiv-ordnerstruktur.md](archiv-ordnerstruktur.md) beschreibt die geplante lokale Ablage und die Regeln für Lesefassungen zu einem Stichtag.
3. [gueltigkeit-abfragen.md](gueltigkeit-abfragen.md) beschreibt die Abfrage von Gültigkeitszeiträumen, bekannte Fehler der Datumssuche und Testfälle für Fassungswechsel.

## Regeln für die Arbeit

- Unterscheide Gliederungsnummer, cite-ID des Teils und Dokument-ID der einzelnen Fassung. Übernimm IDs programmatisch aus der Quelle.
- Wähle die zum Stichtag gültige Übersicht und für jeden Teil die gültige Fassung. Beachte rückwirkende Änderungen und die dokumentierten Ausnahmen. Kennzeichne fehlende Teile, Lücken und widersprüchliche Angaben sichtbar.
- Unterscheide „fehlt“ und „gilt am Stichtag nicht“ nach Abschnitt 12 von `gueltigkeit-abfragen.md`. `FEHLT` steht nur bei echten Lücken. Zähle Bereiche wie „1 bis 31“ und Katalogseiten nie als Teile und ordne Teile über die cite-ID zu.
- Beachte bei der Datumssuche den Fehler am letzten Gültigkeitstag. Berücksichtige Stichtag und Vortag und prüfe die Treffer anhand des Versionsverlaufs. Bei Widersprüchen ist der Versionsverlauf maßgeblich.
- Prüfe Änderungen an der Stichtagslogik anhand der Beispiele in Abschnitt 9 von `gueltigkeit-abfragen.md`, insbesondere am letzten und ersten Gültigkeitstag. Verwende für automatische Tests die lokalen Testdaten in `test_server.py`.
- Der Server verwendet standardmäßig `data/nds-recht` (im Container `/daten/recht`) für Archiv und Abrufcache `seiten/`. Die Konfiguration liegt in `data/config/.env`, auch das Ab-Datum. Es begrenzt Stichtage, nie den Beginn einer Fassung. Prüfe bei Änderungen an der Ablage auch Index, Versionsmetadaten und Lesefassungen.
- Für fachliche Antworten aus der geplanten lokalen Ablage nutze ausschließlich die Lesefassungen unter `stichtag/<Datum>/` des angefragten Tages. Vermische keine Fassungen aus unterschiedlichen Zeiträumen.
- Halte Beobachtungen, offene Fragen und Vorschläge auseinander. Benenne Abweichungen zwischen den Dokumenten und dem Code und aktualisiere die betroffenen Hinweise bei fachlichen Änderungen.
