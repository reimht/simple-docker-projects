# ADR 0003 – Übergabe und Löschfristen pro Nachricht speichern

**Status** Angenommen. Bestehende Umsetzung am 31.12.2026 dokumentiert.

## Ausgangslage

Lokale Ablage, aktive Zustellung und spätere Abholung haben unterschiedliche Erfolgszeitpunkte. Eine Netzunterbrechung kann eine bereits erfolgte Zustellung verdecken.

## Entscheidung

OUTPUT_MODE wählt genau ein Ziel. Der Receiver speichert Zustand und Löschfristen in state.db. Lokale und entfernte Löschregeln sind unabhängig. Fehlermeldungen können optional an den Sender delegiert werden.

## Folgen und Grenzen

Beim Start hebt never die gespeicherten Fristen des jeweiligen Ziels in einer Datenbanktransaktion vor dem Beginn der Verarbeitung auf. Webhook-Empfänger müssen Wiederholungen anhand von Instanz und Idempotency-Key erkennen. Eine Bestätigung kann Daten löschen.

## Nachweis

[API](../../image/api.go) · [Zustand](../../image/state.go) · [Neustarttests](../../image/signature_test.go)

[Prüfbare Anforderungen](../../openspec/specs/uebergabe/spec.md)
