# ADR 0002 – IMAP-Abrufe serialisieren und Ereignisse kombinieren

**Status** Angenommen. Bestehende Umsetzung am 31.12.2026 dokumentiert.

## Ausgangslage

IDLE kann unterbrochen werden. Ein Zeitplan oder eine manuelle Anforderung kann mit dem nächsten Ereignis zusammenfallen.

## Entscheidung

Startabruf, IDLE und Intervall sind getrennt konfigurierbar. Hintergrundereignisse lösen denselben gesperrten Abruf aus wie HTTP und MCP. Der Dienst arbeitet über IMAP mit TLS und prüft beim Zugriff den Postfachzustand.

## Folgen und Grenzen

Ein eigener Cron-Prozess sollte beim laufenden Dienst POST /fetch verwenden. Wartung und Wiederholungen können auch bei deaktiviertem Intervall laufen. Das Empfangsdatum ist in UTC auszuwerten.

## Nachweis

[Abruf](../../image/imap.go) · [TestFilter, TestIDLE und TestEmptyAllowlistAndBusy](../../image/receiver_test.go)

[Prüfbare Anforderungen](../../openspec/specs/abruf/spec.md)
