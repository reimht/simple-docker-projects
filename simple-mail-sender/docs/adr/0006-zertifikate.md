# ADR 0006 – Schlüssel lokal verwalten und nur öffentliche Zertifikate ausgeben

**Status** Angenommen. Bestehende Umsetzung am 31.12.2026 dokumentiert.

## Ausgangslage

Der Agent soll Empfängern das öffentliche Zertifikat zusenden können. Das Versandtoken darf keinen Export privater Schlüssel erlauben.

## Entscheidung

Schlüsselverwaltung und Empfängerimport erfolgen lokal. Die optionale Zertifikatausgabe verwendet den authentifizierten HTTP-Pfad oder eine MCP-Ressource und erweitert die Werkzeugliste nicht.

## Folgen und Grenzen

Das Zertifikat kann weitergegeben werden, der Token berechtigt auch zum Versand. Das aktive Schlüsselpaar wird separat als passwortgeschütztes PKCS#12 gesichert. Empfängerzertifikate benötigen eine unabhängige Bestätigung und bei Widerruf eine manuelle Entfernung.

## Nachweis

[Verwaltung](../../image/certificates.go) · [Zertifikatsausgabe](../../image/smime.go) · [Anleitung](../../SMIME.md)

[Prüfbare Anforderungen](../../openspec/specs/zertifikate/spec.md)
