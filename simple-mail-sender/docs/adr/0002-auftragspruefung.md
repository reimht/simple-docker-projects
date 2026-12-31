# ADR 0002 – Aufträge vor der SMTP-Verbindung prüfen

**Status** Angenommen. Bestehende Umsetzung am 31.12.2026 dokumentiert.

## Ausgangslage

Ein Client kann mehrere Empfänger und Dateien in einem Auftrag kombinieren. Die Größe des HTTP-Aufrufs und der fertigen MIME-Nachricht kann erheblich abweichen.

## Entscheidung

Der Sender prüft den HTTP-Zugriff, die Nachrichtenfelder, die Empfänger und die Größenlimits in getrennten Schritten. Die Serverkonfiguration legt die Absenderadresse fest. Das Stundenlimit zählt geprüfte Aufträge vor der S/MIME-Verarbeitung.

## Folgen und Grenzen

Eine fehlgeschlagene S/MIME-Verarbeitung verbraucht einen Platz. Ohne Reservierung startet kein OpenSSL-Prozess für den Versand. Das Erstellen der ursprünglichen MIME-Nachricht liegt vor der Reservierung. Ein Neustart setzt das Kontingent zurück.

## Nachweis

[prepare und reserve](../../image/main.go) · [Go-Tests](../../image/main_test.go)

[Prüfbare Anforderungen](../../openspec/specs/auftragspruefung/spec.md)
