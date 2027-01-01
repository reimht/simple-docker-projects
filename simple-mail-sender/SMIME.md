# S/MIME für simple-mail-sender

Die Auslieferung lässt Signierung und Verschlüsselung ausgeschaltet. Unabhängig davon bleibt TLS für SMTP Pflicht. Die Empfängerfreigabe gilt vor jeder kryptografischen Verarbeitung für To, CC und BCC.

## Konfiguration

```dotenv
SMIME_SIGN_MODE=optional
SMIME_ENCRYPT_MODE=optional
CERTIFICATE_ENDPOINT=true
CERTIFICATE_REQUIRE_AUTH=false
```

`CERTIFICATE_REQUIRE_AUTH=false` veröffentlicht das Zertifikat einschließlich E-Mail-Adresse ohne Token. Extern nur über HTTPS freigeben. Bei fehlender Einstellung oder `true` bleibt der Bearer-Token erforderlich. `CERTIFICATE_ENDPOINT=false` deaktiviert den HTTP-Abruf vollständig.

Erstellung, Import und Aktivierung schreiben das öffentliche DER-Zertifikat nach `/data/certificates/public/certificate.cer`. Beim Dienststart wird die Kopie bei Bedarf repariert. Bei schreibgeschütztem Bestand dafür einmal Schreibzugriff gewähren und neu starten. Nur die `.cer`-Datei weitergeben. Vertrauensdateien außerhalb von `trusted` vorbereiten und dann atomar verschieben.

| Modus pro Funktion | Aufruf ohne Anforderung | Aufruf mit true |
|---|---|---|
| off | Aus | Versand abgelehnt |
| optional | Aus | Ein |
| required | Immer ein, auch bei explizitem false | Ein |

Beispiel für die Argumente des einzigen MCP-Werkzeugs send_message.

```json
{
  "to": ["bob@example.org"],
  "subject": "Unterlagen",
  "body": "Die Auswertung liegt vor.",
  "sign": true,
  "encrypt": true
}
```

OpenSSL signiert den vollständigen MIME-Inhalt einschließlich Anhängen als CMS signed-data mit SHA-256. Danach verschlüsselt es optional mit AES-256-CBC. Betreff, äußere Kopfzeilen und SMTP-Umschlag bleiben sichtbar. Für Integrität und Vertraulichkeit beide Modi auf required stellen und beim Empfänger eine vertrauenswürdige Signatur verlangen. Sind Schlüssel ungeeignet oder Zertifikate nicht verfügbar, wird die angeforderte Funktion nicht abgeschaltet.


### Automatische Erstausstellung und mehrere Geräte

```dotenv
SMIME_AUTO_CREATE_CERTIFICATE=true
SMIME_CERTIFICATE_VALIDITY_DAYS=730
SMIME_TRUSTED_DIR=/data/certificates/trusted
CERTIFICATE_ENDPOINT=true
```

Die Erstausstellung ist standardmäßig aus. Für den ersten Dienststart ein dauerhaftes, beschreibbares Datenverzeichnis bereitstellen. Die Laufzeit von 1 bis 3650 Tagen gilt nur für neue selbstsignierte RSA-3072-Zertifikate. Ein vorhandenes Paar bleibt erhalten, auch bei Ablauf. Bei beschädigter Auswahl oder verwaisten Schlüsseldateien bricht die Erstausstellung ab. Nach der Einrichtung Fingerabdruck sichern, verschlüsseltes Backup anlegen und die Option wieder ausschalten. Ein vollständig verlorener Datenordner ist bei aktiver Option von einer Neuinstallation nicht unterscheidbar.

```text
data/certificates/trusted/
└── alice@example.org/
    ├── Outlook.cer
    └── FairEmail.pem
```

Den expliziten Ordner vor dem Start anlegen. Ohne Variable wird automatisch der optionale Unterordner `certificates/trusted` unter DATA_DIR verwendet. Pro Datei genau ein öffentliches DER- oder PEM-Zertifikat, frei benannt. Fingerabdrücke unabhängig bestätigen. Nur die Administration darf das Verzeichnis ändern. Die Adresse im Subject Alternative Name muss zur Ordneradresse passen. Falsche Adresse, abgelaufene Zertifikate, ungeeigneter Verwendungszweck und ungültige Dateien verhindern den Start. Änderungen gelten beim nächsten verschlüsselten Versand. Bei ungültigem Bestand scheitert die Verschlüsselung. Bei Entzug auch ältere Einträge derselben Gegenstelle entfernen. Die Adressfreigabe bleibt separat erforderlich.

Der HTTP-Export ist optional. Private Schlüssel und die Verwaltung des Vertrauens bleiben lokal.

Die eigene Adresse kommt aus MAIL_FROM. Für alle Geräte dieselbe Nachricht mit allen passenden RSA-Zertifikaten verschlüsseln. Bestehende recipient-Importe gelten zusätzlich. Über `recipient list` sind nur CLI-Importe sichtbar. Die Verschlüsselungsregel bleibt unabhängig von der Erstausstellung. Für erzwungenen Schutz SMIME_SIGN_MODE und SMIME_ENCRYPT_MODE auf required stellen.

Bei Quadlet erzeugt die aktivierte Option einen beschreibbaren Mount. Nach Abschalten mit --update neu erzeugen. Bei Compose für die Erstausstellung in compose.smime.yaml den Mount auf rw stellen und danach wieder auf ro. Siehe auch [Caddy und Compose](CADDY.md).

## Schlüssel lokal verwalten

Im Projektordner eine private .env mit MAIL_FROM vorbereiten. Für das folgende Beispiel Bash verwenden. Der Verwaltungscontainer benötigt keinen Netzwerkzugang. Die produktive Instanz liest denselben Datenordner schreibgeschützt. Bei der Übernahme eines bestehenden Schlüssels import statt create verwenden.

```bash
umask 077
mkdir -p data import export secrets
sender_admin() {
  podman run --rm --network none --userns=keep-id:uid=65532,gid=65532 \
    --read-only --cap-drop=ALL --security-opt=no-new-privileges \
    -v "$PWD/data:/data" -v "$PWD/import:/import:ro" -v "$PWD/export:/export" \
    -v "$PWD/secrets:/keys:ro" -e SMIME_PASSWORD_FILE=/keys/p12pass \
    localhost/simple-mail-sender:latest "$@"
}
sender_admin certificate create --email alice@example.org --days 365
sender_admin certificate list
sender_admin certificate export --format cer > export/alice.cer
```

Die Adresse im Signaturzertifikat muss MAIL_FROM entsprechen. Für neue selbstsignierte Schlüssel wird RSA mit 3072 Bit verwendet. Den SHA-256-Fingerabdruck über einen unabhängigen Kanal bestätigen. Zum Wechsel ein neues Paar erstellen oder importieren. Bisherige Paare bleiben erhalten. Mit `sender_admin certificate activate SHA256` ein früheres Paar aktivieren. Vor dem Austausch die laufende Instanz anhalten.

Für PKCS#12 ein starkes Passwort in secrets/p12pass hinterlegen, mindestens 16 Zeichen. Backup sichert das aktive Paar. Das Ziel muss neu sein. Die private Schlüsseldatei im Datenordner liegt unverschlüsselt mit restriktiven Dateirechten vor. Datenordner und Datenträger schützen. Der Import übernimmt das Blattzertifikat und den Schlüssel. Zwischenzertifikate werden nicht mitgespeichert.

```bash
sender_admin certificate backup /export/signatur.p12
sender_admin certificate import /import/signatur.p12
# Alternativ PEM-Zertifikat und passender unverschlüsselter PEM-Schlüssel
sender_admin certificate import /import/signatur.pem /import/signatur.key
```

## Empfänger freigeben

Nur unabhängig bestätigte öffentliche Zertifikate importieren. Der Import erteilt Vertrauen für genau diese Adresse und diesen Fingerabdruck. Es gibt keine automatische Übernahme aus Nachrichten und keine Online-Sperrprüfung. Bei Widerruf das Zertifikat entfernen. Auch ein zweites Gerät kann über ein weiteres Zertifikat für dieselbe Adresse entschlüsseln.

```bash
sender_admin recipient import bob@example.org /import/bob.cer
sender_admin recipient import bob@example.org /import/bob-phone.pem
sender_admin recipient list bob@example.org
sender_admin recipient remove bob@example.org SHA256
```

Der Sender prüft beim Import und beim Versand die Laufzeit, E-Mail-Adresse im Subject Alternative Name, Verwendungszweck und RSA-Eignung zur Schlüsselverschlüsselung (mindestens 2048 Bit). Jedes hinterlegte Empfängerzertifikat muss verwendbar sein. Bei einem abgelaufenen Gerät zuerst die Zuordnung bereinigen. Die SMTP-Allowlist ist zusätzlich erforderlich.

Bei Verschlüsselung bilden To und CC eine Gruppe. Jeder BCC-Empfänger bekommt eine eigene verschlüsselte Kopie. Alle Kopien werden vor der ersten SMTP-Verbindung vorbereitet. Das Größenlimit gilt pro MIME-Nachricht, zusätzlich maximal 64 MiB über alle geschützten Kopien pro Auftrag. Das Stundenlimit zählt Aufträge vor Beginn der kryptografischen Verarbeitung, auch wenn sie danach fehlschlagen. Bei Fehler nach einer erfolgreichen Kopie wird Teilannahme gemeldet. Keine automatische Wiederholung.

## Öffentlicher Schlüssel

Bei CERTIFICATE_ENDPOINT=true liefert GET /certificate.cer das öffentliche DER-Zertifikat eines gültigen Signaturzertifikats gemäß CERTIFICATE_REQUIRE_AUTH. MCP bietet keine Zertifikatsressourcen mehr. send_message meldet bei Erfolg signed und encrypted in structuredContent. Den Token niemals an externe Empfänger geben. Nur das exportierte Zertifikat weiterreichen. Der private Schlüssel ist ausschließlich lokal verwaltbar.

## Betrieb

- Quadlet mit `python3 ../quadlet.py simple-mail-sender --update` neu erzeugen, falls schon installiert. Danach die Benutzerdienste neu laden und den Sender neu starten. Ist S/MIME aktiviert, bindet die Vorlage data schreibgeschützt ein.
- Rootloses Podman mit Compose über `podman compose -f compose.yaml -f compose.podman.yaml -f compose.smime.yaml up -d` starten. Bei Docker compose.podman.yaml weglassen und die Dateien für UID 65532 lesbar einbinden.
- Podman Secrets mit `podman secret create sender_token DATEI` und `podman secret create sender_password DATEI` aus privaten Dateien erzeugen. In .env MCP_AUTH_TOKEN_FILE=/run/secrets/sender_token und SMTP_PASSWORD_FILE=/run/secrets/sender_password setzen, direkte Werte leeren. Quadlet bindet beide mit Modus 0400 ein. Für Compose optional compose.secrets.yaml ergänzen und secrets/sender_token sowie secrets/sender_password anlegen.
- Ressourcenlimits je Instanz sind 512 MiB, eine CPU und 64 Tasks. Bei großen Anhängen und vielen BCC-Kopien Last vor produktiver Nutzung prüfen.
