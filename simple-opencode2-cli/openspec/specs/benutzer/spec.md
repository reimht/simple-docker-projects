# Numerische Benutzer ohne Root-Rechte unterstützen

## Purpose

Bei Bind-Mounts entscheiden die Benutzer- und Gruppenkennungen des Hosts über die Schreibrechte. SSH und weitere Werkzeuge benötigen für diese IDs einen auflösbaren Benutzernamen. Der Einstiegspunkt lehnt UID 0 ab und legt temporäre Benutzer- und Gruppendateien für libnss_wrapper an. Die Standard-ID im Image ist 1000. Das Programm übernimmt den gestarteten Befehl mit exec.

[ADR 0002](../../../docs/adr/0002-benutzer.md)

## Requirements

### Requirement: Prozessidentität

Der reguläre Einstiegspunkt SHALL den Start als UID 0 verhindern.

#### Scenario: Unzulässige ID

- **WHEN** die effektive UID null ist
- **THEN** bricht der Einstiegspunkt vor dem angeforderten Befehl mit Fehler ab.

#### Scenario: Freie ID

- **WHEN** das Image mit UID und GID 12345 ausgeführt wird
- **THEN** bleiben beide Kennungen erhalten und getent passwd kann den Benutzer auflösen.

### Requirement: Gruppen und Home

Der Einstiegspunkt SHALL das konfigurierte Home für die effektive Benutzerkennung bereitstellen.

#### Scenario: Temporärer Kontoeintrag

- **WHEN** die Benutzerzuordnung erzeugt wird
- **THEN** enthält der Eintrag das konfigurierte HOME und die effektive GID.
