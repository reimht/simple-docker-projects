"""Prüft den Server gegen nachgebaute Quellseiten (gleicher sichtbarer Aufbau, erfundene Inhalte)."""
import asyncio, os, re, subprocess, sys, tempfile
from datetime import date
os.environ.setdefault("TOKEN", "t" * 32)
os.environ["NI_RECHT_BASIS_URL"] = "https://quelle.example"
os.environ.pop("NI_RECHT_SAMMLUNG", None)
os.environ["DATEN"] = tempfile.mkdtemp()
os.environ["AB_DATUM"] = "alle"  # Die Tests zum Ab-Datum setzen es selbst
os.environ.pop("AB_DATUM_EINZELN", None)
for key in list(os.environ):
    if key.startswith("VORSCHRIFT_"):
        del os.environ[key]
for i, kurz in enumerate(("NSchG", "VerKultRdErl", "NBG", "NVwVfG", "Nds. ArbZVO-Schule"), 1):
    os.environ[f"VORSCHRIFT_{i:02}"] = f"{kurz}|{i:08x}-1111-3000-8000-000000000000|Test {kurz}"
import pytest
import server as S

S.PAUSE = 0
ECHTE_ANFRAGE = S._anfrage
U = lambda n: f"{n:08x}-0000-3000-8000-000000000000"
SEITEN, UMLEITUNG, ABRUFE = {}, {}, []


def seite(id_, h1, abk, nummer, fassungen, cite, text, nachbarn=(), variante="ul"):
    eig = next(f for f in fassungen if f[0] == id_)
    zeile = lambda f: (f"{f[1]} - {f[2]} (alte Fassung)" if f[2] else f"ab {f[1]} ({'zukünftige' if f[1].endswith('2027') else 'aktuelle'} Fassung)")
    liste = "".join(f'<li><a href="/browse/document/{f[0]}">\n {zeile(f)} </a></li>' for f in fassungen)
    nav = "".join(f'<a href="{S.BASIS}/browse/document/{i}"><i></i>{t}</a>' for i, t in nachbarn)
    return f"""<!DOCTYPE html><html><body><nav>{nav}</nav><main><h1>Versionsverlauf</h1><div role=listbox><button><h2>{zeile(eig)}</h2></button><ul>{liste}</ul></div>
<article class="x{variante}"><div><h1>{h1}</h1><div><h2>Bibliographie</h2><dl><dt>Titel</dt><dd>T</dd><dt>Redaktionelle Abkürzung</dt><dd>{abk},NI</dd><dt>Normgeber</dt><dd>Niedersachsen</dd><dt>Gliederungs-Nr.</dt><dd>{nummer}</dd></dl></div></div><div>{text}</div></article>
<input value="{S.BASIS}/browse/document/{id_}"><input value="{S.BASIS}/browse/document/cite/{cite}"></main></body></html>"""


def norm(cite, h1, fassungen, texte, abk="NSchG", nummer="22410 01 00 00 000", nachbarn=()):
    for f, t in zip(fassungen, texte):
        SEITEN[f[0]] = seite(f[0], h1, abk, nummer, fassungen, cite, t, nachbarn)
    UMLEITUNG[cite] = next(f[0] for f in fassungen if not f[1].endswith("2027"))


def baue():
    ueb = S.VORSCHRIFTEN["NSchG"][1]
    zeilen = '<tr><th>Inhaltsübersicht <a href="#fn1">*</a></th><th>§§</th></tr><tr><td><strong>Erster Teil</strong></td><td></td></tr>'
    for nr, c, t in (("1", 101, "Geltungsbereich"), ("6", 105, "Grundschule"), ("6a", 106, "Neu"), ("7", 107, "Später"), ("61", 108, "Falsch")):
        zeilen += f'<tr><td>{t}</td><td><a href="/browse/document/cite/{U(c)}">{nr}</a></td></tr>'
    zeilen += "<tr><td>Ohne Link</td><td>9 a</td></tr>"
    norm(U(500), "Niedersächsisches Schulgesetz", [(U(501), "01.01.2027", ""), (ueb, "01.08.2015", "31.12.2026"), (U(503), "01.01.2001", "31.07.2015")], [f"<table>{zeilen}</table>"] * 3)
    UMLEITUNG[U(500)] = ueb
    norm(U(101), "§ 1 NSchG - Geltungsbereich", [(U(11), "01.08.1974", "")], [f'<!-- geheim --><p>(1) <sup>1</sup>Satz zwei&shy;teilig. <sup>2</sup>Mehr &lt;b&gt;.</p><p onclick="x()">Siehe <a href="/browse/document/cite/{U(106)}">§ 6a</a>.</p><script>alert(1)</script>'])
    norm(U(105), "§ 6 NSchG - Grundschule", [(U(53), "01.01.2027", ""), (U(52), "01.08.2015", "31.12.2026"), (U(51), "01.08.1974", "31.07.2015")],
         ["<p>Zukunft der Grundschule</p>", "<p>Heute gilt für die Grundschule</p>", '<p>(1) Alt gilt für alle:</p><ul><li><span>1.</span><p>Alt eins,</p></li></ul><p>allgemein vorbehalten.<a href="#fnd9">(1)</a></p><div id="fnd9"><p><a href="#idd9">(1) Red. Anm.:</a></p><p>Verlagstext</p></div>'])
    UMLEITUNG[U(105)] = U(52)
    norm(U(106), "§ 6 a NSchG - Neu", [(U(61), "01.08.2011", "")], ['<table><tr><td colspan="2">Tabelle mit Inhalt</td></tr></table>'])
    norm(U(107), "§ 7 NSchG - Später", [(U(71), "01.08.2020", "")], ["<p>Kommt erst später dazu</p>"])
    norm(U(108), "§ 61a NSchG - Ganz anders", [(U(81), "01.08.2000", "")], ["<p>Text mit falscher Überschrift</p>"])
    # Vorschrift ohne Inhaltsübersicht: nur Blättern hilft
    k, t = S.VORSCHRIFTEN["VerKultRdErl"][1], ["VerKultRdErl,NI - Vereinbarungen", "Abschnitt 1 VerKultRdErl", "Anlage 1 VerKultRdErl, Muster", "SchulXY, fremd"]
    a = dict(abk="VerKultRdErl", nummer="22410018250002")
    norm(U(600), "Vereinbarungen", [(k, "01.08.2011", "")], ["<p>RdErl. vom 13. Juni 2001</p><table><tr><td>Allgemeines</td><td>Erster Abschnitt</td></tr><tr><td>Schulen</td><td>1</td></tr></table>"], nachbarn=[(U(999), t[3]), (U(601), t[1])], **a)
    norm(U(611), "Abschnitt 1 VerKultRdErl", [(U(601), "01.08.2011", "")], ["<p>Erster Abschnitt mit Text</p>"], nachbarn=[(k, t[0]), (U(602), t[2])], **a)
    norm(U(612), "Anlage 1 VerKultRdErl - Muster", [(U(602), "01.08.2011", "")], ["<p>Anlage eins mit Text</p>"], nachbarn=[(U(601), t[1]), (U(999), t[3])], **a)


baue()


def test_konfigurierbare_basisadresse(tmp_path):
    code = """
import ablage, server
from pathlib import Path
assert server.BASIS == ablage.BASIS == 'https://quelle.example'
p = ablage.lesefassung(Path({!r}), 'Test', '2020-01-01', {{'teile': [], 'warnungen': []}}, 'abc')
assert 'Übersicht: https://quelle.example/browse/document/abc' in Path(p).read_text()
""".format(str(tmp_path))
    subprocess.run([sys.executable, "-c", code], env=os.environ | {"NI_RECHT_BASIS_URL": "https://quelle.example/"}, check=True)


@pytest.mark.parametrize("wert", [None, "  "])
def test_basisadresse_erforderlich(wert):
    umgebung = os.environ.copy()
    umgebung.pop("NI_RECHT_BASIS_URL", None)
    if wert is not None:
        umgebung["NI_RECHT_BASIS_URL"] = wert
    lauf = subprocess.run([sys.executable, "-c", "import server"], env=umgebung, capture_output=True, text=True)
    assert lauf.returncode != 0 and "NI_RECHT_BASIS_URL fehlt" in lauf.stderr


@pytest.fixture(autouse=True)
def nachbau(monkeypatch):
    async def anfrage(url):
        ABRUFE.append(url)
        p = url.removeprefix(S.BASIS + "/browse/document/")
        i = UMLEITUNG.get(p.removeprefix("cite/"), "") if p.startswith("cite/") else p
        if i not in SEITEN:
            raise S.Fehler("Das Portal ist nicht erreichbar: Status 404")
        return type("R", (), {"url": f"{S.BASIS}/browse/document/{i}", "text": SEITEN[i]})()
    monkeypatch.setattr(S, "_anfrage", anfrage)


async def alle(kurz, tag):
    s, f, teile, w = await S.uebersicht(kurz, date.fromisoformat(tag))
    return {t["nummer"]: await S.lade_teil(t, date.fromisoformat(tag), s.nummer) for t in teile}, w, s


def test_stichtag_und_wortlaut():
    t, _, ueb = asyncio.run(alle("NSchG", "2014-03-15"))
    assert ueb.id == U(503) and list(t) == ["1", "6", "6a", "7", "61", "9 a"]
    assert t["6"]["id"] == U(51) and "1. Alt eins," in t["6"]["text"] and "allgemein vorbehalten." in t["6"]["text"]
    assert "Verlagstext" not in t["6"]["text"] and "(1) Red" not in t["6"]["html"] and any("redaktionelle" in w for w in t["6"]["warnungen"])
    assert t["1"]["text"].startswith("(1) 1 Satz zweiteilig. 2 Mehr <b>.") and "Niedersachsen" not in t["1"]["text"]
    assert all(x not in t["1"]["html"] for x in ("alert", "onclick", "geheim", "<b>"))
    assert t["7"]["status"] == "gilt_nicht" and not t["7"]["fehler"] and "ab 01.08.2020" in t["7"]["hinweis"]
    assert t["9 a"]["status"] == "fehlt" and "ohne Link" in t["9 a"]["fehler"]
    assert any("passt nicht" in w for w in t["61"]["warnungen"]) and not t["6a"]["warnungen"]


@pytest.mark.parametrize("tag,soll", [("1974-08-01", 51), ("2015-07-31", 51), ("2015-08-01", 52), ("2026-12-31", 52), ("2027-01-01", 53)])
def test_grenztage(tag, soll):
    s, _ = asyncio.run(S.fassung_am("cite/" + U(105), date.fromisoformat(tag)))
    assert s.id == U(soll)


def test_vor_erster_fassung():
    with pytest.raises(S.Fehler, match="Früheste Fassung"):
        asyncio.run(S.uebersicht("NSchG", date(1999, 1, 1)))


def test_ohne_uebersicht_wird_geblaettert():
    t, w, _ = asyncio.run(alle("VerKultRdErl", "2020-01-01"))
    assert list(t) == ["Abschnitt 1", "Anlage 1"] and any("Blättern" in x for x in w)
    assert not any(x["fehler"] or x["warnungen"] for x in t.values())


def test_anderes_layout():
    """Andere Klassen, kein <article>, Link im Listeneintrag statt um den Text, lange Striche."""
    h = SEITEN[U(52)].replace("<article", "<section").replace("</article>", "</section>").replace(" - 31.", " – 31.")
    h = re.sub(r'<li><a href="([^"]+)">\s*(.*?) </a></li>', r'<li><span>\2</span><a href="\1">öffnen</a></li>', h).replace("<dl>", '<div><dl class="neu">').replace("</dl>", "</dl></div>")
    s = S.parse({"url": f"{S.BASIS}/browse/document/{U(52)}", "pfad": U(52), "html": h})
    assert [f.id for f in s.fassungen] == [U(51), U(52), U(53)] and "Heute gilt" in s.text and s.nummer == "22410010000000"
    assert any("Ersatzweg" in w for w in s.warnungen)


def test_kaputte_seite_liefert_keinen_text():
    s = S.parse({"url": f"{S.BASIS}/browse/document/{U(1)}", "pfad": U(1), "html": "<html><body>Wartung</body></html>"})
    assert not s.text and len(s.warnungen) == 2
    SEITEN[U(9)] = "<html><body>Wartung</body></html>"
    with pytest.raises(S.Fehler):
        asyncio.run(S.fassung_am(U(9), date(2020, 1, 1)))


def test_luecke_und_widerspruch():
    h = SEITEN[U(52)].replace("01.08.2015", "05.08.2015")
    assert any("Lücke" in w for w in S.parse({"url": f"/browse/document/{U(52)}", "pfad": U(52), "html": h}).warnungen)


@pytest.mark.parametrize("n,t,ok", [("6", "§ 6 NSchG - A", 1), ("6", "§ 6a NSchG", 0), ("6", "§ 61 NSchG", 0), ("35a", "§ 35 a NSchG", 1), ("6", "§ 6 a NSchG", 0),
                                    ("Anlage 1", "Anlage 1 X", 1), ("Anlage 1", "Anlage 10 X", 0), ("1", "Abschnitt 1 EB - Zu § 58", 1), ("Achter Abschnitt", "Achter Abschnitt EB-BbS - Ü", 1)])
def test_nummer_passt(n, t, ok):
    assert S.nummer_passt(n, t) == bool(ok)


def test_zwischenspeicher_und_ids():
    asyncio.run(S.hole(U(11)))
    n = len(ABRUFE)
    asyncio.run(S.hole(U(11)))
    assert len(ABRUFE) == n
    for boese in ("../../etc/passwd", "http://x", "cite/abc", U(1) + "/print/doc"):
        with pytest.raises(S.Fehler):
            asyncio.run(S.hole(boese))


def test_stoerung_bricht_lesefassung_sichtbar_ab(monkeypatch):
    normal, n = S.hole, []

    async def wackelig(pfad, neu=False):
        n.append(pfad)
        if len(n) == 5:
            raise S.Stoerung("Das Portal ist nicht erreichbar: Test")
        return await normal(pfad, neu)
    monkeypatch.setattr(S, "hole", wackelig)

    async def lauf():
        a = S.starte("NSchG", date(2014, 3, 15))
        while not a["fertig"]:
            await asyncio.sleep(0.01)
        return a
    a = asyncio.run(lauf())
    assert "nicht erreichbar" in a["fehler"] and len(a["teile"]) == a["gesamt"] == 6 and len(n) == 5
    assert a["teile"][-1]["fehler"].startswith("Nicht geladen")


def test_ablehnung_stoppt_alles(monkeypatch):
    """Nach Status 403 darf eine Stunde lang kein weiterer Abruf folgen. Mit echtem HTTP geprüft."""
    import http.server, threading
    treffer = []

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            treffer.append(self.path)
            self.send_response(403); self.end_headers()
        def log_message(self, *a): pass
    srv = http.server.HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    monkeypatch.setattr(S, "BASIS", f"http://127.0.0.1:{srv.server_port}")
    monkeypatch.setattr(S, "_anfrage", ECHTE_ANFRAGE)
    monkeypatch.setitem(S._stand, "gesperrt_bis", 0)
    for _ in range(3):
        with pytest.raises(S.Stoerung):
            asyncio.run(S.hole(U(12345)))
    assert len(treffer) == 1
    srv.shutdown()


def test_fertige_seite_mit_luecken_laedt_nicht_endlos():
    from starlette.testclient import TestClient
    S.AUFTRAEGE.clear()
    with TestClient(S.baue_app(), headers={"Authorization": "Bearer " + "t" * 32}) as c:
        for _ in range(50):
            x = c.get("/seite/NSchG/2014-03-15").text
            if "http-equiv" not in x:
                break
        assert "Nicht vollständig: 2 von 6 Teilen fehlen" in x and "Alt eins," in x and "Am Stichtag nicht gültig: 1." in x and "Originalquelle" in x
        assert "Text mit falscher Überschrift" not in x
        assert "http-equiv" not in c.get("/seite/NSchG/2014-03-15").text
        assert c.get("/", headers={"Authorization": ""}).status_code == 401


def test_archiv_alle_fassungen(tmp_path, monkeypatch):
    import csv, json
    monkeypatch.setattr(S, "DATEN", tmp_path)
    monkeypatch.setattr(S, "ARCHIV", {"luecken": [], "neu": 0})
    asyncio.run(S._archivieren(["NSchG"]))
    basis = tmp_path
    teil = basis / "recht/22410/NSchG/p006"
    meta = json.loads((teil / "teil.json").read_text())
    assert meta["cite_id"] == U(105)
    assert len(list(teil.glob("*.md"))) == 3
    assert "Verlagstext" not in (teil / f"1974-08-01_{U(51)}.md").read_text()
    assert (basis / "roh" / f"{U(51)}.html").exists()
    alt = (basis / "stichtag/2001-01-01/NSchG.md").read_text()
    neu = (basis / "stichtag/2015-08-01/NSchG.md").read_text()
    assert "Alt eins" in alt and "Heute gilt" not in alt
    assert "Heute gilt" in neu and "Alt eins" not in neu
    assert "FEHLT: § 61" in alt and "Text mit falscher Überschrift" not in alt
    assert "FEHLT: § 9a" in neu
    rows = list(csv.DictReader((basis / "index.csv").open(), delimiter=";"))
    assert {r["dokument_id"] for r in rows if r["ordner"] == "p006"} == {U(51), U(52), U(53)}
    assert S.ARCHIV["status"] == "mit Lücken"


def test_abrufpause_nach_neustart(tmp_path, monkeypatch):
    monkeypatch.setattr(S, "DATEN", tmp_path)
    monkeypatch.setitem(S._stand, "gesperrt_bis", 0)
    monkeypatch.setattr(S, "_anfrage", ECHTE_ANFRAGE)
    async def antwort(*args, **kwargs):
        return S.httpx.Response(429, headers={"Retry-After": "7200"}, request=S.httpx.Request("GET", S.BASIS + "/"))
    monkeypatch.setattr(S.httpx.AsyncClient, "get", antwort)
    with pytest.raises(S.Stoerung):
        asyncio.run(S.hole(U(99)))
    assert float((tmp_path / "abrufpause").read_text()) >= S.time.time() + 7190
    S._stand["gesperrt_bis"] = 0
    with pytest.raises(S.Stoerung, match="Abrufpause bis"):
        asyncio.run(S.hole(U(100)))


# --- Fälle aus dem Bericht mit 399 falschen FEHLT-Markierungen ------------------------------
def tabelle(*zeilen):
    """Übersicht aus (Titel, Nummer, cite-Nummer oder None). Ohne cite-Nummer hat die Zeile keinen Link."""
    zelle = lambda nr, c: f'<a href="/browse/document/cite/{U(c)}">{nr}</a>' if c else nr
    return "<table><tr><th>Inhaltsübersicht</th><th>§§</th></tr>" + "".join(f"<tr><td>{t}</td><td>{zelle(nr, c)}</td></tr>" for t, nr, c in zeilen) + "</table>"


def baue_nbg():
    """Wie das Portal: 2001 ohne Übersicht, 2002 nur Bereiche, 2009 einzeln, 2023 'Anlage 1', 2024 ein leerer Link."""
    a = dict(abk="NBG", nummer="20411")
    k = S.VORSCHRIFTEN["NBG"][1]
    einzeln = [("Eins", "1", 701), ("Zwei", "2", 702), ("Drei neu", "3", 703), ("Drei a", "3a", 704), ("Vier", "4", 705)]
    norm(U(700), "Niedersächsisches Beamtengesetz", [
        (k, "01.06.2026", ""), (U(7105), "12.11.2024", "31.05.2026"), (U(7104), "01.01.2023", "11.11.2024"),
        (U(7103), "01.04.2009", "31.12.2022"), (U(7102), "01.01.2002", "31.03.2009"), (U(7101), "01.01.2001", "31.12.2001")], [
        tabelle(*einzeln, ("Übergang", "133", 706), ("Liste", "Anlage", 707)),
        tabelle(*einzeln[:3], ("Drei a", "3a", None), einzeln[4], ("Übergang", "133", 706), ("Liste", "Anlage", 707)),
        tabelle(*einzeln, ("Liste", "Anlage 1", 707)),
        tabelle(*einzeln, ("Liste", "Anlage", 707)),
        tabelle(("Allgemeines", "1 bis 3", 790), ("Schluss", "4 und 5", 791)),
        "<p>In der Fassung vom 3. März 1998</p>"], **a)
    norm(U(701), "§ 1 NBG - Eins", [(U(7011), "01.08.1974", "")], ["<p>Text von Paragraf eins</p>"], **a)
    norm(U(702), "§ 2 NBG - Zwei", [(U(7021), "01.08.1974", "")], ["<p>Text von Paragraf zwei</p>"], **a)
    norm(U(703), "§ 3 NBG - Drei neu", [(U(7032), "01.04.2009", ""), (U(7031), "01.08.1974", "31.03.2009")], ["<p>Neuer Text von Paragraf drei</p>", "<p>Alter Text von Paragraf drei</p>"], **a)
    SEITEN[U(7031)] = SEITEN[U(7031)].replace("Drei neu", "Drei alt")
    norm(U(704), "§ 3a NBG - Drei a", [(U(7041), "01.07.2009", "")], ["<p>Text von Paragraf drei a</p>"], **a)
    norm(U(705), "§ 4 NBG (weggefallen)", [(U(7051), "01.08.1974", "")], [""], **a)
    norm(U(706), "§ 133 NBG - Übergang", [(U(7062), "01.06.2026", ""), (U(7061), "12.11.2024", "31.05.2026")], ["<p>Übergang neu mit Text</p>", "<p>Übergang alt mit Text</p>"], **a)
    # Fehler im Portal: Die alte Seite nennt sich selbst "aktuelle Fassung" und kennt nur sich
    SEITEN[U(7061)] = seite(U(7061), "§ 133 NBG - Übergang", "NBG", "20411", [(U(7061), "12.11.2024", "")], U(706), "<p>Übergang alt mit Text</p>")
    norm(U(707), "Anlage NBG - Liste", [(U(7071), "01.04.2009", "")], ["<p>Text der Anlage mit Liste</p>"], **a)


def baue_nvwvfg():
    """Vorschrift ganz ohne Übersicht. Zitierungen und Katalogseite dürfen nicht als Teile gelten."""
    a = dict(abk="NVwVfG", nummer="20210020000000")
    k = S.VORSCHRIFTEN["NVwVfG"][1]
    zit = f'<div><h2>Zitierungen (2)</h2><a href="/browse/document/{U(890)}">20210020000000 NVwVfG</a><a href="/browse/document/{U(8021)}">§ 2a NVwVfG</a></div>'
    norm(U(800), "Niedersächsisches Verwaltungsverfahrensgesetz", [(k, "01.10.2022", ""), (U(8001), "01.01.1977", "30.09.2022")], ["<p>Vom 3. Dezember 1976</p>"] * 2, nachbarn=[(U(8011), "§ 1 NVwVfG")], **a)
    norm(U(801), "§ 1 NVwVfG", [(U(8011), "01.10.2022", ""), (U(8010), "01.01.1977", "30.09.2022")], ["<p>Paragraf eins neu mit Text</p>", "<p>Paragraf eins alt mit Text</p>"], nachbarn=[(U(8021), "§ 2a NVwVfG")], **a)
    SEITEN[U(8010)] = SEITEN[U(8010)].replace("§ 1 NVwVfG", "§ 1 Nds. VwVfG").replace("<dd>NVwVfG,NI</dd>", "<dd>Nds. VwVfG,NI</dd>")
    norm(U(802), "§ 2a NVwVfG", [(U(8021), "01.10.2022", "")], ["<p>Paragraf zwei a mit Text</p>"], nachbarn=[(U(8031), "§ 3 NVwVfG")], **a)
    norm(U(803), "§ 3 NVwVfG", [(U(8031), "01.01.1977", "")], ["<p>Paragraf drei mit Text</p>"], **a)
    SEITEN[U(890)] = f'<html><body><main><article><h1>20210020000000 NVwVfG</h1><h2>Bibliographie</h2><dl><dt>Titel</dt><dd>Vorschriftenkatalog</dd></dl><p>Ressort MI, Erstfassung, Fundstelle</p></article></main></body></html>'
    for i in (k, U(8001), U(8011), U(8021), U(8031)):
        SEITEN[i] = SEITEN[i].replace("</article>", "</article>" + zit)


baue_nbg()
baue_nvwvfg()


def lesefassung(kurz, tag):
    """Lädt eine Lesefassung und gibt Auftrag und Dateiinhalt zurück."""
    from pathlib import Path

    async def lauf():
        S.AUFTRAEGE.clear()
        a = S.starte(kurz, date.fromisoformat(tag))
        while not a["fertig"]:
            await asyncio.sleep(0.01)
        return a
    a = asyncio.run(lauf())
    return a, Path(a["datei"]).read_text()


@pytest.fixture
def archiv(tmp_path, monkeypatch):
    monkeypatch.setattr(S, "DATEN", tmp_path)
    monkeypatch.setattr(S, "ARCHIV", {"luecken": [], "neu": 0})
    return lambda kurz: asyncio.run(S._archivieren([kurz]))


def markiert(text):
    return re.findall(r"FEHLT: ([^*]+)\*\*", text)


@pytest.mark.parametrize("weg", ["einzeln", "archiv"])
def test_widerspruch_in_der_quelle_behaelt_den_text(weg, archiv, tmp_path):
    """§ 133 NBG: Die alte Seite nennt sich 'aktuelle Fassung'. Maßgeblich ist der Verlauf der heutigen Fassung."""
    if weg == "einzeln":
        _, t = lesefassung("NBG", "2024-11-12")
    else:
        archiv("NBG")
        t = (tmp_path / "stichtag/2024-11-12/NBG.md").read_text()
    assert "Übergang alt mit Text" in t and "Übergang neu" not in t and "Das Portal widerspricht sich" in t
    assert markiert(t) == []


@pytest.mark.parametrize("weg", ["einzeln", "archiv"])
@pytest.mark.parametrize("tag,drin,nicht", [
    ("2001-01-01", ["eins", "zwei", "Alter Text von Paragraf drei", "(weggefallen)"], ["Neuer Text", "drei a", "Anlage mit"]),
    ("2002-01-01", ["eins", "zwei", "Alter Text von Paragraf drei", "(weggefallen)"], ["Neuer Text", "drei a", "Anlage mit"])])
def test_uebersicht_mit_bereichen_oder_ohne_teile(weg, tag, drin, nicht, archiv, tmp_path):
    """NSchG 2001 bis 2007: Paragrafen aus späteren Übersichten holen, Bereiche nie als Paragraf zählen."""
    if weg == "einzeln":
        _, t = lesefassung("NBG", tag)
    else:
        archiv("NBG")
        t = (tmp_path / f"stichtag/{tag}/NBG.md").read_text()
    assert all(x in t for x in drin) and not any(x in t for x in nicht)
    assert "Drei alt" in t and "Drei neu" not in t          # Überschrift der damaligen Fassung
    # § 5 nennt nur der Bereich "4 und 5": Das ist eine echte Lücke und muss sichtbar bleiben
    assert markiert(t) == (["§ 5"] if tag == "2002-01-01" else [])


@pytest.mark.parametrize("weg", ["einzeln", "archiv"])
def test_noch_nicht_in_kraft_ist_keine_luecke(weg, archiv, tmp_path):
    """§ 119 NBG, § 99 NPersVG: steht in der Übersicht, gilt aber erst später."""
    if weg == "einzeln":
        a, t = lesefassung("NBG", "2009-04-01")
        assert [x["status"] for x in a["teile"] if x["nummer"] == "3a"] == ["gilt_nicht"]
    else:
        archiv("NBG")
        t = (tmp_path / "stichtag/2009-04-01/NBG.md").read_text()
    assert markiert(t) == [] and "§ 3a" in t and "ab 01.07.2009" in t and "Neuer Text" in t


@pytest.mark.parametrize("weg", ["einzeln", "archiv"])
@pytest.mark.parametrize("tag,text", [("2023-01-01", "Text der Anlage mit Liste"), ("2024-11-12", "Text von Paragraf drei a")])
def test_anderer_name_und_leerer_link(weg, tag, text, archiv, tmp_path):
    """'Anlage 1' statt 'Anlage' und § 58a NSchG ohne Link: Teil über cite-ID oder andere Übersicht finden."""
    if weg == "einzeln":
        _, t = lesefassung("NBG", tag)
    else:
        archiv("NBG")
        t = (tmp_path / f"stichtag/{tag}/NBG.md").read_text()
    assert text in t and markiert(t) == []


@pytest.mark.parametrize("weg", ["einzeln", "archiv"])
def test_ohne_uebersicht_nur_echte_teile(weg, archiv, tmp_path):
    """NVwVfG: Katalogseite ist kein Teil, § 2a galt 1977 nicht, die alte Abkürzung ist kein Fehler."""
    if weg == "einzeln":
        _, t = lesefassung("NVwVfG", "1977-01-01")
    else:
        archiv("NVwVfG")
        t = (tmp_path / "stichtag/1977-01-01/NVwVfG.md").read_text()
    assert "eins alt" in t and "Paragraf drei" in t and "zwei a mit" not in t and "20210020000000" not in t
    assert markiert(t) == ["§ 2"]                            # fehlt wirklich in der Reihe


def test_neu_auswerten_ohne_abruf(archiv, tmp_path):
    """Vorhandene Daten lassen sich ohne einen einzigen Abruf neu auswerten."""
    archiv("NBG")
    n = len(ABRUFE)
    datei = tmp_path / "stichtag/2002-01-01/NBG.md"
    datei.write_text("**FEHLT: 1 bis 3**")
    asyncio.run(S.neu_auswerten("NBG"))
    assert len(ABRUFE) == n and markiert(datei.read_text()) == ["§ 5"]


def test_eine_anlage_ein_ordner(archiv, tmp_path):
    archiv("NBG")
    lesefassung("NBG", "2023-01-01")
    assert [p.name for p in (tmp_path / "recht/20411/NBG").iterdir() if p.name.lower().startswith("an")] == ["Anlage"]


def test_blaettern_nennt_fehlende_seite(archiv, tmp_path):
    archiv("NVwVfG")
    (tmp_path / "seiten" / f"{U(8021)}.json").unlink()
    asyncio.run(S.neu_auswerten("NVwVfG"))
    t = (tmp_path / "stichtag/2022-10-01/NVwVfG.md").read_text()
    assert "Beim Blättern nicht geladen: § 2a NVwVfG" in t and "zwei a mit" in t and "Paragraf drei" in t  # Text kommt aus dem Archiv


# --- Ab-Datum -------------------------------------------------------------------------------
@pytest.fixture
def ab_2023(monkeypatch):
    monkeypatch.setattr(S.ablage, "AB", S.lies_ab("2023-06-01", "NVwVfG=alle"))


def test_ab_datum_archiv(ab_2023, archiv, tmp_path):
    import csv
    alt = tmp_path / "stichtag/2002-01-01/NBG.md"
    alt.parent.mkdir(parents=True)
    alt.write_text("alter Stand")
    n = len(ABRUFE)
    archiv("NBG")
    # Lesefassungen: eine genau zum Ab-Datum, dann jeder spätere Wechsel, keine frühere
    assert sorted(p.parent.name for p in (tmp_path / "stichtag").glob("*/NBG.md")) == ["2023-06-01", "2024-11-12", "2026-06-01"]
    t = (tmp_path / "stichtag/2023-06-01/NBG.md").read_text()
    assert "Text von Paragraf eins" in t and "Neuer Text von Paragraf drei" in t and markiert(t) == []  # gilt seit 1974 bzw. 2009
    # Was vor dem Ab-Datum endete, wird nicht geladen und nicht als fehlend gezählt
    geladen = " ".join(ABRUFE[n:])
    assert not any(U(x) in geladen for x in (7031, 7101, 7102, 7103)) and U(7104) in geladen
    assert S.ARCHIV["fehlende_texte"] == 0 and S.ARCHIV["status"] == "abgeschlossen"
    zeile = next(r for r in csv.DictReader((tmp_path / "index.csv").open(), delimiter=";") if r["dokument_id"] == U(7031))
    assert (zeile["text_vorhanden"], zeile["erfasst"]) == ("0", "0")
    # Alte Lesefassung liegt daneben, gelöscht ist sie nicht
    assert not alt.exists() and (tmp_path / "_vor-ab-datum/2002-01-01/NBG.md").read_text() == "alter Stand"


def test_ab_datum_werkzeuge(ab_2023, archiv):
    aus = asyncio.run(S.wortlaut("NBG", "1", "2023-05-31"))
    assert "erst ab 01.06.2023 erfasst" in aus["fehler"] and "FEHLT" not in str(aus)
    assert "erst ab" in asyncio.run(S.inhalt("NBG", "2001-01-01"))["fehler"]
    assert "erst ab" in asyncio.run(S.lesefassung("NBG", "2001-01-01"))["fehler"]
    assert asyncio.run(S.wortlaut("NBG", "1", "2023-06-01"))["status"] == "text"
    assert asyncio.run(S.wortlaut("NVwVfG", "1", "1977-01-01"))["status"] == "text"      # Ausnahme "alle"
    v = asyncio.run(S.vorschriften())
    assert "erfasst ab 01.06.2023" in v["NBG"] and "erfasst" not in v["NVwVfG"]


def test_ab_datum_einstellung():
    ab = S.lies_ab("2015-08-01", " NSchG=2010-08-01, nds. arbzvo-schule = alle,")
    assert ab["NSchG"] == "2010-08-01" and ab["NBG"] == "2015-08-01" and "Nds-ArbZVO-Schule" not in ab
    for standard, einzeln in (("01.08.2015", ""), ("2015-08-01", "NSchG"), ("2015-08-01", "Quatsch=2015-08-01")):
        with pytest.raises(S.Fehler):
            S.lies_ab(standard, einzeln)


def test_sammlung_bei_teilabruf_und_lesefassung(archiv, tmp_path):
    root = tmp_path / "lesefassungen"
    seite = root / "NBG/2023-01-01.md"
    asyncio.run(S.inhalt("NBG", "2023-07-01"))
    assert "(NBG/index.md)" in (root / "index.md").read_text()
    assert "Unvollständig" in seite.read_text()
    asyncio.run(S.wortlaut("NBG", "1", "2023-07-01"))
    assert "Text von Paragraf eins" in seite.read_text()
    lesefassung("NBG", "2023-07-01")
    text = seite.read_text()
    assert "Unvollständig" not in text and "Text der Anlage mit Liste" in text
    assert f"({S.BASIS}/browse/document/{U(7011)})" in text
    assert '(#teil-1)' in text and 'id="teil-1"' in text
    assert not (seite.parent / "2023-07-01.md").exists()


def test_sammlung_wechsel_eines_teils(archiv, tmp_path):
    archiv("NBG")
    ziel = tmp_path / "lesefassungen/NBG"
    alt = (ziel / "2009-04-01.md").read_text()
    neu = (ziel / "2009-07-01.md").read_text()
    assert "bis 2009-06-30" in alt and "(2009-07-01.md)" in alt
    assert "(2009-04-01.md)" in neu and "(2009-07-01.md)" in (ziel / "index.md").read_text()
    assert "Text von Paragraf drei a" not in alt and "Text von Paragraf drei a" in neu
    assert "FEHLT: § 5" in (ziel / "2002-01-01.md").read_text()


def test_siebenter_abschnitt_ist_keine_luecke():
    teile = [{"nummer": f"Abschnitt {i}", "status": "text"} for i in range(1, 7)]
    teile += [{"nummer": nr, "status": "text"} for nr in ("Siebenter Abschnitt", "Achter Abschnitt")]
    assert S.ablage.mit_fehlenden(teile, [], True) == teile
    assert sorted(teile[::-1], key=lambda t: S.ablage.reihenfolge(t["nummer"])) == teile


def test_auswahl_aus_umgebung(monkeypatch):
    liste = S.lies_vorschriften({"VORSCHRIFT_10": f'"Nds. Test-VO|{U(10)}|Titel, mit Komma"',
                                 "VORSCHRIFT_2": f"Neu|{U(2)}|Neue Vorschrift"})
    monkeypatch.setattr(S, "VORSCHRIFTEN", liste)
    assert list(asyncio.run(S.vorschriften())) == ["Neu", "Nds. Test-VO"]
    assert liste[S.kuerzel("nds test vo")] == ("Titel, mit Komma", U(10))
    with pytest.raises(S.Fehler, match="Unbekannte Vorschrift"):
        S.kuerzel("NSchG")


@pytest.mark.parametrize("wert,fehler", [
    ("Test|falsch|Titel", "Dokument-ID"),
    (f"Test|{U(1)}|", "Titel"),
    (f"TEST vo|{U(1)}|Titel", "Doppelte Abkürzung"),
])
def test_ungueltige_vorschrift(wert, fehler):
    with pytest.raises(S.Fehler, match="VORSCHRIFT_09.*" + fehler):
        S.lies_vorschriften({"VORSCHRIFT_01": f"Test-VO|{U(2)}|Titel", "VORSCHRIFT_09": wert})


def test_vorschriftsklassen():
    env = {"NEBENVERORDNUNGEN": "NV| Nds. ArbZVO-Schule"}
    klassen = S.ablage.vorschriftsklassen(env)
    assert S.ablage.klasse(klassen, "Nds-ArbZVO-Schule") == "Nebenverordnung"
    assert S.ablage.klasse(klassen, "NSchG") == "Schwerpunktverordnung"
    with pytest.raises(ValueError):
        S.ablage.vorschriftsklassen(env | {"SCHWERPUNKTVERORDNUNGEN": "NV"})


def test_html_wechsel_und_kennungen(archiv, tmp_path):
    import json
    archiv("NBG")
    ziel = tmp_path / "lesefassungen/NBG"
    alt = (ziel / "2009-04-01.html").read_text()
    neu = (ziel / "2009-07-01.html").read_text()
    assert 'data-bis="2009-06-30"' in alt and 'href="2009-07-01.html"' in alt
    assert "Text von Paragraf drei a" not in alt and "Text von Paragraf drei a" in neu
    assert (tmp_path/"stichtag/2009-07-01/NBG.html").exists()
    assert 'data-status="fehlt"' in (ziel/"2002-01-01.html").read_text()
    stand = next(s for s in json.loads((ziel/"staende.json").read_text())["staende"] if s["von"]=="2009-07-01")
    for cid,key in stand["anker"].items():
        assert f'id="{key}"' in neu and f'data-cite-id="{cid}"' in neu
    assert f'data-uebersicht="{stand["id"]}"' in neu


def test_html_teil_und_fussnote():
    from bs4 import BeautifulSoup
    import lesehtml
    s = S.Seite(id=U(1))
    S._wortlaut(BeautifulSoup('<article><p>Beispiel <a href="#f">1</a></p><p id="f">Fußnote</p>'
                  '<a href="javascript:alert(1)">kein Skript</a><a href="https://quelle.example/a.pdf">PDF</a></article>',"html.parser").article,s)
    assert f'href="#fn-{U(1)}-f"' in s.html and f'id="fn-{U(1)}-f"' in s.html
    assert "javascript" not in s.html and "a.pdf" in s.html
    assert lesehtml.anker("Anlage")=="anlage"
    assert S.ablage.html_teil({"nummer":"3","ueberschrift":"Abschnitt 3 X"})=="Abschnitt 3"


@pytest.mark.parametrize("zusatz", [", Muster", " (weggefallen)"])
def test_anlage_ohne_tabellenlink(archiv, monkeypatch, zusatz):
    ueb = S.VORSCHRIFTEN["NSchG"][1]
    raw = SEITEN[ueb].replace("</table>", "<tr><td>Muster</td><td> Anlage </td></tr></table>",1)
    raw = raw.replace("<main>",f'<a href="{S.BASIS}/browse/document/{U(987)}">Anlage NSchG{zusatz}</a><main>')
    monkeypatch.setitem(SEITEN,ueb,raw)
    _,_,teile,_=asyncio.run(S.uebersicht("NSchG",date(2016,3,15)))
    assert any(t["nummer"]=="Anlage" and t["pfad"]==U(987) for t in teile)


def test_archiv_html_exakter_tag(archiv,tmp_path):
    archiv("NBG")
    stand = tmp_path/"lesefassungen/NBG/staende.json"
    alt = stand.read_bytes()
    n = len(ABRUFE)
    aus = asyncio.run(S.archiv_html("NBG","2009-07-02","§ 3a"))
    assert "Text von Paragraf drei a" in aus["html"]
    assert aus["cite_id"] and aus["id"] and aus["uebersicht_id"]
    assert (tmp_path/"stichtag/2009-07-02/NBG.html").exists()
    assert stand.read_bytes()==alt and len(ABRUFE)==n
    assert "fehler" in asyncio.run(S.archiv_html("NBG","1890-01-01"))


def test_abgleich_uebersicht_und_cache(archiv, tmp_path):
    import json
    archiv("NBG")
    for p in (tmp_path/"seiten").glob("*.json"):
        d=json.loads(p.read_text())
        d["zeit"]=0
        p.write_text(json.dumps(d))
    anfang=len(ABRUFE)
    asyncio.run(S._archivieren(["NBG"], abgleich=True))
    assert S.ARCHIV["abgleich"]["NBG"]["teile_aus_cache"]
    assert len(ABRUFE)==anfang+1


def test_archiv_html_absatz_und_tabelle(archiv,tmp_path):
    archiv("NSchG")
    d=asyncio.run(S.archiv_html("NSchG","2014-03-15","1"))
    assert 'id="paragraf-1-absatz-1"' in d["html"]
    assert 'href="#paragraf-6a"' in d["html"]
    assert 'colspan="2"' in asyncio.run(S.archiv_html("NSchG","2014-03-15","6a"))["html"]
    assert "FEHLT" in asyncio.run(S.archiv_html("NSchG","2014-03-15"))["html"]


def test_abgleich_mit_nur_dokumentcache(archiv):
    archiv("NSchG")
    # Vorherige Serverversionen speicherten teilweise nur die Start-ID.
    S._ablage("cite/"+U(500)).unlink(missing_ok=True)
    asyncio.run(S._archivieren(["NSchG"],abgleich=True))
    assert S.ARCHIV["abgleich"]["NSchG"]["teile_aus_cache"]


def test_leere_quellseite_ist_keine_fassung(tmp_path):
    seite=S.Seite(id=U(1),cite=U(2),roh="<article></article>",nummer="12345")
    f=S.Fassung(U(1),date(2020,1,1),None,"aktuelle")
    with pytest.raises(ValueError,match="Kein Wortlaut"):
        S.ablage.speichern(tmp_path,"Test","Titel",seite,f,"3")
    assert (tmp_path/"roh"/(U(1)+".html")).read_text()==seite.roh
    assert not list(tmp_path.rglob("*.md"))


def test_wegfall_ausserhalb_uebersicht(archiv,tmp_path):
    import json
    archiv("NBG")
    basis=S.ablage.verzeichnis(tmp_path,"NBG")
    anlage=basis/"Anlage"
    meta=json.loads((anlage/"teil.json").read_text())
    f=meta["fassungen"][-1]
    datei=anlage/(f["von"]+"_"+f["id"]+".md")
    datei.write_text(datei.read_text().split("\n---\n\n")[0]+"\n---\n\n(weggefallen)\n")
    for p in (basis/"uebersicht").glob("*.json"):
        d=json.loads(p.read_text())
        if "teile" in d:
            d["teile"]=[t for t in d["teile"] if not t["nummer"].startswith("Anlage")]
            p.write_text(json.dumps(d))
    x=asyncio.run(S.archiv_html("NBG","2024-11-12","Anlage"))
    assert x["status"]=="gilt_nicht" and x["id"]==f["id"] and "Wegfall" in x["grund"]
