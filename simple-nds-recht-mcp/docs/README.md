# simple-nds-recht-mcp – Architektur und Verhalten

Stand 31.12.2026. Die ADRs halten bereits umgesetzte Entscheidungen fest. Die Szenarien beschreiben das erwartete Verhalten. Eine erfolgreiche Strukturprüfung von OpenSpec belegt keine vollständige Testabdeckung.

| ADR | Entscheidung | OpenSpec | Szenarien |
| --- | --- | --- | ---: |
| [0001](adr/0001-stichtag.md) | Rechtsstand aus den Fassungen der einzelnen Teile bilden | [stichtag](../openspec/specs/stichtag/spec.md) | 4 |
| [0002](adr/0002-quellenabruf.md) | Portalzugriffe begrenzen und Quellseiten getrennt speichern | [quellenabruf](../openspec/specs/quellenabruf/spec.md) | 4 |
| [0003](adr/0003-archiv.md) | Auswahl und Archiv anhand stabiler Kennungen aufbauen | [archiv](../openspec/specs/archiv/spec.md) | 6 |
| [0004](adr/0004-lesefassungen.md) | HTML für die Sammlung und den exakten Stichtag trennen | [lesefassungen](../openspec/specs/lesefassungen/spec.md) | 6 |
| [0005](adr/0005-schnittstellen.md) | Browser und MCP aus derselben Anwendung bedienen | [schnittstellen](../openspec/specs/schnittstellen/spec.md) | 5 |
| [0006](adr/0006-referenzpruefung.md) | Struktur und Text getrennt mit Referenzen vergleichen | [referenzpruefung](../openspec/specs/referenzpruefung/spec.md) | 4 |

## Pflege

Im Projektordner mit `openspec validate --all --strict` prüfen. Änderungen zuerst unter `openspec/changes/` beschreiben. Bei abweichendem Verhalten die betroffenen Tests und die Spezifikation gemeinsam aktualisieren. Für eine neue Architekturentscheidung die nächste freie ADR-Nummer verwenden und abgelöste Entscheidungen verlinken.

## Prüfprotokoll vom 31.12.2026

1. Die drei Fachdokumente mit dem Weg über Übersichten und Versionsverläufe, der Ablage und dem Cache abgeglichen. Die alternative Datumssuche ist kein zusätzlicher Live-Schritt der aktuellen Serverlogik.
2. Alle 67 Tests mit lokalen Quelldaten bestanden sowohl direkt als auch im Podman-Testimage. Es gab keinen Portalabruf.
3. archiv_pruefen.pruefen über das vorhandene Archiv zweimal lesend ausgeführt. 21 Vorschriften, 101 Stände, 9.237 Teilzuordnungen und 28.259 lokale Links. Beide Durchläufe ergaben einen Befund. Keine Referenz wurde verändert.
4. Die sechs Spezifikationen mit OpenSpec 2.5.0 streng validiert. Der Podman-Test lief mit den Quelldateien ohne Einbindung des privaten Datenordners.

### Zufallsbefunde und bekannte Grenzen

- EB-VO-GO, Abschnitt 3, 01.08.2015 bis 31.07.2016. Die HTML-Markierung FEHLT nennt die Quellseite ohne geprüften Wortlaut und die Dokument-ID 77085173-9090-3e3a-ac85-78a55adbba3d. Der Befund bestätigt die bereits dokumentierte Lücke. Kein Ersatz durch die Folgefassung.
- 1.201 externe cite-Verweise über alle Stände, einschließlich Wiederholungen. Die Prüfung wertet sie getrennt von lokalen Defekten aus. Daraus folgt keine Zahl fehlender Vorschriften.
- Beim MCP-Status werden nur die letzten fünf Lücken ausgegeben. Für den vollständigen Importbericht import.json prüfen.
- Der Prüfstand betrifft die vorhandene lokale Sammlung. Weder ein neuer fachlicher Vergleich aller Referenztexte noch ein Live-Abgleich wurde ausgeführt.
