# ADR 0001 – Rechtsstand aus den Fassungen der einzelnen Teile bilden

**Status** Angenommen, bestehende Umsetzung am 31.12.2026 dokumentiert.

## Ausgangslage

Übersicht und einzelne Teile einer Vorschrift können zu unterschiedlichen Zeitpunkten wechseln. Die Datumssuche kann den letzten Gültigkeitstag auslassen.

## Entscheidung

Der Server wählt die am Stichtag gültige Übersicht und ordnet die Teile über die cite-ID zu. Für jeden Teil bestimmt der Versionsverlauf die Dokument-ID der gültigen Fassung.

## Folgen

Das Archiv muss mehrere Fassungen und deren Zeiträume erhalten. Jeder Stichtag erhält eine eigene Lesefassung. Eine nicht belegbare Lücke bleibt sichtbar.

## Nachweis

[OpenSpec mit Beispielen](../../openspec/specs/stichtag/spec.md) · [Grenztage](../../gueltigkeit-abfragen.md) · [Lokale Tests](../../test_server.py)
