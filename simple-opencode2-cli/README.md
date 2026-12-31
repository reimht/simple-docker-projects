# OpenCode 2 CLI

[Architektur, OpenSpec und Prüfprotokoll](docs/README.md)

Für den lokalen Build im Projektordner `.env.example` nach `.env` kopieren und Pfade sowie API-Schlüssel eintragen. Das lokale Compose-Projekt startet ohne Hardware. Für Board, Kamera oder serielle Schnittstelle die benötigten Zusatzdateien aus `arcane/` mit `-f` ergänzen, etwa `podman-compose -f compose.yaml -f arcane/compose.circuitpy.yaml up -d`. Das Board ist dann unter `/pybadge/CIRCUITPY` erreichbar.

Für Arcane in der lokalen `.env` die Variable `GHCR_OWNER` auf den GitHub-Namen des veröffentlichenden Kontos oder der Organisation in Kleinbuchstaben setzen.

Das Image basiert auf `debian:13`. Der [offizielle V2-Installer](https://opencode.ai/v2/install) installiert OpenCode 2.6.7. Der Build prüft vor der Ausführung die SHA-256-Summe des Installers. Bei Änderungen des Skripts bricht der Build ab. Für Updates Installer prüfen, Prüfsumme und OPENCODE_VERSION im Dockerfile pflegen und ./build-test.sh ausführen. Für JavaScript-Projekte kannst du Node.js und npm bei Bedarf ergänzen. Das Image enthält Python 3 mit pip und venv, OpenSSH-Client, Git, GitHub CLI (`gh`), Make, C/C++-Compiler und weiteren üblichen Build-Werkzeugen. Dazu kommen `wget`, `curl`, `zip`, `unzip`, die FTP-Clients `ftp` und `lftp`, `ping`, `traceroute`, `nslookup`, `dig` und der Editor `nano`. Der Container läuft mit einer einstellbaren numerischen Benutzer- und Gruppen-ID ohne Root-Rechte. Es werden ausschließlich Host-Verzeichnisse eingebunden, keine benannten Docker-Volumes.

## Rootloser Betrieb mit Podman Quadlet

Im Projektordner eine private `.env` aus `.env.example` anlegen. Für `PROJECTS_PATH` und `OPENCODE_HOME_PATH` zwei getrennte, vorhandene und beschreibbare Verzeichnisse als absolute Pfade ohne Leerzeichen eintragen. Das zweite Verzeichnis speichert persönliche Einstellungen und Zugangsdaten. Nur freizugebende Projekte einbinden. Für die verwendete Modellanbindung bei Bedarf `QWEN_API_KEY` setzen.

```sh
chmod 600 .env
make build
python3 ../quadlet.py simple-opencode2-cli
systemctl --user daemon-reload
systemctl --user start simple-opencode2-cli
podman exec -it simple-opencode2-cli bash
```

Der Container wartet im Hintergrund. In der Shell unter `/projects` ins gewünschte Projekt wechseln und `opencode` aufrufen. Das Beenden der Shell lässt den Dienst weiterlaufen. Die Vorlage bindet weder das SSH-Verzeichnis des Hosts noch USB-Geräte ein. Für die Hardware-Erweiterungen steht weiterhin Compose zur Verfügung.

Bei geänderten Pfaden `python3 ../quadlet.py simple-opencode2-cli --update` und `systemctl --user daemon-reload` ausführen. Nach Änderungen an Image oder Konfiguration mit `systemctl --user restart simple-opencode2-cli` neu starten. Zuvor laufende Sitzungen beenden. [Autostart, Protokolle und Deinstallation](../README.md#rootlose-quadlets)

## Einrichtung für Podman, Arcane oder Docker Compose

1. Auf dem Docker-Host drei bestehende, separate Verzeichnisse für Projekte, das persistente Home-Verzeichnis und SSH erstellen. Die gewählte Benutzer-ID benötigt Schreibzugriff auf Projekte und Home sowie Zugriff auf SSH. Für private Schlüssel verlangt SSH restriktive Rechte (typisch SSH-Verzeichnis `700`, privater Schlüssel `600`) und passenden Eigentümer. Im SSH-Verzeichnis liegen beispielsweise `id_ed25519`, `id_ed25519.pub`, `config` und `known_hosts`; Schlüssel niemals ins Repository oder Image kopieren.
2. [arcane/compose.yaml](arcane/compose.yaml) in Arcane als Stack verwenden. Die Variablen aus [arcane/.env.example](arcane/.env.example) mit **absoluten Pfaden auf dem Docker-Host** setzen. `PUID` und `PGID` entsprechend dem Eigentümer der Verzeichnisse einstellen (auf Linux mit `id -u` und `id -g` ermitteln). UID 0 ist nicht erlaubt. Bei Docker mit User-Namespace-Remapping müssen die IDs entsprechend der Host-Zuordnung gewählt werden.
3. Stack starten. Der Container bleibt im Hintergrund aktiv. Ein Terminal in Arcane öffnen oder lokal aus dem Verzeichnis `arcane` mit eigener `.env`:

   ```sh
   podman-compose -f compose.yaml -f compose.podman.yaml up -d
   podman-compose -f compose.yaml -f compose.podman.yaml exec opencode sh
   ```

   Bei rootlosem Podman müssen `PUID` und `PGID` den IDs des ausführenden Host-Benutzers entsprechen; `compose.podman.yaml` aktiviert `keep-id` für den Zugriff auf die eingebundenen Verzeichnisse. Für Docker die zusätzliche Datei weglassen und `docker compose` verwenden. Gerätefreigaben für Kamera und seriellen Port können unter rootlosem Podman zusätzliche Gruppenrechte erfordern.

   Alle Projektordner sind unter `/projects` erreichbar. Zum Beispiel:

   ```sh
   cd /projects/mein-projekt
   opencode
   ```

OpenCode fragt beim ersten Einrichten nach einem Modellanbieter; Anmeldung und Konfiguration bleiben im eingebundenen Home-Verzeichnis erhalten. `gh auth login` richtet die GitHub-CLI bei Bedarf separat ein. Git-Identität ebenfalls nach Bedarf mit `git config --global user.name` und `user.email` setzen. Diese Daten sowie mögliche Zugangstoken befinden sich anschließend im privaten Home-Verzeichnis; dieses nicht veröffentlichen. Arcane bindet SSH_PATH schreibgeschützt ein. Die benötigten Hostschlüssel vorab unabhängig prüfen und auf dem Host in `known_hosts` eintragen. Der Container kann freigegebene Schlüssel weiterhin lesen und benutzen. Nur dedizierte Schlüssel einbinden und den SSH-Pfad außerhalb der beschreibbaren Projekte und des Home-Verzeichnisses halten.

Python-Abhängigkeiten pro Projekt in einer virtuellen Umgebung installieren:

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install PAKETNAME
```

Das Image enthält keinen laufenden SSH-Server und öffnet keine Netzwerkports. Bei Bedarf Projektprogramme selbst starten; für von außen erreichbare Dienste müssen Ports ausdrücklich in Compose ergänzt werden.

## Image bauen und testen

```sh
cd simple-opencode2-cli
./build-test.sh
```

Das Skript verwendet standardmäßig Podman; für Docker `CONTAINER_ENGINE=docker ./build-test.sh` verwenden. `make build` unterstützt dieselbe Variable. GitHub Actions verwendet Docker. Das Skript baut `simple-opencode2-cli:latest` und prüft die Werkzeuge und eine von 1000 abweichende Benutzer-ID. Für lokale Nutzung statt GHCR in der Compose-Datei dieses Image einsetzen. Der GitHub-Workflow baut und testet Änderungen, veröffentlicht erfolgreiche Builds unter `ghcr.io/<owner>/simple-opencode2-cli:latest` sowie einem eindeutigen SHA-Tag und wiederholt den Build monatlich am ersten Tag um 03:37 UTC. Er kann zusätzlich manuell gestartet werden. Das Image wird im GitHub-Workflow für `linux/amd64` gebaut. Die GHCR-Paket-Sichtbarkeit und gegebenenfalls nötige Anmeldung müssen in GitHub konfiguriert werden. Ein Workflow wird erst nach Veröffentlichung der Dateien auf GitHub aktiv; bestehende Container müssen zum Aktualisieren das neue Image herunterladen und neu erstellt werden.

## PyBadge LC: Spiele entwickeln

Das Image enthält ein kleines CircuitPython-Beispiel unter `/opt/pybadge/example` und die Werkzeuge `ffmpeg`, `v4l2-ctl` und PySerial. Hinweise für OpenCode liegen im Image unter `/opt/pybadge/README.md`. Das Beispiel zeigt ein Quadrat auf dem 160 × 128 Display und bewegt es mit dem Steuerkreuz. Es verwendet die eingebauten CircuitPython-Module `displayio` und `keypad` und berücksichtigt den Schieberegister-Anschluss der PyBadge-Tasten. Beispiel ins eigene Projektverzeichnis kopieren:

```sh
mkdir -p /projects/pybadge-spiel
cp /opt/pybadge/example/*.py /projects/pybadge-spiel/
cd /projects/pybadge-spiel
opencode
```

Beispiel für einen Auftrag an OpenCode: „Erkläre mir dieses Spiel einfach und hilf mir, einen Punkt einzubauen, den ich mit dem Quadrat einsammeln kann.“

### PyBadge verbinden und Programm übertragen

Das Beispiel benötigt CircuitPython auf dem Board; eine erkannte serielle Schnittstelle allein beweist nicht, welche Firmware installiert ist. PyBadge LC unterstützt auch MakeCode Arcade. **Kein Firmwarewechsel erfolgt automatisch.** Ein Wechsel von MakeCode zu CircuitPython ersetzt die laufende Firmware; sichere vorher gewünschte Programme und Daten. Die Einrichtung wird im [Adafruit-Leitfaden](https://learn.adafruit.com/adafruit-pybadge) erklärt. Für MakeCode Arcade bleibt der [Browser-Editor](https://arcade.makecode.com/) ein eigener Weg; das CircuitPython-Beispiel ist kein MakeCode-Projekt.

1. Board mit einem USB-Datenkabel verbinden. Unter CircuitPython sollte der Host ein Laufwerk namens `CIRCUITPY` einhängen. Den tatsächlichen Host-Pfad ermitteln, z. B. über den Dateimanager oder `findmnt -rn -S LABEL=CIRCUITPY -o TARGET`. Der Pfad muss **vor dem Start des Containers** tatsächlich eingehängt und für die gewählte UID beschreibbar sein. Bei Umstecken oder nach einem Neustart Host-Mount prüfen und Container gegebenenfalls neu erstellen; ein leerer gewöhnlicher Ordner ist kein Board.
2. In Arcane zum Haupt-Compose die zusätzliche Datei [compose.circuitpy.yaml](arcane/compose.circuitpy.yaml) hinzufügen und `CIRCUITPY_PATH` auf den eingehängten Host-Pfad setzen. Per Kommandozeile aus `arcane` mit eigener `.env`:

   ```sh
   podman-compose -f compose.yaml -f compose.podman.yaml -f compose.circuitpy.yaml up -d
   podman-compose -f compose.yaml -f compose.podman.yaml -f compose.circuitpy.yaml exec opencode sh
   ```

   Beispiel für `.env`: `CIRCUITPY_PATH=/media/DEIN_BENUTZER/CIRCUITPY`. Auf einem anderen Container-Host muss das Board dort angeschlossen und eingehängt sein.
3. Im Container zunächst vorhandene `code.py` und `game.py` auf dem Board sichern. Die folgenden Befehle **überschreiben** diese beiden Dateien und das Board startet sein Programm beim Speichern möglicherweise neu:

   ```sh
   cp /projects/pybadge-spiel/game.py /pybadge/CIRCUITPY/game.py
   cp /projects/pybadge-spiel/code.py /pybadge/CIRCUITPY/code.py
   sync
   ```

   Auf dem echten Gerät wurde dieses Beispiel noch nicht getestet. In CircuitPython kann eine Fehlermeldung im seriellen Terminal helfen.

Für die optionale serielle Konsole die [compose.serial.yaml](arcane/compose.serial.yaml) zusätzlich verwenden. `PYBADGE_SERIAL_DEVICE` ist standardmäßig `/dev/ttyACM0`, `SERIAL_GID` muss die numerische Gruppen-ID des Geräts auf dem Docker-Host sein (`stat -c '%g' /dev/ttyACM0`). Der Gerätename kann sich nach Umstecken oder Firmwarewechsel ändern; dann Konfiguration prüfen und Container neu erstellen. Anschließend im Container:

```sh
python3 -m serial.tools.miniterm /dev/ttyACM0 115200
```

Beenden mit `Strg+]`. Die serielle REPL ist abhängig von der tatsächlich installierten Firmware; `/dev/ttyACM0` allein installiert CircuitPython nicht. Auch für MakeCode-UF2-Dateien wird im Bootloader-Modus ein eigenes Laufwerk auf dem Host benötigt; die obige CircuitPython-Freigabe ersetzt keine Bootloader-Freigabe.

### Webcam für das Display

Webcam auf das Display richten und das passende Video-Gerät auf dem Docker-Host z. B. mit `v4l2-ctl --list-devices` ermitteln. Die optionale [compose.camera.yaml](arcane/compose.camera.yaml) zusätzlich verwenden. In `.env` z. B. `CAMERA_DEVICE=/dev/video0` und `CAMERA_GID=<numerische Gruppen-ID>` setzen; die ID liefert auf dem Host `stat -c '%g' /dev/video0`. Der Container muss nach dem Anschließen des Geräts gestartet oder neu erstellt werden. Kamera, serielles Gerät und CIRCUITPY können durch Kombination der entsprechenden Compose-Dateien gemeinsam eingebunden werden. Kamera und Bilddateien sind für Programme im Container zugänglich.

Im Container ein Bild aufnehmen und OpenCode übergeben:

```sh
pybadge-photo /projects/pybadge-spiel/display.jpg
cd /projects/pybadge-spiel
opencode run --file display.jpg "Was ist auf dem PyBadge-Display zu sehen?"
```

Die Kamera landet unabhängig vom gewählten Host-Gerätenamen im Container unter `/dev/video0`. `pybadge-photo` erstellt ein einzelnes JPEG; es gibt keinen automatischen Videostream und kein automatisches Sehen. Die Auswertung benötigt einen Anbieter und ein Modell mit Bildeingabe; das Foto wird dafür an den gewählten Anbieter gesendet. Bei fehlenden Rechten die Gruppen-ID und Host-Geräterechte prüfen. Für manche Kameras sind zusätzliche Formatoptionen erforderlich; `v4l2-ctl --list-formats-ext -d /dev/video0` zeigt unterstützte Formate.

### Schneller Test ohne Hardware

`make test` prüft Spiellogik, Python-Syntax und den Kamera-Aufruf ohne Board, Webcam oder Docker. Der GitHub-Workflow führt diesen schnellen Test als eigenen Job aus. `./build-test.sh` führt ihn ebenfalls aus und baut anschließend das Image; sein Containertest prüft außerdem FFmpeg mit einem künstlichen Bild. Diese Tests ersetzen keinen Test des Displays, der Tasten, USB-Übertragung oder einer echten Webcam.
