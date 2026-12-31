# ADR 0004 – HTML für die Sammlung und den exakten Stichtag trennen

**Status** Angenommen. Bestehende Umsetzung am 31.12.2026 dokumentiert.

## Ausgangslage

Eine statische Sammlung erleichtert das Blättern. Bei Rechtsfragen müssen auch Änderungen einzelner Teile und abweichende Wechsel verlinkter Zielvorschriften berücksichtigt werden.

## Entscheidung

Die Sammlung enthält Intervalle und eine Zuordnung von cite-IDs zu Ankern. archiv_html erzeugt offline die Tagesfassung unter stichtag/JJJJ-MM-TT und liest daraus. HTML-Fragmente ergänzen die weiterhin verwendeten Markdown-Arbeitsdateien.

## Folgen und Grenzen

Ein statischer Link verweist auf den am Intervallbeginn ermittelten Stand. Für eine spätere Rechtsfrage ist das Ziel erneut zum konkreten Tag abzufragen. Ausgabestücke vor der HTML-Auswertung vollständig zusammensetzen.

## Nachweis

[HTML](../../lesehtml.py) · [Tagesfassung](../../ablage.py) · [Werkzeuge](../../server.py)

[Prüfbare Anforderungen](../../openspec/specs/lesefassungen/spec.md)
