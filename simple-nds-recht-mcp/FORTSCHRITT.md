# MCP-Archiv und Referenzprüfung

## 30.12.2026 · Ausgangslage

Der gespeicherte Import umfasste 19 von 21 aktivierten Vorschriften. Der Server lädt EB-AVO-GOBAK und EB-VO-GO mit Versionsverläufen nach. Maßgeblich für die Auswahl sind die 21 Einträge mit Dokument-ID. Die Klassenlisten allein aktivieren keinen Abruf.

Rohseiten, Gliederungsnummern, cite-IDs, Dokument-IDs, Markdown und Archivindex bleiben bestehen. Die Referenzordner sind reine Eingaben. Prüfergebnisse kommen separat unter data/pruefberichte an.

## 01:05 · Erste Auswertung

Für 19 Vorschriften waren 91 Stände im Archiv vorhanden. Die erste HTML-Ausgabe und der lokale Vergleich zeigen eine bisher übersehene Anlage beim Schulfahrten-Erlass. Die Portaltabelle enthält nur „Anlage“ ohne Link, die Navigation führt zum Dokument. Der Parser nutzt bei eindeutiger Nummer und Abkürzung diese Dokument-ID. Der Cachetest weist den noch nicht geladenen Text als Lücke aus.

Bei § 16 NSchG und § 72 NPersVG weist die Kontrollfassung redaktionelle Anmerkungen aus. Der Server filtert sie im Wortlaut. Die Prüfung unterscheidet diese Fälle vom fehlenden Normtext. Weitere Beobachtung – reine Zahlen in Übersichten können Abschnitte statt Paragraphen bezeichnen. Die HTML-Überschrift berücksichtigt den Originaltitel. Die bisherigen 57 Servertests bestanden vor der Erweiterung um diese Fälle.

## 01:10 · Technischer Zwischenstand

Der lokale Archivtest hat 8.911 Teilzuordnungen und 27.130 lokale Links über 91 Stände kontrolliert. Beide gemeldeten Lücken betreffen dieselbe Schulfahrt-Anlage in zwei Ständen. Die Zuordnung über die Portalnavigation ist durch einen Test abgesichert. Das neue Werkzeug archiv_html erzeugt die Fassung eines konkreten Tages aus dem Versionsarchiv. Dazu sind keine Anfragen beim Portal nötig. 61 lokale Tests bestanden.

Der Live-Abruf hat die ersten 29 Hauptabschnitte des EB-AVO-GOBAK erreicht und arbeitet an den Anlagen. Nach dem Abruf der beiden Erlasse folgt der Abgleich der 21 Übersichten mit dem Portal. Bei unveränderter Übersicht werden die vorhandenen Teilseiten erneut ausgewertet. Das ist keine Live-Neuabfrage aller bereits archivierten Einzel-IDs.

## 01:15 · Oberstufenerlasse und MCP-Betrieb

Die fünf Stände von EB-AVO-GOBAK sind erstellt. Am Exporttag stimmen alle 43 zugeordneten Teile und die 13 PDF-Anlagen mit der manuellen Referenz überein. Weitere fünf Einträge im Export sind Wegfallvermerke.

Bei EB-VO-GO Abschnitt 3 ist der HTML-Textbereich der Dokument-ID `77085173-9090-3e3a-ac85-78a55adbba3d` leer. Der Versionsverlauf nennt 01.08.2005 bis 31.07.2016. Dies ist ein Quellenbefund, keine Aussage über den rechtlichen Inhalt. Ohne Wortlaut bleibt die Lücke in der Tagesfassung sichtbar. Kein Auffüllen aus einer anderen Quelle.

Der Dienst antwortet lokal über MCP. Nach 63 erfolgreichen Containertests wurden die Werkzeugliste, der HTML-Abruf und der Fortsetzungsparameter geprüft. Die 18 schon vollständig geladenen Vorschriften wurden über die Schnittstelle zum Exporttag abgefragt.

## 01:29 · Liveabgleich

Alle 21 aktuellen Übersichten wurden abgerufen und mit den gespeicherten Übersichten verglichen. Alle 21 stimmten nach ID, Versionsverlauf, Teilen und Text überein. Die alten Teilseiten konnten wiederverwendet werden. Die fehlende Schulfahrten-Anlage wurde aus dem Portal geholt und ist für beide Stände vorhanden.

Bei der erneuten Erfassung der historischen EB-AVO-GOBAK zeigt die Übersicht von 2014 eine weitere Anlage ohne Link. Der Navigationsname endet auf „(weggefallen)“. Dieser Zusatz wird beim Zuordnen der Nummer berücksichtigt. Der Versionsverlauf belegt eine frühere Anlage 1e bis 31.07.2016 und danach einen Wegfall. Original und PDF wurden nachgeladen. Die Lesefassung ab 01.08.2015 enthält nun 47 Teile. Die Gegenprobe für den gesamten Bestand läuft offline.

## 01:33 · Ergebnis am 30.12.2026

Der Server läuft lokal auf 127.0.0.1:8000. 67 Containertests bestanden. Der authentifizierte MCP-Abruf von `archiv_html` zum 29.12.2026 lieferte für alle 21 aktivierten Vorschriften zusammen 865 Teile. Eine Fortsetzung wurde mit dem entsprechenden Dateiausschnitt abgeglichen. Der Grenztagstest lieferte für Anlage 1e EB-AVO-GOBAK am 31.07.2016 die alte Anlage mit PDF und am 01.08.2016 den belegten Wegfall.

- Sammlung (`data/lesefassungen/index.html`) mit 101 Rechtsständen und 52 lokalen PDF-Dateien. Der Index zählt im erfassten Zeitraum 1.575 Dokumentfassungen einschließlich Übersichten und 904 cite-IDs. Zu 1.574 Fassungen liegt geprüfter Text vor.
- Archivkontrolle (`data/pruefberichte/archiv.json`) über 9.237 Teilzuordnungen und 28.259 lokale Links. Keine defekten lokalen Ziele. Über alle Stände hinweg bleiben 1.201 Verweise zum Portal, einschließlich wiederholter Ziele und Verweisen aus Nebenverordnungen.
- Der abschließende Offline-Import meldet genau eine fehlende Fassung. Bei EB-VO-GO ab August 2015 (`data/lesefassungen/EB-VO-GO/2015-08-01.html`) fehlt der Wortlaut zu Abschnitt 3 bis 31.07.2016. Zum 01.08.2016 liefert der Server wieder Text. Der Archivprüfbefehl meldet diese echte Lücke mit Exitcode 1.
- Vergleich (`data/pruefberichte/vergleich.md`) und Detailbefunde (`data/pruefberichte/vergleich.json`) am Exporttag 29.12.2026. Von 883 Referenzartikeln sind 18 zusätzliche Wegfallvermerke, die restlichen 865 Teile sind zugeordnet. Zwei redaktionelle Anmerkungen sind gesondert behandelt. Keine weiteren Abweichungen bei normiertem Abschnittstext, HTML-Tabellenzellen und Hochstellungen. Alle 17 verglichenen PDF-Anlagen sind bytegleich. Die manuellen Gesamtexporte stammen aus demselben Portal. Der Vergleich prüft die technische Übernahme, keine unabhängige rechtliche Richtigkeit.
- 88 von 98 historischen Stichproben waren zuordenbar, davon 37 von 41 aus dem Git-Prüfbestand, 22 von 23 aus Schure und 29 von 34 aus Landes- und NiBiS-Texten. Ohne passende Fassung bleiben frühere EB-BbS, Schulfahrten und Waffen. Die Quellen überschneiden sich. Niedrige Textabdeckung betrifft EB-AVO-GOBAK mit zahlreichen Formularen und den NiBiS-Schulfahrten-Text. Diese Messung prüft keine Tabellengeometrie oder fachliche Gleichwertigkeit. Den historischen Vergleich nicht als Freigabe behandeln.

Die Referenzsammlungen blieben unverändert. Die lokal erzeugten Berichte und Fassungen unter data/ sind nicht für Git vorgesehen.
