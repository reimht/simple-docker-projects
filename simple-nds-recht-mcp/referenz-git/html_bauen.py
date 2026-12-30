"""Deterministische HTML-Ausgabe aus dem fixierten Prüfbestand, ohne Serverzugriff."""
from collections import defaultdict
from hashlib import sha256
from html import escape as h
import json
from pathlib import Path
import re
import struktur

ROOT = Path(__file__).resolve().parent
ZIEL = ROOT / "html"
TITEL = json.loads((ROOT/"kurztitel.json").read_text())
TAG = re.compile(r'</?(?:sup|span|table|tr|td|br|div|p|ol|ul|li|dt|dd|dl|font)(?: (?:rowspan|colspan)="[1-9][0-9]*")*/?>')
BLOCK = re.compile(r"^(?:\(\d+[a-z]?\)|\d+(?:\.\d+)*\.?|[a-z]{1,2}\)|[•–-])(?:\s|$)")
GRUPPE = re.compile(r"^(?:Erst|Zweit|Dritt|Viert|Fünft|Sechst|Siebent|Siebt|Acht|Neunt|Zehnt)er (?:Abschnitt|Teil)\b")


def anker(key):
    return re.sub("[^a-z0-9]+","-",key.lower().replace("§","paragraf")).strip("-")


def datum(tag):
    return ".".join(reversed(tag.split("-")))


def seite(titel, inhalt, tief=False):
    pfad = "../" if tief else ""
    return f'''<!doctype html>
<html lang="de"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="no-referrer">
<title>{h(titel)} · Niedersachsen</title>
<link rel="stylesheet" href="{pfad}recht.css"></head>
<body id="oben"><header><a href="{pfad}index.html">Niedersachsen · Rechtsarchiv</a>
<span class="meta">Historische Prüfsammlung</span></header>
<main>{inhalt}</main>
<footer><a href="#oben">Nach oben</a> · <a href="{pfad}index.html">Alle Vorschriften</a> ·
<a href="{pfad}katalog.json">JSON-Katalog</a><p>Arbeitsfassung für Textvergleiche. Für den maßgeblichen Wortlaut und die Geltung sind die amtlichen Verkündungen heranzuziehen.</p></footer>
</body></html>
'''


def sicher(s):
    # Positivliste. Auch bei Änderungen der Vorlagen keine Links oder aktiven Inhalte übernehmen.
    pos, out = 0, []
    for m in TAG.finditer(s):
        out.extend((h(s[pos:m.start()],quote=False),m[0].replace('font>', 'span>')))
        pos = m.end()
    return "".join(out)+h(s[pos:],quote=False)


def bloecke(zeilen, key, druck):
    buf, out, ids = [], [], set()
    def abschliessen():
        if not buf:
            return
        wert = "\n".join(buf)
        buf.clear()
        if druck and re.search(r"\S[ \t]{3,}\S",wert):
            out.append('<pre tabindex="0">'+sicher(wert)+'</pre>')
            return
        attr = ""
        if m := re.match(r"\s*\((\d+\s?[a-z]?)\)",wert):
            ziel = key+"-absatz-"+m[1].replace(" ","")
            if ziel not in ids:
                ids.add(ziel)
                attr = f' id="{ziel}"'
        out.append(f'<p{attr}>'+sicher(wert).replace("-\n","-<br>\n")+'</p>')
    for line in zeilen:
        s = line.strip()
        if not s or s in ("~~~","~~~text"):
            abschliessen()
        elif '<table' in line:
            abschliessen()
            out.append('<div class="breit" tabindex="0">'+sicher(line)+'</div>')
        elif s.startswith("## ") or GRUPPE.match(s):
            abschliessen()
            out.append("<h3>"+sicher(s.removeprefix("## "))+"</h3>")
        elif re.search(r"<(?:ol|ul|dl|div|p)>",s):
            abschliessen()
            out.append(sicher(line))
        else:
            if druck and buf and (BLOCK.match(s) or bool(re.search(r"\S {3,}\S",line))!=bool(re.search(r"\S {3,}\S",buf[-1]))):
                if not (re.search(r"\S {3,}\S",line) and re.search(r"\S {3,}\S",buf[-1])):
                    abschliessen()
            buf.append(line)
    abschliessen()
    return "\n".join(out)


def quelle(f):
    q = next(q for q in f["quellen"] if q["pfad"]==f["basis"])
    if q["portalexport"]:
        return "Landes-PDF aus demselben Portal"
    return "Landeslesefassung" if q.get("pdf_ids") else "Historische HTML-Sammlung"


def rolle(f, art):
    if art=="Archivübernahme":
        return "Archivübernahme"
    if art=="Historischer Anhang":
        return "Anhang"
    if "Portal" in quelle(f):
        return "Portalvergleich"
    if f.get("korrektur") or f.get("strukturhinweis") or f.get("absatzhinweis") or f.get("listenpositionen"):
        return "Bearbeiteter Stand"
    return "Vergleichstext"


def bauen(f, staende):
    roh = (ROOT/f["datei"]).read_bytes()
    if sha256(roh).hexdigest()!=f["sha256"]:
        raise ValueError(f"Basisdatei geändert: {f['datei']}")
    s = roh.decode()
    k, tag = f["kuerzel"], f["dokumentdatum"]
    fund = struktur.gliederung(k,s)
    if any(struktur.differenz(struktur.soll(k,int(tag[:4])),fund)):
        raise ValueError("Gliederung überprüfen: "+f["datei"])
    gruppen = defaultdict(list)
    for teil,n in fund:
        gruppen[n-1].append(teil)
    linien = s.splitlines()
    start = sorted(gruppen)
    details = []
    toc, teilindex = [], {}
    teile = ['<div id="vorspann">'+bloecke(linien[1:start[0]],"vorspann","~~~text" in s)+'</div>']
    for i,ende in zip(start,start[1:]+[len(linien)]):
        keys = gruppen[i]
        key = anker(keys[0])
        titel = linien[i].strip().removeprefix("## ")
        quelle_teil = "Basis"
        if keys[0].startswith("Anhang "):
            quelle_teil = "Historischer Anhang"
        if any(n in {"§ "+v for v in f.get("archivteile",[])} for n in keys):
            quelle_teil = "Archivübernahme"
        name = " / ".join(keys)
        klein = ' class="unter"' if '/' in keys[0] else ''
        kurztext = ""
        if keys[0].startswith("§ ") and not klein:
            kandidat = next((line.strip() for line in linien[i+1:ende] if line.strip() not in ("","~~~","~~~text")), "")
            if re.fullmatch(r"[A-ZÄÖÜ][^<>]{2,72}",kandidat) and not kandidat.endswith(("-",".",",",":")):
                kurztext = "<small>"+h(kandidat)+"</small>"
        toc.append(f'<li{klein}><a href="#{key}">{h(name)}{kurztext}</a></li>')
        aliase = "".join(f'<span id="{anker(n)}"></span>' for n in keys[1:])
        for n in keys:
            teilindex[n] = dict(anker=anker(n),block=key,art=quelle_teil,pruefrolle=rolle(f,quelle_teil),zeile=i+1,
                                quellblock_sha256=sha256("\n".join(linien[i:ende]).encode()).hexdigest())
        if quelle_teil=="Archivübernahme":
            hinweis = "<aside>Text aus dem lokalen Archiv. Von unabhängigen Soll-Ist-Prüfungen ausschließen.</aside>"
        elif quelle_teil=="Historischer Anhang":
            hinweis = "<aside>Historisches Material im Anhang. Beim Vergleich des geltenden Haupttexts auslassen.</aside>"
        else:
            hinweis = ""
        body = bloecke(linien[i+1:ende],key,"~~~text" in s)
        level = "h3" if klein else "h2"
        teile.append(f'<section id="{key}" data-teil="{h(keys[0])}" data-art="{quelle_teil}" data-pruefrolle="{rolle(f,quelle_teil)}">{aliase}{hinweis}'
                     f'<{level}><a href="#{key}">{sicher(titel)}</a></{level}>\n{body}</section>')
    for q in f["quellen"]:
        art = "Landes-PDF " + ", ".join(q["pdf_ids"]) if q.get("pdf_ids") else "Historische HTML-Sammlung"
        verwendung = "Grundlage" if q["pfad"]==f["basis"] else "Weitere Quelle"
        details.append(f'<li>{verwendung} · {h(art)}. {h(q.get("hinweis",""))}</li>')
    if "~~~text" in s:
        details.append("<li>Drucklayout aus PDF. Die Zuordnung von hochgestellten Ziffern, Zeilenumbrüchen und Tabellenspalten ist am Original zu prüfen.</li>")
    for merkmal in ("korrektur","strukturhinweis","absatzhinweis"):
        if f.get(merkmal):
            details.append("<li>"+h(f[merkmal])+"</li>")
    if f.get("listenpositionen"):
        details.append(f'<li>{f["listenpositionen"]} rekonstruierte Listenpositionen.</li>')
    warn = []
    if f["datei"]=="SchFRdErl/2023-01-01.md":
        warn.append("Scan mit Texterkennung. Zahlen und Verweise vor einer Verwendung am Original kontrollieren.")
    if f.get("archivteile"):
        warn.append(f"{len(f['archivteile'])} übernommene Archivteile sind im Text gesondert markiert.")
    if "Portal" in quelle(f):
        warn.append("Gleiche Portalherkunft wie beim Download. Nur für technische Gegenproben.")
    if k=="NSchG" and tag=="2026-06-23":
        warn.append("Auf den 01.08.2026 abgegrenzt. Änderungen zum 01.01.2027 sind im Haupttext nicht vorgezogen.")
    if k=="EB-AVO-GOBAK" and tag=="2025-02-23":
        warn.append("Für Nr. 10.6.1 ist der Text der Landeslesefassung mit beiden Fristen maßgeblich für diese Prüfung.")
    nav = " ".join(link(x,False,x==f) for x in staende)
    info = "".join(f"<aside>{h(w)}</aside>" for w in warn)
    titel = f"{k} · {datum(tag)}"
    body = f'''<p class="badge">Dokumentdatum {datum(tag)}</p><h1>{h(k)}</h1><p>{h(TITEL[k])}</p>
<p>Prüftag <strong>{datum(f["prueftag"])}</strong> · {h(f["grund"])} · {quelle(f)}</p>
<nav aria-label="Dokumentstände">{nav}</nav>{info}
<details><summary>Herkunft und Bearbeitung</summary><ul>{"".join(details)}</ul>
<p>Der Prüftag ist eine Zuordnung für den Vergleich. Übergangsregelungen können für einzelne Teile abweichen.</p></details>
<div class="layout"><details open><summary>Inhalt · {len(teilindex)} Schlüssel</summary>
<ol class="toc"><li><a href="#vorspann">Dokumentanfang</a></li>{"".join(toc)}</ol></details>
<article data-kuerzel="{h(k)}" data-prueftag="{f["prueftag"]}" data-datum="{tag}">'''+"\n".join(teile)+"</article></div>"
    seiteninhalt = seite(titel,body,True)
    eintrag = {key:f[key] for key in ("kuerzel","dokumentdatum","prueftag","grund")}
    eintrag["bearbeitung"] = {m:f[m] for m in ("korrektur","strukturhinweis","absatzhinweis","listenpositionen","beleg") if m in f}
    eintrag.update(kurztitel=TITEL[k],datei=f["datei"][:-3]+".html",quelle=quelle(f),basis_sha256=f["sha256"],
                  sha256=sha256(seiteninhalt.encode()).hexdigest(),teile=teilindex,
                  nachweise=[{"format":"Land" if q.get("pdf_ids") else "HTML","pdf_ids":q.get("pdf_ids",[]),
                              "sha256":q["sha256"],"basis":q["pfad"]==f["basis"]} for q in f["quellen"]])
    return seiteninhalt,eintrag


def link(f,ordner,aktiv=False):
    pfad = Path(f["datei"]).with_suffix(".html")
    attr = ' aria-current="page"' if aktiv else ''
    return f'<a href="{pfad.as_posix() if ordner else pfad.name}"{attr}>{datum(f["dokumentdatum"])}</a>'


def erstellen():
    gruppen = defaultdict(list)
    for f in json.loads((ROOT/"katalog.json").read_text()):
        gruppen[f["kuerzel"]].append(f)
    files, karten, katalog = {}, [], []
    for k in sorted(gruppen,key=str.casefold):
        staende = sorted(gruppen[k],key=lambda f:f["dokumentdatum"],reverse=True)
        nav = " ".join(link(f,True) for f in staende)
        karten.append(f'<section><h2>{h(k)}</h2><p>{h(TITEL[k])}</p><nav aria-label="{h(k)}">{nav}</nav></section>')
        for f in staende:
            doc,eintrag = bauen(f,staende)
            files[eintrag["datei"]] = doc
            katalog.append(eintrag)
    index = f'''<p class="badge">Referenzbestand · Niedersachsen</p>
<h1>Schulrecht im Zeitvergleich</h1>
<p>{len(gruppen)} Vorschriften in {len(katalog)} Dokumentständen. Die Datumslinks bezeichnen das Dokumentdatum.
Der für den Vergleich gewählte Prüftag steht jeweils beim Text.</p>
<details><summary>Was lässt sich hier prüfen?</summary>
<p>Die Sammlung dient zum Vergleich von Gliederung, Wortlaut, Anlagen und Tabellen. Sie enthält eine Auswahl historischer Fassungen. Die neueste hier enthaltene Fassung muss heute nicht mehr gelten.</p>
<p>Bei PDF-Vorlagen bleiben Tabellen und Formulare ohne bestätigte Zellgrenzen im Drucklayout. Breite Bereiche lassen sich seitlich verschieben. Nicht alle Texte sind voneinander unabhängig. Herkunft und bekannte Eingriffe stehen bei der jeweiligen Fassung.</p></details>
<div class="uebersicht">'''+"\n".join(karten)+"</div>"
    files[".nojekyll"] = ""
    files["README.md"] = (ROOT/"AUSGABE.md").read_text(encoding="utf-8")
    files["index.html"] = seite("Schulrecht im Zeitvergleich",index)
    files["katalog.json"] = json.dumps(katalog,ensure_ascii=False,indent=2)+"\n"
    return files


if __name__=="__main__":
    for pfad,inhalt in erstellen().items():
        ziel = ZIEL/pfad
        ziel.parent.mkdir(parents=True,exist_ok=True)
        ziel.write_bytes(inhalt.encode())
