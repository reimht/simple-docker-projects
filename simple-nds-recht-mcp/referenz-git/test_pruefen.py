import json
from pathlib import Path
import tempfile
import unittest

from pruefen import ROOT, vergleichen, pruefen


class Vergleich(unittest.TestCase):
    def test_schluesselwoerter(self):
        for alt, neu in [("nicht", ""), ("oder", "und"), ("20", "22"), ("", "nicht")]:
            with self.subTest(alt=alt, neu=neu):
                text = "Die Schule darf hier {} von dieser Regel abweichen."
                self.assertTrue(vergleichen(text.format(alt), text.format(neu))["relevante_aenderungen"])

    def test_layout(self):
        result = vergleichen("<sup>1</sup>Die Schulordnung gilt für alle.",
                            "1 Die Schul-\nordnung   gilt für alle.")
        self.assertEqual(result["abdeckung"], 100)
        self.assertFalse(result["auffaellig"])

    def test_luecke(self):
        beginn = "Alle Schulen stehen unter Aufsicht. " * 80
        self.assertTrue(vergleichen(beginn + "Ein langer fehlender Abschnitt. " * 60,
                                    beginn)["lange_luecken"])

    def test_stichtag(self):
        fall = json.loads((ROOT / "katalog.json").read_text())[0]
        with tempfile.TemporaryDirectory() as tmp:
            pfad = Path(tmp) / fall["kuerzel"]
            pfad.mkdir()
            for ab, bis in [("2016-01-01", "2017-08-01"), ("2017-08-02", "offen")]:
                (pfad / (ab + ".md")).write_text(
                    f"**{fall['kuerzel']} · Stand ab {ab} bis {bis}**\n"
                    '**1 mit Text · 0 fehlend · 0 nicht gültig**\n<a id="teil-1"></a>\nText')
            for tag, ab in [("2017-08-01", "2016-01-01"), ("2017-08-02", "2017-08-02")]:
                result = pruefen(dict(fall, prueftag=tag), Path(tmp))
                self.assertEqual(result["download"], ab + ".md")
            self.assertEqual(pruefen(dict(fall, prueftag="2015-01-01"), Path(tmp))["status"], "offen")
