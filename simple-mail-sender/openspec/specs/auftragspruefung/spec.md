# Aufträge vor der SMTP-Verbindung prüfen

## Purpose

Ein Client kann mehrere Empfänger und Dateien in einem Auftrag kombinieren. Die Größe des HTTP-Aufrufs und der fertigen MIME-Nachricht kann erheblich abweichen. Der Sender prüft den HTTP-Zugriff, die Nachrichtenfelder, die Empfänger und die Größenlimits in getrennten Schritten. Die Serverkonfiguration legt die Absenderadresse fest. Das Stundenlimit zählt geprüfte Aufträge vor der S/MIME-Verarbeitung.

[ADR 0002](../../../docs/adr/0002-auftragspruefung.md)

## Requirements

### Requirement: HTTP-Grenze

Der Dienst SHALL die Anleitung ohne Zugangsdaten ausliefern und den Versand gesondert absichern.

#### Scenario: Anleitung

- **WHEN** GET /skill.md ohne Token eintrifft
- **THEN** wird die statische Anleitung zurückgegeben.

#### Scenario: Browser-Origin

- **WHEN** ein authentifizierter POST an /mcp einen nicht leeren Origin-Header enthält
- **THEN** antwortet der Dienst mit HTTP 403.

#### Scenario: Zu großer Request

- **WHEN** der JSON-Body das HTTP-Limit überschreitet
- **THEN** antwortet der Dienst mit HTTP 413.

### Requirement: Nachrichtenformat

Die Verarbeitung SHALL die Absenderadresse beibehalten und die MIME-Struktur vor dem Versand aufbauen.

#### Scenario: Anzeigename

- **WHEN** fromName gesetzt ist
- **THEN** ändert sich nur der Anzeigename der konfigurierten Absenderadresse.

#### Scenario: Zwei Darstellungen

- **WHEN** body und htmlBody vorliegen
- **THEN** enthält multipart/alternative zuerst Text und dann HTML.

#### Scenario: Fehlender Inhalt

- **WHEN** bei einem Anhang das Feld content fehlt
- **THEN** scheitert der Auftrag vor SMTP.

### Requirement: Stundenlimit

Der Sender SHALL maximal MAX_MAILS_PER_HOUR Aufträge im gleitenden Stundenfenster pro Prozess reservieren.

#### Scenario: Parallelzugriff

- **WHEN** zwei Aufträge gleichzeitig den letzten freien Platz beanspruchen
- **THEN** gelangt höchstens einer zu SMTP.

#### Scenario: Grenze erreicht

- **WHEN** ein geprüfter Auftrag keinen Platz erhält
- **THEN** wird vor Signatur und Verschlüsselung mit RATE_LIMIT_EXCEEDED abgebrochen.
