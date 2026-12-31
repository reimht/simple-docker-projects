# ADR 0004 – CLI und Entwicklungswerkzeuge im Image bündeln

**Status** Angenommen. Bestehende Umsetzung am 31.12.2026 dokumentiert.

## Ausgangslage

Projekte benötigen dieselben Grundwerkzeuge, aber unterschiedliche Python-Bibliotheken. Persönliche Einstellungen dürfen nicht im Build-Kontext landen.

## Entscheidung

Das Debian-Image installiert die festgelegte CLI-Version über den per SHA-256 geprüften V2-Installer und stellt opencode sowie opencode2 bereit. Die Image-Vorgabe für pip verlangt eine virtuelle Umgebung. Die Positivliste des Build-Kontexts beschränkt die übernommenen Projektdateien.

## Folgen und Grenzen

Bei geändertem Installer bricht der Build vor dessen Ausführung ab. Ein Versionswechsel erfordert eine bewusste Aktualisierung. Die Beispielkonfiguration des Modells gehört in die private Laufzeitumgebung.

## Nachweis

[Image](../../Dockerfile) · [Build-Kontext](../../.dockerignore) · [Prüfungen](../../build-test.sh)

[Prüfbare Anforderungen](../../openspec/specs/werkzeuge/spec.md)
