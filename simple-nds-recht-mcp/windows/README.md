# NDS-Recht MCP für Windows x64

Podman bleibt die Standardinstallation. Die portable Ausgabe enthält Python, die Serverbibliotheken und ein kleines Tray-Programm. Sie benötigt weder WSL noch eine lokale Python-Installation. Die EXE ist unsigniert.

1. Das ZIP vollständig in einen kurzen privaten Ordner entpacken, etwa unter dem eigenen Benutzerprofil. Die Unterordner app und runtime müssen neben der EXE bleiben.
2. simple-nds-recht-mcp.exe starten. Der erste Start erzeugt data/config/.env mit zufälligem Token, öffnet den Editor und beendet sich. NI_RECHT_BASIS_URL als HTTPS-Adresse des Quellportals eintragen. Für PDF-Anlagen bei Bedarf NI_RECHT_PDF_HOST ergänzen. UTF-8 verwenden.
3. Speichern und erneut starten. Linksklick auf das Symbol zeigt Status und Anzahl konfigurierter Vorschriften. Rechtsklick öffnet das Menü für Konfiguration und Beenden. Nach Änderungen neu starten.
4. MCP unter http://127.0.0.1:8004/mcp mit Bearer-Token aus der Konfiguration verbinden. Im Browser http://127.0.0.1:8004/ öffnen und bei der Anmeldung einen beliebigen Benutzernamen und das Token als Passwort eingeben. MCP_PORT ändert den Port. Zugriff nur vom eigenen Rechner.

Beim Start findet kein Sammelabruf statt. Den Archivimport über MCP wie in LIESMICH.md beschrieben starten. Vor dem Beenden laufende Importe abschließen lassen. Das Archiv liegt standardmäßig unter data/nds-recht, die Sammlung unter data/lesefassungen. Bei Fehlern data/service.log prüfen. Für Updates beenden und den privaten Ordner data erhalten. Nie gleichzeitig aus mehreren Instanzen in dasselbe Archiv schreiben.

## Build

Im vollständigen Repository mit Python 3.13, pip und Go 1.26 aus diesem Projektordner ausführen.

```sh
python windows/build.py
```

ZIP und SHA-256 liegen unter ../dist. Der Build prüft die eingebettete Python-Laufzeit anhand einer festgelegten Prüfsumme. Die Bibliotheken stammen aus requirements.txt, ergänzt um Zeitzonendaten, pywin32 und Windows-Konsolenunterstützung. Die Tray-Steuerung kommt aus ../windows/tray_windows.go. Das Paket enthält keine privaten Daten und keine Referenzsammlung.
