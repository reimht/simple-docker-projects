"""Prüft HTML-Links und Zuordnung der Einzel-IDs zu den Rechtsständen offline."""
import json
import re
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit
from lxml import html
from aktualisieren import konfigurieren
from ablage import schreiben
import os


def pruefen(archiv, sammlung):
    zahlen = Counter()
    fehler = []
    ids = {}
    links = []
    for pfad in sorted(sammlung.glob("*/staende.json")):
        k = pfad.parent.name
        daten = json.loads(pfad.read_text())
        zahlen["vorschriften"]+=1
        teile = {}
        for meta in (archiv/"recht").glob(f"*/{k}/*/teil.json"):
            d=json.loads(meta.read_text())
            for f in d["fassungen"]:
                teile[f["id"]]=(d["cite_id"],f,meta.parent)
        letzter = ""
        for stand in daten["staende"]:
            tag,bis = stand["von"],stand["bis"]
            p=pfad.parent/(tag+".html")
            zahlen["staende"]+=1
            if tag<=letzter or tag>bis:
                fehler.append(f"{p}: überlappender oder negativer Zeitraum")
            letzter=bis
            dom=html.parse(str(p),html.HTMLParser(encoding="utf-8"))
            if dom.xpath('//aside[@data-status="fehlt"]') or 'Ersatz aus archiviertem Klartext' in p.read_text():
                fehler.append(f"{p}: Lücke oder Ersatztext")
            liste=dom.xpath('//@id')
            ids[p.resolve()]=set(liste)
            if len(set(liste))!=len(liste):
                fehler.append(f"{p}: doppelte Anker")
            for a in dom.xpath('//a[@href]'):
                h=urlsplit(a.get("href"))
                if h.scheme:
                    if h.path.endswith(".pdf"):
                        fehler.append(f"{p}: PDF nicht lokal")
                    if "/browse/document/cite/" in h.path:
                        zahlen["portalverweise"]+=1
                    continue
                ziel=(p.parent/h.path).resolve() if h.path else p.resolve()
                links.append((p,ziel,h.fragment))
            artikel=dom.xpath("//article")
            if {e.get("data-cite-id"):e.get("id") for e in artikel}!=stand["anker"]:
                fehler.append(f"{p}: Anker und Katalog weichen ab")
            for e in [dom.xpath("//main")[0],*artikel]:
                uid=e.get("data-id") or e.get("data-uebersicht")
                if uid not in teile:
                    fehler.append(f"{p}: unbekannte Dokument-ID {uid}")
                    continue
                cid,f,ordner=teile[uid]
                if not (f["von"]<=tag<=bis<=(f["bis"] or "offen")):
                    fehler.append(f"{p}: falscher Zeitraum für {uid}")
                if not (archiv/"roh"/(uid+".html")).exists():
                    fehler.append(f"{p}: Original fehlt {uid}")
                if e.tag=="article":
                    zahlen["teile"]+=1
                    if cid!=e.get("data-cite-id") or not (ordner/(f["von"]+"_"+uid+".html")).is_file():
                        fehler.append(f"{p}: Teilzuordnung {uid}")
    for p,ziel,fragment in links:
        zahlen["lokale_links"]+=1
        if not ziel.is_file() or (fragment and fragment not in ids.get(ziel,set())):
            fehler.append(f"{p}: ungültiger Link {ziel}#{fragment}")
    return {"zahlen":dict(zahlen),"fehler":fehler}


if __name__=="__main__":
    konfigurieren()
    bericht=pruefen(Path(os.environ["DATEN"]),Path(os.environ["NI_RECHT_SAMMLUNG"]))
    schreiben(Path("data/pruefberichte/archiv.json"),json.dumps(bericht,ensure_ascii=False,indent=2))
    print(bericht["zahlen"],len(bericht["fehler"]),"Befunde")
    raise SystemExit(bool(bericht["fehler"]))
