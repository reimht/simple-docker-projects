# ni-recht-mcp

[Architektur, OpenSpec und Prüfprotokoll](docs/README.md)

[Optionale portable Windows-Version mit Tray-Symbol](windows/README.md)

Niedersächsisches Schulrecht zu einem Stichtag, als MCP-Server und als Webseite zum Gegenlesen.

Das Projekt ist unabhängig und kein amtliches Angebot.

Für Arcane gibt es eine [eigene Einrichtung mit Git-Sync](arcane/README.md) und eine [Variablenvorlage für alle 21 Vorschriften](arcane/.env.example).

## 1. Starten

Im Projektordner das Token erzeugen und den Datenordner anlegen:

```
cd simple-nds-recht-mcp  # vom Stamm des Repositorys aus
mkdir -p -m 700 data/config data/nds-recht data/lesefassungen
(umask 077; set -C; sed "s/^TOKEN=.*/TOKEN=$(openssl rand -hex 32)/" .env.example > data/config/.env)
```

In `data/config/.env` die Basisadresse des Quellsystems bei `NI_RECHT_BASIS_URL` eintragen. Bei einer bestehenden Installation die Zeilen mit `VORSCHRIFT_` aus `.env.example` einmalig übernehmen, falls sie fehlen.

Beim Umstieg von einer bisherigen Installation den alten Dienst vor dem Start des neuen Dienstes stoppen, damit Port 8000 frei ist. In der bestehenden Konfiguration den Schlüssel für die Quelladresse in `NI_RECHT_BASIS_URL` umbenennen. Für Compose den vorhandenen Archivpfad als `NI_RECHT_DATEN` eintragen. Für Quadlet beim Installieren denselben Pfad verwenden.

### Mit Podman (empfohlen, ohne root, ab Version 4.4)

```
podman build -t ni-recht-mcp .
mkdir -p ~/.config/containers/systemd
archiv=$(sed -n 's/^NI_RECHT_DATEN=//p' data/config/.env)
sed -e "s|@PROJEKT@|$(pwd -P)|g" -e "s|@ARCHIV@|$(realpath "${archiv:-./data/nds-recht}")|" ni-recht-mcp.container > ~/.config/containers/systemd/ni-recht-mcp.container
systemctl --user daemon-reload
systemctl --user start ni-recht-mcp
sudo loginctl enable-linger $USER      # läuft auch ohne Anmeldung und nach Neustart
curl http://127.0.0.1:8000/gesund      # muss "ok" zeigen
```

`systemctl enable` ist nicht nötig, der Autostart steht in der Datei. Protokoll: `podman logs ni-recht-mcp`.

Den Archivpfad ohne Anführungszeichen eintragen. Bei einem anderen Projektstandort `EnvironmentFile` anpassen. Nach Pfadänderungen die Vorlage erneut installieren und `systemctl --user daemon-reload` ausführen.

### Mit Docker

```
NI_RECHT_UID=$(id -u) NI_RECHT_GID=$(id -g) docker compose --env-file data/config/.env -f compose.yaml up -d --build
curl http://127.0.0.1:8000/gesund
```

Für rootloses Podman mit Compose:

```sh
podman-compose --env-file data/config/.env -f compose.yaml -f compose.podman.yaml up -d --build
curl http://127.0.0.1:8000/gesund
```

Die zweite Datei ordnet dem Containerbenutzer die Rechte des Host-Benutzers zu. `podman-compose` funktioniert direkt ohne Podman-Socket. Den Token für den MCP-Client findest du in der lokalen `data/config/.env`.

### Nach außen

Der Container ist nur lokal auf Port 8000 erreichbar. Nach außen geht es über deinen Webserver mit HTTPS auf Port 443. Andere Ports kann Claude nicht ansprechen.

**Caddy**

```
recht.example.de {
    reverse_proxy 127.0.0.1:8000
}
```

**nginx** (im vorhandenen `server`-Block mit Zertifikat)

```
location / {
    proxy_pass http://127.0.0.1:8000;
    proxy_set_header Host $host;
    proxy_read_timeout 120s;
}
```

**Apache** (im vorhandenen vHost mit Zertifikat, Module `proxy` und `proxy_http`)

```
ProxyPass / http://127.0.0.1:8000/ timeout=120
ProxyPassReverse / http://127.0.0.1:8000/
```

Der Server braucht eine eigene Subdomain, kein Unterverzeichnis.

- **Fedora, RHEL, Alma, Rocky:** Meldet nginx oder Apache Fehler 502, blockiert meist SELinux: `sudo setsebool -P httpd_can_network_connect 1`
- **Proxy läuft selbst im Container:** Dann erreicht er `127.0.0.1` des Servers nicht. Beide Container in dasselbe Netz legen und `ni-recht-mcp:8000` als Ziel eintragen.

## 2. Mit Claude verbinden

1. Im Browser `claude.ai/customize/connectors` öffnen, dann „Add“ und „Add custom connector“.
2. Adresse: `https://recht.example.de/mcp`
3. Anmeldung: API key, als „Authorization: Bearer“, dort das Token eintragen.
4. Im Chat den Connector über „+“ und „Connectors“ einschalten.

Das Token gehört nur in diese Einstellung, nicht in den Chat.

## 3. Zum Gegenlesen im Browser

`https://recht.example.de/` öffnen. Benutzername beliebig, Passwort ist das Token. Vorschrift und Stichtag wählen, die ganze Vorschrift erscheint als eine Seite, durchsuchbar mit Strg+F. Fehlende Teile stehen rot im Text. Teile, die am Stichtag nicht galten, stehen mit Grund am Ende. Das NSchG braucht beim ersten Mal einige Minuten.

## 4. Werkzeuge

| Werkzeug | Zweck |
|---|---|
| `vorschriften` | Liste der bekannten Vorschriften |
| `inhalt` | Inhaltsübersicht am Stichtag, auch mit Suchbegriff |
| `wortlaut` | Text eines Paragrafen, Abschnitts oder einer Anlage |
| `lesefassung` | ganze Vorschrift laden |
| `archivieren` | alle verfügbaren Fassungen im Hintergrund laden oder den Stand abfragen |
| `selbsttest` | prüft an bekannten Fassungen, ob der Parser noch passt |
| `diagnose` | zeigt, was der Parser erkennt, und den Quelltext dazu |

## 5. Lokales Archiv und RAG

Der Server speichert Archiv und Abrufcache standardmäßig unter `data/nds-recht/`. Der Container bindet das Archiv unter `/daten/recht` und die Markdown-Sammlung unter `/daten/lesefassungen` ein. Die Konfiguration in `data/config/.env` wird als Umgebungsvariablen eingelesen. Git und der Image-Build schließen `data/` aus. Für die Suche im RAG nur `stichtag/JJJJ-MM-TT/` des gewünschten Datums einlesen. Die Lesefassungen enthalten Quellen, Zeiträume und sichtbare Hinweise auf fehlende Teile. `lesefassung` erzeugt die Datei für ein konkretes Datum. Der Archivimport erstellt zusätzlich Lesefassungen zu den bekannten Wechseln des Rechtsstands, soweit eine Übersicht vorliegt.

Die Basisadresse der Quelle wird über `NI_RECHT_BASIS_URL` in `data/config/.env` eingestellt, etwa `NI_RECHT_BASIS_URL=https://example.org`. Die Einstellung ist erforderlich. Nach einer Änderung den Dienst neu starten. Eine alternative Adresse muss dieselbe Seitenstruktur und dieselben Dokument-IDs unterstützen. Bereits gespeicherte Dateien und der Abrufcache werden nicht automatisch angepasst; gespeicherte Fassungen können bei geänderter Quelladresse als abweichend erkannt werden.

In den Fachdokumenten steht `${NI_RECHT_BASIS_URL}` als Platzhalter für die Basisadresse. Markdown ersetzt ihn nicht automatisch: Für einen Aufruf den Platzhalter durch die konfigurierte Basisadresse ersetzen.

- `recht/22410/NSchG/p061/` enthält `teil.json` mit cite-ID und Zeiträumen sowie eine Markdown-Datei je geladener Fassung. Die Übersicht und ihre Reihenfolge liegen in `uebersicht/`.
- `index.csv` enthält alle erkannten Versionen. `text_vorhanden=0` bedeutet, dass nur die Metadaten vorliegen. `roh/` enthält die Originalseiten zur Kontrolle.
- `archivieren(vorschrift="NSchG", starten=true)` lädt eine Vorschrift. `vorschrift="*"` wählt alle im Server hinterlegten Vorschriften. `archivieren()` zeigt den Stand. Details und Lücken stehen in `import.json`. Nach einer Unterbrechung denselben Auftrag erneut starten. Vorhandene Texte werden übersprungen.
- **Was `FEHLT` bedeutet:** Der Teil müsste da sein, der Text wurde aber nicht gefunden. Teile, die am Stichtag noch nicht oder nicht mehr galten, stehen am Ende unter „Am Stichtag nicht gültig“. Die erste Zeile nennt die Anzahl. Regeln: `gueltigkeit-abfragen.md`, Abschnitt 12.
- **Vorhandene Daten neu auswerten**, ohne das Portal aufzurufen, z. B. nach einer neuen `server.py`: `podman exec ni-recht-mcp python server.py --neu-auswerten '*'` (statt `'*'` auch ein Kürzel, mit Docker `docker exec`). Das schreibt die vom Import erzeugten Lesefassungen neu. Fehlt danach etwas, `archivieren` starten.
- Der Import folgt den Übersichten und Versionsverläufen. Frühe Fassungen ohne Übersicht und Teile ohne verlinkte Fundstelle können fehlen. Die Portalsuche wird dabei nicht verwendet.
- Für den Import gilt mindestens 10 Sekunden Abstand zwischen Anfragen. Bei 401, 403, 429 oder 503 mit Wartehinweis hält der Import an. Die Pause beträgt mindestens eine Stunde und berücksichtigt längere `Retry-After`-Angaben. Die Sperrfrist bleibt in `abrufpause` über Neustarts erhalten.

### Markdown-Sammlung zum Lesen

Öffne `data/lesefassungen/index.md` in einem Markdown-Viewer. Über die Vorschrift gelangst du zu den einzelnen Rechtsständen. Die neueste Fassung kann in der Zukunft liegen. Jeder Stand enthält ein Inhaltsverzeichnis, Quellenlinks und Verweise auf die benachbarten Fassungen.

Bei `inhalt`, `wortlaut`, beim Laden im Browser oder per `lesefassung` und beim Archivimport aktualisiert der Server die Sammlung aus dem lokalen Bestand. Eine Einzelabfrage lädt keine zusätzlichen historischen Texte. Das Verzeichnis zeigt nur Stände mit gespeicherter Übersicht. Fehlende Teile werden markiert. Für alle verfügbaren Fassungen einer Vorschrift nutze `archivieren`.

Vor dem ersten Start oder beim Update `mkdir -p -m 700 data/lesefassungen` ausführen und den Container mit der neuen Konfiguration erstellen. Für Quadlet die Vorlage gemäß Abschnitt 1 erneut installieren. Ohne `NI_RECHT_SAMMLUNG` (z. B. beim Testlauf) liegt die Sammlung im Unterordner `lesefassungen/` des jeweiligen Archivs. Die Dateien werden automatisch neu erzeugt. Eigene Notizen separat speichern.

## 6. Ab-Datum

Der Server erfasst jede Vorschrift erst ab einem Datum, voreingestellt ist der **01.08.2015**. Ändern in `data/config/.env`, ohne Anführungszeichen:

```
AB_DATUM=2015-08-01
AB_DATUM_EINZELN=NSchG=2010-08-01,NBG=alle
```

- `AB_DATUM` gilt für alle Vorschriften, `AB_DATUM_EINZELN` für Ausnahmen. `alle` heißt ohne Grenze.
- Das Datum gilt für den **Stichtag**, nicht für den Beginn einer Fassung. Ein Paragraf von 1974, der 2015 noch galt, ist dabei.
- Frühere Stichtage beantwortet der Server mit „erst ab … erfasst“. Das ist keine Aussage darüber, was damals galt.
- Weggelassen werden nur Fassungen, die vor dem Ab-Datum endeten. In `index.csv` steht bei ihnen `erfasst=0`.
- Zum Ab-Datum selbst entsteht eine Lesefassung.
- Frühere Lesefassungen wandern beim nächsten Import oder bei `--neu-auswerten` nach `data/nds-recht/_vor-ab-datum/`. Gelöscht wird nichts, auch gespeicherte Texte bleiben liegen.

Danach den Dienst neu starten (Podman: `systemctl --user restart ni-recht-mcp`, Docker: `docker compose --env-file data/config/.env -f compose.yaml up -d` mit den Angaben aus Abschnitt 1) und `--neu-auswerten` starten. Wer das Datum **früher** setzt, lädt mit `archivieren` die fehlenden Fassungen nach.

NSchG vor 2008: Die Übersichten nennen dort laut Import nur Bereiche oder gar keine Teile, siehe `gueltigkeit-abfragen.md`, Abschnitt 12.

## 7. Ändern

Die aktiven Vorschriften stehen in `data/config/.env`. Jede Zeile enthält Abkürzung, Dokument-ID einer Fassung der Übersicht und Titel. Die Nummer hinter `VORSCHRIFT_` bestimmt die Reihenfolge. Lücken sind erlaubt.

```dotenv
VORSCHRIFT_01="NSchG|c4cc4ad3-86a1-3d2a-a63e-21c0f493d1de|Niedersächsisches Schulgesetz"
```

Zum Ergänzen eine freie Nummer verwenden. Zum Deaktivieren ein `#` vor die Zeile setzen und gegebenenfalls den Eintrag in `AB_DATUM_EINZELN` entfernen. Das Archiv bleibt erhalten. Mindestens eine Vorschrift muss aktiv sein. Die Auswahl gilt für Browser, MCP und den Sammelimport mit `*`. Ein Import startet erst auf Anforderung.

Nach Änderungen Quadlet mit `systemctl --user restart ni-recht-mcp` neu starten oder bei Compose den Startbefehl aus Abschnitt 1 mit `--force-recreate` statt `--build` ausführen. Für reine Listenänderungen ist kein neues Image nötig.

- **Neue `server.py` einspielen:** Datei ersetzen, dann
  - Podman: `podman build -t ni-recht-mcp . && systemctl --user restart ni-recht-mcp`
  - Docker: `NI_RECHT_UID=$(id -u) NI_RECHT_GID=$(id -g) docker compose --env-file data/config/.env -f compose.yaml up -d --build`
- **Zwischenspeicher leeren:** Dienst stoppen, den Ordner `seiten` im Datenverzeichnis umbenennen und den Dienst wieder starten.
- **Tests:** `pip install -r requirements.txt pytest httpx`, dann `pytest`.

## Gut zu wissen

- Der Server ruft Seiten einzeln und mit mindestens einer Sekunde Abstand ab. Lehnt das Portal einen Abruf ab, pausiert er eine Stunde.
- Abgerufene Seiten liegen unter `data/nds-recht/seiten`. Compose erlaubt einen anderen Pfad über `NI_RECHT_DATEN`. `./testrun.sh` verwendet separat `data/nds-recht-test` oder den Pfad aus `NI_RECHT_TEST_DATEN`.
- Das Portal untersagt in seinem Nutzungsvorbehalt kommerzielles Text- und Data-Mining. Kläre den automatischen Abruf vor dem Dauerbetrieb mit dem Betreiber des Portals.
- Redaktionelle Anmerkungen werden weggelassen und gezählt. Die Texte sind keine amtliche Fassung.

## Umfang des öffentlichen Repositorys

Die Volltexte, Anhänge und Prüfausgaben der vier Referenzsammlungen bleiben lokal. Für den Serverbetrieb werden sie nicht benötigt. Der Vergleich mit allen Sammlungen setzt den separat vorbereiteten lokalen Bestand voraus. Die Quellenangaben und Prüfprogramme bleiben öffentlich. Die Rechte an zusätzlich enthaltenen redaktionellen Beiträgen, Layouts und Abbildungen sind nicht für jede Datei geklärt.

## Manuelle HTML-Referenzen

Die [Dokumentation der HTML-Sammlung](referenz-nds-recht/README.md) beschreibt die Bereinigung und die lokalen Verweise. Die [Vorschriftenliste](referenz-nds-recht/auswahl.md) zeigt je Kürzel die Klasse und den Abrufstatus in `data/config/.env`.

## Referenzen des Landes

[Quellen und Nutzungsrechte der Landesreferenzen](referenzen-nds/html/QUELLEN-UND-RECHTE.md)

Die [PDF-Referenzen des Kultusministeriums und von NiBiS](referenzen-nds/README.md) lassen sich mit `python3 referenzen-nds/tools/laden.py` separat bereitstellen.

## 8. HTML-Archiv und lokale Prüfungen

Ein normaler Serverimport über `archivieren` erzeugt neben Markdown auch HTML. [Arbeitsprotokoll](FORTSCHRITT.md). Als Alternative ruft das folgende Programm dieselbe Importfunktion direkt auf. Nicht gleichzeitig mit einem anderen Import ins gleiche Archiv starten.

```sh
# Im Projektstamm mit der Python-Umgebung aus requirements.txt
python3 aktualisieren.py --abgleich
python3 aktualisieren.py --html
# Optional eine einzelne Vorschrift mit den normalen Cachefristen aktualisieren
python3 aktualisieren.py BbS-VO
```

- Ohne Kürzel werden alle aktiven Einträge mit Dokument-ID aus `data/config/.env` verwendet. Namen in den Klassenlisten allein aktivieren keinen Abruf.
- Ohne Option gelten die normalen Cachefristen. `--abgleich` fragt die bekannte aktuelle Übersicht live ab. Stimmen ID, Versionsverlauf, Teile und Text überein, werden gespeicherte Teilseiten wiederverwendet und fehlende Seiten nachgeladen. Nachträgliche Änderungen einzelner Teilseiten bei unveränderter Übersicht können dabei unbemerkt bleiben. Für eine reguläre Aktualisierung mit erneuter Prüfung abgelaufener Cacheeinträge `python3 aktualisieren.py` verwenden.
- `--offline` wiederholt den Import nur mit dem Abrufcache. `--html` erstellt die Sammlung direkt aus dem Archiv einschließlich der bisherigen Markdown-Ausgabe. Beide arbeiten ohne Netz.
- Für PDF-Anlagen den erlaubten Medienhost in `NI_RECHT_PDF_HOST` konfigurieren. Nur HTTPS vom eingetragenen Host wird automatisch geladen. Die PDFs werden einmal pro URL unter `data/lesefassungen/anlagen/` abgelegt. Externe Links bleiben erkennbar, wenn die Datei fehlt.
- HTML-Übersicht (`data/lesefassungen/index.html`) lokal im Browser öffnen. Die Stände enthalten Titel, Gültigkeit, Inhaltsverzeichnis, Hinweise und Originalquellen. Querverweise aus Schwerpunktvorschriften werden auf die zum Beginn des angezeigten Stands passende lokale Fassung gesetzt, soweit die cite-ID bekannt ist. Ein späterer Wechsel des Zielgesetzes ändert den statischen Link nicht. Für einen konkreten Tag das Ziel erneut mit dem gewünschten Datum abfragen. Verbliebene Portalverweise können zur heutigen Fassung führen.
- `archiv_html(vorschrift="NSchG", stichtag="2026-12-29", teil="§ 61")` erzeugt die Tagesfassung offline und liest aus dieser. Ohne Teil kommt die Gesamtfassung. `wortlaut` liefert auf Wunsch mit `als_html=true` HTML über die übliche Portalabfrage. Fortsetzungen anhand von `weiter_mit_ab_zeichen` zusammensetzen. HTML und Tabellen erst nach dem Zusammenfügen auswerten.

### Prüfen nach dem Import

Auf dem Host mit Python 3, lxml und Poppler (pdftotext) ausführen. Die Referenzordner werden nur gelesen. Die Berichte stehen lokal in `data/pruefberichte/`.

```sh
python3 archiv_pruefen.py
python3 referenzen_pruefen.py
```

`archiv.json` kontrolliert Zeitgrenzen, Originaldateien, Dokument- und cite-IDs, Anker und lokale Links. `vergleich.md` und `vergleich.json` stellen den HTML-Ständen die manuellen Exporte am Exporttag gegenüber. Verglichen werden Teilkennungen, normalisierte Texte, Tabellenzellen einschließlich verbundener Zellen, Hochstellungen und PDF-Prüfsummen. Erläuterungen zu redaktionellen Unterschieden stehen im Bericht. Die historischen Vergleiche sind Suchhilfen mit Prüftagen und Textabdeckung. Die Ausgaben erlauben keine Aussage zur Rechtsgültigkeit. Ein fehlender automatischer Treffer ist keine Erlaubnis, eine andere Fassung einzusetzen.

Der erste Prüfbefehl meldet technische Lücken mit Rückgabewert 1, der zweite offene Abweichungen der aktiven Vorschriften von den manuellen Exporten. Historische Stichproben ohne passenden Stand und zusätzliche Wegfallvermerke stehen separat im Bericht.

## 9. HTML als Arbeitsgrundlage

### Zielbild für den MCP-Server und `referenz-git`

Schlankes, strukturiertes HTML soll künftig die einzige aufbereitete Textgrundlage für Rechtsvorschriften sein. Menschen können die Dateien direkt im Browser lesen. Python kann mit `lxml` einzelne Paragraphen, Absätze oder Tabellen anhand ihrer Anker auswählen und lokal vergleichen. So genügt für eine KI-Prüfung oft die abweichende Passage mit ihrem Kontext.

| Eigenschaft | Markdown | Schlankes HTML |
|---|---|---|
| KI-Verarbeitung | Sehr gut | Sehr gut |
| Tokenverbrauch bei gleichem Text | Meist geringer | Durch Auszeichnung meist etwas höher |
| Tabellen mit verbundenen Zellen | Eingeschränkt | Zellverbindungen mit `rowspan` und `colspan` abbildbar |
| Hochgestellte Satznummern | Abhängig vom Renderer | Mit `sup` eindeutig ausgezeichnet |
| Fußnoten | Abhängig vom Markdown-Dialekt | Über Anker und Rückverweise verknüpfbar |
| Absatzgenaue Verlinkung | Häufig zusätzliche Auszeichnung nötig | Stabile IDs direkt am Absatz |
| Automatisierte Vergleiche | Gut für Fließtext | Text und Struktur getrennt prüfbar |
| Browserdarstellung | Benötigt einen Markdown-Renderer | Direkt lesbar |

### Aufgaben der Dateiformate

- **HTML** enthält den aufbereiteten Wortlaut einschließlich Gliederung, Tabellen und Fußnoten.
- **JSON** hält Metadaten, Gliederungsnummern, cite-IDs, Dokument-IDs, Quellen und Gültigkeitszeiträume fest.
- **Original-HTML und PDF** bleiben als unveränderte Quellnachweise erhalten.
- **Markdown** soll nach der Umstellung nur noch der technischen Dokumentation dienen.

### Heutiger Stand und Umstellung

Der Server erzeugt bereits HTML-Lesefassungen, verwendet aber weiterhin Markdown-Dateien zur Prüfung und Zusammenstellung der archivierten Teile. Auch die [HTML-Referenz](referenz-git/README.md) entsteht derzeit aus kuratierten Markdown-Vorlagen.

Die Markdown-Arbeitsfassungen sollen erst entfallen, wenn Erzeugung und Prüfung ohne sie funktionieren und ein automatisierter Vergleich für alle Stände die verlustfreie Übernahme bestätigt. Zu prüfen sind insbesondere Wortlaut und Reihenfolge, Gliederung, Satznummern, Fußnoten, Tabellenzellen und Zellverbindungen, Anlagen, Verweisziele sowie die Zuordnung zu IDs und Gültigkeitszeiträumen. Bereits bekannte Unsicherheiten der Quellen müssen sichtbar bleiben.
