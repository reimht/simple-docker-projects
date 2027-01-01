# Schlüssel lokal verwalten und nur öffentliche Zertifikate ausgeben

## Purpose

Der Agent soll Empfängern das öffentliche Zertifikat zusenden können. Das Versandtoken darf keinen Export privater Schlüssel erlauben. Schlüsselverwaltung und Empfängerimport erfolgen lokal. Die optionale Zertifikatausgabe verwendet den optional öffentlichen HTTP-Pfad und erweitert die Werkzeugliste nicht.

[ADR 0006](../../../docs/adr/0006-zertifikate.md)

## Requirements

### Requirement: Zertifikatausgabe

Der Dienst SHALL den Export des öffentlichen Zertifikats nur bei aktivierter Option und erfolgreicher Anmeldung anbieten.

#### Scenario: HTTP-Export

- **WHEN** CERTIFICATE_ENDPOINT aktiv ist und ein gültiges Signaturzertifikat vorliegt
- **THEN** kann der autorisierte Client das öffentliche DER-Zertifikat über /certificate.cer lesen. MCP stellt keine Zertifikatsressourcen bereit.

#### Scenario: Ohne Anmeldung

- **WHEN** der Export aktiviert ist, CERTIFICATE_REQUIRE_AUTH=true gilt und der HTTP-Anfrage das Token fehlt
- **THEN** antwortet der Server mit HTTP 401.

### Requirement: Schlüsselsicherung

Das lokale Backup SHALL das aktive Paar passwortgeschützt in eine neue Datei schreiben.

#### Scenario: Zielkonflikt

- **WHEN** die angegebene Datei existiert
- **THEN** bricht der Export ohne Überschreiben ab.

#### Scenario: Schlüsselwechsel

- **WHEN** ein anderes vorhandenes Zertifikat per Fingerabdruck aktiviert wird
- **THEN** bleibt das vorherige Paar lokal erhalten.

### Requirement: Lokale Geräteverwaltung

Der Dienst SHALL ein eigenes Paar nur bei aktivierter Erstausstellung und fehlendem Bestand erzeugen. Der Dienst aktualisiert `public/certificate.cer` im Zertifikatsordner. `GET /certificate.cer` ist optional und nur bei `CERTIFICATE_REQUIRE_AUTH=false` ohne Token zugänglich. Änderungen im Vertrauensordner gelten ab der nächsten Prüfung.

#### Scenario: Neustart

- **WHEN** ein eigenes Schlüsselpaar vorhanden ist
- **THEN** bleibt dessen Fingerabdruck erhalten

#### Scenario: Zwei Geräte

- **WHEN** zwei gültige Gerätezertifikate zur selben Ordneradresse gehören
- **THEN** berücksichtigt der Dienst beide zusätzlich zu den bisherigen lokalen Zuordnungen
