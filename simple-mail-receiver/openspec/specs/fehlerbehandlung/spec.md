# Fehler speichern und gezielte Wiederholungen ermöglichen

## Purpose

Ein Agent muss nach einem Verarbeitungsfehler nachvollziehen können, welche Nachricht betroffen ist und was er korrigieren kann. Eine automatische Antwort an die From-Adresse ist unerwünscht. Der Receiver speichert Fehlercode, Beschreibung, Handlungshinweis und Versuche. Eine optionale Benachrichtigung delegiert er per send_message an den separaten Sender mit festem administrativem Ziel.

[ADR 0008](../../../docs/adr/0008-fehlerbehandlung.md)

## Requirements

### Requirement: Wiederholung

Der Receiver SHALL automatische Wiederholungen begrenzen und persistierte Fehler abfragbar halten.

#### Scenario: Limit ausgeschöpft

- **WHEN** der Versuchszähler RETRY_MAX übersteigt
- **THEN** wird für diesen Fehler kein nächster automatischer Wiederholungstermin gesetzt.

#### Scenario: Postfachkennung geändert

- **WHEN** UIDVALIDITY_CHANGED auftritt
- **THEN** unterbleibt ein automatischer Wiederholungstermin auch bei verbleibenden Versuchen.

#### Scenario: Manuelles retry

- **WHEN** ein gespeicherter Fehler bei freier Verarbeitungssperre zurückgesetzt wird
- **THEN** wird ein neuer Abruf angefordert.

### Requirement: Benachrichtigung

Der Receiver SHALL bei aktivierter Benachrichtigung ausschließlich ERROR_RECIPIENT als Ziel der Fehlermail verwenden.

#### Scenario: Erster Nachrichtenfehler

- **WHEN** eine konkrete Nachricht erstmals wegen eines fehlenden Schlüssels scheitert
- **THEN** wird dem Sender eine Meldung mit ID, Fehlercode und Handlungshinweis übergeben.

#### Scenario: Verbindungsfehler

- **WHEN** der IMAP-Verbindungsaufbau ohne Nachrichten-UID scheitert
- **THEN** ist der Fehler abfragbar und es erfolgt keine Fehlermail.

#### Scenario: Wiederholung

- **WHEN** derselbe gespeicherte Fehler erneut auftritt
- **THEN** wird innerhalb der Fehlerfolge keine weitere Benachrichtigung gesendet.
