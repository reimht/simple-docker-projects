# ADR 0001 – Projektdateien und persönliche CLI-Daten getrennt einbinden

**Status** Angenommen, bestehende Umsetzung am 31.12.2026 dokumentiert.

## Ausgangslage

Die CLI benötigt Zugriff auf ausgewählte Projekte und dauerhafte persönliche Einstellungen. Manche Projekte benötigen zusätzlich Hardware.

## Entscheidung

Die Standardinstallation verwendet getrennte Host-Verzeichnisse für Projekte und das CLI-Home. Der Prozess läuft ohne Root-Rechte. Hardware wird über optionale Compose-Erweiterungen eingebunden.

## Folgen

Projekte und Einstellungen überstehen einen Containeraustausch. Der Betreiber muss passende Schreibrechte vergeben. Die CLI kann die eingebundenen Projektdateien ändern.

## Nachweis

[OpenSpec mit Beispielen](../../openspec/specs/arbeitsumgebung/spec.md) · [Compose](../../compose.yaml) · [Build und Test](../../build-test.sh)
