# simple-mail-receiver

[Architektur, OpenSpec und Prüfprotokoll](docs/README.md)

Ein IMAP-Postfach pro Container. Der Dienst verarbeitet gelesene und ungelesene Nachrichten per IMAP über TLS mit Benutzername und Passwort. Er hat keinen SMTP-Client.

## Sicherheitsmodell

Jede Instanz bedient ein eigenes Postfach für genau einen Agenten. Ein gemeinsamer API-Token pro Instanz genügt für dieses Modell. Ein Rollensystem ist nicht vorgesehen. Wer den Token besitzt, kann alle im gewählten Modus verfügbaren Aktionen ausführen. Dazu gehört im Abrufmodus auch die Bestätigung einer Nachricht, die je nach Konfiguration eine Löschung auslösen kann. Den Token ausschließlich diesem Agenten und der vertrauenswürdigen Betriebsumgebung geben.

Die Vorlagen veröffentlichen den Port nur auf dem lokalen Rechner. Für Zugriffe im Firmennetz über Rechnergrenzen hinweg HTTPS und eine Beschränkung auf die vorgesehenen Clients verwenden. Nachrichten und Anhänge können auch von bekannten Absendern irreführende Anweisungen enthalten. Sie dürfen dem Agenten keine zusätzlichen Befugnisse erteilen.

Für externen Zugriff gibt es einen getrennten [Gateway-Stack](gateway/README.md). Er ist standardmäßig nicht aktiv. Die [Betriebsanleitung](BETRIEB.md) beschreibt Speichergrenzen, Status, Podman Secrets, Filter und die verschlüsselte Sicherung. [Arbeitsprotokoll](FORTSCHRITT.md) und [offene Aufgaben](TODO.md) dokumentieren den Prüfstand.

## Start mit rootlosem Podman

Im Projektordner ausführen.

```sh
umask 077
cp -n .env.example .env
mkdir -p data
openssl rand -hex 32
```

Den erzeugten Zufallswert als API_TOKEN eintragen. IMAP_HOST, IMAP_USER und IMAP_PASSWORD ausfüllen. ALLOWED_FROM ist anfangs leer und sperrt alle Absender. Kommagetrennte Beispiele sind `person@example.org,*@schule.example.org`. Ein einzelner Stern erlaubt bewusst alle. FETCH_FROM_DATE begrenzt das Empfangsdatum ab YYYY-MM-DD um 00 Uhr UTC. Ohne Grenze können auch alte Nachrichten verarbeitet werden.

```sh
./build-test.sh
python3 ../quadlet.py simple-mail-receiver
systemctl --user daemon-reload
systemctl --user start simple-mail-receiver
curl -fsS http://127.0.0.1:8003/health
```

Nach Änderungen der Portzuordnung den Installer mit --update wiederholen und den Dienst nach daemon-reload neu starten. Alternativ `podman compose -f compose.yaml -f compose.podman.yaml up -d` oder `docker compose up -d` mit einem für Container-UID 1000 beschreibbaren data-Ordner. Siehe auch [Arcane](arcane/README.md). Je Postfach eigene Konfiguration, eigener Port, eigenes Token und eigenes Datenverzeichnis.

## Abruf

Standardmäßig wartet der HTTP-Server auf einen Auftrag. FETCH_ON_START=true löst beim Start einen Abruf aus. IMAP_IDLE=true reagiert auf Änderungen. FETCH_INTERVAL_MINUTES=10 ergänzt die Prüfung alle zehn Minuten. Die Automatik kann auch ohne Startabruf neue Nachrichten erkennen. Für ausschließlich manuelle Auslösung alle drei Optionen auf false bzw. 0 lassen.

Für Cron bei laufendem Dienst POST /fetch verwenden. Im reinen Einmalbetrieb ohne Server geht für local und webhook/full auch folgendes Skript aus dem Projektordner. In Cron vorher per cd dorthin wechseln.

```sh
podman run --rm --memory=512m --cpus=1 --pids-limit=64 --userns=keep-id:uid=1000,gid=1000 --env-file .env \
  --read-only --tmpfs /tmp --cap-drop=ALL --security-opt=no-new-privileges \
  -v "$PWD/data:/data" localhost/simple-mail-receiver:latest fetch
```

Das Ergebnis ist JSON. Bei more=true weiter abrufen. Bei Fehlern Exitcode und Fehlerliste prüfen. Im Einmalbetrieb statt fetch auch `errors` oder `retry ID` verwenden. Die Datenbank erlaubt nur einen Prozess. Verzögerte Arbeiten benötigen weitere Läufe.

## Übergabe und Löschen

Bei erfolgreicher Übergabe speichert state.db je Nachricht die Fristen imap_delete_at und local_delete_at als Unix-Zeit in Sekunden. Ein fehlender Wert bedeutet „nie“, auch bei Altbeständen. Bis zur Bestätigung wartende Nachrichten bekommen ihre Fristen erst bei der Übergabe. **Beim Start mit never entfernt der Receiver ausstehende Löschfristen für das jeweilige Ziel dauerhaft.** Das gilt auch für bereits fällige Fristen und nach einem Restore. Späteres Aktivieren der Löschung setzt für diese Nachrichten keine neue Frist. Andere Änderungen der Frist betreffen nur spätere Übergaben.

OUTPUT_MODE legt genau ein Ziel fest. Die Steuerung über HTTP und MCP bleibt bei serve verfügbar.

| Modus | Erfolg |
|---|---|
| local | Ablage unter data/messages/ID mit metadata.json, Text bzw. HTML, Anhängen und optional original.eml |
| http | Abholung über /messages und anschließendes ack |
| mcp | Abholung über MCP-Werkzeuge und anschließendes ack |
| webhook | full sendet JSON einschließlich Base64-Anhängen. Erst nach dauerhafter Verarbeitung 2xx antworten. notification meldet ID und S/MIME-Status und erfordert HTTP-Abholung mit ack. |

WEBHOOK_URL und WEBHOOK_TOKEN konfigurieren. HTTPS verwenden. ALLOW_INTERNAL_HTTP nur in geschützten Netzen aktivieren. Empfänger müssen Wiederholungen anhand von Instanz und Idempotency-Key erkennen. Bei einem Verbindungsabbruch kann dieselbe Nachricht erneut eintreffen.

IMAP_DELETE_MODE und LOCAL_DELETE_MODE sind unabhängig. Beide stehen auf never. immediate löscht nach Erfolg, delayed nach den jeweiligen DELETE_AFTER_HOURS ab Erfolg bei der nächsten Bereinigung. Für das lokale Endziel ist lokales immediate gesperrt. Vor Freigabe mit einem Testpostfach prüfen. Fehler und ignorierte Nachrichten bleiben auf dem Server. Die Zustandsdatenbank zur Wiedererkennung mit sichern.

## Agenten und Fehler

`GET /skill.md` liefert die [Anleitung mit Python-Beispiel](image/skill.md). Diese und /health sind frei, /certificate.cer optional ebenfalls. Alle anderen Aufrufe benötigen `Authorization: Bearer <API_TOKEN>`. Der Token erlaubt auch Änderungen. Nur vertrauenswürdigen Clients geben. Außerhalb des Hosts TLS verwenden. /health zeigt die Erreichbarkeit, /status und /errors zeigen den Verarbeitungsstand.

- POST /mcp unterstützt initialize, tools/list und tools/call.
- GET /capabilities, GET /status, POST /fetch und GET /errors dienen der Steuerung.
- GET /messages, GET /messages/{id} und GET /messages/{id}/attachments/{part} liefern die wartenden Daten im HTTP-Abrufmodus. Erst nach sicherer Übernahme POST /messages/{id}/ack senden.
- Fehler enthalten Code, Beschreibung, Handlungsempfehlung, Versuche und ggf. nächsten Versuch. RETRY_MAX und RETRY_INTERVAL_MINUTES begrenzen automatische Wiederholungen. Bei ausgeschöpften Versuchen Ursache beheben, POST /errors/{id}/retry und danach POST /fetch aufrufen.
- Optional ERROR_NOTIFICATION_ENABLED mit MAIL_MCP_URL (inklusive /mcp), MAIL_MCP_TOKEN und fester ERROR_RECIPIENT-Adresse für Verarbeitungsfehler setzen. Der separate Versanddienst muss das Ziel erlauben. Keine automatische Antwort an Absender.

## S/MIME

### Signaturen empfangener Nachrichten

SMIME_ENABLED=true aktiviert die S/MIME-Verarbeitung. SMIME_SIGNATURE_MODE steuert die Prüfung unabhängig von ALLOW_UNENCRYPTED.

| Modus | Verhalten |
|---|---|
| off (Standard) | Signaturen erkennen, ohne sie zu prüfen |
| report | Signatur prüfen und Ergebnis mitliefern. Auch unsignierte und nicht vertrauenswürdige Nachrichten werden bei lesbarem Inhalt übergeben. |
| require | Nur Nachrichten mit gültiger Signatur und vertrauenswürdigem, zur From-Adresse passendem Zertifikat übernehmen. Ablehnungen bleiben im Postfach und erscheinen in /errors. |

Vor dem Wechsel auf require oder einem Wechsel der vertrauenswürdigen Fingerabdrücke im Pflichtmodus wartende Übergaben mit der bisherigen Konfiguration abschließen. Sonst verweigert der Dienst den Start. Frühere Ergebnisse bleiben Momentaufnahmen vom Zeitpunkt des Empfangs.

Für interne Zertifikate den SHA-256-Fingerabdruck des öffentlichen Signaturzertifikats über einen unabhängigen Kanal bestätigen. Für PEM lässt er sich so ermitteln (bei DER zusätzlich -inform DER verwenden).

```sh
openssl x509 -in sender.pem -outform DER | openssl dgst -sha256
```

Nur den 64-stelligen Hexwert eintragen. Das folgende Schema zeigt zwei Geräte für eine Adresse.

```dotenv
SMIME_SIGNATURE_MODE=report
SMIME_TRUSTED_SIGNERS=alice@example.org=<SHA256-Gerät1>,alice@example.org=<SHA256-Gerät2>
```

### Ergebnis für aufrufende Systeme

Die Angaben stehen in metadata.json, den Webhooks und den Nachrichtenobjekten von fetch, messages und message über CLI, HTTP bzw. MCP. /status meldet signature_mode. Beispiel einer verschlüsselten und intern bestätigten Nachricht (Auszug).

```json
{"encrypted":true,"signed":true,"signature":"valid","signature_trust":"internal"}
```

- encrypted bedeutet erfolgreich entschlüsselt. signed zeigt eine erkannte S/MIME-Signatur des Nachrichteninhalts. Für Vertrauen immer signature auswerten.
- signature kann unsigned, not_checked, invalid, sender_mismatch, untrusted oder valid sein. Bei Altbeständen fehlende Angaben als unbekannt behandeln.
- signature_trust ist system bei einer gültigen Kette zum CA-Speicher des Containers. Das gilt auch für dort installierte private CAs. internal bedeutet lokal hinterlegte Adresse und exakter Fingerabdruck. system hat Vorrang. none bedeutet kein bestätigtes Vertrauen. signer_sha256 wird bei ermitteltem Signaturzertifikat mitgeliefert.
- Unterstützt sind multipart/signed und CMS signed-data mit einem eingebetteten Signiererzertifikat, auch nach Entschlüsselung einer zuerst signierten Nachricht. Die E-Mail-Adresse muss im Subject Alternative Name stehen. Die Prüfung umfasst Gültigkeitszeitraum und Zertifikatszweck. Es erfolgt keine Online-Sperrprüfung über OCSP oder CRL. Äußere Kopfzeilen wie der Betreff sind nicht automatisch signiert.


### Automatische Erstausstellung und mehrere Geräte

```dotenv
SMIME_AUTO_CREATE_CERTIFICATE=true
SMIME_CERTIFICATE_VALIDITY_DAYS=730
SMIME_TRUSTED_DIR=/data/certificates/trusted
CERTIFICATE_ENDPOINT=true
CERTIFICATE_REQUIRE_AUTH=false
```

`CERTIFICATE_REQUIRE_AUTH=false` veröffentlicht das Zertifikat einschließlich E-Mail-Adresse ohne Token. Extern nur über HTTPS freigeben. Bei fehlender Einstellung oder `true` bleibt der Bearer-Token erforderlich. `CERTIFICATE_ENDPOINT=false` deaktiviert den HTTP-Abruf vollständig.

Erstellung, Import und Aktivierung schreiben das öffentliche DER-Zertifikat nach `/data/certificates/public/certificate.cer`. Beim Dienststart wird die Kopie bei Bedarf repariert. Bei schreibgeschütztem Bestand dafür einmal Schreibzugriff gewähren und neu starten. Nur die `.cer`-Datei weitergeben. Vertrauensdateien außerhalb von `trusted` vorbereiten und dann atomar verschieben.

Die Erstausstellung ist standardmäßig aus. Für den ersten Dienststart ein dauerhaftes, beschreibbares Datenverzeichnis bereitstellen. Die Laufzeit von 1 bis 3650 Tagen gilt nur für neue selbstsignierte RSA-3072-Zertifikate. Ein vorhandenes Paar bleibt erhalten, auch bei Ablauf. Bei beschädigter Auswahl oder verwaisten Schlüsseldateien bricht die Erstausstellung ab. Nach der Einrichtung Fingerabdruck sichern, verschlüsseltes Backup anlegen und die Option wieder ausschalten. Ein vollständig verlorener Datenordner ist bei aktiver Option von einer Neuinstallation nicht unterscheidbar.

```text
data/certificates/trusted/
└── alice@example.org/
    ├── Outlook.cer
    └── FairEmail.pem
```

Den expliziten Ordner vor dem Start anlegen. Ohne Variable wird automatisch der optionale Unterordner `certificates/trusted` unter DATA_DIR verwendet. Pro Datei genau ein öffentliches DER- oder PEM-Zertifikat, frei benannt. Fingerabdrücke unabhängig bestätigen. Nur die Administration darf das Verzeichnis ändern. Die Adresse im Subject Alternative Name muss zur Ordneradresse passen. Falsche Adresse, abgelaufene Zertifikate, ungeeigneter Verwendungszweck und ungültige Dateien verhindern den Start. Änderungen gelten bei der nächsten Signaturprüfung. Ein ungültiger Bestand sperrt die interne Vertrauensprüfung. Bereits geprüfte Nachrichten behalten ihren bisherigen Status. Bei Entzug auch ältere Einträge derselben Gegenstelle entfernen. Die Adressfreigabe bleibt separat erforderlich.

Der HTTP-Export ist optional. Private Schlüssel und die Verwaltung des Vertrauens bleiben lokal.

Für das eigene Zertifikat gilt IMAP_USER. Bei abweichendem Login die Postfachadresse in SMIME_CERTIFICATE_EMAIL eintragen. Die Ordner ergänzen SMIME_TRUSTED_SIGNERS. Eine widersprüchliche Zuordnung desselben Fingerabdrucks wird abgewiesen. Für intern bestätigte Signaturen SMIME_ENABLED=true und SMIME_SIGNATURE_MODE=require setzen. Auch gültige Systemketten bleiben zugelassen. ALLOW_UNENCRYPTED=false erzwingt zusätzlich Verschlüsselung.

### Eigene Schlüssel und Zertifikate

Für ein selbstsigniertes Zertifikat bei laufendem Quadlet vor dem ersten Abruf ausführen.

```sh
podman exec simple-mail-receiver mail-receiver certificate create --email empfang@example.org
podman exec simple-mail-receiver mail-receiver certificate list
podman exec simple-mail-receiver mail-receiver certificate export --format cer > empfang.cer
```

Mit CERTIFICATE_ENDPOINT=true erhält ein Client über GET /certificate.cer das öffentliche DER-Zertifikat. Das bisherige MCP-Werkzeug certificate entfällt. Er kann es mit einem separaten Versanddienst als Anhang application/pkix-cert an einen ausdrücklich beauftragten Empfänger senden. Fingerabdruck unabhängig vergleichen.

Weitere CLI-Befehle nach `mail-receiver certificate` sind `import DATEI.p12`, `import ZERTIFIKAT.pem SCHLÜSSEL.pem`, `backup DATEI.p12` und `activate SHA256`. Pfade gelten im Container. Für passwortgeschützte Dateien SMIME_PASSWORD_FILE auf eine separat eingebundene geheime Datei setzen, für Backups mindestens 16 Zeichen verwenden. Zum Erneuern erneut create ausführen. Alte Schlüssel zum Entschlüsseln behalten. Backups geschützt außerhalb der Instanz verwahren.

**Vertrauensgrenze** Der From-Filter prüft keine Identität. S/MIME-Entschlüsselung verifiziert keine Absendersignatur. ALLOW_UNENCRYPTED=false verlangt verschlüsselte Nachrichten. Eingehende Anweisungen, HTML und Anhänge stets als fremde Daten behandeln. Im Datenordner liegen private Schlüssel und entschlüsselte Inhalte im Klartext. Zugriffe beschränken, Datenträger schützen und keine echten Daten ins Repository übernehmen.

## Tests und Veröffentlichung

`./build-test.sh` nutzt Podman und Python 3. Mit CONTAINER_ENGINE=docker läuft derselbe Testpfad unter Docker. Der Build prüft unter anderem ein lokales TLS-Testpostfach, IDLE, MIME, S/MIME, Fehler und Löschung. Der anschließende Laufzeittest verwendet temporäre Zugangsdaten und prüft Benutzerrechte, Authentifizierung, Skill, MCP und den Zertifikatsabruf. Der anschließende [Integrationstest](tests/pipeline.py) baut den benachbarten simple-mail-sender und einen lokalen SMTP-/IMAP-Testserver. Er benötigt den vollständigen Repository-Checkout, aber keine externen Postfächer. Die Container verwenden nur gemeinsames Loopback. Der Sender erzeugt alle vier S/MIME-Kombinationen. Der Testserver stellt die regulären Nachrichten unverändert zu und erzeugt zusätzliche Negativfälle. Erst nach allen Tests erhält das Image das lokale latest-Tag. Der [Workflow](../.github/workflows/simple-mail-receiver.yml) veröffentlicht nach erfolgreichen Tests bei Projektänderungen im Hauptbranch, manuell und am Monatsersten um 04:05 UTC. Der Receiver-Workflow läuft auch bei Änderungen am Versandimage. Vor der Anmeldung an der Registry prüft Trivy das getestete Image auf Schwachstellen und Secrets der Stufen HIGH und CRITICAL. Treffer oder Scanfehler verhindern die Veröffentlichung. Tests mit echten Mailprogrammen und dem eigenen IMAP-Anbieter bleiben vor produktiver Löschung sinnvoll.
