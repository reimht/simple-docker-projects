# ADR 0003 – Lokale Entwicklung und verwaltete Installation trennen

**Status** Angenommen. Bestehende Umsetzung am 31.12.2026 dokumentiert.

## Ausgangslage

Interaktive Sitzungen sollen einen Shell-Wechsel überstehen. Arcane verwendet ein bereitgestelltes Image, während lokal direkt aus dem Projekt gebaut werden kann.

## Entscheidung

Die rootlose Quadlet-Vorlage bindet Projekte und Home ein. Arcane verwendet ein Registry-Image mit zusätzlichem SSH-Pfad. Compose kann die Benutzerzuordnung über eine Podman-Erweiterung anpassen.

## Folgen und Grenzen

Die Vorlagen unterscheiden sich bei SSH-Zugriff und Konfiguration. Die SSH-Einbindung in Arcane ist schreibgeschützt. known_hosts auf dem Host pflegen. Lesender Zugriff auf private Schlüssel bleibt möglich. Nur ein dafür vorgesehenes Verzeichnis freigeben.

## Nachweis

[Quadlet](../../simple-opencode2-cli.container) · [Lokal](../../compose.yaml) · [Arcane](../../arcane/compose.yaml)

[Prüfbare Anforderungen](../../openspec/specs/bereitstellung/spec.md)
