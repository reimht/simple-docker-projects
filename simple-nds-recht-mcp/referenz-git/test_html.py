import json
import unittest
from html_pruefen import SITE, pruefen
from html_bauen import sicher


class HtmlBestand(unittest.TestCase):
    def test_veroeffentlichung(self):
        _, zahlen = pruefen()
        self.assertEqual((zahlen["Seiten"],zahlen["Blöcke"],zahlen["Schlüssel"]),(42,2068,2074))
        self.assertEqual((zahlen["table"],zahlen["tr"],zahlen["td"],zahlen["sup"]),(384,3309,7592,3550))

    def test_auswahl(self):
        katalog = json.loads((SITE/"katalog.json").read_text())
        archiv = {(f["kuerzel"],k) for f in katalog for k,t in f["teile"].items()
                  if t["pruefrolle"]=="Archivübernahme"}
        self.assertEqual(archiv,{("NBG","§ "+k) for k in "19a 25 80 108 117 118 120b 133".split()} |
                         {("NVwVfG","§ "+k) for k in "5a 5b 5c".split()})
        for f in katalog:
            if "Portal" in f["quelle"]:
                self.assertEqual({t["pruefrolle"] for t in f["teile"].values()},{"Portalvergleich"})
            if f["kuerzel"]=="BbS-VO":
                self.assertNotEqual(f["teile"]["§ 1"]["block"], f["teile"]["Anlage 1/§ 1"]["block"])

    def test_keine_aktiven_inhalte(self):
        s = sicher('<script>abc</script><td onclick="x">1</td><sup>3</sup>')
        self.assertNotIn("<script",s)
        self.assertNotIn("<td onclick",s)
        self.assertIn("<sup>3</sup>",s)
