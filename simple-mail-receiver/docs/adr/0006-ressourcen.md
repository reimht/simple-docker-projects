# ADR 0006 – Verfügbarkeit, Zugriff und Ressourcen getrennt überwachen

**Status** Angenommen. Bestehende Umsetzung am 31.12.2026 dokumentiert.

## Ausgangslage

Große Postfächer und parallele Agentenanfragen konkurrieren um Speicher. Eine vorübergehende IMAP-Störung soll keinen Neustartzyklus auslösen.

## Entscheidung

Die Instanz trennt den öffentlichen Erreichbarkeitstest vom geschützten Betriebsstatus. Anfragen teilen sich ein Kontingent. Listen, Anhänge und lokale Ablage werden begrenzt.

## Folgen und Grenzen

Die Speicherprüfung ersetzt keine Dateisystem-Quota. Anfragen außer /health durchlaufen das gemeinsame Ratenlimit vor der Tokenprüfung. Bei Missbrauch können deshalb auch berechtigte Clients vorübergehend HTTP 429 erhalten. Für externe Anfragen bleibt ein vorgeschalteter Schutz erforderlich.

## Nachweis

[Betrieb](../../BETRIEB.md) · [TestPages, TestStorageHealth und TestOnlyRequestedAttachment](../../image/operations_test.go)

[Prüfbare Anforderungen](../../openspec/specs/ressourcen/spec.md)
