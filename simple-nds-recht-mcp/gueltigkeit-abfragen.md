# Das Portal: Gültigkeitszeiträume abfragen

Geprüft am 25.12.2026 im Browser auf <${NI_RECHT_BASIS_URL}>. Eine offizielle Schnittstelle oder Beschreibung habe ich nicht gefunden. Alle Angaben stammen aus dem Verhalten der Suchseite und können sich ändern.

Ergänzt `quelle-aufbau.md` und `archiv-ordnerstruktur.md`. Abschnitt 12 beschreibt, wie ein Programm fehlende, noch nicht geltende und falsch gelesene Teile unterscheidet.

## 1. Ergebnis

Ja, das geht einfacher. Der Server muss nicht jeden Paragrafen öffnen, um die passende Fassung zu finden. Die Suche des Portals liefert Listen mit Dokument-ID und Gültigkeitsbeginn:

| Frage | Weg | Aufwand beim NSchG |
|---|---|---|
| Was galt an einem Tag? | A: Suche mit Datum | 222 Treffer, 19 Seiten |
| Welche Fassungen gibt es überhaupt? | B: Suche über alle Fassungen | 953 Treffer, 80 Seiten |
| Von wann bis wann gilt dieser eine Teil genau? | C: Versionsverlauf der Dokumentseite | 1 Seite je Teil |

**Wichtig:** Die Datumssuche hat einen Fehler am letzten Gültigkeitstag. Deshalb immer **zwei Tage abfragen**, siehe Abschnitt 4.

Die Listen enthalten nicht den Wortlaut. Den holt der Server danach über die Dokument-ID.

## 2. Weg A: Was galt an einem Tag?

```
${NI_RECHT_BASIS_URL}/search?query=22410010000000&date_operator=on&pit=all&date_type=law_pit&date=2014-03-15
```

| Parameter | Wert | Bedeutung |
|---|---|---|
| `query` | `22410010000000` | Suchbegriff, siehe Abschnitt 5 |
| `date_operator` | `on` | „gültig am“ |
| `date_type` | `law_pit` | Datum meint den Rechtsstand |
| `date` | `2014-03-15` | Stichtag, **nur als JJJJ-MM-TT** |
| `pit` | `all` | alle Fassungen einbeziehen |
| `page` | `1` | zweite Trefferseite, die erste hat kein `page` |

Dieselbe Adresse entsteht auf der Suchseite über das Feld „Gültig am“ und den Knopf „Anwenden“.

Bei gültigem Datum zeigt das Portal den Hinweis „Gesetze und Verordnungen nach Rechtsstand“. Fehlt er, hat der Datumsfilter vermutlich nicht gegriffen.

## 3. Weg B: Alle Fassungen auf einmal

```
${NI_RECHT_BASIS_URL}/search?query=22410010000000&pit=all
```

Beim NSchG sind das 953 Treffer, die ältesten mit Beginn 01.08.1974. Einer davon ist eine Seite aus dem Vorschriftenkatalog, keine Fassung.

Jeder Treffer enthält:

| Angabe | Beispiel |
|---|---|
| Titel des Teils | `§ 61 NSchG, Erziehungsmittel, Ordnungsmaßnahmen` |
| Dokument-ID (im Link) | `895936af-cc9b-3519-a0b1-3533d87ea596` |
| Rechtsstand = **erster** Gültigkeitstag | `01.08.2011` |
| Gliederungsnummer | `22410010000000` |

**Der letzte Gültigkeitstag fehlt.** Er lässt sich berechnen: Tag vor dem Beginn der nächsten Fassung desselben Teils.

Beispiel § 61 NSchG:

| Beginn | Ende (berechnet) | Dokument-ID |
|---|---|---|
| 01.08.1974 | 19.12.1997 | `847d9d96-66b1-3135-9c22-fe21589fbdd7` |
| 20.12.1997 | 31.07.2007 | `5b169c78-8c49-37c4-ae70-fcc69bf4bdc5` |
| 01.08.2007 | 31.07.2011 | `f24aaf2c-e68d-3fa2-a253-8295044f92ac` |
| 01.08.2011 | 31.07.2015 | `895936af-cc9b-3519-a0b1-3533d87ea596` |
| 01.08.2015 | 31.07.2020 | `bab9471e-e12b-3358-acfc-206067171ba8` |
| 01.08.2020 | offen | `081b56b5-f1a8-3588-82a7-7a6297d6c278` |

Beginn und Dokument-ID stammen hier aus dem Versionsverlauf der Dokumentseite. Das berechnete Ende stimmt in allen Zeilen mit dem dort genannten Ende überein. In der Trefferliste selbst habe ich die Fassungen ab 2011 und ab 2020 gesehen, mit demselben Beginn.

Grenzen der Berechnung:

- Wegfallende Paragrafen führt das Portal oft als eigene Fassung weiter, etwa `§ 24 NSchG (weggefallen)` ab 01.09.2002. Dann stimmt die Berechnung.
- Fehlt eine solche Fassung, wirkt der Teil fälschlich unbegrenzt gültig. Bei jeder letzten Fassung deshalb einmal Weg C nutzen.
- Überschriften können sich ändern. Fassungen über den Anfang des Titels zuordnen (`§ 61 NSchG`), nicht über den ganzen Titel.

Weitere Werte für `pit`: `in_force` (aktuell), `future` (zukünftig), `history` (historisch), `out_of_force` (außer Kraft). Ohne `pit` zeigte die Suche im Test nur aktuelles Recht.

## 4. Fehler am letzten Gültigkeitstag

Die Datumssuche lässt eine Fassung schon **an** ihrem letzten Gültigkeitstag weg. Zwei Tests:

| Suche | Stichtag | Treffer | Ergebnis |
|---|---|---|---|
| `SchrARdErl` | 18.11.2025 | 6 | richtig |
| `SchrARdErl` | **19.11.2025** | **4** | Abschnitt 5 und Übersicht fehlen, obwohl sie laut Portal bis 19.11.2025 gelten |
| `SchrARdErl` | 20.11.2025 | 6 | richtig, neue Fassungen |
| `§ 61 NSchG Erziehungsmittel` | 30.07.2015 | 8 | § 61 dabei |
| `§ 61 NSchG Erziehungsmittel` | **31.07.2015** | **2** | § 61 fehlt, obwohl er laut Portal bis 31.07.2015 gilt |

Das betrifft gerade die Tage, die in der Schule zählen: Der **31. Juli** ist oft der letzte Tag vor einer Änderung zum neuen Schuljahr.

**Abhilfe:** Stichtag und Vortag abfragen und beide Listen zusammenlegen.

```
gültig am Stichtag = Treffer(Stichtag) + Treffer(Stichtag − 1 Tag)
```

- Was am Vortag erscheint, gilt mindestens bis zum Stichtag, weil das Portal den letzten Tag weglässt.
- Was am Stichtag neu beginnt, steht in der Liste des Stichtags.
- Doppelte Dokument-IDs nur einmal zählen.
- Nicht erfasst wird nur eine Fassung, die genau einen Tag galt.

Sollte das Portal den Fehler beheben, liefert diese Regel am ersten Tag einer Änderung zwei Fassungen desselben Teils. Der Server nimmt dann die mit dem späteren Beginn. Der Testfall 31.07.2015 in Abschnitt 9 zeigt, ob der Fehler noch besteht.

## 5. Welcher Suchbegriff?

| Vorschrift | Begriff | Grund |
|---|---|---|
| NSchG | `22410010000000` | lange Nummer; auf den geprüften Seiten kamen nur Treffer aus dem NSchG |
| BbS-VO | `BbS-VO` | hat nur die Sammelnummer 22410; 53 Treffer am 15.03.2014 |
| Erlasse | Abkürzung, z. B. `SchrARdErl` | meist nur Sammelnummer |

Die Suche geht über den **Volltext**. `§ 61 NSchG` findet 77 Rechtsvorschriften, weil auch Texte erscheinen, die § 61 nur erwähnen. Jeden Treffer deshalb prüfen:

1. Der Titel passt: `§ … NSchG`, `Anlage … BbS-VO`, `Abschnitt … SchrARdErl` oder die Übersicht, z. B. `NSchG,NI - Niedersächsisches Schulgesetz`.
2. Die Gliederungsnummer passt.
3. Es steht „Rechtsstand:“ dabei. Bei Katalogseiten steht dort „Erscheinungsdatum:“; diese weglassen.

## 6. Weg C: Genauer Zeitraum eines Teils

```
${NI_RECHT_BASIS_URL}/browse/document/895936af-cc9b-3519-a0b1-3533d87ea596
```

Der Versionsverlauf auf dieser Seite nennt alle Fassungen des Teils mit **Beginn und Ende**. Er ist die maßgebliche Angabe, wenn Liste und Berechnung nicht zusammenpassen. Der MCP-Server nutzt nur diesen Weg.

**Maßgeblich ist der Versionsverlauf der heutigen Fassung**, erreichbar über `/browse/document/cite/<cite-ID>`. Eine alte Seite kann über sich selbst falsche Angaben machen (§ 133 NBG, siehe Abschnitt 12).

## 7. Fallen

| Falle | Folge | Schutz |
|---|---|---|
| Datum als `19.11.2025` | Seite „nicht gefunden“ | immer `2025-11-19` |
| Unzulässige Sortierung, z. B. `sort_order=paragraph_asc` ohne Werkfilter | „keine passenden Dokumente gefunden“, obwohl es Treffer gibt | `sort_order` weglassen; bei „Fehlermeldung“ abbrechen |
| Suche „Innerhalb von NSchG“ (`content_tree_nodes`) mit altem Datum | **unvollständig**: 102 statt 222 Treffer am 15.03.2014. § 4, § 5, § 11 und § 12 fehlen zum Beispiel. Offenbar kennt der Werkfilter nur Fassungen, die heute noch gelten | für alte Stichtage nicht verwenden |
| Null Treffer | kann ein Fehler sein | nie als „gab es damals nicht“ melden |
| 12 Treffer je Seite | Rest wird übersehen | Trefferzahl lesen, Seiten = aufgerundet (Zahl / 12), am Ende nachzählen |

## 8. Ablauf für den MCP-Server

**Für einen einzelnen Stichtag**

1. Weg A für den Stichtag, alle Seiten.
2. Weg A für den Vortag, alle Seiten.
3. Treffer prüfen (Abschnitt 5) und zusammenlegen (Abschnitt 4).
4. Anzahl der gelesenen Treffer mit der angezeigten Trefferzahl vergleichen.
5. Teile mit der Übersichtsseite desselben Stichtags vergleichen. Fehlt ein Teil, diesen über Weg C klären.
6. Wortlaut über die Dokument-IDs laden. Zeitraum auf der Dokumentseite gegenprüfen.

**Für viele Stichtage oder lokale Speicherung**

1. Einmal Weg B, alle Seiten.
2. Ende je Fassung berechnen, letzte Fassungen über Weg C prüfen.
3. Als `index.csv` speichern (siehe `archiv-ordnerstruktur.md`).
4. Danach beantwortet der Server jeden Stichtag aus dem Index, ohne neue Suche. Der Fehler aus Abschnitt 4 spielt dabei keine Rolle.
5. Neue Fassungen regelmäßig mit `pit=in_force` und `pit=future` nachladen.

Für deinen Zweck, mehrere Stichtage zu denselben Vorschriften, ist der zweite Ablauf der bessere.

## 9. Testfälle

Der MCP-Server beantwortet Stichtage vor seinem Ab-Datum nicht (siehe `LIESMICH.md`, Abschnitt 6). Für die älteren Fälle `AB_DATUM=alle` setzen. `selbsttest` prüft auch ältere Fassungen.

| Abfrage | Erwartet |
|---|---|
| § 61 NSchG am 15.03.2014 | `895936af-cc9b-3519-a0b1-3533d87ea596` |
| § 61 NSchG am 31.07.2015 | `895936af-…` (nur mit Vortag zu finden) |
| § 61 NSchG am 01.08.2015 | `bab9471e-e12b-3358-acfc-206067171ba8` |
| Übersicht NSchG am 15.03.2014 | `4a72cf45-2021-36a9-a222-a332714d1e6d` |
| Abschnitt 5 SchrARdErl am 19.11.2025 | `4e7aa872-aa16-3a44-a0ae-e4115b642a8b` (nur mit Vortag zu finden) |
| Abschnitt 5 SchrARdErl am 20.11.2025 | `60140426-4f79-3721-af84-4d5a8d78dc52` |
| § 133 NBG am 31.05.2026 | `43c529d3-f881-33a7-9249-ffb13a617958`, mit Hinweis auf den Widerspruch im Portal |
| § 133 NBG am 01.06.2026 | `a0859c9b-06df-3555-885e-45e69d0c77cc` |
| § 119 NBG am 01.04.2009 | gilt nicht (erst ab 01.07.2009), keine Lücke |
| § 99 NPersVG am 01.04.1994 | gilt nicht (erst ab 01.08.1994), keine Lücke |
| Anlage NBG am 01.01.2024 | `68a29a19-d1ef-321f-8a86-75b32e3a97ca`, auch wenn die Übersicht „Anlage 1“ sagt |
| § 58a NSchG am 26.06.2026 | `a5490fd5-f5e4-30b8-b55e-86bb4e3b7f8a` |
| § 2a NVwVfG am 01.01.1977 | gilt nicht (erst ab 01.10.2022), keine Lücke |
| NSchG ganz am 01.01.2001 | die Suche nennt 202 Treffer, also 201 Teile und die Übersicht |
| NSchG ganz am 15.03.2014 | die Suche nennt 222 Treffer, also 221 Teile und die Übersicht |
| NSchG ganz am 01.08.2015 | die Suche nennt 222 Treffer, also 221 Teile und die Übersicht |

## 10. Noch offen

- **Nur im Browser geprüft.** Ob ein einfaches Programm ohne Browser dieselben Trefferlisten bekommt, muss der erste Test auf deinem Server zeigen.
- Beim NSchG habe ich am 15.03.2014 die erste und die letzte Trefferseite gelesen, nicht alle 19. Ob die 222 Treffer das Gesetz vollständig abbilden, prüft Schritt 5 im Ablauf.
- Bei der BbS-VO habe ich nur die erste von fünf Trefferseiten gelesen.
- Der MCP-Server ruft die Suche nicht auf. Er arbeitet mit Übersichten und Versionsverläufen (Weg C). Die Trefferzahlen aus Abschnitt 9 eignen sich zur Gegenprobe von Hand.

## 11. Regeln für den Abruf

- `robots.txt` sperrt für automatische Programme `/search/`. Die Adressen hier beginnen mit `/search?`. Dem Wortlaut nach fallen sie nicht darunter, gemeint sein kann die Suche trotzdem. `/browse/` ist nicht gesperrt.
- Der [Nutzungsvorbehalt](${NI_RECHT_BASIS_URL}/nutzungsvorbehalt) untersagt kommerzielles Text- und Data-Mining.
- Gesetze, Verordnungen und amtliche Erlasse sind nach § 5 Abs. 1 UrhG gemeinfrei. Für die Datenbank des Betreibers kann eigener Schutz bestehen.
- Vor Weg B über viele Vorschriften beim Betreiber des Portals nachfragen. Sonst: eine Anfrage zur Zeit, Pausen, Ergebnisse speichern statt neu laden.

Das ist keine Rechtsberatung.

## 12. Fehlt, gilt nicht oder falsch gelesen

Anlass: In 37 Lesefassungen standen 399 Markierungen `FEHLT`. Nach der Prüfung im Portal am 25.12.2026 war fast keine davon richtig. Zugleich fehlten in den Lesefassungen des NSchG von 2001 bis 2007 die meisten Paragrafen, ohne dass das klar gemeldet wurde.

### Drei Zustände statt einem

| Zustand | Bedingung | Ausgabe |
|---|---|---|
| **Text** | Eine Fassung gilt am Stichtag. Auch „(weggefallen)“ ist ein Text. | Wortlaut |
| **Gilt nicht** | Der Versionsverlauf ist gelesen, der Stichtag liegt vor der ersten oder nach der letzten Fassung. | am Ende der Lesefassung mit Grund, **kein** `FEHLT` |
| **Fehlt** | Der Teil müsste da sein, wurde aber nicht gefunden, nicht geladen oder ist widersprüchlich. Auch eine Lücke mitten im Versionsverlauf zählt dazu. | `FEHLT` mit Grund |

„Gilt nicht“ heißt genau: Das Portal führt für den Tag keine Fassung.

### Was der Server falsch machte und wie es richtig ist

| Fall | Falsch | Richtig |
|---|---|---|
| NSchG 2002 bis 2007: Übersicht nennt Bereiche | „1 bis 31“ als einen Paragrafen gezählt, 24-mal je Stand `FEHLT` gemeldet. Die Paragrafen selbst gar nicht geladen. | Bereiche sind Gliederung. Teile aus der nächsten Übersicht nehmen, die sie einzeln nennt. Danach **jede Nummer im Bereich prüfen** und nur fehlende Nummern melden. |
| NSchG 2001: Übersicht ohne Teile | Über Zitierungen durch das Gesetz gesprungen und nach 60 Seiten ohne Meldung aufgehört | Teile aus anderen Übersichten nehmen. Blättern nur, wenn keine Übersicht Teile nennt, und nur über „voriger/nächster Teil“. Eine Grenze immer melden. |
| Teile aus einer späteren Übersicht (§§ 10a, 31a NSchG 2001, § 2a NVwVfG) | `FEHLT` | Versionsverlauf lesen, dann „gilt nicht“ |
| Übersicht nennt den Teil zu früh (§ 119 NBG, § 99 NPersVG) | `FEHLT` | „gilt nicht“ mit Beginn |
| § 133 NBG: alte Seite nennt sich „aktuelle Fassung“ | Text verworfen | ID und Beginn stimmen, also ist der Text eindeutig. Behalten, Zeitraum aus dem Versionsverlauf der heutigen Fassung nehmen, Widerspruch als Hinweis zeigen. Weicht der **Beginn** ab, bleibt es bei `FEHLT`. |
| „Anlage 1“ und „Anlage“ (NBG 2023/24) | Über den Namen gesucht und nicht gefunden | Teile über die **cite-ID** zuordnen, nie über den Namen |
| § 58a NSchG ohne Link | `FEHLT` | Link aus einer anderen Übersicht nehmen, Hinweis setzen |
| Katalogseiten „22410“, „22410010000000 NSchG“ | Als Paragraf gezählt | Seiten ohne passende Gliederungsnummer, cite-ID und Versionsverlauf überspringen |
| „Nds. VwVfG“ statt „NVwVfG“ | Einzelabruf brach ab | Hinweis genügt, die cite-ID legt den Teil fest |

### Ab-Datum

Ein Ab-Datum grenzt **Stichtage** ein. Eine Fassung bleibt, wenn sie am Ab-Datum oder danach noch galt (`bis` leer oder `bis` ≥ Ab-Datum). Nach dem Beginn zu filtern wäre falsch: § 2 NSchG gilt unverändert seit 20.12.1997. Ein Stichtag vor dem Ab-Datum ist „nicht erfasst“, weder „fehlt“ noch „gilt nicht“.

### Merksätze für den Code

1. Die Übersicht sagt, was **genannt** ist. Ob ein Teil **gilt**, sagt nur sein Versionsverlauf.
2. Eine kurze Übersicht ist kein Beleg für ein kurzes Gesetz. Immer gegenprüfen, ob Nummern fehlen.
3. Überschriften aus einer anderen Übersicht nicht übernehmen. Sie können sich geändert haben. Die Überschrift steht auf der Seite der Fassung.
4. Jede Lesefassung beginnt mit der Zahl der Teile mit Text, der fehlenden und der nicht geltenden Teile.

### Was offen bleibt

Teile, die vor der ersten Einzelübersicht aufgehoben wurden und die das Portal nicht als „weggefallen“ weiterführt, findet der Server nicht von selbst. Fällt dadurch eine Nummer aus der Reihe, meldet er `FEHLT`. Bei Nummern mit Buchstaben (§ 12a) oder am Ende des Gesetzes fällt es nicht auf. Dafür ist die Gegenprobe mit den Trefferzahlen aus Abschnitt 9 da.

## Nachtrag zum Grenztag 31.07.2016

Bei EB-AVO-GOBAK Anlage 1e liefert die Navigation heute einen Wegfallvermerk. Der Versionsverlauf verweist für den 31.07.2016 auf die frühere Anlage. Am 01.08.2016 gilt der Wegfall. Das Werkzeug archiv_html gibt für den zweiten Tag bei Einzelabfrage den Status gilt_nicht mit der ID des Wegfallvermerks aus. Bei EB-VO-GO Abschnitt 3 ist dagegen die im ersten Zeitraum ausgelieferte Quellseite leer. Dies bleibt bis 31.07.2016 als Lücke gekennzeichnet. Die folgende Fassung darf den fehlenden historischen Text nicht ersetzen.
