# Mail im Windows-Infobereich

Podman bleibt die Standardinstallation. Die zusätzliche portable Variante läuft auf Windows 11 x64 in einer angemeldeten Sitzung. Kein WSL, Installer, Autostart oder Administratorzugriff erforderlich. Die EXE ist unsigniert. Windows kann beim Start warnen.

## Erste Schritte

1. Im GitHub-Actions-Lauf „Mail Windows x64“ das Artefakt entpacken. Den SHA-256-Wert des gewünschten inneren ZIP mit der zugehörigen .sha256 vergleichen. In PowerShell etwa `Get-FileHash .\simple-mail-sender-windows-amd64.zip` ausführen. Die Prüfsumme allein belegt keine Herkunft.
2. Jedes ZIP vollständig in einen eigenen privaten Ordner unter dem Benutzerprofil entpacken. Schreibrechte für andere Benutzer ausschließen. Der Ordner enthält später Passwörter, Schlüssel und gegebenenfalls Nachrichten. Keinen Netz-, Cloud- oder Downloadordner verwenden.
3. EXE starten. Beim ersten Start erzeugt sie eine .env mit zufälligem Token, öffnet den Editor und beendet sich. Die .env.example dient nur zum Nachschlagen. UTF-8 verwenden, ein NAME=Wert je Zeile, ohne Anführungszeichen. Leerzeichen im Wert bleiben erhalten. Relative Pfade beginnen beim Programmordner.
4. Beim Sender SMTP_HOST, SMTP_USER, SMTP_PASSWORD, MAIL_FROM und ALLOWED_TO anpassen. Beim Receiver IMAP_HOST, IMAP_USER, IMAP_PASSWORD und ALLOWED_FROM setzen. Für Passwortdateien den zugehörigen direkten Wert leeren. Der Empfang startet standardmäßig erst bei einer Anfrage. Für regelmäßigen Abruf etwa FETCH_INTERVAL_MINUTES=5 setzen.
5. Speichern und EXE erneut starten. Linksklick zeigt den Status. Rechtsklick öffnet das Menü für Status, Konfiguration und Beenden. Nach Änderungen beenden und neu starten. Bei fehlendem Symbol auch den ausgeblendeten Infobereich und service.log prüfen.

Der Sender lauscht auf 127.0.0.1 Port 8002, der Receiver auf Port 8003. Die Ports sind konfigurierbar. Die API benötigt weiterhin den jeweiligen Bearer-Token. Eine aktive HTTP-Schnittstelle bestätigt keine SMTP-Anmeldung. IMAP kann zwischen Abrufen getrennt sein.

Die Dienstoptionen und Zertifikatsbefehle der beiden Projektanleitungen gelten weiterhin. Für CLI-Aufrufe der GUI-Datei in PowerShell beispielsweise `Start-Process .\simple-mail-receiver.exe -ArgumentList 'certificate','list' -Wait -RedirectStandardOutput .\liste.json` verwenden. Daten liegen in data neben der EXE. Vor Backup, Restore und Updates beenden. Beim Update .env und data erhalten und neue Optionen abgleichen. Dateien werden synchronisiert, unter Windows entfällt die zusätzliche Synchronisation des Verzeichnisses.

## Build und Prüfung

Aus dem Repository-Stamm mit Go 1.26 und Python 3.14 ausführen. Unter Linux mit älterem Python wird zusätzlich zstd benötigt.

```sh
python windows/build.py sender
python windows/build.py receiver
```

Der Build kombiniert den jeweiligen Dienst mit den gemeinsamen Windows-Dateien in einem temporären Verzeichnis. Er überprüft die SHA-256 des [OpenSSL-Pakets von MSYS2](https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-openssl), übernimmt nur EXE, zwei DLLs und Lizenz und legt die Pakete unter dist ab. Für Updates URL, Prüfsumme, Dateiliste und Versionstest zusammen prüfen. Die Lizenzen der eingebundenen Komponenten liegen in licenses.

GitHub Actions baut bei Änderungen auf main, monatlich und manuell. Der Windows-Runner prüft Win32-Strukturgrößen, Speicherabfrage, OpenSSL und die S/MIME-Tests beider Programme. Bei veröffentlichten Releases mit dem Tag-Präfix mail-v werden ZIPs und Prüfsummen angehängt. Die Container haben eigene Workflows.

Manueller Test am Desktop vor produktivem Einsatz: Ersteinrichtung, Symbol nach Explorer-Neustart, Status, Editor und Beenden prüfen. Danach den Port erneut verwenden und mit einem Testpostfach senden und abrufen.

## Gemeinsames Windows-Release

Am Ersten jedes Monats ab 05:35 UTC baut „Windows Monatsrelease“ Sender, Receiver und NDS-Recht aus demselben Commit. Erst nach den Windows-Tests und der Prüfung der drei ZIPs samt Prüfsummen veröffentlicht GitHub die Dateien unter **Releases**. Die separaten Builds bei Änderungen bleiben als kurzlebige Testartefakte verfügbar.

Für einen erneuten Versuch im laufenden Monat unter Actions den Workflow „Windows Monatsrelease“ auf main starten. Ein bereits veröffentlichtes Monatsrelease bleibt erhalten. Auch bei Änderungen am Release-Workflow auf main wird eine noch fehlende Monatsausgabe gebaut. Für den Release-Job genügt das automatische GitHub-Token. Die Container werden unabhängig davon veröffentlicht.
