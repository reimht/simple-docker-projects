# Portalzugriffe begrenzen und Quellseiten getrennt speichern

## Purpose

Historische und aktuelle Dokumente werden unterschiedlich häufig geändert. Eine große Abfrage darf den Anbieter nicht mit parallelen Anfragen belasten. Der Server liest die Basisadresse aus der Konfiguration, begrenzt die Dokumentpfade auf bekannte ID-Formen und serialisiert Abrufe. Der Abrufcache liegt unter seiten, die Originale für das Archiv unter roh.

[ADR 0002](../../../docs/adr/0002-quellenabruf.md)

## Requirements

### Requirement: Abrufgrenze

Der Dokumentabruf SHALL nur Dokument- oder cite-IDs an der eingestellten Basisadresse zulassen.

#### Scenario: Unzulässiger Pfad

- **WHEN** statt einer ID eine fremde URL übergeben wird
- **THEN** erfolgt keine Dokumentanfrage.

#### Scenario: Ablehnung

- **WHEN** das Portal HTTP 429 liefert
- **THEN** stoppt der Abruf und die gespeicherte Abrufpause bleibt nach Neustart wirksam.

### Requirement: Cache

Der Server SHALL im Offline-Modus ausschließlich den lokalen Abrufcache verwenden.

#### Scenario: Fehlender Eintrag

- **WHEN** eine angeforderte Seite lokal fehlt
- **THEN** wird die fehlende Cachefassung gemeldet und keine Netzabfrage gestartet.

#### Scenario: Zwischenspeicher

- **WHEN** eine frische Seite ohne erzwungenen Neuabruf angefordert wird
- **THEN** wird der gespeicherte Stand verwendet.
