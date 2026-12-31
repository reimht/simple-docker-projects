# S/MIME für simple-mail-sender

Die Auslieferung lässt Signierung und Verschlüsselung ausgeschaltet. Unabhängig davon bleibt TLS für SMTP Pflicht. Die Empfängerfreigabe gilt vor jeder kryptografischen Verarbeitung für To, CC und BCC.

## Konfiguration

```dotenv
SMIME_SIGN_MODE=optional
SMIME_ENCRYPT_MODE=optional
CERTIFICATE_ENDPOINT=true
```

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

Mit CERTIFICATE_ENDPOINT=true und gültigem Signaturzertifikat liefern GET /certificate.cer und MCP resources/read mit URI `smime://sender/certificate.cer` das öffentliche DER-Zertifikat, in MCP als Base64. Beide Zugriffe erfordern das gleiche Bearer-Token wie der Versand. Den Token niemals an externe Empfänger geben. Nur das exportierte Zertifikat weiterreichen. Der private Schlüssel ist ausschließlich lokal verwaltbar.

## Betrieb

- Quadlet mit `python3 ../quadlet.py simple-mail-sender --update` neu erzeugen, falls schon installiert. Danach die Benutzerdienste neu laden und den Sender neu starten. Ist S/MIME aktiviert, bindet die Vorlage data schreibgeschützt ein.
- Rootloses Podman mit Compose über `podman compose -f compose.yaml -f compose.podman.yaml -f compose.smime.yaml up -d` starten. Bei Docker compose.podman.yaml weglassen und die Dateien für UID 65532 lesbar einbinden.
- Podman Secrets mit `podman secret create sender_token DATEI` und `podman secret create sender_password DATEI` aus privaten Dateien erzeugen. In .env MCP_AUTH_TOKEN_FILE=/run/secrets/sender_token und SMTP_PASSWORD_FILE=/run/secrets/sender_password setzen, direkte Werte leeren. Quadlet bindet beide mit Modus 0400 ein. Für Compose optional compose.secrets.yaml ergänzen und secrets/sender_token sowie secrets/sender_password anlegen.
- Ressourcenlimits je Instanz sind 512 MiB, eine CPU und 64 Tasks. Bei großen Anhängen und vielen BCC-Kopien Last vor produktiver Nutzung prüfen.
