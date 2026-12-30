"""Statische HTML-Lesefassungen aus den geprüften Teilen eines Rechtsstands."""
import hashlib
import json
import re
from html import escape as esc

MARKER = "<!-- ni-recht-mcp -->"
CSS = """body{max-width:76ch;margin:auto;padding:1rem;font:1.08rem/1.55 system-ui;color:#17283b}
a{color:#005790}nav,small,aside{font-size:.92rem}article{border-top:1px solid #abc;margin:1.5rem 0}
h1,h2{font-family:Georgia,serif;line-height:1.25}h1{font-size:1.65rem}h2{font-size:1.35rem}
section{overflow:auto}table{border-collapse:collapse;font-size:.92rem}td,th{border:1px solid #abc;padding:.3rem}
aside{background:#fff2cf;padding:.4rem}sup{font-size:.72em}:target{background:#eff7ff}
@media print{nav{display:none}section{overflow:visible}}"""
CITE = re.compile(r'<a href="[^"]*/browse/document/cite/([0-9a-f-]+)" title="Das Portal, heutige Fassung">')
PDF = re.compile(r'href="(https://[^"]+?\.pdf)"', re.I)


def seite(titel, inhalt):
    return (MARKER+'<!doctype html><html lang="de"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>{esc(titel)}</title><style>{CSS}</style></head><body>'
            + "\n".join(inhalt) + '</body></html>')


def anker(nummer):
    nr = nummer.lower().strip()
    nr = re.sub(r"^§\s*", "paragraf-", nr)
    nr = re.sub(r"^(abschnitt|anlage|nr\.?|art\.?)\s*", r"\1-", nr)
    return re.sub(r"[^a-z0-9-]", "", nr).rstrip("-")


def pdfname(url):
    return hashlib.sha256(url.encode()).hexdigest()+".pdf"


def dokument(kurz, tag, bis, uid, teile, warnungen, basis, nav="", sammlung=None, ziele=None):
    titel = f"{kurz} · {tag}"
    kopf = [nav, f'<main data-von="{tag}" data-bis="{bis}" data-uebersicht="{esc(uid)}">',
            f'<h1>{esc(titel)}</h1>', f'<p>Bis {esc(bis)} · <a href="{esc(basis)}/browse/document/{esc(uid)}">Originalübersicht</a></p>']
    kopf.extend(f'<aside>{esc(w)}</aside>' for w in warnungen)
    links, inhalt, lokal = [], [], {}
    for t in teile:
        if t.get("cite_id") and t["status"]=="text":
            lokal[t["cite_id"]] = "#"+anker(t["teil"])
    def verweis(m):
        cid = m[1]
        ziel = lokal.get(cid) or (ziele or {}).get(cid)
        return f'<a data-cite="{cid}" href="{esc(ziel)}">' if ziel else m[0]
    def pdf(m):
        datei = pdfname(m[1])
        if sammlung and (sammlung/"anlagen"/datei).is_file():
            return f'href="../anlagen/{datei}"'
        return m[0]
    for t in teile:
        nr = t["teil"]
        if t["status"] != "text":
            grund = "FEHLT: " + t["fehler"] if t["status"]=="fehlt" else "Gilt nicht: "+t["hinweis"]
            quelle = f' · <a href="{esc(t["original"])}">Originalseite</a>' if t.get("original") else ""
            inhalt.append(f'<aside data-status="{esc(t["status"])}">{esc(nr)} · {esc(grund)}{quelle}</aside>')
            continue
        key = anker(nr)
        links.append(f'<a href="#{key}">{esc(nr)}</a>')
        inhalt.extend([f'<article id="{key}" data-teil="{esc(nr)}" data-cite-id="{esc(t.get("cite_id",""))}" data-id="{esc(t["id"])}">',
                       f'<h2>{esc(t["ueberschrift"])}</h2>',
                       f'<small>{esc(t["gueltig"])} · <a href="{esc(t["original"])}">Original</a></small>'])
        inhalt.extend(f'<aside>{esc(w)}</aside>' for w in t["warnungen"])
        body = t.get("html")
        if not body:
            inhalt.append('<aside>HTML fehlt, Ersatz aus archiviertem Klartext</aside>')
            body = '<pre>'+esc(t["text"])+'</pre>'
        body = PDF.sub(pdf, CITE.sub(verweis, body))
        n = 0
        def absatz(m):
            nonlocal n
            n += 1
            return f'<p id="{key}-p{n}">'
        body = re.sub("<p>",absatz,body)
        if key.startswith("paragraf-"):
            gesehen = set()
            def absatzanker(m):
                nr = m[2].replace(" ","")
                if nr in gesehen:
                    return m[0]
                gesehen.add(nr)
                return f'<span id="{key}-absatz-{nr}"></span>'+m[0]
            body = re.sub(r'(<p id="[^"]+">)\s*\((\d+ ?[a-z]?)\)',absatzanker,body)
        inhalt.append('<section>'+body+'</section></article>')
    kopf.append('<nav>'+' · '.join(links)+'</nav>')
    return seite(titel,kopf+inhalt+['</main>'])


def verzeichnis(sammlung, schreiben):
    links = []
    for pfad in sorted(sammlung.glob("*/staende.json")):
        daten = json.loads(pfad.read_text())
        links.append(f'<li><a href="{esc(pfad.parent.name)}/index.html">{esc(daten["kurz"])}</a> – {esc(daten["titel"])}</li>')
    schreiben(sammlung/"index.html",seite("Niedersächsisches Recht",["<h1>Niedersächsisches Recht</h1><ul>",*links,"</ul>"]))


def querziele(sammlung, eigener_ordner):
    """Nur ab dem Standdatum belegte Verweise. Kein Rückgriff auf eine heutige Fassung."""
    for p in sammlung.glob("*/staende.json"):
        if p.parent == eigener_ordner:
            continue
        for stand in json.loads(p.read_text())["staende"]:
            for cid, key in stand["anker"].items():
                yield cid,stand["von"],stand["bis"],f'../{p.parent.name}/{stand["von"]}.html#{key}'
