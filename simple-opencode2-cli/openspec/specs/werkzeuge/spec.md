# CLI und Entwicklungswerkzeuge im Image bündeln

## Purpose

Projekte benötigen dieselben Grundwerkzeuge, aber unterschiedliche Python-Bibliotheken. Persönliche Einstellungen dürfen nicht im Build-Kontext landen. Das Debian-Image installiert die festgelegte CLI-Version über den per SHA-256 geprüften V2-Installer und stellt opencode sowie opencode2 bereit. Die Image-Vorgabe für pip verlangt eine virtuelle Umgebung. Die Positivliste des Build-Kontexts beschränkt die übernommenen Projektdateien.

[ADR 0004](../../../docs/adr/0004-werkzeuge.md)

## Requirements

### Requirement: Werkzeugbestand

Das Image SHALL die CLI und lokale Entwicklungswerkzeuge als normaler Benutzer bereitstellen.

#### Scenario: Versionsprüfung

- **WHEN** der Image-Test opencode und opencode2 mit --version aufruft
- **THEN** melden beide die im Dockerfile festgelegte Version.

#### Scenario: Python

- **WHEN** pip ohne aktive virtuelle Umgebung mit unveränderter Image-Konfiguration installieren soll
- **THEN** verlangt pip eine virtuelle Umgebung.

### Requirement: Privater Zustand

Der Build SHALL die eingebundenen Projekte und das persönliche Home aus dem Image-Kontext heraushalten.

#### Scenario: Lokale Dateien

- **WHEN** unter projects oder opencode-home private Dateien liegen
- **THEN** werden diese über die Ausschlussregeln nicht in den Build-Kontext übernommen.
