"""Prüft die HTML-Ausgabe blockweise und packt ausschließlich den freigegebenen Bestand."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import re
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED
from lxml import html
import html_bauen as bau
import json
import struktur

ROOT, SITE = bau.ROOT,bau.ZIEL


def check(ok, grund):
    if not ok:
        raise ValueError(grund)


def kompakt(s):
    return re.sub(r"\s+", "", s)


def pruefe_text(quelle, element, ort, zahlen):
    roh = re.sub(r"(?m)^~~~(?:text)?$|^## ", "", quelle)
    erwartet = kompakt(re.sub(r"<[^>\n]+>", "", roh))
    check(erwartet==kompakt(element.text_content()), f"Wortlaut oder Reihenfolge: {ort}")
    for tag in ("sup","table","tr","td"):
        n = len(re.findall("<"+tag+r"\b",roh))
        check(n==len(element.xpath(".//"+tag)), f"Anzahl {tag}: {ort}")
        zahlen[tag]+=n
    if "<sup" in roh or "<td" in roh:
        alt = html.fragment_fromstring(roh,create_parent="div")
        def merkmale(e):
            return [(t.tag,t.get("colspan","1"),t.get("rowspan","1"),kompakt(t.text_content()))
                    for t in e.xpath(".//td | .//sup")]
        check(merkmale(alt)==merkmale(element), f"Tabellen- oder Satznummernabweichung: {ort}")


def pruefen():
    erwartet=bau.erstellen()
    pfade=set(erwartet)|{"recht.css"}
    vorhanden={p.relative_to(SITE).as_posix() for p in SITE.rglob("*") if p.is_file()}
    check(not any(p.is_symlink() for p in SITE.rglob("*")), "Symlink in der Ausgabe")
    check(vorhanden==pfade, f"Bestand prüfen: {vorhanden^pfade}")
    for pfad,inhalt in erwartet.items():
        check(inhalt.encode()==(SITE/pfad).read_bytes(), "HTML neu bauen: "+pfad)
    css=(SITE/"recht.css").read_text()
    check(not re.search(r"url\s*\(|@import",css,re.I),"Externe CSS-Ressource")
    quelle = {f["datei"][:-3]+".html":f for f in json.loads((ROOT/"katalog.json").read_text())}
    katalog=json.loads((SITE/"katalog.json").read_text())
    zahlen=Counter()
    for pfad in sorted(p for p in pfade if p.endswith(".html")):
        seite=html.fromstring((SITE/pfad).read_text())
        zahlen["Seiten"]+=1
        ids=seite.xpath('//@id')
        check(len(ids)==len(set(ids)),f"Doppelte ID in {pfad}")
        check(not seite.xpath('//script|//iframe|//form|//img|//object|//embed|//base|//*[@src]|//*[@style]'),pfad)
        for e in seite.iter():
            check(not any(a.lower().startswith("on") for a in e.attrib),pfad)
        for link in seite.xpath('//@href'):
            if link.startswith("#"):
                check(link[1:] in ids, f"Sprungziel fehlt {pfad} {link}")
            else:
                ziel=((SITE/pfad).parent/link).resolve().relative_to(SITE.resolve())
                check(ziel.as_posix() in pfade,f"Linkziel fehlt {pfad} {link}")
            zahlen["Links"]+=1
        if pfad=="index.html":
            check(set(quelle)<=set(seite.xpath('//@href')),"Dokument ohne Link")
            continue
        f=quelle[pfad]
        doc=next(d for d in katalog if d["datei"]==pfad)
        check(sha256((SITE/pfad).read_bytes()).hexdigest()==doc["sha256"],pfad)
        s=(ROOT/f["datei"]).read_text()
        zeilen=s.splitlines()
        fund=defaultdict(list)
        for key,i in struktur.gliederung(f["kuerzel"],s):
            fund[i-1].append(key)
        check(set(doc["teile"])=={k for keys in fund.values() for k in keys},pfad)
        artikel=seite.xpath("//article")[0]
        for notiz in artikel.xpath(".//aside"):
            notiz.drop_tree()
        pruefe_text("\n".join(zeilen[1:min(fund)]),artikel.xpath('./div[@id="vorspann"]')[0],pfad,zahlen)
        abschnitte=artikel.xpath("./section")
        check(len(abschnitte)==len(fund),pfad)
        for i,j,teil in zip(fund,list(fund)[1:]+[len(zeilen)],abschnitte):
            block="\n".join(zeilen[i:j])
            for key in fund[i]:
                meta=doc["teile"][key]
                check(meta["anker"] in ids and meta["block"]==teil.get("id"),f"Anker {pfad} {key}")
                check(sha256(block.encode()).hexdigest()==meta["quellblock_sha256"],pfad)
                zahlen["Schlüssel"]+=1
                zahlen[meta["art"]]+=1
            pruefe_text(block,teil,pfad+" "+fund[i][0],zahlen)
        zahlen["Blöcke"]+=len(fund)
    check(len(katalog)==41 and zahlen["Schlüssel"]==2074 and zahlen["Archivübernahme"]==11,
          "Auswahl geändert, Prüfumfang neu feststellen")
    return sorted(pfade),dict(zahlen)


def paket(pfade):
    ziel=ROOT/"lokal"/"referenz-git-html.zip"
    ziel.parent.mkdir(exist_ok=True)
    summen="".join(f"{sha256((SITE/p).read_bytes()).hexdigest()}  {p}\n" for p in pfade)
    with ZipFile(ziel.with_suffix(".tmp"),"w") as z:
        for p in pfade+["SHA256SUMS"]:
            info=ZipInfo(p,(2026,12,30,0,0,0))
            info.external_attr=0o100644<<16
            z.writestr(info,summen.encode() if p=="SHA256SUMS" else (SITE/p).read_bytes(),compress_type=ZIP_DEFLATED)
    ziel.with_suffix(".tmp").replace(ziel)
    with ZipFile(ziel) as z:
        check(z.testzip() is None and all(z.read(p)==(SITE/p).read_bytes() for p in pfade),"Paket prüfen")
    print(ziel.name,sha256(ziel.read_bytes()).hexdigest())


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paket",action="store_true")
    args=parser.parse_args()
    pfade,bericht=pruefen()
    print(bericht)
    if args.paket:
        paket(pfade)
