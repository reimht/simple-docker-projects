"""Struktur der Vergleichsstände, unabhängig von der aktuellen Download-Ausgabe."""
from collections import Counter
import re

ORDINAL = "Erster Zweiter Dritter Vierter Fünfter Sechster Siebenter Achter".split()
ERLASSE = {"BbSFStRdErl": 4, "BbSZVRdErl": 3, "EB-SchPflRdErl": 7,
           "KAM-BBSRdErl": 5, "SchFRdErl": 15, "SchrARdErl": 5, "WaffVRdErl": 9,
           "EB-VO-GO": 16, "EB-AVO-GOBAK": 29, "EB-BbS": 8, "VerKultRdErl": 1}
GESETZE = {
    "BB-GVO": (7, ""), "NBG": (133, "19a 62a 80a 83a 87a 92a 108a 108b 120a 120b"),
    "NDSG": (61, "20a"), "NVwVfG": (8, "5a 5b 5c"), "Nds. ArbZVO-Schule": (30, "6a 25a"),
    "NPersVG": (126, "9a 56a 60a 72a 107a 107b 107c 107d 107e 107f 108a"),
    "NSchG": (197, "10a 18a 35a 38a 38b 38c 54a 59a 61a 113a 120a 123a 151a 161a 161b 161c 183a 183b 183c 189a 192a"),
}
ANLAGEN = {"AVO-GOBAK": 9, "EB-VO-GO": 5, "VO-GO": 3, "VerKultRdErl": 4,
           "Nds. ArbZVO-Schule": 4}
EINZEL = {"KAM-BBSRdErl", "NBG", "SchFRdErl"}


def reihe(n, zusatz=""):
    return list(map(str, range(1, n+1))) + zusatz.split()


def soll(k, jahr):
    """Manuell gepflegte Nummernfolgen. Untergliederungen behalten ihren Elternteil."""
    regeln = dict(GESETZE)
    regeln["AVO-GOBAK"] = (29, "" if jahr == 2016 else "28a 28b 28c" + (" 28d" if jahr >= 2022 else ""))
    regeln["VO-GO"] = (16, "15a 15b" + (" 15c 15d" if jahr >= 2022 else ""))
    regeln["BbS-VO"] = (36, "1a 1b 1c" if jahr >= 2021 else "")
    if k in ERLASSE:
        teile = ["Nr " + n for n in reihe(ERLASSE[k])]
    else:
        teile = ["§ " + n for n in reihe(*regeln[k])]
    anlagen = reihe(ANLAGEN.get(k, 0))
    if k == "EB-AVO-GOBAK":
        anlagen = "1a 1b 1c 1d 2 3a 3b 3 4 5a 5b 5c 5d 6 7 8".split()
    if k == "BbS-VO":
        anlagen = reihe(10 if jahr >= 2020 else 9)
        for nr, ende in zip(anlagen, [1, 4, 5, 15 if jahr == 2014 else 11, 6, 5, 9, 9, 14, 3]):
            extra = {"4": "9a", "7": "7a"}.get(nr, "") if jahr >= 2021 else ""
            if nr == "1" and jahr == 2025:
                extra = "2"  # Streichungsvermerk
            teile.extend(f"Anlage {nr}/§ {p}" for p in reihe(ende, extra))
    if k == "NSchG" and jahr == 2026:
        teile.extend("§ " + n for n in "12a 12b 31a 31b 58a 71a 112a 179a 183d 184a 184b 185a 191a".split())
        for nr, ps in enumerate(["12", "4 14 23 68 183c", "114"], 1):
            teile.append(f"Anhang {nr}")
            teile.extend(f"Anhang {nr}/§ {p}" for p in ps.split())
    if k == "VerKultRdErl":
        teile.extend(f"Anlage {a}/Anlage {b}" for a in (2, 3) for b in (1, 2))
        teile.append("Anlage 4/Anlage")
    if k in EINZEL:
        teile.append("Anlage")
    return teile + ["Anlage " + n for n in anlagen]


def gliederung(k, text):
    fund = []
    bereich = ""
    for i, raw in enumerate(text.splitlines(), 1):
        s = raw.removeprefix("## ").strip()
        if m := re.fullmatch(r"(Anlage|Anhang)(?: +(\d+ *[a-z]?))?", s):
            name = m[1] + (" " + m[2].replace(" ", "") if m[2] else "")
            if k == "VerKultRdErl" and bereich in ("Anlage 2", "Anlage 3", "Anlage 4") and name in ("Anlage 1", "Anlage 2", "Anlage"):
                fund.append((bereich + "/" + name, i))
            else:
                bereich = name
                fund.append((name, i))
            continue
        if k == "VerKultRdErl" and s == "Vereinbarungen der Kultusministerkonferenz":
            fund.append(("Nr 1", i))
        if k in ERLASSE:
            if bereich:
                continue
            if k == "EB-BbS":
                if m := re.match(r"(\w+) Abschnitt\b", s):
                    if m[1] in ORDINAL:
                        fund.append((f"Nr {ORDINAL.index(m[1])+1}", i))
            elif k in ("EB-AVO-GOBAK", "EB-VO-GO"):
                if m := re.match(r"(?:Nr\. )?(\d+) *[-–] Zu ", s):
                    fund.append(("Nr " + m[1], i))
            elif k != "VerKultRdErl" and (k != "EB-SchPflRdErl" or raw.startswith("## ")):
                if m := re.match(r"(\d+)\.\s+[A-ZÄÖÜ]", s):
                    fund.append(("Nr " + m[1], i))
            continue
        if k == "NPersVG" and s in ("§ 103 und § 104", "§ 111 bis 113", "§§ 122 bis 125"):
            von, bis = map(int, re.findall(r"\d+", s))
            fund.extend((f"§ {n}", i) for n in range(von, bis+1))
            continue
        if k == "NDSG":
            s = re.split(r"\s+(?=[A-ZÄÖÜ])", s, maxsplit=1)[0]
        if m := re.fullmatch(r"§ *(\d+ *[a-z]?)(?: +nicht besetzt)?", s):
            fund.append(((bereich + "/" if bereich else "") + "§ " + m[1].replace(" ", ""), i))
    return fund


def differenz(sollteile, fund):
    a, b = Counter(sollteile), Counter(name for name, _ in fund)
    return list((a-b).elements()), list((b-a).elements())


def abschnitte(text, fund):
    """Nummerngruppen mit gemeinsamem Wegfallvermerk haben denselben Text."""
    zeilen = text.splitlines()
    grenzen = sorted({i for _, i in fund} | {len(zeilen)+1})
    bis = dict(zip(grenzen, grenzen[1:]))
    return {name: "\n".join(zeilen[i-1:bis[i]-1]) for name, i in fund}


def download(k, text):
    fund = []
    bereich = ""
    for i, raw in enumerate(text.splitlines(), 1):
        if raw.startswith("## "):
            s = raw[3:]
            bereich = ""
            if m := re.match(r"Anlage(?: (\d+[a-z]?))?\b", s):
                bereich = "Anlage" + (" " + m[1] if m[1] else "")
                fund.append((bereich, i))
            elif m := re.match(r"(?:§|Abschnitt|Nr\.) +(\d+[a-z]?)\b", s):
                fund.append((("Nr " if k in ERLASSE else "§ ") + m[1], i))
            elif s.strip() and s.split()[0] in ORDINAL:
                fund.append((f"Nr {ORDINAL.index(s.split()[0])+1}", i))
        elif bereich and k == "BbS-VO" and (m := re.fullmatch(r"§ *(\d+ *[a-z]?)", raw)):
            fund.append((bereich + "/§ " + m[1].replace(" ", ""), i))
        elif bereich and k == "VerKultRdErl" and re.fullmatch(r"Anlage(?: [12])?", raw.rstrip(":")):
            fund.append((bereich + "/" + raw.rstrip(":"), i))
        elif k == "VerKultRdErl" and bereich == "Anlage 4" and "Stand: 3.3.2010" in raw:
            fund.append(("Anlage 4/Anlage", i))
    return fund


def merkmale(s):
    s = re.sub(r"(?m)^\(\d+\) Amtl\. Anm\.:.*", "", s)
    s = re.sub(r"(?m)^\s*\d{1,2}\.\d{1,2}\.(?:\d{4})? ", "", s)
    return {
        "Absätze": re.findall(r"(?m)^[ \t]*\((\d+ ?[a-z]?)\)", s),
        "Unterpunkte": re.findall(r"(?m)^[ \t]*(\d+(?:\.\d+)+)\.?(?=[ \t]+[A-Za-zÄÖÜäöü]|[ \t]*$)", s),
        "Liste": re.findall(r"(?m)^[ \t]*(\d+\.|[a-z]{1,2}\))[ \t]+(?=\S)", s),
    }


def zellen(werte):
    return tuple(re.sub(r"\s+", "", re.sub("<[^>]+>", "", s)).casefold() for s in werte)


def tabellenzeilen(text):
    # Die Sammlung enthält auch verschachtelte Tabellen. Nur Blattzeilen vergleichen.
    zeilen = re.findall(r"<tr[^>]*>((?:(?!<tr).)*?)</tr>", text, re.S)
    return [zellen(re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", z, re.S)) for z in zeilen]


def vergleich(fall, referenz, ist):
    k = fall["kuerzel"]
    fund = gliederung(k, referenz)
    dl = download(k, ist)
    a, b = abschnitte(referenz, fund), abschnitte(ist, dl)
    # Historische Anhänge sind redaktionelle Zusatztexte des Ministeriums.
    historisch = [n for n in a if n.startswith("Anhang ")]
    erwartet = [n for n in a if n not in historisch]
    fehlt, extra = differenz(erwartet, dl)
    inaktiv = [n for n in fehlt if re.search(r"aufgehoben|gestrichen|weggefallen|nicht besetzt", a[n][:135], re.I)]
    fehlt = [n for n in fehlt if n not in inaktiv]
    gemeinsam = set(erwartet) & b.keys()
    folge = [n for n, _ in dl if n in gemeinsam] != [n for n in erwartet if n in gemeinsam]
    detail = {}
    for name in sorted(a.keys() & b.keys()):
        x, y = a[name], b[name]
        y = re.sub(r"(?m)^(?:<a id=|## |Gültig |>|Red\. |Außer Kraft am |\[).*", "", y)
        if name.startswith("Nr "):
            x = re.sub(r"^(?:## )?\d+\.\s+", "", x)
        mx, my = merkmale(x), merkmale(y)
        diff = {}
        for typ in mx:
            if mx[typ] != my[typ]:
                diff[typ] = {"Referenz": mx[typ], "Download": my[typ]}
        # Hinweise in PDF-Tabellen werden als n) oder *) gesetzt.
        noten = re.findall(r"(?m)^[ \t]*(\d{1,2}|\*)\)(?=[ \t]|$)", x)
        archivnoten = re.findall(r"(?m)^\(?(\d+|\*)\)(?: Amtl\. Anm\.|$)", b[name])
        if noten != archivnoten and (noten or archivnoten):
            diff["Notenmarker"] = {"Referenz": noten, "Download": archivnoten}
        zeilen = tabellenzeilen(x)
        if zeilen:
            ausgabe = [zellen(z.split("|")) for z in y.splitlines() if "|" in z]
            fehlen = list((Counter(zeilen) - Counter(ausgabe)).elements())
            if zeilen != ausgabe:
                diff["Tabellenzeilen"] = {"gesamt": len(zeilen), "Download": len(ausgabe), "ohne_exakte_Entsprechung": len(fehlen),
                                           "Beispiele": [str(z)[:145] for z in fehlen[:3]]}
        if not y.strip() and len(re.sub(r"(?m)^##.*|~~~(?:text)?", "", x).strip()) > 10:
            diff["Inhalt"] = "leer"
        if diff:
            detail[name] = diff
    verweise = [name for name, s in b.items() if re.search(r"^Anlage als pdf", s, re.M | re.I)]
    return dict(pdf_verweise=verweise, reihenfolge_abweichend=folge, fehlt=fehlt, zusaetzlich=extra, wegfallvermerke=inaktiv,
                historische_anhaenge=historisch, einzelfragen=detail)


def stichtagsbefund(fall, text):
    if fall["kuerzel"] != "NSchG":
        return []
    gl = download("NSchG", text)
    teile = abschnitte(text, gl)
    meldungen = []
    if "tagesbildungsstätten" in teile.get("§ 191", "").casefold():
        meldungen.append("§ 191 enthält Text zu Tagesbildungsstätten aus § 191a")
    if fall["dokumentdatum"] == "2026-06-23":
        if "tagesbildungsstätten" not in teile.get("§ 191a", "").casefold():
            meldungen.append("§ 191a zu Tagesbildungsstätten prüfen")
        if fall["prueftag"] < "2027-01-01":
            for name, nr in [("§ 4", "3"), ("§ 183c", "6")]:
                if nr in merkmale(teile.get(name, ""))["Absätze"]:
                    meldungen.append(f"{name} Abs. {nr} vor dem 01.01.2027")
    return meldungen
