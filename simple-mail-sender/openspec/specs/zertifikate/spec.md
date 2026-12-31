# Schlüssel lokal verwalten und nur öffentliche Zertifikate ausgeben

## Purpose

Der Agent soll Empfängern das öffentliche Zertifikat zusenden können. Das Versandtoken darf keinen Export privater Schlüssel erlauben. Schlüsselverwaltung und Empfängerimport erfolgen lokal. Die optionale Zertifikatausgabe verwendet den authentifizierten HTTP-Pfad oder eine MCP-Ressource und erweitert die Werkzeugliste nicht.

[ADR 0006](../../../docs/adr/0006-zertifikate.md)

## Requirements

### Requirement: Zertifikatausgabe

Der Dienst SHALL den Export des öffentlichen Zertifikats nur bei aktivierter Option und erfolgreicher Anmeldung anbieten.

#### Scenario: Ressource

- **WHEN** CERTIFICATE_ENDPOINT aktiv ist und ein gültiges Signaturzertifikat vorliegt
- **THEN** kann der autorisierte Client das öffentliche DER-Zertifikat über /certificate.cer oder Base64 über smime://sender/certificate.cer lesen.

#### Scenario: Ohne Anmeldung

- **WHEN** das Zertifikat aktiviert ist und der HTTP-Anfrage das Token fehlt
- **THEN** antwortet der Server mit HTTP 401.

### Requirement: Schlüsselsicherung

Das lokale Backup SHALL das aktive Paar passwortgeschützt in eine neue Datei schreiben.

#### Scenario: Zielkonflikt

- **WHEN** die angegebene Datei existiert
- **THEN** bricht der Export ohne Überschreiben ab.

#### Scenario: Schlüsselwechsel

- **WHEN** ein anderes vorhandenes Zertifikat per Fingerabdruck aktiviert wird
- **THEN** bleibt das vorherige Paar lokal erhalten.
