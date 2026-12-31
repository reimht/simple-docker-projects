# ADR 0002 – Numerische Benutzer ohne Root-Rechte unterstützen

**Status** Angenommen. Bestehende Umsetzung am 31.12.2026 dokumentiert.

## Ausgangslage

Bei Bind-Mounts entscheiden die Benutzer- und Gruppenkennungen des Hosts über die Schreibrechte. SSH und weitere Werkzeuge benötigen für diese IDs einen auflösbaren Benutzernamen.

## Entscheidung

Der Einstiegspunkt lehnt UID 0 ab und legt temporäre Benutzer- und Gruppendateien für libnss_wrapper an. Die Standard-ID im Image ist 1000. Das Programm übernimmt den gestarteten Befehl mit exec.

## Folgen und Grenzen

Das Image benötigt ein beschreibbares /tmp. Eine aufgelöste Kennung erteilt keine zusätzlichen Dateirechte. Die Host-Pfade müssen zur Benutzerzuordnung der gewählten Betriebsart passen.

## Nachweis

[Einstiegspunkt](../../entrypoint.sh) · [Test mit anderer UID](../../build-test.sh)

[Prüfbare Anforderungen](../../openspec/specs/benutzer/spec.md)
