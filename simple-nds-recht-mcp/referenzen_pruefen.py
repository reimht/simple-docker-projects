"""Vergleicht lokale HTML-Rechtsstände mit getrennten, nur gelesenen Referenzen."""
import json
import os
from aktualisieren import konfigurieren
import re
import subprocess
from functools import lru_cache
from collections import Counter
from datetime import datetime
from hashlib import sha256
from pathlib import Path
from lxml import html
from ablage import name, schreiben

ROOT = Path(__file__).resolve().parent
SAM = ROOT/"data/lesefassungen"
OUT = ROOT/"data/pruefberichte"


def lesen(p):
    return json.loads(p.read_text(encoding="utf-8"))


def dom(p):
    return html.parse(str(p),html.HTMLParser(encoding="utf-8"))


def norm(s):
    return re.sub(r"[\s\xad\u200b\ufeff]+","",s)


def text(e):
    return " ".join(e.itertext())


def teile(p):
    return {e.get("id"):e for e in dom(p).xpath('//article[@id!="uebersicht"]')}


def inhalt(e):
    return " ".join(text(x) for x in e.xpath("./section"))


def waehlen(k,tag):
    basis = SAM/name(k)
    if not (basis/"staende.json").exists() or not tag:
        return None
    liste = [d for d in lesen(basis/"staende.json")["staende"] if d["von"]<=tag<=d["bis"]]
    if len(liste)!=1:
        return None
    return basis/(liste[0]["von"]+".html")


def zellen(e):
    return [(x.tag,x.get("colspan","1"),x.get("rowspan","1"),norm(text(x)))
            for x in e.xpath('./section//td|./section//th')]


def pdf(e,p):
    return [sha256((p.parent/h).read_bytes()).hexdigest() if not h.startswith('http') and (p.parent/h).is_file()
            else "extern oder fehlt" for h in e.xpath('./section//a[contains(@href,".pdf")]/@href')]


def anfang(a,b):
    i = next((i for i,(x,y) in enumerate(zip(a,b)) if x!=y),min(len(a),len(b)))
    return [s[max(0,i-26):i+46] for s in (a,b)]


def aktuell(d,p):
    ref = ROOT/"referenz-nds-recht/html"/d["datei"]
    a,b = teile(ref),teile(p)
    r = dict(stand=p.stem,teile=len(b),referenz=len(a),wegfall=[],nur_referenz=[],nur_server=[],text=[],tabellen=[],hochstellungen=[],pdf=[],pdf_geprueft=0)
    r["redaktion"] = []
    for i,e in a.items():
        if i not in b:
            r["wegfall" if norm(inhalt(e)).lower().strip("().")=="weggefallen" else "nur_referenz"].append(i)
            continue
        x,y = norm(inhalt(e)),norm(inhalt(b[i]))
        if x!=y:
            # Nur die vom MCP explizit entfernten redaktionellen Anmerkungen abziehen.
            for f in e.xpath('.//div[contains(@class,"fn_redaktionell")]'):
                if re.match(r"^(?:\(?[\d*]+\)?\s*)?Red\.\s*Anm\.",text(f).strip()):
                    for ziel in {re.sub(r"-[0-9]+$", "", x) for x in f.xpath(".//@id")}:
                        for link in e.xpath('.//a[@href=$ziel and contains(@class,"fn_redaktionell")]',ziel="#"+ziel):
                            link.drop_tree()
                    f.drop_tree()
            if norm(inhalt(e))==y:
                r["redaktion"].append(i)
            else:
                r["text"].append([i,*anfang(x,y)])
        if zellen(e)!=zellen(b[i]):
            r["tabellen"].append([i,len(zellen(e)),len(zellen(b[i]))])
        if [norm(text(z)) for z in e.xpath('./section//sup')] != [norm(text(z)) for z in b[i].xpath('./section//sup')]:
            r["hochstellungen"].append(i)
        soll,ist=pdf(e,ref),pdf(b[i],p)
        if soll!=ist or 'extern oder fehlt' in ist:
            r["pdf"].append(i)
        else:
            r["pdf_geprueft"]+=len(ist)
    r["nur_server"]=sorted(b.keys()-a.keys())
    return r


def folgen(s):
    s = re.sub(r"(?<=\w)-\s*\n\s*(?=[a-zäöü])","",s)
    w = re.findall(r"\d+|[^\W\d_]+|§|%",s.lower().replace("\xad",""))
    return Counter(zip(w,w[1:],w[2:],w[3:]))


@lru_cache(maxsize=128)
def pdftext(p):
    return subprocess.check_output(["pdftotext","-enc","UTF-8",str(p),"-"],stderr=subprocess.DEVNULL).decode()


def mit_pdf(p,baum):
    dateien = {h for h in baum.xpath('//article//a/@href') if h.endswith(".pdf") and not h.startswith(("https:", "http:"))}
    return " ".join(pdftext(p.parent/h) for h in sorted(dateien) if (p.parent/h).is_file())


def historisch(datei,k,tag,art):
    p = waehlen(k,tag)
    r = dict(quelle=str(datei.relative_to(ROOT)),tag=tag,zuordnung=art)
    if p is None or not datei.exists():
        return dict(r,status="kein Stand" if not p else "Quelle fehlt")
    if datei.suffix==".html":
        quelle = dom(datei)
        soll = " ".join(text(x) for x in quelle.xpath("//article"))+" "+mit_pdf(datei,quelle)
    else:
        soll = re.sub(r"<[^>\n]+>"," ",datei.read_text())
    server = dom(p)
    ist = " ".join(inhalt(e) for e in server.xpath("//article"))+" "+mit_pdf(p,server)
    a,b = folgen(soll),folgen(ist)
    anzahl = sum((a&b).values())
    if not a or not b:
        return dict(r,status="leer")
    return dict(r,status="verglichen",stand=p.stem,abdeckung=round(100*anzahl/sum(a.values()),1),
                rueckvergleich=round(100*anzahl/sum(b.values()),1))


def historie():
    git = lesen(ROOT/"referenz-git/katalog.json")
    tage = {(name(f["kuerzel"]),f["dokumentdatum"]):f["prueftag"] for f in git}
    for f in git:
        yield historisch(ROOT/"referenz-git"/f["datei"],f["kuerzel"],f["prueftag"],"Prüftag")
    for d in lesen(ROOT/"referenzen-extern/html/katalog.json")["dokumente"]:
        yield historisch(ROOT/"referenzen-extern/html"/d["datei"],d["kuerzel"],d["vergleichstag"],"Vergleichstag")
    land = lesen(ROOT/"referenzen-nds/html/katalog.json")
    for d in land["dokumente"]:
        k=d["kuerzel"]
        tag=d["stand_ab"] or tage.get((name(k),d["dokumentdatum"]))
        yield historisch(ROOT/"referenzen-nds/html"/d["datei"],k,tag,"Stand ab" if d["stand_ab"] else "Prüftag aus Git-Katalog")
    for f in land["pdfs"].values():
        if f["id"].startswith("nibis-"):
            yield historisch((ROOT/"referenzen-nds/html"/f["datei"]).with_suffix(".txt"),
                              f["vorschriften"][0],f["id"][-10:],"NiBiS-Datum als Stichprobe")


def main():
    global SAM
    konfigurieren()
    SAM = Path(os.environ["NI_RECHT_SAMMLUNG"]).resolve()
    aktiv = {name(v.split("|",1)[0].strip()) for k,v in os.environ.items() if re.fullmatch(r"VORSCHRIFT_\d+",k) and v}
    summary = {}
    offen = []
    for d in lesen(ROOT/"referenz-nds-recht/html/katalog.json")["dokumente"]:
        k=d["kuerzel"]
        tag=datetime.strptime(d["export"][:10],"%d.%m.%Y").date().isoformat()
        p=waehlen(k,tag)
        if p:
            summary[k]=dict(tag=tag,**aktuell(d,p))
        else:
            offen.append(k)
    fehlt = sorted(aktiv - {name(k) for k in summary})
    hist=list(historie())
    out=["# Vergleich der MCP-Lesefassungen","",
         "## Manuelle Exporte am jeweiligen Exporttag","",
         "Der Abgleich verwendet den Exporttag als Stichprobe. Er belegt keine einheitliche rechtliche Geltung. "
         "Teiltexte ohne Überschrift werden einschließlich Zahlen und Satzzeichen nach Entfernen von Leerraum und weichen Trennzeichen verglichen. "
         "Die Tabellenprüfung berücksichtigt Zellreihenfolge, Zelltyp und Spannweiten. PDFs werden nach SHA-256 verglichen. "
         "Redaktion zählt ausschließlich entfernte redaktionelle Anmerkungen. Die letzten vier Spalten zählen Teile mit Abweichungen. Wegfallvermerke sind gesondert ausgewiesen.","",
         "| Kürzel | Stand ab | Teile MCP / Ref. | Nur Wegfall | Nur Ref. | Nur MCP | Redaktion | Text | Tabellen | Hochstellungen | PDF |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for k,r in summary.items():
        out.append(f'| [{k}](../lesefassungen/{name(k)}/{r["stand"]}.html) | {r["stand"]} | {r["teile"]} / {r["referenz"]} | '+
                   " | ".join(str(len(r[key])) for key in ["wegfall","nur_referenz","nur_server","redaktion","text","tabellen","hochstellungen","pdf"])+" |")
    out+=["","Aktiviert ohne passenden Exportvergleich – "+(", ".join(fehlt) or "keine"),"","Ohne zugeordneten MCP-Stand – "+", ".join(offen),"","## Weitere Vergleichsstände","",
          "Abdeckung von Vierergruppen aus Wörtern, Zahlen und Zeichen § und % in beide Richtungen. "
          "Dies ist eine Suchhilfe für Abweichungen. Dokumentköpfe, Anhänge, Tabellen, OCR und Fußnoten beeinflussen die Werte. "
          "Lokale PDF-Anlagen der HTML-Dateien werden mit pdftotext einbezogen. Die Landesfassungen verwenden die vorhandenen Vergleichstexte, NiBiS die lokalen PDF-Textauszüge. "
          "Schure, Landesfassungen und Git können auf derselben Vorlage beruhen.","",
          "| Referenz | Tag | Zuordnung | Stand ab | Ref. in MCP % | MCP in Ref. % |","|---|---|---|---|---|---|"]
    for r in hist:
        out.append(f'| [{r["quelle"]}](../../{r["quelle"]}) | {r["tag"] or "offen"} | {r["zuordnung"]} | {r.get("stand",r["status"])} | {r.get("abdeckung","–")} | {r.get("rueckvergleich","–")} |')
    schreiben(OUT/"vergleich.md","\n".join(out)+"\n")
    schreiben(OUT/"vergleich.json",json.dumps(dict(export=summary,offen=offen,aktiv_ohne_vergleich=fehlt,historie=hist),indent=2,ensure_ascii=False))
    print(len(summary),"Exporte",Counter(d["status"] for d in hist))
    return any(any(r[key] for key in ("nur_referenz","nur_server","text","tabellen","hochstellungen","pdf"))
               for r in summary.values()) or not summary or bool(fehlt)


if __name__=="__main__":
    raise SystemExit(int(main()))
