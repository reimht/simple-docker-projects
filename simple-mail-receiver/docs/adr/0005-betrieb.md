# ADR 0005 – Container als Standard und optionales Windows-Paket

**Status** Angenommen. Bestehende Umsetzung am 31.12.2026 dokumentiert.

## Ausgangslage

Der Dienst soll auf einem Server und in einer einzelnen Windows-Sitzung laufen. Zwei getrennte Implementierungen der Fachlogik müssten unabhängig geprüft werden.

## Entscheidung

Das Go-Programm bleibt identisch in seiner Fachlogik. Podman nutzt das Image, Docker denselben Build-Kontext. Der Windows-Build ergänzt die gemeinsame Tray-Steuerung und ein geprüftes OpenSSL-Paket.

## Folgen und Grenzen

Unter Windows liegen Konfiguration und Schlüssel im privaten Programmordner. Die lokalen Dateirechte hängen vom Benutzerprofil ab. Der Windows-Build ersetzt den manuellen Desktop-Test nicht.

## Nachweis

[Container](../../image/Dockerfile) · [Windows](../../../windows/README.md) · [Paketbau](../../../windows/build.py)

[Prüfbare Anforderungen](../../openspec/specs/betrieb/spec.md)
