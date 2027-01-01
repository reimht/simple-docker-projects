# Mail-Versand in Arcane

[Gemeinsame Einrichtung und Anmeldung](../../ARCANE.md) · [Compose](compose.yaml) · [Variablen](.env.example)

Für das Projekt `simple-mail-sender` den Pfad `simple-mail-sender/arcane/compose.yaml` verwenden. Die Vorlage ist für einen SMTP-Anbieter mit STARTTLS eingerichtet.

| Einstellung | Beispiel oder Vorgabe |
|---|---|
| `GHCR_OWNER`, `IMAGE_TAG` | Eigentümer des Pakets und zunächst `latest` |
| `MCP_PORT` | `8002` auf dem Host und im Container |
| `MCP_AUTH_TOKEN` | Separat erzeugtes Token für den MCP-Client |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_SECURITY` | `smtp.example.invalid`, `587`, `starttls`. Alternativ `465` mit `ssl` |
| `SMTP_USER`, `SMTP_PASSWORD` | Eigene SMTP-Anmeldedaten gemäß Anbieter |
| `MAIL_FROM`, `MAIL_FROM_NAME` | Freigegebene Absenderadresse und Anzeigename |
| `ALLOWED_TO` | Zunächst nur die eigene Testadresse. Mehrere Einträge durch Kommas trennen |

Für die erste Prüfung `curl -fsS http://127.0.0.1:8002/skill.md` auf dem Host ausführen. Danach mit dem [Anmeldetest](../../ARCANE.md#3-anmeldung-testen-ohne-daten-zu-ändern) prüfen, ob genau das Werkzeug `send_message` erscheint. Beide Prüfungen kommen ohne Mailversand aus. Sie prüfen keine SMTP-Anmeldedaten oder Zustellung.

Die Vorlage verwendet die öffentlichen CA-Zertifikate im Image. Für eine private CA muss das Zertifikat zusätzlich als schreibgeschützte Datei eingebunden und `SMTP_CA_FILE` auf den Containerpfad gesetzt werden. Details zu Empfängerregeln und Limits stehen in der [Projektanleitung](../README.md).

## Optionales S/MIME

Für S/MIME den vorbereiteten Datenordner als Bind-Mount nach `/data` eintragen und die Container-UID 65532 berücksichtigen. Für die Erstausstellung und die erste Kopie nach `certificates/public/certificate.cer` Schreibzugriff erlauben. Danach genügt ein schreibgeschützter Mount. Bei Podman das User-Namespace-Mapping beachten. Die Voreinstellung ohne S/MIME benötigt keinen Datenordner. Die Felder mit Suffix _FILE erfordern separate Secret-Mounts. Siehe [Zertifikate und Betriebsmodi](../SMIME.md).
