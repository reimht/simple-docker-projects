# ADR 0004 – Entschlüsselung, Signatur und Vertrauen trennen

**Status** Angenommen. Bestehende Umsetzung am 31.12.2026 dokumentiert.

## Ausgangslage

Eine freigegebene From-Adresse allein belegt keine Identität. Verschlüsselung und Signierung können unabhängig eingesetzt werden.

## Entscheidung

Der Receiver meldet encrypted, signed, signature und signature_trust getrennt. Zur Prüfung dienen die Systemvertrauenskette oder an eine Adresse gebundene SHA-256-Fingerabdrücke. Für S/MIME nutzt er OpenSSL.

## Folgen und Grenzen

Eine intern installierte CA kann system ergeben. Das Feld ist kein Nachweis einer weltweit anerkannten Zertifizierungsstelle. Interne Fingerabdrücke müssen unabhängig bestätigt werden. Entschlüsselte Dateien benötigen lokalen Zugriffsschutz.

## Nachweis

[Signaturprüfung](../../image/signature.go) · [TestSignaturePolicy](../../image/signature_test.go)

[Prüfbare Anforderungen](../../openspec/specs/signatur/spec.md)
