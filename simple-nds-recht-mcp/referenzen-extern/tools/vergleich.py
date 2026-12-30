"""Lokaler Vergleich mit den manuellen Gesamtexporten. Keine Netzabfragen."""
from collections import Counter
from pathlib import Path
import json
import re
from lxml import html

BASIS = Path(__file__).resolve().parents[1]
S = BASIS / "html"
N = BASIS.parent / "referenz-nds-recht/html"


def katalog(root):
    return json.loads((root / "katalog.json").read_text(encoding="utf-8"))["dokumente"]


def kuerzel(d):
    return d["kuerzel"].replace("Nds. ArbZVO-Schule", "Nds-ArbZVO-Schule")


def lesen(root, d):
    return html.parse(root / d["datei"], html.HTMLParser(encoding="utf-8"))


def text(e):
    return " ".join(" ".join(e.itertext()).split())


def glied(k, e):
    if e.tag != 'p' or e.xpath('ancestor::td|ancestor::th'):
        return []
    s = text(e)
    if m := re.match(r"^Anlage\s*(\d+[a-z]?)(?:\s|$)", s):
        return ["anlage-" + m[1]]
    if s == "Anlage":
        return ["anlage"]
    if k == "NPersVG" and re.match(r"§+ (103 und|111 bis|122 bis)", s):
        a,b = map(int,re.findall(r"\d+",s)[:2])
        return [f"paragraf-{i}" for i in range(a,b+1)]
    if k in {"NPersVG","BbS-VO","BB-GVO","Nds-ArbZVO-Schule","AVO-GOBAK","VO-GO"}:
        if m := re.match(r"^§\s*(\d+\s*[a-z]?)(?=\s|$)",s):
            return ["paragraf-" + m[1].replace(" ","")]
    elif k in {"EB-AVO-GOBAK","EB-VO-GO"}:
        if m := re.match(r"(?:Nr\. )?(\d+)\s*[-–]\s*Zu ",s):
            return ["abschnitt-" + m[1]]
    elif m := re.match(r"(\d+)\.\s+[A-ZÄÖÜ]",s):
        return ["abschnitt-" + m[1]]
    return []


def schure(k, tree):
    from lxml.etree import iterwalk
    teile, aktuell, doppelt = {}, [], []
    for event,e in iterwalk(tree.xpath("//article")[0],events=("start","end")):
        if not isinstance(e.tag,str):
            continue
        if event == "start" and e.tag == "p":
            ids = glied(k,e)
            if k == "NPersVG" and text(e).startswith("§ 14 Abs."):
                ids = []
            if aktuell and aktuell[0].startswith("anlage") and not text(e).startswith("Anlage"):
                ids = []
            if ids:
                aktuell = ids
                for i in ids:
                    if i in teile:
                        doppelt.append(i)
                        aktuell = [i+"-zweite"]
                        i = aktuell[0]
                    teile[i] = []
        for i in aktuell:
            if event == "start" and e.tag in ("td","th"):
                teile[i].append((e.tag,text(e)))
            teile[i].append(("text", (e.text if event=="start" else e.tail) or ""))
    return teile,doppelt


def nds(tree):
    for e in tree.xpath('//*[contains(@class,"fn_redaktionell")]'):
        e.drop_tree()
    teile = {}
    for e in tree.xpath('//article[@id!="uebersicht"]'):
        i = e.get("id")
        assert i not in teile
        teile[i] = []
        for sec in e.xpath(".//section[not(ancestor::section)]"):
            teile[i].append(("text",text(sec)))
            teile[i].extend((z.tag,text(z)) for z in sec.xpath(".//td|.//th"))
    return teile


def wortlaut(teil):
    return " ".join(" ".join(t for tag,t in teil if tag=="text").split())


def tokens(s):
    return re.findall(r"§|\d+|[a-zäöüß]+|[%€±<>≤≥]",s.lower().replace("\xad",""))


def vergleich(a,b):
    # Reihenfolge innerhalb der Fünfergruppen, mehrfache Vorkommen mitzählen.
    def folgen(w):
        return Counter(zip(*(w[i:] for i in range(5))))
    def zellen(teil):
        return [tokens(t) for tag,t in teil if tag!="text"]
    x,y = tokens(wortlaut(a)),tokens(wortlaut(b))
    u,v = folgen(x),folgen(y)
    if x==y:
        status = "Tokenfolge gleich"
    elif len(x)>=5 and len(y)>=5:
        gemeinsam = sum((u&v).values())
        status = f"{100*gemeinsam/sum(u.values()):.1f} / {100*gemeinsam/sum(v.values()):.1f}"
    else:
        status = "Kurztext prüfen"
    p,q = zellen(a),zellen(b)
    z = "–" if not p and not q else (f"{len(p)} gleich" if p==q else f"{len(p)} / {len(q)} prüfen")
    neg = [w for w in ("nicht","kein","keine","nur","muss","darf") if x.count(w)!=y.count(w)]
    return status,z,", ".join(neg) or "–"


def main():
    s,n = katalog(S),katalog(N)
    nd = {kuerzel(d):d for d in n}
    assert len(nd)==len(n)
    paare = [(kuerzel(d),d,nd.get(kuerzel(d))) for d in s]
    gleich = [(k,a,b) for k,a,b in paare if b and a["dokumentdatum"]==b["dokumentdatum"]]
    out = ["# Vergleich Schure und NDS-Recht", "", "## 1. Vorschriften und Stand", "",
           f"{len(s)} Schure-Dokumente zu {len(set(kuerzel(d) for d in s))} Vorschriften, {len(n)} Gesamtexporte. "
           f"{len(gleich)} Paare mit identischem Dokumentdatum. Das Datum belegt keine identische Geltung einzelner Teile. "
           "Die Schul-Arbeitszeitverordnung wird über ihr vereinheitlichtes Kürzel zugeordnet.", "",
           "| Vorschrift | Schure | NDS-Recht | Vergleichstag Schure | Hinweis |","|---|---|---|---|---|"]
    for k,a,b in paare:
        rechts = f'[{b["dokumentdatum"]}](../referenz-nds-recht/html/{b["datei"]})' if b else "–"
        status = "gleiches Datum" if (k,a,b) in gleich else "abweichender oder fehlender Stand"
        out.append(f'| {k} | [{a["dokumentdatum"]}](html/{a["datei"]}) | {rechts} | {a["vergleichstag"]} | {status}. {a["hinweis"]} |')
    for klasse in sorted({d["klasse"] for d in n}):
        rest = sorted(k for k in nd.keys()-{p[0] for p in paare} if nd[k]["klasse"]==klasse)
        out.extend(["",f"Nur NDS-Recht ({klasse}) – "+", ".join(rest)])
    out.extend(["","## 2. Struktur der Paare mit gleichem Datum","",
                "Verglichen werden Hauptparagraphen oder Erlassnummern und Anlagen auf oberster Ebene. "
                "Gruppen aufgehobener Paragraphen werden nach Nummer aufgeteilt. Die Zuordnung folgt den gedruckten Überschriften. "
                "Doppelte Nummern bleiben sichtbar. Reihenfolge jeweils Schure / NDS-Recht.","",
                "| Vorschrift | Hauptteile | Anlagen | Nur rechts mit Wegfallvermerk | Sonstige Abweichungen |",
                "|---|---|---|---|---|"])
    daten = []
    for k,a,b in gleich:
        l,doppelt = schure(k,lesen(S,a))
        r = nds(lesen(N,b))
        weg = {i for i in r.keys()-l.keys() if wortlaut(r[i]).strip("(). ").lower()=="weggefallen"}
        diff = sorted((l.keys()^r.keys())-weg)
        def zahl(t):
            return sum(i.startswith("anlage") for i in t)
        out.append(f"| {k} | {len(l)-zahl(l)} / {len(r)-zahl(r)} | {zahl(l)} / {zahl(r)} | {', '.join(sorted(weg)) or '–'} | {', '.join(diff) or '–'} |")
        if k=="SchFRdErl" and doppelt==["abschnitt-14"] and wortlaut(l["abschnitt-14-zweite"]).startswith("14. Schlussbestimmungen"):
            l["abschnitt-15"]=l.pop("abschnitt-14-zweite")
        daten.append((k,l,r))
    out.extend(["","Beim Schulfahrten-Erlass trägt Schure zweimal die Nummer 14. Die zweite 14 wird nur für die Textprüfung der Nummer 15 zugeordnet. Die Quelldateien bleiben unverändert.",
                "","## 3. Inhalt je zugeordnetem Teil","",
                "Die beiden Prozentwerte zeigen die Abdeckung der Fünfergruppen aus Wörtern, Zahlen und ausgewählten Zeichen in Schure bzw. NDS-Recht. "
                "Die Auswertung ignoriert Großschreibung, die meisten Satzzeichen und redaktionelle Fußnoten mit der Klasse fn_redaktionell. "
                "Überschriften, Listen, Satznummern und Fußnoten können unterschiedlich ausgezeichnet sein. Die Werte dienen zur Sichtung. "
                "Die Spalte Signalwörter nennt abweichende Häufigkeiten. Bei Tabellen werden HTML-Zellen in Quellreihenfolge verglichen, ohne Prüfung der Zellverbindungen. "
                "PDF-Anlagen sind separat zu prüfen. Dokumentköpfe vor dem ersten Teil sind ausgenommen."])
    out.extend(["","### Einzelbefunde vom 30.12.2026","",
        "- EB-AVO-GOBAK Nr. 10.6.1 enthält in Schure nach dem Vorschlagsrecht direkt Nr. 10.6.2. Im Gesamtexport und in der Landeslesefassung 2025 stehen dort zusätzlich zwei Fristen zur Präsentationsprüfung.",
        "- BbS-VO Anlage 1 enthält in Schure nach dem Streichungsvermerk zu § 2 noch Absatztext. Der Gesamtexport endet bei § 1. Den nachstehenden Text nicht als Sollwert übernehmen.",
        "- NPersVG §§ 119 und 120 zeigen unterschiedliche Hinweise zum Abdruck. Die Abweichung beim Wort „nicht“ betrifft den redaktionellen Hinweis.",
        "- VO-GO Anlage 2 enthält in Schure eine doppelte Wortfolge mit „muss“. Vor der Bewertung die Zuordnung zur Tabelle prüfen."])
    for k,l,r in daten:
        out.extend(["",f"### {k}","","| Teil | Fünfergruppen % | HTML-Zellen | Signalwörter |","|---|---|---|---|"])
        for i in r:
            if i not in l:
                continue
            if 'anlage als pdf' in wortlaut(r[i]).lower():
                result = ("PDF separat prüfen","–","–")
            else:
                result = vergleich(l[i],r[i])
            out.append(f"| {i} | "+" | ".join(result)+" |")
    (BASIS/"vergleich.md").write_text("\n".join(out)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
