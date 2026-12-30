# Checkliste für den öffentlichen GitHub-Upload

Das Repository umfasst alle Projekte unter `server/`. Die Befehle im Stamm des Repositorys ausführen. Die Prüfung selbst veröffentlicht nichts.

## Einmal pro lokalem Klon

- [ ] Den [Pre-Push-Hook](.githooks/pre-push) prüfen. Er benötigt Python 3.8 oder neuer und für Rückfragen ein Terminal mit `/dev/tty`.
- [ ] Mit `git config --get core.hooksPath` und `git rev-parse --git-path hooks/pre-push` prüfen, ob schon eigene Hooks eingerichtet sind. Vorhandene Hooks erhalten und bei Bedarf beide Prüfungen kombinieren. Ohne eigene Hooks mit `git config --local core.hooksPath .githooks` aktivieren. Diese lokale Einstellung wird beim Klonen nicht übernommen.
- [ ] Eine private Liste im Stamm anlegen. Unter Linux kann sie mit folgenden Befehlen erstellt und bearbeitet werden.

```sh
(umask 077 && touch .github-ausschluss.txt)
chmod 600 .github-ausschluss.txt
nano .github-ausschluss.txt
git check-ignore -v .github-ausschluss.txt
git ls-files -- .github-ausschluss.txt
```

Der vorletzte Befehl muss eine Ignore-Regel anzeigen. Der letzte darf nichts ausgeben. Die Liste gehört weder in Git noch in Issues, Protokolle oder öffentliche Beispiele.

Pro Zeile einen Suchbegriff eintragen, etwa einen privaten Benutzernamen, einen Pfadbestandteil, eine interne Domain oder eine unerwünschte Bezeichnung. Keine Passwörter oder Schlüssel eintragen. Leerzeilen und Zeilen mit führendem `#` werden ignoriert. Teilzeichenfolgen werden unabhängig von der Großschreibung gefunden. Keine Sternchen oder regulären Ausdrücke verwenden.

**Fehlt die Liste oder enthält sie keine Begriffe**, erscheint eine Warnung. Nur die exakte Eingabe `WEITER` bestätigt diesen einzelnen Lauf ohne Begriffssuche. Eine andere Eingabe, die Eingabetaste allein oder ein fehlendes Terminal brechen die Prüfung ab. Bei einem Treffer gibt es keine Freigabe auf diesem Weg. Wenn Git die Liste bereits erfasst hat, wird die Prüfung ebenfalls abgebrochen.

## Vor jedem Commit

- [ ] Ziel und Umfang anhand von `git remote -v`, `git status -sb` und `git fetch origin` prüfen. Private Remote-Adressen nicht weitergeben.
- [ ] Mit `python3 .githooks/pre-push --vorschau` die Arbeitskopie einschließlich neuer, nicht ignorierter Dateien prüfen. Bei gelöschten Dateien die Löschung zunächst im Index vormerken.
- [ ] Private Pfade, Namen, E-Mail-Adressen, Gerätekennungen, lokale Maschinen, Sitzungsdaten und Dateimetadaten prüfen. Auch den Git-Autor und seine E-Mail-Adresse kontrollieren.
- [ ] Keine echten Zugangsdaten, privaten Schlüssel, Cookies, Protokolle, Backups oder Laufzeitdaten übernehmen. Alle Beispiel- und Testkonfigurationen auf Platzhalter prüfen. Einen separaten Secret-Scan der Änderungen und der ausgehenden Historie durchführen.
- [ ] Für fremden Code, Dokumente, Bilder und Daten Herkunft, Nutzungsrechte, Lizenzpflichten und Quellenangaben prüfen. Ungeklärte Materialien lokal belassen. Die [Quellen und Rechte der Landesreferenzen](simple-nds-recht-mcp/referenzen-nds/html/QUELLEN-UND-RECHTE.md) berücksichtigen.
- [ ] Die betroffenen Tests ausführen. Docker-Build-Kontexte, Workflow-Berechtigungen und automatisch veröffentlichte Container-Images prüfen.
- [ ] Nur die vorgesehenen Änderungen mit `git add -- <Pfade>` vormerken. Anschließend den tatsächlichen Index prüfen.

```sh
git diff --cached --stat
git diff --cached --check
git diff --cached
python3 .githooks/pre-push
```

## Vor dem Push

- [ ] Für eine Veröffentlichung in einem Schritt alle freigegebenen Änderungen in einem Commit zusammenfassen. Mit `git log --oneline origin/main..HEAD` prüfen, dass genau der beabsichtigte Commit vorliegt. Mit `git diff --stat origin/main HEAD` den Umfang kontrollieren.
- [ ] Vor `git push origin main` sicherstellen, dass Ziel und Branch stimmen und die Veröffentlichung gewollt ist. Bei aktiviertem Hook prüft Git automatisch ausgehende Commits einschließlich Zwischenständen, Commit-Metadaten, Pfaden, Inhalten und Tag-Nachrichten. Bei einem neuen Branch wird die erreichbare Historie geprüft.
- [ ] Bei einem Treffer den betroffenen Stand korrigieren. Ein späterer Löschcommit entfernt den früheren Inhalt nicht. Bereits offengelegte Zugangsdaten nach den [Hinweisen von GitHub](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository) umgehend sperren oder ersetzen.

## Grenzen

Die lokale Prüfung vergleicht Zeichenfolgen in UTF-8-Text. Sie entpackt keine Archive, erkennt keine Schrift in Bildern und prüft keine externen LFS-Objekte. Eine Suchliste erkennt unbekannte Geheimnisse nicht zuverlässig. Die Prüfung ersetzt weder einen Secret-Scanner noch die Rechteprüfung. Sie läuft nur in Klonen mit aktiviertem Hook. Uploads über die GitHub-Webseite und andere Clients ohne aktive Hooks sind davon unabhängig.
