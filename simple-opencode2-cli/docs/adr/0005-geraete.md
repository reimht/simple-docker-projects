# ADR 0005 – Board, seriellen Anschluss und Kamera einzeln freigeben

**Status** Angenommen. Bestehende Umsetzung am 31.12.2026 dokumentiert.

## Ausgangslage

Die CLI wird auch ohne angeschlossene Geräte eingesetzt. Für ein Foto, eine serielle Sitzung und die Übertragung von Dateien sind unterschiedliche Zugriffe nötig.

## Entscheidung

Separate Compose-Dateien ergänzen das eingehängte CIRCUITPY-Verzeichnis, ein serielles Gerät oder eine Kamera. pybadge-photo nimmt über FFmpeg genau ein Bild auf.

## Folgen und Grenzen

Die Geräte müssen auf dem Host vorhanden sein. Rootloser Betrieb kann zusätzliche Gruppenrechte erfordern. Ein Foto mit demselben Ausgabepfad überschreibt die vorhandene Datei. Ohne echte Geräte bleibt die physische Übertragung offen.

## Nachweis

[Geräteanleitung](../../pybadge/README.md) · [Fototests](../../pybadge/tests/test_photo.py) · [Beispieltests](../../pybadge/tests/test_game.py)

[Prüfbare Anforderungen](../../openspec/specs/geraete/spec.md)
