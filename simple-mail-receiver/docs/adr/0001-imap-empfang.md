# ADR 0001 – Ein IMAP-Postfach je Instanz

**Status** Angenommen, bestehende Umsetzung am 31.12.2026 dokumentiert.

## Ausgangslage

Ein Agent verarbeitet Nachrichten mit Anhängen. Bei Verbindungsabbrüchen muss er die Verarbeitung fortsetzen können, ohne vorschnell Originale zu löschen.

## Entscheidung

Jede Instanz verwendet ein IMAP-Postfach, einen gemeinsamen API-Token und eine persistente Zustandsdatenbank. Im Abrufmodus bestätigt der Client die Verarbeitung ausdrücklich.

## Folgen

Weitere Postfächer benötigen eigene Instanzen und getrennte Datenverzeichnisse. Die Datenbank gehört zur Sicherung. Ein Token berechtigt auch zur Bestätigung.

## Nachweis

[OpenSpec mit Beispielen](../../openspec/specs/imap-empfang/spec.md) · [Betrieb](../../BETRIEB.md) · [Empfangstests](../../image/receiver_test.go)
