"""Zeitlich gestaffelte Änderungen gemäß Nds. GVBl. 2026 Nr. 48 Art. 1 und 4."""
from struktur import abschnitte, gliederung

BELEG = "https://www.verkuendung-niedersachsen.de/api/ndsgvbl/2026/48/0/nds-gvbl-2026-48.pdf"


def teilen(text, vorjahr):
    neu = abschnitte(text, gliederung("NSchG", text))
    alt = abschnitte(vorjahr, gliederung("NSchG", vorjahr))
    januar = {}

    def ersetzen(n, august, folge):
        nonlocal text
        if text.count(neu[n]) != 1 or august == folge:
            raise ValueError(n)
        text = text.replace(neu[n], august)
        januar[n] = folge

    # PDF-Extraktion führt durchgestrichene Wörter und Ergänzungen zusammen.
    s = neu["§ 1"]
    z = s.replace("16 des Gesetzes vom 15. August 2019\n(BGBl. I S. 1307) 5 des", "5 des")
    ersetzen("§ 1", s[:s.index("(5)")] + alt["§ 1"][alt["§ 1"].index("(5)"):] + "\n~~~\n", z)
    s = neu["§ 4"]
    ersetzen("§ 4", s.replace("(3) § 14 bleibt unberührt.\n", ""), s)
    s = neu["§ 14"].replace("an-gewiesen", "angewiesen")
    august = s[:s.index("2In eine Förderschule")] + "2In" + s.split("3In", 1)[1]
    ersetzen("§ 14", august, s.replace("werden insbesondere Schülerinnen", "werden Schülerinnen"))
    s = neu["§ 16"]
    z = s.replace("nicht nach den §§ 26", "nicht nach § 26").replace("sowie und das", "und das")
    z = z.replace("zu treffen. und", "zu treffen und")
    ersetzen("§ 16", s[:s.index("(3)")] + alt["§ 16"][alt["§ 16"].index("(3)"):] + "\n~~~\n", z)
    s = neu["§ 151a"]
    z = s.replace("– ,und der", "– und der").replace(" – und der Berufsfachschule – Pflegeassistenz –", " –")
    z = z.replace(" sowie in der Pflegeassistenz", "")
    ersetzen("§ 151a", s.replace("– ,und der", "–, der"), z)
    s = neu["§ 179"]
    ab = s.index("Übergangsregelung für die Berufsfachschule")
    ersetzen("§ 179", s[:ab].rstrip() + "\n~~~\n", "## § 179\n\n~~~text\n" + s[ab:])
    s = neu["§ 183c"]
    ersetzen("§ 183c", s[:s.index("(6) 1Schülerinnen")].rstrip() + "\n~~~\n", s)
    return text, januar
