# Ordnerstruktur des lokalen Archivs

Vorschlag für eine lokale Ablage, die der Logik des Portals folgt. Wie das Portal selbst aufgebaut ist, steht in `quelle-aufbau.md`.

## 1. Grundidee

**Nummer → Vorschrift → Teil → Fassung**

| Das Portal | Lokal |
|---|---|
| Gliederungsnummer (Sachgebiet) | Ordner mit den ersten fünf Ziffern, z. B. `22410` |
| Vorschrift | Ordner mit der Abkürzung, z. B. `NSchG` |
| Teil mit cite-ID (Paragraf, Abschnitt, Anlage) | Ordner, z. B. `p061`, die cite-ID steht in `teil.json` |
| Fassung mit Dokument-ID | eine Datei, Startdatum und Dokument-ID im Namen |
| Gültigkeitszeitraum | `von` und `bis` in `teil.json` |

## 2. Ordnerbaum

```
data/nds-recht/
├── index.csv                     eine Zeile je Fassung, automatisch erzeugt
├── recht/
│   ├── 22410/
│   │   ├── NSchG/
│   │   │   ├── vorschrift.json   Titel, volle Nummer, Links
│   │   │   ├── katalog.md        Änderungen und Ablaufdatum, falls vorhanden
│   │   │   ├── uebersicht/
│   │   │   │   ├── teil.json
│   │   │   │   └── 2026-08-01_c4cc4ad3-86a1-3d2a-a63e-21c0f493d1de.md
│   │   │   ├── p010a/
│   │   │   ├── p061/
│   │   │   │   ├── teil.json     cite-ID und alle Fassungen
│   │   │   │   ├── 2011-08-01_895936af-cc9b-3519-a0b1-3533d87ea596.md
│   │   │   │   └── 2020-08-01_081b56b5-f1a8-3588-82a7-7a6297d6c278.md
│   │   │   └── ...
│   │   ├── BbS-VO/               p022/, anl01/, ...
│   │   └── EB-BbS/               abs01/ bis abs08/
│   ├── 22560/
│   │   └── SchrARdErl/
│   ├── 20411/
│   │   ├── NBG/
│   │   └── Nds-ArbZVO-Schule/
│   └── _andere-quellen/          von Hand abgelegt, z. B. Schulinspektion
├── roh/                          Originalseiten, Dateiname = Dokument-ID
│   └── 895936af-cc9b-3519-a0b1-3533d87ea596.html
└── stichtag/                     fertige Lesefassungen, automatisch erzeugt
    └── 2014-03-15/
        └── NSchG.md
```

## 3. Namen

**Teile**

| Im Portal | Ordner |
|---|---|
| Übersichtsseite | `uebersicht` |
| § 7 | `p007` |
| § 10a | `p010a` |
| § 61 | `p061` |
| Abschnitt 5, Fünfter Abschnitt | `abs05` |
| Siebter Abschnitt, Siebenter Abschnitt | `abs07` (bestehende Ordner bleiben über die cite-ID zugeordnet) |
| Anlage 1 | `anl01` |
| Art. 2 | `art02` |

**Regeln**

- **Nummern auffüllen.** Paragrafen dreistellig, alles andere zweistellig. Sonst steht § 10 vor § 7.
- **Kein „§“, Punkt, Komma oder Leerzeichen.** Aus „Nds. ArbZVO-Schule“ wird `Nds-ArbZVO-Schule`. Die genaue Schreibweise steht in `vorschrift.json`.
- **Datum immer als JJJJ-MM-TT.** Dann stehen die Fassungen in zeitlicher Reihenfolge.
- **Nur das Startdatum in den Dateinamen.** Das Enddatum steht erst fest, wenn eine neue Fassung kommt.
- **IDs immer vollständig** und per Programm übernehmen, nie abtippen.

## 4. Was in den Dateien steht

### vorschrift.json

```json
{
  "abkuerzung": "NSchG",
  "titel": "Niedersächsisches Schulgesetz",
  "gliederungsnummer": "22410010000000",
  "suchen_nach": "NSchG"
}
```

### teil.json

Vollständiges Beispiel für § 61 NSchG:

```json
{
  "teil": "§ 61",
  "cite_id": "505e709b-103c-394e-a555-423eb455b126",
  "fassungen": [
    {"id": "847d9d96-66b1-3135-9c22-fe21589fbdd7", "von": "1974-08-01", "bis": "1997-12-19"},
    {"id": "5b169c78-8c49-37c4-ae70-fcc69bf4bdc5", "von": "1997-12-20", "bis": "2007-07-31"},
    {"id": "f24aaf2c-e68d-3fa2-a253-8295044f92ac", "von": "2007-08-01", "bis": "2011-07-31"},
    {"id": "895936af-cc9b-3519-a0b1-3533d87ea596", "von": "2011-08-01", "bis": "2015-07-31"},
    {"id": "bab9471e-e12b-3358-acfc-206067171ba8", "von": "2015-08-01", "bis": "2020-07-31"},
    {"id": "081b56b5-f1a8-3588-82a7-7a6297d6c278", "von": "2020-08-01", "bis": null}
  ]
}
```

`"bis": null` heißt: gilt noch. Das Feld `hinweis` steht nur bei einer Fassung, deren Zeitraum das Portal widersprüchlich angibt. Sinnvolle Zusatzfelder je Fassung sind `abgerufen` (Datum) und `sha256` (Prüfsumme der Textdatei). Damit fällt auf, wenn sich ein Text unbemerkt ändert.

### Textdatei einer Fassung (.md)

```
---
vorschrift: NSchG
teil: § 61
id: 895936af-cc9b-3519-a0b1-3533d87ea596
cite_id: 505e709b-103c-394e-a555-423eb455b126
von: 2011-08-01
original: ${NI_RECHT_BASIS_URL}/browse/document/895936af-cc9b-3519-a0b1-3533d87ea596
---

(unveränderter Wortlaut, ohne redaktionelle Anmerkungen des Verlags)
```

Das Enddatum fehlt hier absichtlich. So wird die Datei **einmal geschrieben und nie mehr geändert**.

### index.csv

```
nummer;vorschrift;teil;ordner;cite_id;dokument_id;von;bis;text_vorhanden;erfasst
22410;NSchG;§ 61;p061;505e709b-103c-394e-a555-423eb455b126;895936af-cc9b-3519-a0b1-3533d87ea596;2011-08-01;2015-07-31;0;0
22560;SchrARdErl;Abschnitt 5;abs05;4a7181c7-59dd-34b4-ae25-68c395fa0ef0;4e7aa872-aa16-3a44-a0ae-e4115b642a8b;2020-01-01;2025-11-19;1;1
22560;SchrARdErl;Abschnitt 5;abs05;4a7181c7-59dd-34b4-ae25-68c395fa0ef0;60140426-4f79-3721-af84-4d5a8d78dc52;2025-11-20;;1;1
```

`erfasst=0` heißt: Die Fassung endete vor dem Ab-Datum (hier 01.08.2015). Ein fehlender Text ist dann gewollt. Eine Lücke ist nur `erfasst=1` mit `text_vorhanden=0`.

Der Index entsteht aus den `teil.json`-Dateien und lässt sich jederzeit neu erzeugen. Bei Widerspruch gilt `teil.json`. In der Spalte `nummer` steht der Ordner, die volle Nummer steht in `vorschrift.json`.

## 5. Lesefassung zu einem Stichtag erzeugen

1. Die Übersicht wählen, die am Stichtag galt. Sie nennt die Teile. Nennt sie nur Bereiche („1 bis 31“) oder gar keine Teile, alle Teilordner nehmen und jede Nummer im Bereich prüfen.
2. Je Teil die Fassung wählen, für die gilt: `von` ≤ Stichtag und (`bis` ≥ Stichtag oder `bis` leer).
3. Alle Texte in der Reihenfolge der Übersicht zu einer Datei zusammensetzen.
4. Über jeden Teil Zeitraum und Link zum Original schreiben.
5. Fehlende Teile sichtbar melden: `FEHLT: § ...`. Nie still weglassen.
6. Teile, die am Stichtag nicht galten, am Ende mit Grund nennen. Sie sind keine Lücke und bekommen kein `FEHLT`.
7. Oben die Anzahl nennen: mit Text, fehlend, nicht gültig.

Teile immer über die **cite-ID** zuordnen, nicht über den Namen in der Übersicht. Die genaue Unterscheidung steht in `gueltigkeit-abfragen.md`, Abschnitt 12.

**Ausnahmen:** Bei EB-BbS, KMK-Vereinbarungen und NVwVfG nennt keine Übersicht verlinkte Teile. Dort alle vorhandenen Teilordner nehmen und die Vollständigkeit von Hand prüfen.

**Zum Testen:** § 61 NSchG am 15.03.2014 muss die Fassung `895936af-cc9b-3519-a0b1-3533d87ea596` ergeben.

## 6. Wenn eine neue Fassung kommt

1. Neue Textdatei anlegen. Alte Dateien bleiben unberührt.
2. In `teil.json` die neue Fassung ergänzen und bei der alten `bis` auf den Tag davor setzen.
3. Prüfen, dass zwischen den Zeiträumen keine Lücke und keine Überschneidung ist.
4. `index.csv` neu erzeugen.
5. In `stichtag/` alle Ordner löschen, deren Datum ab dem Start der neuen Fassung liegt. Frühere bleiben richtig.

Achtung: Das Portal führt Fassungen manchmal rückwirkend. Die EB-BbS wurden am 27.05.2025 geändert, die Fassung gilt dort aber ab 01.08.2024. Deshalb in Schritt 5 immer nach dem Gültigkeitsdatum gehen.

## 7. Wer liest was

| Ordner | Mensch | Lokale KI |
|---|---|---|
| `stichtag/<Datum>/` | ja, mit Strg+F durchsuchbar | **ja, nur diesen Ordner** |
| `recht/` | zum Nachsehen | nein, sonst mischt sie alte und neue Fassungen |
| `index.csv` | ja, z. B. in Excel | nur über ein Programm |
| `roh/` | zum Nachprüfen | nein |

**Herunterladen und Sortieren gehört in ein Programm, nicht in die KI.** Sie kann sich bei langen IDs und Daten vertun, ohne dass es auffällt. Ihre Stärke ist, in der fertigen Lesefassung passende Stellen zu finden.

## 8. Ordner für die BBS-Vorschriften

| Vorschrift | Ordner unter `recht/` |
|---|---|
| NSchG | `22410/NSchG` |
| BbS-VO | `22410/BbS-VO` |
| EB-BbS | `22410/EB-BbS` |
| Schulpflicht-Erlass | `22410/EB-SchPflRdErl` |
| Funktionsstellen | `22410/BbSFStRdErl` |
| Zielvereinbarungen | `22410/BbSZVRdErl` |
| KAM-BBS | `22410/KAM-BBSRdErl` |
| BB-GVO | `22410/BB-GVO` |
| KMK-Vereinbarungen | `22410/VerKultRdErl` |
| VO-GO | `22410/VO-GO` |
| AVO-GOBAK | `22410/AVO-GOBAK` |
| Schulfahrten | `22410/SchFRdErl` |
| Waffen und Chemikalien | `22410/WaffVRdErl` |
| Aufbewahrung und Löschung | `22560/SchrARdErl` |
| Beamtengesetz | `20411/NBG` |
| Arbeitszeitverordnung-Schule | `20411/Nds-ArbZVO-Schule` |
| Personalvertretungsgesetz | `20470/NPersVG` |
| Verwaltungsverfahrensgesetz (Land) | `20210/NVwVfG` |
| Datenschutzgesetz (Land) | `20600/NDSG` |
| Schulinspektion | `_andere-quellen/Schulinspektion` |
| Entgelterlass | `_andere-quellen/Entgelterlass` |

Die letzten beiden habe ich im Portal nicht gefunden. Sie brauchen eine andere Quelle, etwa das Schulverwaltungsblatt.

## 9. Vor dem Herunterladen

- Gesetze, Verordnungen und amtliche Erlasse sind nach § 5 Abs. 1 UrhG gemeinfrei. Redaktionelle Zusätze des Verlags und die Datenbank können geschützt sein.
- Das Portal untersagt in seinem [Nutzungsvorbehalt](${NI_RECHT_BASIS_URL}/nutzungsvorbehalt) kommerzielles Text- und Data-Mining. Einen größeren Abruf vorher mit dem Betreiber des Portals klären.
- `roh/` enthält Verlagsinhalte und ist nur zum eigenen Nachprüfen gedacht, nicht zum Weitergeben.
- Klein anfangen: NSchG, ein Stichtag, Ergebnis gegen das Portal prüfen.


## 10. Zusätzliche Markdown-Sammlung

`data/lesefassungen/index.md` verlinkt auf `<Kürzel>/index.md` und von dort auf `JJJJ-MM-TT.md`. Maßgeblich sind die Erfassungsgrenze, der Beginn jeder bekannten Fassung und der Tag nach einem befristeten Ende. Ein Stand endet spätestens am Tag vor dem nächsten Wechsel. Ohne gespeicherte Übersicht wird keine Gesamtfassung erzeugt. Die Sammlung dient zum Blättern. Für Stichtagsabfragen bleibt `stichtag/<Datum>/` maßgeblich.

## 11. HTML und Identität der Fassungen

Die Teilordner behalten ihre Namen und `teil.json`. Neben dem Markdown steht ein bereinigtes HTML-Fragment mit demselben Namen aus Beginn und Dokument-ID. Alte Fragmente werden aus den archivierten Originalen nur bei passendem Klartext nacherzeugt. Beim Fehlen eines Fragments wird der Ersatz aus Klartext ausdrücklich gekennzeichnet.

In der Sammlung liegt je Vorschrift `staende.json` mit Gültigkeitsintervallen, Übersicht-ID und der Zuordnung von cite-ID zu HTML-Anker. Die Dateinamen der Gesamtfassungen folgen dem Startdatum des erfassten Intervalls, gegebenenfalls dem konfigurierten Ab-Datum. Jeder Artikel hat eine Dokument-ID und eine cite-ID. Die Quelldateien unter `roh/` bleiben erhalten. Die HTML-Absatzanker mit `-p` sind laufende Positionen. Bei erkennbaren Absatznummern gibt es zusätzlich Anker wie `paragraf-61-absatz-2`.

Für Tagesabfragen erzeugt der Server `stichtag/JJJJ-MM-TT/Kürzel.html` aus der an diesem Tag gültigen Übersicht und den einzelnen Fassungen. Eine solche Abfrage verschiebt keine Intervallgrenzen der Sammlung. Erläuterungen und Prüfkommandos stehen in [LIESMICH.md](LIESMICH.md).
