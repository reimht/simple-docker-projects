# ADR 0008 – Fehler speichern und gezielte Wiederholungen ermöglichen

**Status** Angenommen. Bestehende Umsetzung am 31.12.2026 dokumentiert.

## Ausgangslage

Ein Agent muss nach einem Verarbeitungsfehler nachvollziehen können, welche Nachricht betroffen ist und was er korrigieren kann. Eine automatische Antwort an die From-Adresse ist unerwünscht.

## Entscheidung

Der Receiver speichert Fehlercode, Beschreibung, Handlungshinweis und Versuche. Eine optionale Benachrichtigung delegiert er per send_message an den separaten Sender mit festem administrativem Ziel.

## Folgen und Grenzen

Eine erfolgreiche Benachrichtigung beseitigt den ursprünglichen Fehler nicht. Nach einem manuellen retry beginnt eine neue Fehlerfolge. Die Absenderfreigabe des Receivers und die Empfängerfreigabe des Senders sind getrennt zu konfigurieren.

## Nachweis

[Fehlerkatalog](../../image/state.go) · [Benachrichtigung](../../image/api.go) · [Fehlertests](../../image/receiver_test.go)

[Prüfbare Anforderungen](../../openspec/specs/fehlerbehandlung/spec.md)
