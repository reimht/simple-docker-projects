# Schulrecht im Zeitvergleich · Niedersachsen

[Startseite](index.html) · [Katalog](katalog.json)

41 historische Textstände zu 21 Vorschriften für die Prüfung von Software. Zum Lesen den vollständigen Ordner herunterladen und `index.html` lokal öffnen. Für GitHub Pages den gesamten Inhalt einschließlich Unterordnern und `.nojekyll` als statische Website verwenden. Kein Serverprogramm, JavaScript oder externer Dienst erforderlich.

Die Sammlung ist eine nichtamtliche Arbeitshilfe. Die Auswahl ist weder lückenlos noch eine Feststellung der aktuell geltenden Rechtslage. Dokumentdatum und Prüftag haben verschiedene Bedeutungen. Die Datumsangabe im Dateinamen bezeichnet das Dokument. Für Vergleiche ist der gesonderte Prüftag vorgesehen. Die Daten erlauben keine automatische Fortschreibung bis zum nächsten Dokumentdatum.

## Automatisierte Vergleiche

1. Im JSON-Katalog nach Kürzel und Prüftag auswählen. Nur bei eindeutiger Zuordnung vergleichen.
2. Unter `teile` den vollständigen Schlüssel auswählen, etwa `Anlage 4/§ 7`. Über `anker` lässt sich der Teil im Browser anspringen. Das umschließende HTML-Element für den Vergleich ist `section` mit der ID aus `block`. Zusammengefasste Aufhebungsvermerke können mehrere Schlüssel im selben Block haben. Diesen nur einmal zählen.
3. Hinweise aus `aside` aus dem Textvergleich entfernen. Überschriften, hochgestellte Satznummern und Tabellen gesondert vergleichen. Zahlen, Einheiten, Fristen und verneinende Wörter unverändert belassen.
4. Bei abweichenden oder nicht sicher zugeordneten Teilen eine Prüfung auslösen. Keine automatische Übernahme in die Vergleichsquelle.

| Prüfrolle | Verwendung |
|---|---|
| Vergleichstext | Für den Textvergleich vorgesehen. Keine Gewähr für Fehlerfreiheit oder Unabhängigkeit. |
| Bearbeiteter Stand | Änderungen oder rekonstruierte Struktur im Dokument. Vor Einzelbewertungen Bearbeitungsnachweise prüfen. |
| Portalvergleich | Gleiche Portalherkunft wie beim zu prüfenden Download. Nur technische Gegenprobe. |
| Archivübernahme | Nicht als unabhängigen Nachweis für denselben Download werten. |
| Anhang | Historisches Zusatzmaterial außerhalb des Vergleichs des geltenden Haupttexts. |

Der Katalog enthält SHA-256-Werte der HTML-Dateien, der kuratierten Basisdateien und der herangezogenen Vergleichsdateien. `quellblock_sha256` bezieht sich auf den Zeilenblock der kuratierten Vorlage mit LF zwischen den Zeilen. Die Dateiprüfsummen gelten für unveränderte UTF-8-Dateien. Die Werte dokumentieren den technischen Stand, keine amtliche Authentifizierung.

Übernommene HTML-Tabellen erhalten die Zellstruktur. Bei Textauszügen aus PDF bleibt das Spaltenlayout ohne zuverlässig erkennbare Zellgrenzen in Festbreite. Hier sind Zuordnung von Zahlen, hochgestellte Zeichen, Formulare und Fußnoten am Original zu prüfen. Die enthaltenen Quellenangaben begründen keine pauschale Lizenz für Fremdmaterial.
