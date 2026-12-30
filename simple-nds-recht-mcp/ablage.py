"""Lokale Rechtsablage. Nur geprüfte Fassungen erhalten eine Textdatei."""
import csv
import html
import io
import json
import os
import re
import tempfile
import lesehtml
from datetime import date, timedelta
from pathlib import Path

AB = {}  # Ordnername der Vorschrift -> frühester Stichtag (JJJJ-MM-TT), wird vom Server gesetzt
BASIS = os.environ.get("NI_RECHT_BASIS_URL", "").strip().rstrip("/")
ORDINAL = "erster zweiter dritter vierter fünfter sechster siebter achter neunter zehnter".split()


def schreiben(pfad, text):
    pfad.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=pfad.parent, encoding="utf-8", delete=False) as tmp:
        tmp.write(text)
    Path(tmp.name).replace(pfad)


def name(kurz):
    return re.sub(r"[^a-zA-Z0-9-]+", "-", kurz).strip("-")


def erfasst(kurz, bis):
    """Galt eine Fassung mit diesem Ende am Ab-Datum oder danach noch? Der Beginn spielt keine Rolle."""
    return not bis or str(bis) >= AB.get(name(kurz), "")


def teilname(nummer):
    if nummer == "Übersicht":
        return "uebersicht", nummer
    nr = nummer.strip().lower()
    if nr == "siebenter abschnitt":
        nr = "siebter abschnitt"
    if (m := re.fullmatch(r"(\w+) abschnitt", nr)) and m[1] in ORDINAL:
        nr = f"abschnitt {ORDINAL.index(m[1]) + 1}"
    m = re.fullmatch(r"(§|abschnitt|anlage|art\.?|nr\.?)?\s*(\d+)\s*([a-z]?)", nr)
    if not m:
        return name(nummer), nummer
    art, zahl, zusatz = m.groups()
    typ = {"abschnitt": "abs", "anlage": "anl", "art": "art", "nr": "nr"}.get((art or "").rstrip("."), "p")
    titel = {"abs": "Abschnitt", "anl": "Anlage", "art": "Art.", "nr": "Nr.", "p": "§"}[typ]
    return typ + zahl.zfill(3 if typ == "p" else 2) + zusatz, f"{titel} {zahl}{zusatz}"


def reihenfolge(nummer):
    """Sortierschlüssel: Paragrafen, Abschnitte, Nummern, Artikel, Anlagen, Rest."""
    ordner = teilname(nummer)[0].lower()
    if m := re.match(r"(p|abs|nr|art|anl)\d", ordner):
        return ["p", "abs", "nr", "art", "anl"].index(m[1]), ordner
    return (4 if ordner.startswith("anl") else 5), ordner


def ohne_fassung(zeiten, tag):
    """Warum gibt es am Stichtag keine Fassung? zeiten: [(von, bis)], sortiert. Ergebnis: (echte Lücke?, Grund)."""
    zeige = lambda d: f"{d:%d.%m.%Y}"
    if tag < zeiten[0][0]:
        return False, f"Am {zeige(tag)} keine Fassung im Portal. Früheste Fassung ab {zeige(zeiten[0][0])}."
    if zeiten[-1][1] and tag > zeiten[-1][1]:
        return False, f"Am {zeige(tag)} keine Fassung im Portal. Letzte Fassung bis {zeige(zeiten[-1][1])}."
    return True, f"Lücke im Versionsverlauf des Portals am {zeige(tag)}"


def mit_fehlenden(teile, bereiche, ersatz):
    """Ergänzt Paragrafen, die es geben muss, zu denen aber gar kein Teil gefunden wurde.

    Nennt die Übersicht Bereiche ("1 bis 31"), muss es jede Nummer darin geben. Nennt sie gar keine Teile,
    muss wenigstens die Reihe bis zur höchsten geltenden Nummer lückenlos sein."""
    def zahl(t, art, zusatz=""):  # § 2a ersetzt § 2 nicht, zählt aber für die höchste Nummer
        m = re.fullmatch(art + r"0*(\d+)" + zusatz, teilname(t["nummer"])[0])
        return int(m[1]) if m else None
    neu = []
    if bereiche:
        da = {zahl(t, "p") for t in teile}
        for b in bereiche:
            neu += [{"nummer": str(n), "titel": b["titel"], "fehler": f"Die Übersicht nennt „{b['nummer']}“, aber kein Teil mit dieser Nummer gefunden"}
                    for n in b["zahlen"] if n not in da]
    elif ersatz:
        for art, name_ in (("p", "{}"), ("abs", "Abschnitt {}")):
            da = {zahl(t, art) for t in teile}
            hoechste = max((zahl(t, art, "[a-z]?") or 0 for t in teile if t["status"] != "gilt_nicht"), default=0)
            neu += [{"nummer": name_.format(n), "titel": "", "fehler": "Nummer fehlt in der Reihe, kein Teil gefunden"}
                    for n in range(1, hoechste) if n not in da]
    if not neu:
        return teile
    return sorted(teile + [n | {"status": "fehlt", "warnungen": []} for n in neu], key=lambda t: reihenfolge(t["nummer"]))


def _json(pfad, obj):
    text = json.dumps(obj, ensure_ascii=False, indent=2) + "\n"
    if not pfad.exists() or pfad.read_text() != text:
        schreiben(pfad, text)


def speichern(daten, kurz, titel, seite, fassung, nummer):
    wurzel = daten
    ordner, teil = teilname(nummer)
    if not ordner or not seite.nummer or not seite.cite:
        raise ValueError(f"{kurz} {teil}: Nummer oder cite-ID fehlt")
    if not seite.text:
        if seite.id == fassung.id and seite.roh:
            original = wurzel / "roh" / f"{fassung.id}.html"
            if not original.exists():
                schreiben(original,seite.roh)
        raise ValueError(f"{kurz} {nummer}: Kein Wortlaut auf der Quellseite {fassung.id}")
    basis = wurzel / "recht" / seite.nummer[:5] / name(kurz)
    _json(basis / "vorschrift.json", {"abkuerzung": kurz, "titel": titel, "gliederungsnummer": seite.nummer,
                                     "suchen_nach": titel if kurz == "BB-GVO" else kurz})
    pfad = basis / ordner
    meta = pfad / "teil.json"
    if not meta.exists():  # Derselbe Teil kann schon unter anderem Namen liegen ("Anlage" und "Anlage 1"): cite-ID entscheidet
        for m in basis.glob("*/teil.json"):
            if (d := json.loads(m.read_text()))["cite_id"] == seite.cite:
                pfad, meta, teil = m.parent, m, d["teil"]
                break
    alt = json.loads(meta.read_text()) if meta.exists() else {}
    if alt and alt["cite_id"] != seite.cite:
        raise ValueError(f"Abweichende cite-ID für {kurz} {teil}")
    liste = {f["id"]: f for f in alt.get("fassungen", [])}
    for f in seite.fassungen:
        hinweis = seite.widerspruch if f.id == fassung.id else ""
        hinweis = hinweis or liste.get(f.id, {}).get("hinweis")
        liste[f.id] = {"id": f.id, "von": str(f.von), "bis": str(f.bis) if f.bis else None} | ({"hinweis": hinweis} if hinweis else {})
    versionen = sorted(liste.values(), key=lambda f: f["von"])
    for a, b in zip(versionen, versionen[1:]):
        if not a["bis"] or a["bis"] >= b["von"]:
            raise ValueError(f"Überlappende Fassungen für {kurz} {teil}")
    datei = pfad / f"{fassung.von}_{fassung.id}.md"
    original = f"{BASIS}/browse/document/{fassung.id}"
    text = (f"---\nvorschrift: {kurz}\nteil: {teil}\nid: {fassung.id}\ncite_id: {seite.cite}\n"
            f"von: {fassung.von}\noriginal: {original}\n---\n\n{seite.text}\n")
    if datei.exists() and datei.read_text() != text:
        raise ValueError(f"Abweichender Text zur unveränderten ID {fassung.id}")
    if not datei.exists():
        schreiben(datei, text)
        schreiben(wurzel / "roh" / f"{fassung.id}.html", seite.roh)
    if seite.html and ordner != "uebersicht":
        _aktualisieren(datei.with_suffix(".html"), seite.html.rstrip())
    _json(meta, {"teil": teil, "cite_id": seite.cite, "fassungen": versionen})
    return datei


def hat_text(daten, kurz, fassung):
    return any((daten / "recht").glob(f"*/{name(kurz)}/*/{fassung.von}_{fassung.id}.md"))


def verzeichnis(daten, kurz):
    return next((daten / "recht").glob(f"*/{name(kurz)}"))


def ordnung(daten, kurz, fassung, teile, warnungen, bereiche=()):
    pfad = verzeichnis(daten, kurz) / "uebersicht" / f"{fassung.id}.json"
    _json(pfad, {"teile": teile, "bereiche": list(bereiche), "warnungen": warnungen})


def _ueberschrift(daten, id_):
    """Überschrift aus der Originalseite dieser Fassung. Die Übersicht eines anderen Stands kann eine andere nennen."""
    roh = daten / "roh" / f"{id_}.html"
    m = re.search(r"<article\b.*?<h1\b[^>]*>(.*?)</h1>", roh.read_text(), re.S) if roh.exists() else None
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", m[1])).replace("\u00ad", "")).strip() if m else ""


def _vor_ab_weglegen(daten, kurz, ab):
    """Lesefassungen vor dem Ab-Datum werden nicht mehr gepflegt. Sie wandern aus stichtag/ heraus, gelöscht wird nichts."""
    for datei in (daten / "stichtag").glob(f"*/{name(kurz)}.*"):
        if datei.suffix not in (".md", ".html"):
            continue
        if datei.parent.name < ab:
            ziel = daten / "_vor-ab-datum" / datei.parent.name / datei.name
            ziel.parent.mkdir(parents=True, exist_ok=True)
            datei.replace(ziel)
            if not any(datei.parent.iterdir()):
                datei.parent.rmdir()


def html_teil(t):
    nr = teilname(t["nummer"])[1]
    if nr.startswith("§ ") and re.match(r"Abschnitt\s+\d", t.get("ueberschrift",""),re.I):
        nr = "Abschnitt " + nr[2:]
    return nr


def zeitraeume(daten, kurz, *, stichtage=True, einzeltag=None):
    """Erzeugt eine Lesefassung an jedem belegten Wechsel des Rechtsstands."""
    basis = verzeichnis(daten, kurz)
    alle = {p.parent.name: json.loads(p.read_text()) for p in basis.glob("*/teil.json")}
    uebersichten = alle.pop("uebersicht")
    ordner_zu = {}  # cite-ID und Dokument-IDs -> Ordner. Der Name taugt nicht als Schlüssel ("Anlage" und "Anlage 1").
    for key, meta in alle.items():
        ordner_zu |= {meta["cite_id"]: key} | {f["id"]: key for f in meta["fassungen"]}

    def am(meta, tag):
        return next((f for f in meta["fassungen"] if f["von"] <= tag and (not f["bis"] or tag <= f["bis"])), None)

    def eintrag(t, key, tag, eigene_ueberschrift):
        e = {"nummer": t["nummer"], "titel": t.get("titel", ""), "status": "fehlt", "fehler": "", "warnungen": []}
        meta = alle.get(key)
        if not meta:
            return e | {"fehler": "Teil noch nicht im Archiv" if t["pfad"] else "In der Inhaltsübersicht ohne Link"}
        f = am(meta, tag)
        if not f:
            zeiten = [(date.fromisoformat(x["von"]), date.fromisoformat(x["bis"]) if x["bis"] else None) for x in meta["fassungen"]]
            luecke, grund = ohne_fassung(zeiten, date.fromisoformat(tag))
            if luecke:
                return e | {"fehler": grund}
            return e | {"status": "gilt_nicht", "hinweis": grund + ("" if t.get("ersatz") else " Die Übersicht nennt den Teil bereits oder noch.")}
        datei = basis / key / f"{f['von']}_{f['id']}.md"
        if not datei.exists():
            roh = daten / "roh" / (f["id"]+".html")
            grund = "Quellseite ohne geprüften Wortlaut" if roh.is_file() else "Text noch nicht geladen"
            return e | {"fehler": grund+" · "+f["id"], "id":f["id"], "cite_id":meta["cite_id"],
                        "ueberschrift":_ueberschrift(daten,f["id"]), "original":f"{BASIS}/browse/document/{f['id']}"}
        kopf = f"{teilname(t['nummer'])[1]} {kurz}"
        originaltitel = _ueberschrift(daten, f["id"])
        if eigene_ueberschrift or originaltitel.startswith("Abschnitt "):
            kopf = originaltitel or kopf
        elif t.get("titel"):
            kopf += f" – {t['titel']}"
        fragment = datei.with_suffix(".html")
        return e | {"status": "text", "ueberschrift": kopf, "id": f["id"], "cite_id": meta["cite_id"],
                    "html": fragment.read_text().strip() if fragment.is_file() else "", "gueltig": f"{f['von']} bis {f['bis'] or 'offen'}",
                    "text": datei.read_text().split("\n---\n\n", 1)[1].rstrip(),
                    "warnungen": [h for h in (t.get("hinweis"), f.get("hinweis")) if h],
                    "original": f"{BASIS}/browse/document/{f['id']}"}

    ab = AB.get(name(kurz), "")
    if stichtage and einzeltag is None:
        _vor_ab_weglegen(daten, kurz, ab)
    tage = {ab} if ab else set()
    for meta in [uebersichten, *alle.values()]:
        for f in meta["fassungen"]:
            tage.add(f["von"])
            if f["bis"] and f["bis"] < "9999-12-31":
                tage.add(str(date.fromisoformat(f["bis"]) + timedelta(days=1)))
    tage = sorted(t for t in tage if t >= ab)
    staende = []
    for i, tag in enumerate(tage):
        ueb = am(uebersichten, tag)
        plan = basis / "uebersicht" / f"{ueb['id']}.json" if ueb else None
        if plan and plan.exists():
            bis = str(date.fromisoformat(tage[i+1]) - timedelta(days=1)) if i+1 < len(tage) else "offen"
            staende.append((tag, bis, ueb["id"], plan))
    if einzeltag is not None:
        treffer = [s for s in staende if s[0] <= einzeltag <= s[1]]
        if len(treffer) != 1:
            raise ValueError(f"Kein eindeutiger Archivstand für {kurz} am {einzeltag}")
        staende = [(einzeltag, einzeltag, *treffer[0][2:])]
    sammlung = Path(os.environ.get("NI_RECHT_SAMMLUNG") or daten / "lesefassungen")
    ziel = sammlung / name(kurz)
    titel = json.loads((basis / "vorschrift.json").read_text())["titel"]
    liste = [f"# {kurz} – {titel}", "", "[Alle Vorschriften](../index.md)", "",
             "Rechtsstände mit lokal vorliegender Übersicht, neueste zuerst.", "",
             "| Stand ab | Bis | Teile mit Text | Fehlend | Hinweise |", "|---|---|---:|---:|---:|"]
    zeilen = []
    katalog = []
    quer = list(lesehtml.querziele(sammlung,ziel)) if einzeltag is None and klasse(vorschriftsklassen(os.environ),kurz)=="Schwerpunktverordnung" else []
    for i, (tag, bis, uid, plan) in enumerate(staende):
        plan = json.loads(plan.read_text())
        bereiche, warnungen = plan.get("bereiche", []), list(plan["warnungen"])
        ersatz = bool(bereiche) or any(t.get("ersatz") for t in plan["teile"])
        teile, benutzt = [], set()
        for t in plan["teile"]:
            key = ordner_zu.get(t["pfad"].removeprefix("cite/")) if t["pfad"] else teilname(t["nummer"])[0]
            if key not in benutzt or key is None:
                teile.append(eintrag(t, key, tag, ersatz))
                benutzt.add(key)
        # Was das Archiv am Stichtag sonst noch als geltend kennt
        for key, meta in alle.items():
            f = am(meta, tag) if key not in benutzt else None
            if not f:
                continue
            if ersatz:
                teile.append(eintrag({"nummer": meta["teil"], "pfad": f["id"], "ersatz": True}, key, tag, True))
            elif not (datei := basis / key / f"{f['von']}_{f['id']}.md").exists() or not datei.read_text().rstrip().endswith("(weggefallen)"):
                warnungen.append(f"{meta['teil']} gilt laut Portal am {tag}, steht aber nicht in der Übersicht")
            elif einzeltag is not None:
                # Der datierte Wegfall ist ein Nachweis, kein zusätzlicher Normtext.
                teile.append({"nummer":meta["teil"],"status":"gilt_nicht","fehler":"","warnungen":[],
                              "cite_id":meta["cite_id"],"id":f["id"],"original":f"{BASIS}/browse/document/{f['id']}",
                              "hinweis":f"Wegfallvermerk ab {f['von']}. In der Übersicht nicht mehr aufgeführt."})
        if ersatz:
            teile = mit_fehlenden(sorted(teile, key=lambda t: reihenfolge(t["nummer"])), bereiche, ersatz)
        for t in teile:
            t["teil"] = html_teil(t)
        if einzeltag is not None:
            auftrag = {"teile":teile,"warnungen":warnungen}
            pfad = lesefassung(daten,kurz,tag,auftrag,uid,neu_index=False)
            return Path(pfad).with_suffix(".html"), auftrag, uid
        ziele = {cid:link for cid,von,ende,link in quer if von <= tag <= ende}
        nav = ['<a href="../index.html">Alle Vorschriften</a>', '<a href="index.html">Alle Stände</a>']
        for j,label in ((i-1,"Vorheriger Stand"),(i+1,"Nächster Stand")):
            if 0 <= j < len(staende):
                nav.append(f'<a href="{staende[j][0]}.html">{label}</a>')
        stand = {"von":tag,"bis":bis,"id":uid,
                 "fehlt":sum(t["status"]=="fehlt" for t in teile),
                 "anker":{t["cite_id"]:lesehtml.anker(t["teil"]) for t in teile if t["status"]=="text"}}
        katalog.append(stand)
        _aktualisieren(ziel / (tag+".html"), lesehtml.dokument(kurz,tag,bis,uid,teile,warnungen,BASIS,
                        "<nav>"+" · ".join(nav)+"</nav>",sammlung,ziele))
        if stichtage:
            lesefassung(daten, kurz, tag, {"teile": teile, "warnungen": warnungen}, uid, neu_index=False)
        navigation = ["[Alle Vorschriften](../index.md)", "[Alle Fassungen](index.md)"]
        if i:
            navigation.append(f"[← Vorherige Fassung]({staende[i-1][0]}.md)")
        if i+1 < len(staende):
            navigation.append(f"[Nächste Fassung →]({staende[i+1][0]}.md)")
        kopf = _ueberschrift(daten, uid) or titel
        zeilen.append(_leseseite(ziel, kurz, kopf, tag, bis, uid, navigation, teile, warnungen))
    _aktualisieren(ziel / "index.md", "\n".join(liste + zeilen[::-1]))
    _json(ziel/"staende.json",{"kurz":kurz,"titel":titel,"staende":katalog})
    liste_html = ['<a href="../index.html">Alle Vorschriften</a>',f'<h1>{html.escape(kurz)} – {html.escape(titel)}</h1><ul>']
    for d in reversed(katalog):
        liste_html.append(f'<li><a href="{d["von"]}.html">{d["von"]} bis {d["bis"]}</a> · {len(d["anker"])} Teile · {d["fehlt"]} fehlend</li>')
    _aktualisieren(ziel/"index.html",lesehtml.seite(kurz,liste_html+["</ul>"]))
    lesehtml.verzeichnis(sammlung,_aktualisieren)
    aktuell = {s[0] for s in staende}
    for alt in ziel.glob("????-??-??.html"):
        if alt.stem not in aktuell and alt.read_text().startswith(lesehtml.MARKER):
            alt.unlink()
    for alt in ziel.glob("????-??-??.md"):
        if alt.stem not in aktuell and alt.read_text().startswith("<!-- ni-recht-mcp -->"):
            alt.unlink()
    links = []
    for idx in sorted(sammlung.glob("*/index.md")):
        titelzeile = idx.read_text().splitlines()[0].removeprefix("# ")
        links.append(f"- [{titelzeile}]({idx.parent.name}/index.md)")
    _aktualisieren(sammlung / "index.md", "# Niedersächsisches Recht\n\n" + "\n".join(links))


def _aktualisieren(pfad, text):
    text += "\n"
    if not pfad.exists() or pfad.read_text() != text:
        schreiben(pfad, text)


def _leseseite(ziel, kurz, titel, tag, bis, uid, navigation, teile, warnungen):
    """Erzeugt eine offline navigierbare Seite und die zugehörige Tabellenzeile."""
    anzahl = sum(t["status"] == "text" for t in teile)
    fehlt = sum(t["status"] == "fehlt" for t in teile)
    hinweise = len(warnungen) + sum(len(t["warnungen"]) for t in teile)
    nav = " · ".join(navigation)
    zeilen = ["<!-- ni-recht-mcp -->", nav, f"# {titel}", f"**{kurz} · Stand ab {tag} bis {bis}** · "
              f"[Originalübersicht]({BASIS}/browse/document/{uid})",
              f"**{anzahl} mit Text · {fehlt} fehlend · {len(teile)-anzahl-fehlt} nicht gültig**"]
    if fehlt:
        zeilen.append("> **Unvollständig.** Einzelne Teile fehlen im lokalen Archiv.")
    zeilen.extend(f"> **Hinweis:** {w}" for w in warnungen)
    inhalt, text, ruht = [], [], []
    for i, t in enumerate(teile, 1):
        nr = teilname(t["nummer"])[1]
        if t["status"] == "gilt_nicht":
            ruht.append(f"- **{nr}** – {t['hinweis']}")
            continue
        heading = t.get("ueberschrift") or f"FEHLT: {nr}"
        inhalt.append(f"- [{heading}](#teil-{i})")
        text.extend([f'<a id="teil-{i}"></a>', f"## {heading}"])
        if t["status"] == "fehlt":
            text.append(f"> {t['fehler']}")
            continue
        text.append(f"Gültig {t['gueltig']} · [Originalfassung]({t['original']})")
        text.extend(f"> **Hinweis:** {w}" for w in t["warnungen"])
        text.append(t["text"])
    zeilen.extend(['<a id="inhalt"></a>', "## Inhalt", "\n".join(inhalt), *text])
    if ruht:
        zeilen.extend(["## Am Stichtag nicht gültig", "\n".join(ruht)])
    zeilen.extend(["[Zum Inhalt](#inhalt)", nav])
    _aktualisieren(ziel / f"{tag}.md", "\n\n".join(zeilen))
    return f"| [{tag}]({tag}.md) | {bis} | {anzahl} | {fehlt} | {hinweise} |"


def index(daten):
    wurzel = daten
    ausgabe = io.StringIO()
    csv_datei = csv.writer(ausgabe, delimiter=";", lineterminator="\n")
    csv_datei.writerow(["nummer", "vorschrift", "teil", "ordner", "cite_id", "dokument_id", "von", "bis", "text_vorhanden", "erfasst"])
    fehlend = 0
    for pfad in sorted((wurzel / "recht").glob("*/*/*/teil.json")):
        meta = json.loads(pfad.read_text())
        nummer, kurz, ordner, _ = pfad.relative_to(wurzel / "recht").parts
        for f in meta["fassungen"]:
            vorhanden = (pfad.parent / f"{f['von']}_{f['id']}.md").is_file()
            gewollt = erfasst(kurz, f["bis"])
            fehlend += gewollt and not vorhanden
            csv_datei.writerow([nummer, kurz, meta["teil"], ordner, meta["cite_id"], f["id"], f["von"], f["bis"], int(vorhanden), int(gewollt)])
    schreiben(wurzel / "index.csv", ausgabe.getvalue())
    return fehlend


def lesefassung(daten, kurz, tag, auftrag, uebersicht, neu_index=True):
    """Schreibt die Lesefassung. FEHLT steht nur bei echten Lücken, nicht bei Teilen, die am Stichtag nicht galten."""
    pfad = daten / "stichtag" / str(tag) / f"{name(kurz)}.md"
    html_teile = [t | {"teil":html_teil(t)} for t in auftrag["teile"]]
    _aktualisieren(pfad.with_suffix(".html"),lesehtml.dokument(kurz,str(tag),str(tag),uebersicht,
                    html_teile,auftrag["warnungen"],BASIS))
    zahl = lambda status: sum(t["status"] == status for t in auftrag["teile"])
    zeilen = [f"# {kurz} – Stand {tag}", f"Übersicht: {BASIS}/browse/document/{uebersicht}",
              f"**Vollständigkeit:** mit Text: {zahl('text')} · fehlen: {zahl('fehlt')} · am Stichtag nicht gültig: {zahl('gilt_nicht')}"]
    for warnung in auftrag["warnungen"]:
        zeilen.append(f"**Hinweis:** {warnung}")
    ruht = []
    for t in auftrag["teile"]:
        if t["status"] == "gilt_nicht":
            ruht.append(f"- {teilname(t['nummer'])[1]}: {t['hinweis']}")
            continue
        if t["status"] == "fehlt":
            zeilen.append(f"**FEHLT: {teilname(t['nummer'])[1]}** – {t['fehler']}")
            continue
        zeilen += [f"## {t['ueberschrift']}", f"Gültig: {t['gueltig']} · Quelle: {t['original']}"]
        zeilen.extend(f"**Hinweis:** {w}" for w in t["warnungen"])
        zeilen.append(t["text"])
    if ruht:
        zeilen += ["## Am Stichtag nicht gültig (keine Lücke)", "\n".join(ruht)]
    schreiben(pfad, "\n\n".join(zeilen) + "\n")
    if neu_index:
        index(daten)
    return str(pfad)


def vorschriftsklassen(umgebung):
    klassen = {}
    for klasse in ("Schwerpunktverordnung", "Nebenverordnung"):
        for kurz in umgebung.get(klasse.upper() + "EN", "").split("|"):
            if kurz.strip():
                key = name(kurz.strip()).casefold()
                if klassen.setdefault(key, klasse) != klasse:
                    raise ValueError(f"{kurz} ist beiden Vorschriftsklassen zugeordnet")
    return klassen


def klasse(klassen, kurz):
    return klassen.get(name(kurz).casefold(), "Schwerpunktverordnung")
