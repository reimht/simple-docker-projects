# Zustand und Schlüssel gemeinsam verschlüsselt sichern

## Purpose

Bei Verlust des Verarbeitungsstands könnten Nachrichten erneut zugestellt werden. Zertifikate und Schlüssel dürfen nicht ungeschützt ins Backup gelangen. Der gestoppte Dienst sichert Datenbank und Zertifikate in einem age-verschlüsselten Archiv. Nachrichten können mit --with-messages eingeschlossen werden. Restore prüft das Archiv und verlangt ein leeres Ziel.

[ADR 0007](../../../docs/adr/0007-wiederherstellung.md)

## Requirements

### Requirement: Backup

Der Dienst SHALL Sicherungen vor Überschreiben und unverschlüsselter Ablage schützen.

#### Scenario: Kurzes Passwort

- **WHEN** die Passwortdatei weniger als 16 Byte nach Entfernen der Zeilenenden liefert
- **THEN** wird keine Sicherung angelegt.

#### Scenario: Vorhandenes Ziel

- **WHEN** die Sicherungsdatei schon existiert
- **THEN** bleibt sie unverändert.

### Requirement: Wiederanlauf

Der Dienst SHALL einen erkennbaren Zustandsverlust melden.

#### Scenario: Initialisierte Instanz

- **WHEN** .initialized vorhanden ist und die Datenbank fehlt
- **THEN** erfolgt keine stille Neuinitialisierung.

#### Scenario: Wiederherstellung

- **WHEN** das Restore-Ziel bereits Daten enthält
- **THEN** wird die Übernahme abgebrochen.
