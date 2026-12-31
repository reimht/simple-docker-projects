# Arbeitsstand Mail-Empfang

## Umgesetzt

- [x] Anfragenlimit, Burst, Parallelität sowie RAM-, CPU- und Prozessgrenzen.
- [x] Löschfristen pro Übergabe und optionale S/MIME-Signaturprüfung.
- [x] Secret-Dateien für Podman, Quadlet und Compose.
- [x] Einzelne Anhänge gezielt lesen und Nachrichten filtern und seitenweise auflisten.
- [x] Speicherprüfung, geschützter Betriebsstatus und Zertifikatswarnungen.
- [x] Verschlüsseltes Offline-Backup mit optionaler Nachrichtensicherung und Wiederherstellung.
- [x] Isolierter Test mit Versandcontainer, SMTP-/IMAP-Testserver und Empfangscontainer.
- [x] Sicherheitsprüfung des Receiver-Images vor der Veröffentlichung in GitHub Actions.
- [x] Separater optionaler Gateway-Stack mit Caddy, OAuth-Proxy und Redis.

## Abnahme auf dem Zielsystem

- [ ] Eigenes Testpostfach mit FairEmail, Thunderbird und Outlook Classic prüfen. Vor Freigabe der Löschung Wiederherstellung und Dublettenbehandlung am Ziel testen.
- [ ] Auf dem VServer reale Spitzenlast mit parallelen großen Anhängen messen und Speichergrenzen bei Bedarf anpassen.
- [ ] Vor öffentlicher Freigabe Domain, TLS, Identitätsanbieter, Gruppe, Client-Callbacks und Firewall einrichten. Berechtigte, gruppenfremde und abgelaufene Zugänge mit den vorgesehenen MCP-Clients prüfen. Siehe [Gateway](gateway/README.md).
- [ ] Beim ersten GitHub-Lauf Ergebnis für Docker und die Registry-Berechtigungen prüfen.

[Arbeitsprotokoll](FORTSCHRITT.md) · [Betrieb und Sicherung](BETRIEB.md)
