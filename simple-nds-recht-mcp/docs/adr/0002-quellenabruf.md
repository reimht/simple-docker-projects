# ADR 0002 – Portalzugriffe begrenzen und Quellseiten getrennt speichern

**Status** Angenommen. Bestehende Umsetzung am 31.12.2026 dokumentiert.

## Ausgangslage

Historische und aktuelle Dokumente werden unterschiedlich häufig geändert. Eine große Abfrage darf den Anbieter nicht mit parallelen Anfragen belasten.

## Entscheidung

Der Server liest die Basisadresse aus der Konfiguration, begrenzt die Dokumentpfade auf bekannte ID-Formen und serialisiert Abrufe. Der Abrufcache liegt unter seiten, die Originale für das Archiv unter roh.

## Folgen und Grenzen

Eine gespeicherte Sperre wirkt nach einem Neustart weiter. Ein schneller Abgleich der Übersicht kann spätere Korrekturen an einzelnen Teilseiten übersehen.

## Nachweis

[Abruflogik](../../server.py) · [Portalstruktur](../../quelle-aufbau.md) · [Tests](../../test_server.py)

[Prüfbare Anforderungen](../../openspec/specs/quellenabruf/spec.md)
