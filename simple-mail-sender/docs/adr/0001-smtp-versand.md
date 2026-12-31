# ADR 0001 – Versand über ein einzelnes MCP-Werkzeug

**Status** Angenommen, bestehende Umsetzung am 31.12.2026 dokumentiert.

## Ausgangslage

Ein Agent soll Nachrichten versenden können, ohne SMTP-Zugangsdaten zu erhalten. Eine zweite Versand-API würde dieselben Berechtigungsprüfungen benötigen.

## Entscheidung

Der Sender bietet send_message über MCP an. Er prüft die Empfänger vor der SMTP-Übergabe und nutzt für optionales S/MIME OpenSSL.

## Folgen

Eine zentrale Prüfung deckt To, CC und BCC ab. Der Empfang erfordert einen eigenen Dienst. Bei unklarem SMTP-Ergebnis muss der Aufrufer vor einem erneuten Versand eine mögliche Doppelzustellung klären.

## Nachweis

[OpenSpec mit Beispielen](../../openspec/specs/smtp-versand/spec.md) · [Anforderungen](../../Anforderungen/SMTP-MCP-Anforderungen.md) · [Integrationstests](../../tests/integration_test.py)
