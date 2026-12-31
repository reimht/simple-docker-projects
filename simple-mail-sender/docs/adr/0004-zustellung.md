# ADR 0004 – SMTP-Ergebnisse ohne automatische Wiederholung melden

**Status** Angenommen. Bestehende Umsetzung am 31.12.2026 dokumentiert.

## Ausgangslage

Ein Verbindungsabbruch während DATA lässt offen, ob die Gegenstelle die Nachricht gespeichert hat.

## Entscheidung

Der Dienst verwendet TLS ab Version 1.2 mit Zertifikatsprüfung. Er unterscheidet Ablehnung, Teilannahme und unklaren Ausgang. Eine Warteschlange für automatische Wiederholungen gibt es nicht.

## Folgen und Grenzen

Ein erfolgreicher Aufruf belegt die SMTP-Annahme. Die spätere Zustellung ins Zielpostfach bleibt offen. Vor einer Wiederholung muss der Betreiber den bisherigen Verlauf klären.

## Nachweis

[SMTP-Ablauf](../../image/main.go) · [Testserver](../../tests/smtp_server.py)

[Prüfbare Anforderungen](../../openspec/specs/zustellung/spec.md)
