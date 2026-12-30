# Das Portal: Aufbau und Fundstellen für die BBS

Stand der Prüfung: 25.12.2026. Beschrieben ist, was auf den Seiten des Portals sichtbar ist. Eine offizielle technische Beschreibung habe ich nicht gefunden.

Adresse: <${NI_RECHT_BASIS_URL}>

## 1. Kurzfassung

- Das Portal speichert kein Gesetz als einen Text. Gespeichert sind **einzelne Teile** (Paragraf, Abschnitt, Anlage), jeder in **einzelnen Fassungen**.
- Jede Fassung hat eine eigene **Dokument-ID** und einen **Zeitraum**, in dem sie gilt.
- Ändert sich ein Teil nicht, behält er seine ID, auch über viele Jahre.
- Die **Gliederungsnummer** ordnet nur nach Sachgebiet. Sie kommt in keiner Adresse vor und reicht zum Finden nicht aus.
- Zum Finden dient die **Abkürzung** der Vorschrift, siehe Abschnitt 9.

## 2. Ebenen

```
Das Portal
├── Rechtsprechung
└── Rechtsvorschriften
    └── Vorschrift                  z. B. NSchG, Nummer 22410 01 00 00 000
        ├── Übersichtsseite         eigenes Dokument mit eigenen Fassungen
        └── Teil                    z. B. § 61, hat eine feste cite-ID
            ├── Fassung 1           eigene Dokument-ID, von ... bis ...
            ├── Fassung 2           eigene Dokument-ID, von ... bis ...
            └── aktuelle Fassung    eigene Dokument-ID, ab ...
```

Dazu kommt der **Vorschriftenkatalog** mit Seiten zu einzelnen Vorschriften, siehe Abschnitt 7.

**Kleinster Teil mit eigener ID**

| Vorschrift | Kleinster Teil |
|---|---|
| NSchG | Paragraf |
| BbS-VO | Paragraf oder ganze Anlage |
| EB-BbS, Schulpflicht-Erlass und andere Erlasse | ganzer Abschnitt oder ganze Anlage |

Absätze, Sätze und Unternummern wie „2.7“ in den EB-BbS haben keine eigene ID.

## 3. Die drei Kennungen

| Kennung | Beispiel | Bedeutung |
|---|---|---|
| Gliederungsnummer | `22410` | Sachgebiet, viele Vorschriften teilen sich eine Nummer |
| cite-ID | `505e709b-103c-394e-a555-423eb455b126` | fester Name eines Teils, hier § 61 NSchG |
| Dokument-ID | `895936af-cc9b-3519-a0b1-3533d87ea596` | genau eine Fassung, hier § 61 NSchG vom 01.08.2011 bis 31.07.2015 |

**Zur Gliederungsnummer**

- Es gibt kurze Nummern (`22410`) und lange (`22410 01 82 50 002`).
- In den Daten stehen lange Nummern ohne Leerzeichen: `22410018250002`.
- Die ersten Ziffern sind das Sachgebiet. Beispiel aus dem Katalog: 225 = Allgemeine Kulturpflege, Kulturgutschutz, Archivwesen; 2256 = Archivwesen; 22560 = Aufbewahrungserlass.
- Änderungsgesetze haben statt einer Nummer den Eintrag „Keine FN“.

## 4. Adressen

Alle Adressen beginnen mit `${NI_RECHT_BASIS_URL}`.

| Adresse | Was sie öffnet | Dauerhaft? |
|---|---|---|
| `/browse/document/<Dokument-ID>` | genau diese Fassung | ja, für Belege geeignet |
| `/browse/document/cite/<cite-ID>` | immer die heute geltende Fassung | ja |
| `/browse/source/csh-da-filter%21...` | ganze Vorschrift, nur aktueller Stand | nein, eine Adresse von 2025 war schon ungültig |
| `/browse/law/compare/<ID>%2C<ID>` | Vergleich zweier Fassungen | nicht geprüft |
| `/browse/document/<Dokument-ID>/print/doc` | Druckansicht | nicht geprüft |
| `/search?query=<Begriff>` | Suche | ja, die Trefferfolge kann sich ändern |

**Zusätze zur Suche** (mit `&` anhängen)

| Zusatz | Wirkung |
|---|---|
| `pit=in_force` | aktuelles Recht |
| `pit=future` | zukünftiges Recht |
| `pit=history` | historisches Recht (alte Fassungen) |
| `pit=out_of_force` | außer Kraft gesetztes Recht |
| `publicationtype=publicationform-ats-filter%21ATS_Rechtsvorschriften` | nur Vorschriften, keine Urteile |
| `page=1` | zweite Trefferseite (die Zählung beginnt bei 0) |

Auf der Suchseite gibt es außerdem das Datumsfeld „Gültig am“.

## 5. Was auf der Seite eines Teils steht

1. Links zum vorherigen und nächsten Teil (nur bei der aktuellen Fassung)
2. **Versionsverlauf** mit allen Fassungen und einem Datumsfeld
3. Überschrift, z. B. „§ 61 NSchG - ...“
4. **Bibliographie:** Titel, Abkürzung, Normtyp, Normgeber, Gliederungs-Nr.
5. **Wortlaut**, teils mit redaktionellen Anmerkungen des Verlags („Red. Anm.“)
6. Hinweis, wann die Vorschrift außer Kraft tritt, falls befristet
7. Zitierungen
8. Zwei Links zum Kopieren: einer auf diese Fassung, einer auf die jeweils aktuelle

**Schreibweise der Zeiträume**

| Anzeige | Bedeutung |
|---|---|
| `ab 20.11.2025 (aktuelle Fassung)` | gilt heute |
| `01.01.2020 - 19.11.2025 (alte Fassung)` | galt in diesem Zeitraum, beide Tage eingeschlossen |

In der Trefferliste steht bei „Rechtsstand“ der Beginn der Fassung.

## 6. Wie sich Fassungen verhalten

**Beispiel § 61 NSchG** ([aktuelle Fassung](${NI_RECHT_BASIS_URL}/browse/document/cite/505e709b-103c-394e-a555-423eb455b126))

| Zeitraum | Dokument-ID |
|---|---|
| ab 01.08.2020 | [081b56b5-f1a8-3588-82a7-7a6297d6c278](${NI_RECHT_BASIS_URL}/browse/document/081b56b5-f1a8-3588-82a7-7a6297d6c278) |
| 01.08.2015 bis 31.07.2020 | [bab9471e-e12b-3358-acfc-206067171ba8](${NI_RECHT_BASIS_URL}/browse/document/bab9471e-e12b-3358-acfc-206067171ba8) |
| 01.08.2011 bis 31.07.2015 | [895936af-cc9b-3519-a0b1-3533d87ea596](${NI_RECHT_BASIS_URL}/browse/document/895936af-cc9b-3519-a0b1-3533d87ea596) |
| 01.08.2007 bis 31.07.2011 | [f24aaf2c-e68d-3fa2-a253-8295044f92ac](${NI_RECHT_BASIS_URL}/browse/document/f24aaf2c-e68d-3fa2-a253-8295044f92ac) |
| 20.12.1997 bis 31.07.2007 | [5b169c78-8c49-37c4-ae70-fcc69bf4bdc5](${NI_RECHT_BASIS_URL}/browse/document/5b169c78-8c49-37c4-ae70-fcc69bf4bdc5) |
| 01.08.1974 bis 19.12.1997 | [847d9d96-66b1-3135-9c22-fe21589fbdd7](${NI_RECHT_BASIS_URL}/browse/document/847d9d96-66b1-3135-9c22-fe21589fbdd7) |

**Regeln**

- **Nur der geänderte Teil bekommt eine neue ID.** Beim Aufbewahrungserlass änderten sich am 20.11.2025 nur die Übersicht und Abschnitt 5. Die Abschnitte 1 bis 4 haben weiter ihre Fassung vom 01.01.2020.
- **Eine neue ID heißt nicht immer neuer Text.** § 61 NSchG bekam zum 20.12.1997 eine neue ID, der Wortlaut im Portal ist gleich.
- **Gültigkeit und Änderungsdatum können auseinanderfallen.** Die EB-BbS wurden durch Erlass vom 27.05.2025 geändert, das Portal führt die Fassung aber ab 01.08.2024.
- **Die Übersichtsseite hat eigene Fassungen.** Beim NSchG waren es 43, zurück bis 01.01.2001. Für einen Stichtag vorher gibt es dort keine Übersicht.
- **Links im Text führen zur heutigen Fassung**, auch wenn du eine alte Fassung liest.
- **Alte Fassungen gibt es nur einzeln.** „Gesamte Quelle anzeigen“ zeigt immer nur den aktuellen Stand.

**Ausnahmen bei der Übersichtsseite**

Die Übersicht nennt nicht immer jeden Teil. Auch innerhalb einer Vorschrift ändert sich das je nach Stand:

| Art der Übersicht | Beispiel | So findest du die Teile |
|---|---|---|
| jeder Teil einzeln mit Link | NSchG heute | direkt über die Links |
| nur Bereiche wie „1 bis 31“ | [NSchG ab 01.01.2002](${NI_RECHT_BASIS_URL}/browse/document/e9c06a2c-0918-3716-a0ae-15e0a18b7750), einzeln nur §§ 100 und 167; laut Import bis 2007 so | Übersicht eines anderen Stands |
| gar keine Teile | [NSchG 01.01. bis 31.12.2001](${NI_RECHT_BASIS_URL}/browse/document/910eb711-3ebd-31c6-b724-bb97d908b2b6), NVwVfG, KMK-Vereinbarungen | Übersicht eines anderen Stands, sonst „nächster Teil“ ab der heutigen Übersicht |
| Tabelle ohne Links | EB-BbS | „nächster Teil“ ab der heutigen Übersicht |

Die Links „voriger/nächster Teil“ stehen **vor** dem Text. Bei den beiden alten NSchG-Übersichten fehlen sie. Links **hinter** dem Text gehören zu „Zitierungen“ und springen quer durch das Recht. Sie sind keine Reihenfolge.

**Weitere Unregelmäßigkeiten**

- **Teil genannt, aber noch nicht in Kraft:** Die Übersicht des NPersVG vom 01.04.1994 nennt § 99, er gilt erst ab 01.08.1994. Die des NBG vom 01.04.2009 nennt § 119, er gilt erst ab 01.07.2009.
- **Teil unter anderem Namen:** Vier Übersichten des NBG von 2023/24 sagen „Anlage 1“, der Teil heißt „Anlage“. Zuverlässig ist nur die cite-ID.
- **Zeile ohne Link:** In der Übersicht des NSchG vom 26.06.2026 fehlt laut Import der Link bei § 58a. Der Text ist [vorhanden](${NI_RECHT_BASIS_URL}/browse/document/a5490fd5-f5e4-30b8-b55e-86bb4e3b7f8a).
- **Falsche Selbstauskunft:** Die alte Fassung von [§ 133 NBG](${NI_RECHT_BASIS_URL}/browse/document/43c529d3-f881-33a7-9249-ffb13a617958) nennt sich „ab 12.11.2024 (aktuelle Fassung)“ und kennt nur sich selbst. Der Versionsverlauf der heutigen Fassung nennt richtig 12.11.2024 bis 31.05.2026.
- **Wechselnde Abkürzung:** Ältere Fassungen des NVwVfG heißen teils „§ 1 Nds. VwVfG“.
- **Weggefallene Teile** führt das Portal oft als eigene Fassung mit dem Text „(weggefallen)“ weiter.

## 7. Vorschriftenkatalog

Der Katalog hat eigene Seiten zu einzelnen Vorschriften. Dort stehen Titel, Gliederungsnummer, Ressort, Ablaufdatum, Erstfassung und alle Änderungen mit Fundstelle. Für einen Stichtag siehst du so schnell, wann etwas geändert wurde.

Eine Katalogseite ist kein Teil der Vorschrift. Sie hat keine Gliederungsnummer und keinen Versionsverlauf.

In der Trefferliste heißt eine solche Seite nur wie die Nummer, z. B. „22410“, bei Vorschriften mit langer Nummer z. B. „22410010000000 NSchG“. Sie erscheint, wenn du **ohne** den Filter „aktuelles Recht“ suchst.

| Vorschrift | Katalogseite |
|---|---|
| Schulpflicht-Erlass | [öffnen](${NI_RECHT_BASIS_URL}/browse/document/2c910e6d-465f-34eb-a6d9-4c59e6ee4007) |
| Funktionsstellen | [öffnen](${NI_RECHT_BASIS_URL}/browse/document/05ea6f29-5e57-3074-98ba-ff21cba7b72d) |
| Zielvereinbarungen | [öffnen](${NI_RECHT_BASIS_URL}/browse/document/1c6144ba-5884-3ba0-8749-5527f2b6a868) |
| KAM-BBS | [öffnen](${NI_RECHT_BASIS_URL}/browse/document/d8c713f9-0a23-3488-bdad-4c76069a9329) |
| KMK-Vereinbarungen | [öffnen](${NI_RECHT_BASIS_URL}/browse/document/49f18df9-ba0a-3f36-a4e9-9cb8aabe0999) |
| Waffen und Chemikalien | [öffnen](${NI_RECHT_BASIS_URL}/browse/document/bf63e1d6-88ce-3842-8e6a-fd40faf3a672) |
| Aufbewahrung und Löschung | [öffnen](${NI_RECHT_BASIS_URL}/browse/document/9d1e86d1-4a93-3400-855f-28abfb3bd1f8) |

## 8. So findest du den Stand zu einem Stichtag

1. Vorschrift über die Abkürzung oder den Link in Abschnitt 9 öffnen.
2. Den gesuchten Paragrafen oder Abschnitt öffnen.
3. Im Versionsverlauf das Datum eingeben oder die Fassung wählen, in deren Zeitraum der Stichtag liegt.
4. Prüfen, ob der angezeigte Zeitraum den Stichtag wirklich enthält.
5. Als Beleg den Link „ausgewählten Stand teilen“ kopieren (Dokument-ID), nicht den cite-Link.

**Beispiel:** § 61 NSchG am 15.03.2014 ist die Fassung `895936af-...`, gültig vom 01.08.2011 bis 31.07.2015.

## 9. Vorschriften für die BBS

Der Link öffnet die Übersichtsseite in der Fassung, die am 25.12.2026 galt. Nach einer Änderung zeigt derselbe Link weiter die alte Fassung.

### Grundlagen

| Vorschrift | Gliederungsnummer | Suchen nach | Übersicht | Fassung ab |
|---|---|---|---|---|
| NSchG | 22410 01 00 00 000 | `NSchG` | [öffnen](${NI_RECHT_BASIS_URL}/browse/document/c4cc4ad3-86a1-3d2a-a63e-21c0f493d1de) | 01.08.2026 |
| BbS-VO | 22410 | `BbS-VO` | [öffnen](${NI_RECHT_BASIS_URL}/browse/document/cb73706b-c0c9-37e3-945b-e0a2675dc111) | 28.05.2025 |
| EB-BbS | 22410 | `EB-BbS` | [öffnen](${NI_RECHT_BASIS_URL}/browse/document/4d8d83d0-5e23-347a-9de1-3ae6c539b235) | 01.08.2024 |
| Schulpflicht-Erlass | 22410 | `EB-SchPflRdErl` | [öffnen](${NI_RECHT_BASIS_URL}/browse/document/89245f48-c47c-362a-9963-24809912950b) | 01.01.2026 |

Für das NSchG steht die nächste Fassung schon bereit: [ab 01.01.2027](${NI_RECHT_BASIS_URL}/browse/document/a1e7ed29-f09d-3fcc-a186-d22246582d6b).

### Leitung und Qualität an der BBS

| Vorschrift | Gliederungsnummer | Suchen nach | Übersicht | Fassung ab |
|---|---|---|---|---|
| Funktionsstellen | 22410 | `BbSFStRdErl` | [öffnen](${NI_RECHT_BASIS_URL}/browse/document/746af107-3a62-3f63-9ba4-9d444784ffd3) | 01.11.2024 |
| Zielvereinbarungen | 22410 | `BbSZVRdErl` | [öffnen](${NI_RECHT_BASIS_URL}/browse/document/482a5157-4742-3240-9ef0-6d4ffaed2ac6) | 01.08.2022 |
| KAM-BBS | 22410 | `KAM-BBSRdErl` | [öffnen](${NI_RECHT_BASIS_URL}/browse/document/ddec3af7-d97d-30c4-a298-15e56038dfa3) | 01.08.2022 |
| Schulinspektion | 22410 | **im Portal nicht gefunden** | | |

**Frist:** Der Erlass zu den Funktionsstellen gilt nur bis 31.12.2026. Einen Nachfolger habe ich nicht gefunden.

### Abschlüsse

| Vorschrift | Gliederungsnummer | Suchen nach | Übersicht | Fassung ab |
|---|---|---|---|---|
| BB-GVO | 22410 | `Gleichwertigkeit von Abschlüssen im Bereich der beruflichen Bildung` | [öffnen](${NI_RECHT_BASIS_URL}/browse/document/66051936-7a32-37dd-8e21-18a49b2a1663) | 01.08.2016 |
| KMK-Vereinbarungen | 22410 01 82 50 002 | `VerKultRdErl` | [öffnen](${NI_RECHT_BASIS_URL}/browse/document/f5dde1a3-f66b-32a0-83af-b347ebdd42fd) | 01.08.2011 |
| Entgelterlass | 22410 | **im Portal nicht gefunden** | | |
| VO-GO | 22410 | `VO-GO` | [öffnen](${NI_RECHT_BASIS_URL}/browse/document/75c8601c-5175-33d3-a714-685c5d32cb0b) | 25.02.2021 |
| AVO-GOBAK | 22410 | `AVO-GOBAK` | [öffnen](${NI_RECHT_BASIS_URL}/browse/document/75b3382e-8528-3b3c-83c4-5afd5f429e0a) | 05.03.2025 |

### Schulalltag

| Vorschrift | Gliederungsnummer | Suchen nach | Übersicht | Fassung ab |
|---|---|---|---|---|
| Schulfahrten | 22410 | `SchFRdErl` | [öffnen](${NI_RECHT_BASIS_URL}/browse/document/354a172d-f36e-3f23-ab0d-cb8b98c4780f) | 19.02.2024 |
| Waffen und Chemikalien | 22410 | `WaffVRdErl` | [öffnen](${NI_RECHT_BASIS_URL}/browse/document/d6bfd06a-6888-3257-9681-ab64ff03cbeb) | 01.01.2022 |
| Aufbewahrung und Löschung | 22560 | `SchrARdErl` | [öffnen](${NI_RECHT_BASIS_URL}/browse/document/640e4c85-5bee-31a9-90a1-255f5186216c) | 20.11.2025 |

Der Aufbewahrungserlass gilt bis 31.12.2027.

### Personal, Verwaltung, Datenschutz

| Vorschrift | Gliederungsnummer | Suchen nach | Übersicht | Fassung ab |
|---|---|---|---|---|
| Beamtengesetz | 20411 | `NBG` | [öffnen](${NI_RECHT_BASIS_URL}/browse/document/647fa154-dfde-33c5-bf7d-7b97fe4c1458) | 01.08.2026 |
| Arbeitszeitverordnung-Schule | 20411 | `Nds. ArbZVO-Schule` | [öffnen](${NI_RECHT_BASIS_URL}/browse/document/53db4792-1594-3e91-804c-4bc75b9cfc21) | 01.08.2017 |
| Personalvertretungsgesetz | 20470 02 00 00 000 | `NPersVG` | [öffnen](${NI_RECHT_BASIS_URL}/browse/document/d6c9e7e8-0140-3df8-a980-dbeac490aa3d) | 01.07.2023 |
| Verwaltungsverfahrensgesetz (Land) | 20210 02 00 00 000 | `NVwVfG` | [öffnen](${NI_RECHT_BASIS_URL}/browse/document/631d25e7-bc57-322f-8763-640c7c45a804) | 01.10.2022 |
| Datenschutzgesetz (Land) | 20600 | `NDSG` | [öffnen](${NI_RECHT_BASIS_URL}/browse/document/c56475e6-3a41-324c-a8ab-8b207bf0130b) | 03.06.2026 |

## 10. Suche: was funktioniert und was nicht

- **Abkürzung:** führt bei allen Vorschriften oben direkt zum ersten Treffer, außer bei der BB-GVO. Bei NSchG, BbS-VO, EB-BbS, VO-GO, AVO-GOBAK und den Personal- und Verwaltungsvorschriften war dabei „Rechtsvorschriften“ und „aktuelles Recht“ eingestellt.
- **BB-GVO:** Die Abkürzung liefert falsche Treffer, zum Beispiel zum Umsatzsteuergesetz. Der volle Titel funktioniert.
- **Datumssuche:** `rderl mk 31.07.2018` (Schulinspektion) und `rderl mk 23.06.2004` (Entgelterlass) lieferten nur Gerichtsurteile. `rderl mk 13.06.2001` habe ich nicht getestet.
- **Schulinspektion und Entgelterlass:** auch über Titelbegriffe nicht gefunden. Die Nummer 22410 stammt bei beiden aus anderen Quellen. Maßgeblich ist dort das Schulverwaltungsblatt.
- **Nummer allein:** 22410 teilen sich sehr viele Vorschriften.

## 11. Was das Portal nicht enthält

- Bundesgesetze wie BBiG, HwO, JArbSchG, PflBG, BeamtStG, VwGO und IfSG stehen auf <https://www.gesetze-im-internet.de>.
- Die DSGVO steht im EU-Recht auf <https://eur-lex.europa.eu>.
- Lehrpläne und Richtlinien stehen beim Bildungsserver <https://www.nibis.de>.

## 12. Rechtliches

- Gesetze, Verordnungen und amtliche Erlasse sind nach § 5 Abs. 1 UrhG gemeinfrei.
- Redaktionelle Zusätze des Verlags und die Datenbank können geschützt sein.
- Das Portal untersagt in seinem [Nutzungsvorbehalt](${NI_RECHT_BASIS_URL}/nutzungsvorbehalt) kommerzielles Text- und Data-Mining.
- Maßgeblich ist die amtliche Verkündung, nicht die Anzeige im Portal.

## 13. Offen

- Wie das Portal die IDs erzeugt, ist nicht dokumentiert. Verlass dich nicht darauf, sie berechnen zu können.
- Die Regeln aus Abschnitt 6 habe ich an einzelnen Vorschriften geprüft, vor allem NSchG, BbS-VO, EB-BbS, Schulpflicht- und Aufbewahrungserlass. Ausnahmen sind möglich.
- Alte Texte können nachträglich bearbeitet sein. § 61 NSchG „ab 1974“ steht in neuer Rechtschreibung und ist daher wahrscheinlich nicht der Originalwortlaut.

## Nachtrag zum Schulfahrten-Erlass am 30.12.2026

Die Übersicht nennt die Anlage zum Schulfahrten-Erlass ohne Link in der letzten Tabellenzelle. Die Navigation vor dem Artikel enthält die Dokument-ID. Der Parser verwendet diesen Ersatzweg bei genau einem passenden Navigationstitel aus Anlagenbezeichnung und Kürzel. Gliederungsnummer, Titel und Versionsverlauf werden beim Laden geprüft. Bei Mehrdeutigkeit bleibt die Lücke sichtbar. Bei einer reinen Zahl in der Tabelle entscheidet die Überschrift des Teils, ob in HTML ein Abschnitt oder ein Paragraph ausgewiesen wird.
