# ADR 0005 – Browser und MCP aus derselben Anwendung bedienen

**Status** Angenommen. Bestehende Umsetzung am 31.12.2026 dokumentiert.

## Ausgangslage

Menschen und Agenten brauchen denselben Stichtagsbestand. Ein Verfügbarkeitstest soll ohne Zugriff auf Inhalte funktionieren.

## Entscheidung

Die Python-Anwendung bedient Browser und MCP. Der Container verwendet den internen Port 8000. Das optionale Windows-Paket startet dieselbe Anwendung mit lokal gebundenem HTTP-Port und eigener Laufzeit.

## Folgen und Grenzen

Die Anmeldung bleibt auch bei lokalem Betrieb erforderlich. Die Windows-Vorlage legt ein eigenes Token an. Der gemeinsame Tray-Code stammt aus dem übergeordneten Repository.

## Nachweis

[Server](../../server.py) · [Windows-Start](../../windows/start.py) · [Pakettest](../../windows/smoke.py)

[Prüfbare Anforderungen](../../openspec/specs/schnittstellen/spec.md)
