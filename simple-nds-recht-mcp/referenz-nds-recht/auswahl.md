# Vorschriften und Abrufstatus am 29.12.2026

Alle 43 HTML-Exporte sind in `data/config/.env` ausdrücklich einer Klasse zugeordnet. Die beiden Klassenlisten und alle 21 Einträge mit Dokument-ID und Titel stimmen mit der [Vorlage](../.env.example) überein. Die Klassen gelten auch für Gesetze und Erlasse.

| Klasse | HTML vorhanden | MCP-Abruf eingerichtet | Nur manuell |
|---|---:|---:|---:|
| Schwerpunktverordnungen | 23 | 19 | 4 |
| Nebenverordnungen | 20 | 2 | 18 |
| Gesamt | 43 | 21 | 22 |

Die erste Spalte der Einzellisten verlinkt den Gesamtexport. Die zweite nennt den konkreten Schlüssel in der Konfiguration. „Nur manuell“ bedeutet, dass das Kürzel in der Klassenliste steht und der Abruf durch den MCP-Server noch nicht eingerichtet ist. Die dritte Spalte zählt separat verlinkte PDFs. Im HTML enthaltene Anlagen sind darin nicht mitgezählt.

## Schwerpunktverordnungen

Klassenliste `SCHWERPUNKTVERORDNUNGEN`

| Kürzel in der .env | MCP-Abruf | PDFs |
|---|---|---:|
| AVO-GOBAK (`html/AVO-GOBAK/2025-03-03.html`) | `VORSCHRIFT_11` | 0 |
| BB-GVO (`html/BB-GVO/2017-01-13.html`) | `VORSCHRIFT_08` | 0 |
| BbS-VO (`html/BbS-VO/2025-05-26.html`) | `VORSCHRIFT_02` | 0 |
| BbSFStRdErl (`html/BbSFStRdErl/2024-11-01.html`) | `VORSCHRIFT_05` | 0 |
| BbSZVRdErl (`html/BbSZVRdErl/2022-05-23.html`) | `VORSCHRIFT_06` | 0 |
| EB-AVO-GOBAK (`html/EB-AVO-GOBAK/2025-02-23.html`) | `VORSCHRIFT_21` | 13 |
| EB-BbS (`html/EB-BbS/2025-05-27.html`) | `VORSCHRIFT_03` | 0 |
| EB-SchPflRdErl (`html/EB-SchPflRdErl/2025-12-08.html`) | `VORSCHRIFT_04` | 0 |
| KAM-BBSRdErl (`html/KAM-BBSRdErl/2022-02-16.html`) | `VORSCHRIFT_07` | 1 |
| NArchG (`html/NArchG/2025-03-27.html`) | Nur manuell | 0 |
| NBG (`html/NBG/2026-12-14.html`) | `VORSCHRIFT_15` | 0 |
| NDiszG (`html/NDiszG/2026-05-27.html`) | Nur manuell | 0 |
| Nds. ArbZVO (`html/Nds-ArbZVO/2026-11-17.html`) | Nur manuell | 0 |
| Nds. ArbZVO-Schule (`html/Nds-ArbZVO-Schule/2017-07-06.html`) | `VORSCHRIFT_17` | 0 |
| NDSG (`html/NDSG/2026-05-27.html`) | `VORSCHRIFT_16` | 0 |
| NPersVG (`html/NPersVG/2023-06-21.html`) | `VORSCHRIFT_18` | 0 |
| NRKVO (`html/NRKVO/2024-12-09.html`) | Nur manuell | 0 |
| NSchG (`html/NSchG/2026-06-23.html`) | `VORSCHRIFT_01` | 0 |
| NVwVfG (`html/NVwVfG/2022-09-22.html`) | `VORSCHRIFT_19` | 0 |
| SchFRdErl (`html/SchFRdErl/2024-04-01.html`) | `VORSCHRIFT_12` | 0 |
| SchrARdErl (`html/SchrARdErl/2025-11-20.html`) | `VORSCHRIFT_14` | 0 |
| VerKultRdErl (`html/VerKultRdErl/2011-06-22.html`) | `VORSCHRIFT_09` | 0 |
| WaffVRdErl (`html/WaffVRdErl/2021-10-27.html`) | `VORSCHRIFT_13` | 0 |

## Nebenverordnungen

Klassenliste `NEBENVERORDNUNGEN`

| Kürzel in der .env | MCP-Abruf | PDFs |
|---|---|---:|
| AllGO (`html/AllGO/2026-06-24.html`) | Nur manuell | 1 |
| AVO-Sek I (`html/AVO-Sek-I/2023-09-13.html`) | Nur manuell | 0 |
| EB-VO-AK (`html/EB-VO-AK/2025-04-03.html`) | Nur manuell | 2 |
| EB-VO-GO (`html/EB-VO-GO/2025-02-23.html`) | `VORSCHRIFT_20` | 3 |
| LForstAnstG (`html/LForstAnstG/2013-12-16.html`) | Nur manuell | 0 |
| LHO (`html/LHO/2025-11-18.html`) | Nur manuell | 0 |
| NBeamtVG (`html/NBeamtVG/2026-05-27.html`) | Nur manuell | 0 |
| NBesG (`html/NBesG/2026-05-27.html`) | Nur manuell | 11 |
| NBildUG (`html/NBildUG/1999-12-17.html`) | Nur manuell | 0 |
| NBQFG (`html/NBQFG/2022-03-23.html`) | Nur manuell | 0 |
| NGöGD (`html/NGöGD/2024-12-13.html`) | Nur manuell | 0 |
| NHG (`html/NHG/2026-09-10.html`) | Nur manuell | 0 |
| NKomVG (`html/NKomVG/2026-10-07.html`) | Nur manuell | 0 |
| NRiG (`html/NRiG/2026-05-27.html`) | Nur manuell | 0 |
| NVerfSchG (`html/NVerfSchG/2025-12-16.html`) | Nur manuell | 0 |
| NVwKostG (`html/NVwKostG/2016-12-15.html`) | Nur manuell | 0 |
| NVwVG (`html/NVwVG/2025-01-29.html`) | Nur manuell | 0 |
| Verf (`html/Verf/2026-12-14.html`) | Nur manuell | 0 |
| VO-AK (`html/VO-AK/2025-04-03.html`) | Nur manuell | 0 |
| VO-GO (`html/VO-GO/2022-01-25.html`) | `VORSCHRIFT_10` | 0 |

Die Niedersächsische Verfassung führt das Exportkürzel `Verf` (zuvor NV). Die LHO ist als Nebenverordnung eingestuft. Die allgemeine Nds. ArbZVO und die Nds. ArbZVO-Schule sind zwei verschiedene Vorschriften.

## Offene Verweise aus den Schwerpunktverordnungen

Die sechs neuen Exporte decken 14 der zuvor 20 offenen Fundstellen ab. Sechs Verweise bleiben offen. Geprüft wurden die im Export hinterlegten Links. Reine Textzitate sind nicht systematisch erfasst. Die einzelnen Zielkennungen stehen im [Katalog](html/katalog.json) unter `offen`.

Vier Verweise stehen in den Dokumentköpfen von NArchG, NDiszG (zweimal) und Nds. ArbZVO. Sie verweisen auf Artikel von Änderungs- oder Einführungsgesetzen.

Die beiden übrigen Links in Nr. 11.4 (`html/EB-AVO-GOBAK/2025-02-23.html#abschnitt-11`) und Nr. 18.3 (`html/EB-AVO-GOBAK/2025-02-23.html#abschnitt-18`) der EB-AVO-GOBAK führen laut Portal zu Anlagen 1 und 5 der EB-AVO-GOFAK. Bei Nr. 11.4 nennt das Ziel ein Zeugnismuster, der Text behandelt die Berechnung eines Prüfungsergebnisses. Die Links bleiben bis zur fachlichen Klärung offen.

## Konfiguration

In `data/config/.env` enthalten `SCHWERPUNKTVERORDNUNGEN` und `NEBENVERORDNUNGEN` die durch `|` getrennten Kürzel. Ein Kürzel darf nur in einer Liste stehen. Ohne Zuordnung gilt Schwerpunktverordnung. Nur ein Eintrag `VORSCHRIFT_XX` mit Dokument-ID und Titel aktiviert den Abruf im MCP-Server. Die HTML-Aufbereitung nutzt die Klassen beim Verlinken der lokal vorhandenen Exporte. Neue Exporte und Anlagen müssen separat eingepflegt werden.
