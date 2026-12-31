# Projektdateien und persönliche CLI-Daten getrennt einbinden

## Purpose

Die CLI benötigt Zugriff auf ausgewählte Projekte und dauerhafte persönliche Einstellungen. Manche Projekte benötigen zusätzlich Hardware. Die Standardinstallation verwendet getrennte Host-Verzeichnisse für Projekte und das CLI-Home. Der Prozess läuft ohne Root-Rechte. Hardware wird über optionale Compose-Erweiterungen eingebunden.

[Architekturentscheidung 0001](../../../docs/adr/0001-arbeitsumgebung.md)

## Requirements

### Requirement: Dauerhafte Ablage

Die CLI SHALL im Standardbetrieb getrennte Einbindungen für Projekte und persönliche Daten verwenden.

#### Scenario: Container ersetzen

- **WHEN** der Container mit denselben Host-Pfaden neu erstellt wird
- **THEN** bleiben die zuvor gespeicherten Projekte und Einstellungen verfügbar.

### Requirement: Minimale Gerätefreigabe

Die Standardkonfiguration SHALL ohne zusätzliche Hardware und ohne Root-Rechte funktionieren.

#### Scenario: Start ohne Erweiterungen

- **WHEN** die Standardvorlage ohne Hardware-Erweiterung gestartet wird
- **THEN** läuft die CLI mit einer Benutzer-ID ungleich null und benötigt kein angeschlossenes Board.

#### Scenario: Board zuschalten

- **WHEN** die CIRCUITPY-Erweiterung mit korrekt eingebundenem Board aktiviert wird
- **THEN** ist das Board unter /pybadge/CIRCUITPY erreichbar.
