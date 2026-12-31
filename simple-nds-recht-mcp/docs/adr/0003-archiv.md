# ADR 0003 – Auswahl und Archiv anhand stabiler Kennungen aufbauen

**Status** Angenommen. Bestehende Umsetzung am 31.12.2026 dokumentiert.

## Ausgangslage

Die Gliederungsnummer kann von mehreren Vorschriften verwendet werden. Auch die Bezeichnung einer Anlage kann sich ändern.

## Entscheidung

VORSCHRIFT_XX aktiviert eine Vorschrift mit einer Übersichts-ID. Die Gliederungsnummer strukturiert die Ablage, die cite-ID verbindet Fassungen eines Teils und die Dokument-ID identifiziert die einzelne Fassung. Der Import protokolliert seinen Stand in import.json.

## Folgen und Grenzen

Ein Klassenname allein löst keinen Abruf aus. Ein fortgesetzter Import muss den vorhandenen Stand prüfen. Das Ab-Datum begrenzt die erfassten Stichtage.

## Nachweis

[Archivaufbau](../../archiv-ordnerstruktur.md) · [Speicherung](../../ablage.py) · [Import](../../aktualisieren.py)

[Prüfbare Anforderungen](../../openspec/specs/archiv/spec.md)
