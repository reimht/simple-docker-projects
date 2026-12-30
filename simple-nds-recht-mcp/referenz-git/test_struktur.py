import json
import unittest

import bestand
import struktur
from pruefen import ROOT


class Bestand(unittest.TestCase):
    def test_katalog_und_alle_dateien(self):
        daten = bestand.pruefe()
        self.assertEqual(len(daten), 41)
        self.assertFalse([(d["datei"], d["fehler"]) for d in daten if d["fehler"]])
        self.assertEqual(sum(len(d["teile"]) for d in daten), 2074)

    def test_aufhebung(self):
        gruppen = "§ 103 und § 104\n- aufgehoben -\n§ 111 bis 113\n- aufgehoben -"
        self.assertEqual([x for x, _ in struktur.gliederung("NPersVG", gruppen)],
                         ["§ 103", "§ 104", "§ 111", "§ 112", "§ 113"])
        self.assertEqual(struktur.gliederung("NBG", "§§ 1 bis 31\n§ 22 Abs. 2"), [])

    def test_anlagen_mit_eigenen_paragraphen(self):
        a = "§ 1\nGesetz\nAnlage 1\n§ 1\nA\nAnlage 2\n§ 1\nB"
        b = "## § 1 BbS-VO\nGesetz\n## Anlage 1 BbS-VO\n§ 1\nA\n## Anlage 2 BbS-VO\nB"
        r = struktur.vergleich({"kuerzel": "BbS-VO"}, a, b)
        self.assertEqual(r["fehlt"], ["Anlage 2/§ 1"])

    def test_anhang_keine_doppelte_norm(self):
        a = "## § 12\nHeute\n## Anhang 1\n## § 12\nFrüher"
        b = "## § 12 NSchG\nHeute"
        r = struktur.vergleich({"kuerzel": "NSchG"}, a, b)
        self.assertFalse(r["fehlt"])
        self.assertIn("Anhang 1/§ 12", r["historische_anhaenge"])

    def test_doppelt_vertauscht_und_luecke(self):
        a = "§ 1\n(1) A\n(2) B\n§ 2\nC"
        b = "## § 2 NBG\nC\n## § 1 NBG\n(1) A\n## § 2 NBG\nC"
        r = struktur.vergleich({"kuerzel": "NBG"}, a, b)
        self.assertTrue(r["reihenfolge_abweichend"])
        self.assertEqual(r["zusaetzlich"], ["§ 2"])
        self.assertIn("Absätze", r["einzelfragen"]["§ 1"])

    def test_tabellen_und_fussnoten(self):
        a = "§ 1\n<table><tr><td>12</td><td>15</td></tr></table>\n1) Hinweis"
        for zeile in ["15 | 12", "12 | | 15", "12 | 16"]:
            r = struktur.vergleich({"kuerzel": "NBG"}, a, "## § 1 NBG\n" + zeile)
            self.assertIn("Tabellenzeilen", r["einzelfragen"]["§ 1"])
            self.assertIn("Notenmarker", r["einzelfragen"]["§ 1"])

    def test_stichtag_und_zuordnung(self):
        f = {"kuerzel": "NSchG", "dokumentdatum": "2026-06-23", "prueftag": "2026-08-01"}
        text = "## § 191 NSchG\nTagesbildungsstätten\n## § 4 NSchG\n(3) § 14 bleibt unberührt."
        self.assertEqual(len(struktur.stichtagsbefund(f, text)), 3)
        f["prueftag"] = "2027-01-01"
        self.assertFalse(struktur.stichtagsbefund(f, text.replace("191 ", "191a ")))

    def test_fassungen_getrennt(self):
        a = (ROOT / "NSchG/2026-06-23.md").read_text()
        august = struktur.abschnitte(a, struktur.gliederung("NSchG", a))
        januar = json.loads((ROOT / "nschg-2027.json").read_text())
        self.assertEqual(len(januar), 7)
        self.assertNotIn("Pflegeassistenz", august["§ 179"])
        self.assertNotIn("Altenpfleger", januar["§ 179"])
        self.assertNotIn("(6)", august["§ 183c"])
        self.assertIn("(6)", januar["§ 183c"])
        self.assertIn("insbesondere", august["§ 14"])
        self.assertNotIn("insbesondere", januar["§ 14"])
        self.assertIn("3Abweichend", januar["§ 1"])

    def test_aenderungsgesetz(self):
        s = (ROOT / "NBG/2024-11-06.md").read_text()
        teile = struktur.abschnitte(s, struktur.gliederung("NBG", s))
        for n in ("§ 19a", "§ 120b", "§ 133"):
            self.assertGreater(len(teile[n]), 800)
        self.assertIn("22 000 Euro", teile["§ 80"])
        self.assertIn("zehn Arbeitstage je Kalenderjahr", teile["§ 80"])
