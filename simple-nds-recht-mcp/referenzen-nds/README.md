# PDF-Referenzen aus Niedersachsen

[Quellen und Nutzungsrechte](html/QUELLEN-UND-RECHTE.md) · [SHA-256 aller 29 PDFs](html/SHA256SUMS) · [Gemeinsamer Katalog](html/katalog.json) · [Downloadskript](tools/laden.py) · [Kultusministerium](#pdf-quellen-des-kultusministeriums) · [NiBiS](#pdf-quellen-bei-nibis) · [PDF nach HTML mit Docling](docling.md)

23 PDFs des Kultusministeriums und sieben NiBiS-Fundstellen ergeben **29 unterschiedliche PDFs mit 2.027 Seiten**. Der Waffenerlass von 2021 ist bytegleich und unter der Nummer 91534 mit beiden Quellen hinterlegt. Die beiden Schulfahrten-PDFs von 2023 unterscheiden sich und bleiben getrennt.

## Ablage und Abruf

Die in den HTML-Dateien wiedergegebenen Gesetze, Verordnungen und amtlichen Erlasse sind nach [§ 5 Abs. 1 UrhG](https://www.gesetze-im-internet.de/urhg/__5.html) urheberrechtsfrei. Für Inhalte über den amtlichen Wortlaut hinaus gelten die [Hinweise zu Quellen und Nutzungsrechten](html/QUELLEN-UND-RECHTE.md).

Nach dem Abruf öffnet man `html/index.html` im Browser. Die Übersicht verlinkt alle vorhandenen PDFs, TXT-Auszüge, HTML-Arbeitsfassungen und Markdown-Vergleichstexte. Zum Kopieren der vollständigen Sammlung den gesamten Ordner `html/` übernehmen. Die Skripte liegen in `tools/`.

Unter `html/<Kürzel>/` liegen PDF und gleichnamiger TXT-Seitenauszug. Die sechs zweispaltigen PDFs liegen jeweils im Ordner der Verordnung. Ihre Dateinamen nennen auch den Erlass. Bei Dateien des Ministeriums folgt auf die Downloadnummer das Kürzel und der Vergleichsbeginn. `Dokument-` kennzeichnet ein Dokumentdatum bei ungeklärtem Beginn. Für NiBiS kennzeichnet das Datum den in der Linkliste erläuterten Stand oder Änderungstag. PDF, TXT, Docling-HTML, zugehörige JSON-Protokolle und der lokale Index bleiben von Git ausgeschlossen. Katalog und Prüfsummen sind für Git vorgesehen. Die Markdown-Vergleichstexte bleiben lokal.

Im Projektstamm mit Python 3 ausführen. Für die Textauszüge wird Poppler benötigt, für die Scans zusätzlich Tesseract mit deutschen Sprachdaten.

```sh
# Gesamten Bestand laden oder vorhandene Dateien prüfen
python3 referenzen-nds/tools/laden.py
# Nur aus dem lokalen Bestand arbeiten
python3 referenzen-nds/tools/laden.py --offline
# Quellen, Kürzel und Dokumentarten auswählen
python3 referenzen-nds/tools/laden.py --quelle nibis --liste
python3 referenzen-nds/tools/laden.py --quelle nibis --nur-lesefassungen
python3 referenzen-nds/tools/laden.py --quelle mk BbS-VO EB-BbS
python3 referenzen-nds/tools/laden.py NSchG
```

Der Katalog führt zu jeder PDF unter `quellen` Anbieter, Abrufdatum und URL. `datei` ist der Pfad relativ zu `html/`. Die SHA-256-Prüfsumme gilt für alle angegebenen Downloadquellen derselben Datei. Das Skript übernimmt nur geprüfte Dateien. Bei geändertem Inhalt bleibt das vorhandene Original erhalten. Der Filter `--quelle` begrenzt den Abruf auf den gewählten Anbieter. `--liste` zeigt die Auswahl ohne Download.

Alle 29 PDFs erhalten lokale Seitenauszüge. Die bisherigen 28 Markdown-Vergleichstexte des Ministeriums bleiben als eigener Abschnitt `dokumente` im Katalog erhalten. Sie werden bei vollständiger Quellenauswahl für die jeweilige Vorschrift neu erzeugt. Ein reiner NiBiS-Lauf erzeugt ausschließlich PDFs und TXT-Auszüge.

## PDF-Quellen des Kultusministeriums

Die 23 PDFs des Kultusministeriums ergeben 28 Markdown-Dateien zu 11 Vorschriften. Pro Kürzel gibt es einen Ordner. Der Dateiname nennt das Datum des Erlasses oder der letzten angeführten Änderung. Der [Katalog](html/katalog.json) verbindet jeden Text über `pdf_ids` mit seinen Originalen und Prüfsummen.

Der Stand stammt aus dem Dokument. Ein Strich steht für einen offenen oder ungeklärten Beginn. Die Texte dienen als Vergleichsgrundlage. Vor der Prüfung den Stichtag und die Übergangsregelungen klären. Bei Portalexporten ist die Herkunft im Katalog markiert.

Bei gemeinsamen PDFs steht die Verordnung links und der Erlass rechts. Die Anlagen folgen jeweils in voller Seitenbreite. Die Markdown-Dateien enthalten je eine Vorschrift mit ihren Anlagen. Tabellen und Formulare behalten die Abstände des PDF-Textes. Zeilenumbrüche, Worttrennungen und die Texterkennung können vom Original abweichen.

| Vorschrift | Dokumentdatum | Stand ab | Stand bis | Original | Hinweise |
|---|---|---|---|---|---|
| AVO-GOBAK | 2020-09-23 (`html/AVO-GOBAK/2020-09-23.md`) | 2020-03-16 | – | [PDF 136515](https://www.mk.niedersachsen.de/download/136515) |  |
| AVO-GOBAK | 2022-01-25 (`html/AVO-GOBAK/2022-01-25.md`) | 2021-02-25 | – | [PDF 64008](https://www.mk.niedersachsen.de/download/64008) |  |
| AVO-GOBAK | 2025-03-03 (`html/AVO-GOBAK/2025-03-03.md`) | 2025-03-05 | – | [PDF 110382](https://www.mk.niedersachsen.de/download/110382) |  |
| BB-GVO | 2017-01-13 (`html/BB-GVO/2017-01-13.md`) | – | – | [PDF 114633](https://www.mk.niedersachsen.de/download/114633) |  |
| BbS-VO | 2014-06-23 (`html/BbS-VO/2014-06-23.md`) | – | – | [PDF 89923](https://www.mk.niedersachsen.de/download/89923) | Ausgangsfassung für 2015. Geltung prüfen. |
| BbS-VO | 2017-01-13 (`html/BbS-VO/2017-01-13.md`) | – | – | [PDF 118369](https://www.mk.niedersachsen.de/download/118369) |  |
| BbS-VO | 2019-01-11 (`html/BbS-VO/2019-01-11.md`) | – | – | [PDF 139917](https://www.mk.niedersachsen.de/download/139917) |  |
| BbS-VO | 2020-08-31 (`html/BbS-VO/2020-08-31.md`) | 2020-06-01 | 2021-07-31 | [PDF 162477](https://www.mk.niedersachsen.de/download/162477) | Auf der Downloadseite als 2019 bezeichnet. |
| BbS-VO | 2021-09-02 (`html/BbS-VO/2021-09-02.md`) | 2021-08-01 | 2022-07-31 | [PDF 182741](https://www.mk.niedersachsen.de/download/182741) | Gleicher extrahierter Text wie Download 175316. |
| BbS-VO | 2025-05-26 (`html/BbS-VO/2025-05-26.md`) | – | – | [PDF 220431](https://www.mk.niedersachsen.de/download/220431) | Portalexport vom 18.08.2025. |
| EB-AVO-GOBAK | 2018-09-04 (`html/EB-AVO-GOBAK/2018-09-04.md`) | 2018-08-01 | – | [PDF 136515](https://www.mk.niedersachsen.de/download/136515) |  |
| EB-AVO-GOBAK | 2023-09-01 (`html/EB-AVO-GOBAK/2023-09-01.md`) | 2023-09-01 | – | [PDF 64008](https://www.mk.niedersachsen.de/download/64008) | Stand laut Kopf. Schlussbestimmung nennt 01.08.2018. |
| EB-AVO-GOBAK | 2025-02-23 (`html/EB-AVO-GOBAK/2025-02-23.md`) | – | – | [PDF 110382](https://www.mk.niedersachsen.de/download/110382) | Kopf nennt 15.03.2023, Schlussbestimmung 15.03.2025. Rechtsstand prüfen. |
| EB-BbS | 2014-05-20 (`html/EB-BbS/2014-05-20.md`) | – | – | [PDF 89924](https://www.mk.niedersachsen.de/download/89924) | Ausgangsfassung für 2015. Geltung prüfen. |
| EB-BbS | 2017-01-14 (`html/EB-BbS/2017-01-14.md`) | – | – | [PDF 118796](https://www.mk.niedersachsen.de/download/118796) |  |
| EB-BbS | 2019-01-25 (`html/EB-BbS/2019-01-25.md`) | 2018-08-01 | – | [PDF 162476](https://www.mk.niedersachsen.de/download/162476) |  |
| EB-BbS | 2022-08-01 (`html/EB-BbS/2022-08-01.md`) | 2022-08-01 | – | [PDF 187026](https://www.mk.niedersachsen.de/download/187026) |  |
| EB-BbS | 2025-05-27 (`html/EB-BbS/2025-05-27.md`) | – | – | [PDF 220432](https://www.mk.niedersachsen.de/download/220432) | Portalexport vom 18.08.2025. |
| EB-SchPflRdErl | 2025-12-08 (`html/EB-SchPflRdErl/2025-12-08.md`) | 2026-01-01 | – | [PDF 226234](https://www.mk.niedersachsen.de/download/226234) | Schulverwaltungsblatt, Seiten 9–14. Ende vor dem nächsten Erlass. |
| EB-VO-GO | 2018-09-04 (`html/EB-VO-GO/2018-09-04.md`) | 2018-08-01 | – | [PDF 136513](https://www.mk.niedersachsen.de/download/136513) |  |
| EB-VO-GO | 2023-09-01 (`html/EB-VO-GO/2023-09-01.md`) | 2023-09-01 | – | [PDF 64007](https://www.mk.niedersachsen.de/download/64007) | Stand laut Kopf. Schlussbestimmung nennt 01.08.2018. |
| EB-VO-GO | 2025-02-23 (`html/EB-VO-GO/2025-02-23.md`) | 2025-03-15 | – | [PDF 110377](https://www.mk.niedersachsen.de/download/110377) |  |
| NSchG | 2026-06-23 (`html/NSchG/2026-06-23.md`) | 2026-08-01 | – | [PDF 151500](https://www.mk.niedersachsen.de/download/151500) | Einzelne Änderungen gelten erst ab 01.01.2027. |
| SchFRdErl | 2015-11-01 (`html/SchFRdErl/2015-11-01.md`) | 2015-11-01 | – | [PDF 101996](https://www.mk.niedersachsen.de/download/101996) |  |
| SchFRdErl | 2023-01-01 (`html/SchFRdErl/2023-01-01.md`) | – | – | [PDF 176979](https://www.mk.niedersachsen.de/download/176979) | Texterkennung aus Scan. Wortlaut am Original prüfen. |
| VO-GO | 2020-09-23 (`html/VO-GO/2020-09-23.md`) | 2020-03-16 | – | [PDF 136513](https://www.mk.niedersachsen.de/download/136513) |  |
| VO-GO | 2022-01-25 (`html/VO-GO/2022-01-25.md`) | 2021-02-25 | – | [PDF 110377](https://www.mk.niedersachsen.de/download/110377) · [PDF 64007](https://www.mk.niedersachsen.de/download/64007) | Gleicher Verordnungstext und gleiche Anlagen. Das ältere Titelblatt endet mit einem zusätzlichen „und“. |
| WaffVRdErl | 2021-10-27 (`html/WaffVRdErl/2021-10-27.md`) | 2022-01-01 | – | [PDF 91534](https://www.mk.niedersachsen.de/download/91534) |  |

## Lokale Dateinamen für BbS-VO und EB-BbS

Die PDF- und TXT-Dateien in `html/` verwenden `Downloadnummer_Kürzel_Gültig-ab`. Das Datum bezieht sich auf den vollständigen Vergleichsstand. Einzelne Teile können früher gelten. Die Markdown-Dateien behalten ihr Dokumentdatum. Das Ladeskript benennt vorhandene nummerierte Originale nach Prüfung der PDF-Prüfsumme um.

| PDF | Dokumentdatum | Vergleichsstand ab |
|---|---|---|
| `89923_BbS-VO_2013-08-01.pdf` | 2014-06-23 | 2013-08-01 |
| `118369_BbS-VO_2016-08-01.pdf` | 2017-01-13 | 2016-08-01 |
| `139917_BbS-VO_2018-08-01.pdf` | 2019-01-11 | 2018-08-01 |
| `162477_BbS-VO_2020-06-01.pdf` | 2020-08-31 | 2020-06-01 |
| `182741_BbS-VO_2021-08-01.pdf` | 2021-09-02 | 2021-08-01 |
| `220431_BbS-VO_2025-05-28.pdf` | 2025-05-26 | 2025-05-28 |
| `89924_EB-BbS_2013-08-01.pdf` | 2014-05-20 | 2013-08-01 |
| `118796_EB-BbS_2016-08-01.pdf` | 2017-01-14 | 2016-08-01 |
| `162476_EB-BbS_2018-08-01.pdf` | 2019-01-25 | 2018-08-01 |
| `187026_EB-BbS_2022-08-01.pdf` | 2022-08-01 | 2022-08-01 |
| `220432_EB-BbS_2024-08-01.pdf` | 2025-05-27 | 2024-08-01 |

Die Zuordnung der BbS-VO stützt sich auf die dokumentierten Stände und den Versionsverlauf der Übersicht im lokalen Archiv. Für 2025 gilt die [Änderungsverordnung](https://www.verkuendung-niedersachsen.de/api/ndsgvbl/2025/34/0/nds-gvbl-2025-34.pdf) überwiegend rückwirkend ab 01.08.2024. Einzelne Änderungen gelten erst ab 28.05.2025.

Für die EB-BbS sind die Rückwirkungen in den [Änderungen 2014](https://www.mk.niedersachsen.de/download/89932/EB-BbS_Aenderung_2013.pdf), im [Schulverwaltungsblatt 2017](https://www.mk.niedersachsen.de/download/117927/Schulverwaltungsblatt_05_2017_-_Amtlicher_Teil.pdf#page=14) und im [Ministerialblatt 2025](https://www.verkuendung-niedersachsen.de/api/ndsmbl/2025/244/0/mbl-2025-244.pdf) dokumentiert. Die PDFs 162476 und 187026 nennen den Beginn im Dokumentkopf.

## PDF-Quellen bei NiBiS

Die Datumsspalte verlinkt direkt auf das PDF. Maßgeblich für die Einordnung sind Titelblatt, Text und Fundstelle. Der Uploadmonat kann deutlich später liegen. Die drei ausdrücklich als Lesefassung bezeichneten PDFs sind nicht amtlich. Die Angaben zum Inkrafttreten stammen aus dem jeweiligen Dokument und belegen keine einheitliche Geltung sämtlicher Teile.

| Vorschrift | Datum / PDF | Quelle | Seiten | Einordnung |
|---|---|---|---:|---|
| NSchG | [2020-09-24](https://wordpress.nibis.de/stsghrver/files/2020/09/NSchG.pdf) | Gesamtausgabe | 89 | Abrufstand 24.09.2020. Als letzte Änderung nennt der Kopf den 17.12.2019. |
| NSchG | [2020-12-10](https://wordpress.nibis.de/stsghrver/files/2021/02/Nds._Schulgesetz_Lesefassung__zuletzt_gendert_durch_Artikel_1_des_Gesetzes_vom_10._Dezember_2020.pdf) | Lesefassung | 143 | Änderung vom 10.12.2020 mit Wirkung vom 01.12.2020 laut Titelblatt. |
| NSchG | [2021-12-16](https://wordpress.nibis.de/stsghrver/files/2022/01/Nds._Schulgesetz_Lesefassung__zuletzt_gendert_durch_Artikel_12_des_Gesetzes_vom_16._Dezember_2021.pdf) | Lesefassung | 145 | Änderung vom 16.12.2021, Inkrafttreten laut Titelblatt am 01.01.2022. |
| NSchG | [2023-05-03](https://wordpress.nibis.de/stsghrver/files/2023/08/Nds._Schulgesetz_zuletzt_gendert_durch_Artikel_8_des_Gesetzes_vom_3._Mai_2023.pdf) | Lesefassung | 145 | Änderung vom 03.05.2023, Inkrafttreten laut Titelblatt am 01.08.2023. |
| SchFRdErl | [2023-01-01](https://wordpress.nibis.de/bes/files/2025/08/Schulfahrten.pdf) | Amtsblatt | 4 | Schulfahrten, SVBl. 1/2023, S. 9–12 mit Anlage. Zweispaltige Erstveröffentlichung ohne spätere Änderungen. |
| WaffVRdErl | [2019-07-26](https://wordpress.nibis.de/rsvechelde/files/2023/02/Verbot-des-Mitbringens-von-Waffen.pdf) | Schulabdruck | 1 | Erlass vom 06.08.2014 mit Änderung vom 26.07.2019. Nr. 9 nennt den 31.12.2021 als Enddatum. |
| WaffVRdErl | [2021-10-27](https://wordpress.nibis.de/foerderschule-ammerland/files/2025/05/Waffenerlass_Schule.pdf) | Schulabdruck | 2 | Erlass vom 27.10.2021. Nr. 9 nennt den 01.01.2022 als Beginn. |

Die Schulabdrucke eignen sich zum Textvergleich unter Vorbehalt. Ein [weiterer Abdruck von 2021 mit Zusatz der Schule](https://wordpress.nibis.de/gsmarschacht/files/2023/04/Waffenerlass.pdf) und eine [Fassung mit widersprüchlichem Kopf von 2014 und Inkrafttreten 2022](https://wordpress.nibis.de/gsmenslage/files/2022/04/Waffenerlass.pdf) sind vom automatischen Download ausgenommen.

## Ältere Fundstellen ohne bestätigten Download

Die früher bei NiBiS verfügbare [EB-BbS vom 01.08.2022 im Internet Archive](https://web.archive.org/web/20240919192758id_/https://www.nibis.de/uploads/rlsb-mersiowsky/EB-BbS_2022.pdf) ist bytegleich mit der Landesdatei 187026. Diese Archivkopie wird nicht zusätzlich heruntergeladen. Die folgenden Links stammen aus dem Suchindex. Das Skript überspringt sie. Die letzte Spalte verweist auf separat katalogisierte Landesfassungen zur weiteren Prüfung. Deren Identität mit den früheren NiBiS-Dateien ist nicht belegt.

| Vorschrift | Fundstelle bei NiBiS | Direktabruf | Alternative des Kultusministeriums |
|---|---|---|---|
| AVO-GOBAK und EB-AVO-GOBAK | [Gemeinsame Fassung 2020 und 2018](https://www.nibis.de/uploads/nlschb-lamche/files/2020_VO-EB-AVO-GOBAK_LF-1.pdf) | HTTP 404 | [PDF 136515](https://www.mk.niedersachsen.de/download/136515) |
| BbS-VO | [Archivfassung, Datum ungeprüft](https://www.nibis.de/nli1/bbs/archiv/rahmenrichtlinien/bfi/externe_dokumente/nbbsvo.pdf) | HTTP 404 | Landesbestand unten |
| EB-BbS | [2022 auf www.nibis.de](https://www.nibis.de/uploads/rlsb-mersiowsky/EB-BbS_2022.pdf) | HTTP 404 | [PDF 187026](https://www.mk.niedersachsen.de/download/187026) |
| EB-BbS | [2022](https://arbeitsschutz.nibis.de/uploads/rlsb-mersiowsky/EB-BbS_2022.pdf) | Zeitüberschreitung | [PDF 187026](https://www.mk.niedersachsen.de/download/187026) |
| SchFRdErl | [Schulfahrten 2015](https://www.nibis.de/uploads/2bbs-gerdes/Schulfahrtenerlass.pdf) | HTTP 404 | [PDF 101996](https://www.mk.niedersachsen.de/download/101996) |

## BbS-VO und EB-BbS

Für die **BbS-VO** konnte ich auf NiBiS keine abrufbare vollständige Lesefassung bestätigen. Der [Katalog des Landesbestands](#pdf-quellen-des-kultusministeriums) enthält eigene PDF-Links für [2014](https://www.mk.niedersachsen.de/download/89923), [2017](https://www.mk.niedersachsen.de/download/118369), [2019](https://www.mk.niedersachsen.de/download/139917), [2020](https://www.mk.niedersachsen.de/download/162477), [2021](https://www.mk.niedersachsen.de/download/182741) und [2025](https://www.mk.niedersachsen.de/download/220431). Sie sind nicht Teil des NiBiS-Downloads.

Für die **EB-BbS** liegen im selben Landesbestand [2014](https://www.mk.niedersachsen.de/download/89924), [2017](https://www.mk.niedersachsen.de/download/118796), [2019](https://www.mk.niedersachsen.de/download/162476), [2022](https://www.mk.niedersachsen.de/download/187026) und [2025](https://www.mk.niedersachsen.de/download/220432) vor. Alle elf lokalen Landes-PDFs beider Reihen stimmen mit den Prüfsummen im Landeskatalog überein. Das belegt keine Identität mit den älteren NiBiS-Links. Die beiden Landesdateien von 2025 sind Portalexporte.

## Weitere Schwerpunktvorschriften bei NiBiS

Auch für KAM-BBSRdErl, EB-SchPflRdErl, BbSFStRdErl, BbSZVRdErl, BB-GVO, VerKultRdErl, SchrARdErl, NBG, NDSG, Nds. ArbZVO-Schule, NPersVG, NVwVfG, NDiszG, Nds. ArbZVO, NRKVO und NArchG ist keine eigenständige vollständige NiBiS-Fassung bestätigt.
