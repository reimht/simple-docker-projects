# Board, seriellen Anschluss und Kamera einzeln freigeben

## Purpose

Die CLI wird auch ohne angeschlossene Geräte eingesetzt. Für ein Foto, eine serielle Sitzung und die Übertragung von Dateien sind unterschiedliche Zugriffe nötig. Separate Compose-Dateien ergänzen das eingehängte CIRCUITPY-Verzeichnis, ein serielles Gerät oder eine Kamera. pybadge-photo nimmt über FFmpeg genau ein Bild auf.

[ADR 0005](../../../docs/adr/0005-geraete.md)

## Requirements

### Requirement: Optionale Freigaben

Eine Compose-Erweiterung SHALL nur die jeweilige Hardware ergänzen.

#### Scenario: Serieller Port

- **WHEN** nur die serielle Erweiterung aktiviert ist
- **THEN** wird das konfigurierte Gerät nach /dev/ttyACM0 durchgereicht und keine Kamera ergänzt.

#### Scenario: Kamera

- **WHEN** die Kamera-Erweiterung ohne CAMERA_GID aktiviert wird
- **THEN** verlangt Compose die Gerätegruppe.

### Requirement: Foto

Das Foto-Skript SHALL Geräte vor dem Aufruf von FFmpeg prüfen.

#### Scenario: Gerät fehlt

- **WHEN** der angegebene Pfad kein Zeichengerät ist
- **THEN** endet der Aufruf mit Fehler vor der Aufnahme.

#### Scenario: Eigener Zielpfad

- **WHEN** ein gültiges Gerät und ein Ausgabepfad übergeben werden
- **THEN** erhält FFmpeg diese Werte und die Vorgabe für genau ein Bild.

### Requirement: Hardwarefreies Beispiel

Das mitgelieferte Bewegungsbeispiel SHALL ohne Hardware testbar bleiben.

#### Scenario: Bildschirmrand

- **WHEN** eine Bewegung das Objekt über den sichtbaren Bereich führen würde
- **THEN** bleibt es innerhalb der Displaygrenzen.
