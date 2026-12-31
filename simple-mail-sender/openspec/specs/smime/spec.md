# S/MIME vor dem Versand vollständig vorbereiten

## Purpose

Transportverschlüsselung allein schützt Inhalte nur auf der jeweiligen Verbindung. Eine gemeinsame verschlüsselte Kopie kann Blindempfänger über Zertifikatskennungen offenlegen. Signatur und Verschlüsselung sind getrennt konfigurierbar. OpenSSL signiert zuerst die MIME-Einheit und verschlüsselt danach. Jeder verschlüsselte Blindempfänger erhält eine eigene Kopie.

[ADR 0003](../../../docs/adr/0003-smime.md)

## Requirements

### Requirement: Schutzmodus

Der Dienst SHALL off, optional und required für Signatur und Verschlüsselung unabhängig anwenden.

#### Scenario: Deaktiviert

- **WHEN** eine deaktivierte Funktion ausdrücklich angefordert wird
- **THEN** wird der Versand mit SMIME_DISABLED abgelehnt.

#### Scenario: Pflicht

- **WHEN** Verschlüsselung required ist und der Auftrag encrypt auf false setzt
- **THEN** bleibt die Verschlüsselung vorgeschrieben.

### Requirement: Zertifikate und Blindkopien

Der Sender SHALL alle geschützten Kopien vor der ersten Übergabe vorbereiten.

#### Scenario: Zertifikat fehlt

- **WHEN** für einen verschlüsselten BCC-Empfänger kein Zertifikat hinterlegt ist
- **THEN** geht auch die sichtbare Kopie nicht an SMTP.

#### Scenario: Getrennte Empfänger

- **WHEN** ein sichtbarer und ein blinder Empfänger verschlüsselt beliefert werden
- **THEN** ist der Blindempfänger weder im sichtbaren Header noch Ziel der sichtbaren Verschlüsselung.

#### Scenario: Kombination

- **WHEN** beide Schutzfunktionen aktiv sind
- **THEN** enthält die entschlüsselte Kopie die signierte MIME-Einheit.
