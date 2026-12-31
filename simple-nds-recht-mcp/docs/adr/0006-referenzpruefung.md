# ADR 0006 – Struktur und Text getrennt mit Referenzen vergleichen

**Status** Angenommen. Bestehende Umsetzung am 31.12.2026 dokumentiert.

## Ausgangslage

Lesefassungen unterschiedlicher Herkunft können abweichende Stichtage, Formatierungen oder zusammengefasste Vorschriften enthalten.

## Entscheidung

Die lokalen Prüfskripte prüfen Archivstruktur und Referenzabgleich getrennt. Zeiträume, Anker und Teilkennungen bilden die Basis. Text-, Tabellen- und PDF-Vergleiche ergänzen sie.

## Folgen und Grenzen

Ein hoher Textüberlappungswert belegt keine Rechtsgültigkeit. Eine erkannte Lücke bleibt im Ergebnis sichtbar. Ein fehlender automatischer Treffer muss anhand der Quellen geprüft werden.

## Nachweis

[Archivprüfung](../../archiv_pruefen.py) · [Vergleich](../../referenzen_pruefen.py) · [Prüfstand](../../FORTSCHRITT.md)

[Prüfbare Anforderungen](../../openspec/specs/referenzpruefung/spec.md)
