# ADR 0003 – S/MIME vor dem Versand vollständig vorbereiten

**Status** Angenommen. Bestehende Umsetzung am 31.12.2026 dokumentiert.

## Ausgangslage

Transportverschlüsselung allein schützt Inhalte nur auf der jeweiligen Verbindung. Eine gemeinsame verschlüsselte Kopie kann Blindempfänger über Zertifikatskennungen offenlegen.

## Entscheidung

Signatur und Verschlüsselung sind getrennt konfigurierbar. OpenSSL signiert zuerst die MIME-Einheit und verschlüsselt danach. Jeder verschlüsselte Blindempfänger erhält eine eigene Kopie.

## Folgen und Grenzen

Betreff und äußere Kopfzeilen bleiben sichtbar. Fehlende Zertifikate blockieren den Auftrag. Mehrere SMTP-Transaktionen können unterschiedliche Ergebnisse haben.

## Nachweis

[S/MIME](../../SMIME.md) · [Verarbeitung](../../image/smime.go) · [Tests](../../image/smime_test.go)

[Prüfbare Anforderungen](../../openspec/specs/smime/spec.md)
