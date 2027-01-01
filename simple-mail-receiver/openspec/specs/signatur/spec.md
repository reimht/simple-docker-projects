# Entschlüsselung, Signatur und Vertrauen trennen

## Purpose

Eine freigegebene From-Adresse allein belegt keine Identität. Verschlüsselung und Signierung können unabhängig eingesetzt werden. Der Receiver meldet encrypted, signed, signature und signature_trust getrennt. Zur Prüfung dienen die Systemvertrauenskette oder an eine Adresse gebundene SHA-256-Fingerabdrücke. Für S/MIME nutzt er OpenSSL.

[ADR 0004](../../../docs/adr/0004-signatur.md)

## Requirements

### Requirement: Prüfmodus

Der Dienst SHALL die Signaturregel getrennt von ALLOW_UNENCRYPTED anwenden.

#### Scenario: Nur Erkennung

- **WHEN** off aktiv ist und eine Signatur erkannt wird
- **THEN** belegt signed allein keine gültige Signatur.

#### Scenario: Bericht

- **WHEN** report aktiv ist und eine ansonsten zulässige Nachricht unsigniert ist
- **THEN** darf sie mit entsprechendem Befund übergeben werden.

#### Scenario: Pflicht

- **WHEN** require aktiv ist und das Signaturzertifikat nicht zur Absenderadresse passt
- **THEN** unterbleibt die Übernahme.

### Requirement: Vertrauensweg

Der Receiver SHALL die Herkunft der Vertrauensentscheidung ausweisen.

#### Scenario: Interne Freigabe

- **WHEN** eine gültige passende Signatur nur über den bestätigten Fingerabdruck akzeptiert wird
- **THEN** lautet signature_trust internal.

#### Scenario: Beide Wege

- **WHEN** Systemprüfung und interne Freigabe erfolgreich sind
- **THEN** hat system Vorrang.

#### Scenario: Entschlüsselung

- **WHEN** eine unsignierte Nachricht erfolgreich entschlüsselt wurde
- **THEN** ist encrypted wahr und signed falsch.

### Requirement: Lokale Geräteverwaltung

Der Dienst SHALL ein eigenes Paar nur bei aktivierter Erstausstellung und fehlendem Bestand erzeugen. Der Dienst aktualisiert `public/certificate.cer` im Zertifikatsordner. `GET /certificate.cer` ist optional und nur bei `CERTIFICATE_REQUIRE_AUTH=false` ohne Token zugänglich. Änderungen im Vertrauensordner gelten ab der nächsten Prüfung.

#### Scenario: Neustart

- **WHEN** ein eigenes Schlüsselpaar vorhanden ist
- **THEN** bleibt dessen Fingerabdruck erhalten

#### Scenario: Zwei Geräte

- **WHEN** zwei gültige Gerätezertifikate zur selben Ordneradresse gehören
- **THEN** berücksichtigt der Dienst beide zusätzlich zu den bisherigen lokalen Zuordnungen
