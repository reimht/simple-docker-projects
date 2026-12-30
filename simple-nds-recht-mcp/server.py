"""ni-recht-mcp: niedersächsisches Schulrecht zu einem Stichtag, als schlanker MCP-Server.

Grundsatz: lieber eine sichtbare Lücke melden als einen falschen Text liefern.
Aufbau: 1 Einstellungen, 2 Abruf, 3 Parser, 4 Stichtag, 5 Werkzeuge, 6 Lesefassung, 7 Start
"""
import asyncio, hashlib, hmac, base64, html, json, os, re, time
from contextvars import ContextVar
from email.utils import parsedate_to_datetime
import ablage
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import httpx2 as httpx
from bs4 import BeautifulSoup, NavigableString
from bs4.element import PreformattedString
from mcp.server import MCPServer
from mcp.server.transport_security import TransportSecuritySettings
from mcp.types import ToolAnnotations
from starlette.requests import Request
from starlette.responses import HTMLResponse, PlainTextResponse, RedirectResponse

# --- 1 Einstellungen --------------------------------------------------------
BASIS = ablage.BASIS
if not BASIS:
    raise SystemExit("NI_RECHT_BASIS_URL fehlt. Bitte die Basisadresse in data/config/.env eintragen.")
TOKEN = os.environ.get("TOKEN", "")
DATEN = Path(os.environ.get("DATEN", "/daten/recht"))
PAUSE = max(1.0, float(os.environ.get("PAUSE", "1")))  # Sekunden zwischen zwei Abrufen
FRISCH = 24 * 3600          # aktuelle Seiten nach einem Tag neu holen
FRISCH_ALT = 90 * 24 * 3600  # alte Fassungen ändern sich praktisch nicht
MAX_ZEICHEN = 20000         # je Antwort, der Rest kommt über ab_zeichen

# Ab-Datum: Frühere Stichtage beantwortet der Server nicht. Einstellbar in data/config/.env, siehe LIESMICH.md.
AB_STANDARD = "2015-08-01"
# (Start-Adresse, Stichtag, erwartete Fassung): von Hand im Portal nachgesehen
SELBSTTEST = [
    ("§ 61 NSchG", "cite/505e709b-103c-394e-a555-423eb455b126", "2014-03-15", "895936af-cc9b-3519-a0b1-3533d87ea596"),
    ("Abschnitt 5 SchrARdErl", "cite/4a7181c7-59dd-34b4-ae25-68c395fa0ef0", "2025-11-19", "4e7aa872-aa16-3a44-a0ae-e4115b642a8b"),
    ("Abschnitt 5 SchrARdErl", "cite/4a7181c7-59dd-34b4-ae25-68c395fa0ef0", "2025-11-20", "60140426-4f79-3721-af84-4d5a8d78dc52"),
    # Das Portal widerspricht sich hier selbst: Die alte Seite nennt sich "aktuelle Fassung"
    ("§ 133 NBG", "cite/0889157d-3c09-3cce-bdd3-70f897137fed", "2026-05-31", "43c529d3-f881-33a7-9249-ffb13a617958"),
]


class Fehler(Exception):
    """Fehler mit einer Meldung, die Mensch und KI verstehen."""


class GiltNicht(Fehler):
    """Am Stichtag galt keine Fassung dieses Teils. Das ist eine Auskunft und keine Lücke."""


class Stoerung(Fehler):
    """Das Portal antwortet gerade nicht oder will nicht: nicht weiter anklopfen."""


# --- 2 Abruf: einzeln, langsam, mit Zwischenspeicher -------------------------
UUID = r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}"
RE_PFAD = re.compile(rf"(?:cite/)?{UUID}")
_schloss = asyncio.Lock()
_stand = {"zuletzt": 0.0, "gesperrt_bis": 0.0, "abrufe": 0}
_bestand = ContextVar("bestand", default=False)
_nur_cache = ContextVar("nur_cache", default=False)
_archiv = ContextVar("archiv", default=False)


def _wartezeit(wert):
    if not wert:
        return 0
    try:
        return int(wert) if wert.isdigit() else parsedate_to_datetime(wert).timestamp() - time.time()
    except (ValueError, OverflowError, TypeError):
        return 0


def _sperre(bis):
    _stand["gesperrt_bis"] = bis
    ablage.schreiben(DATEN / "abrufpause", str(bis))


def _ablage(pfad):
    return DATEN / "seiten" / (pfad.replace("/", "-") + ".json")


async def hole(pfad: str, neu=False) -> dict:
    """Holt eine Dokumentseite. pfad ist '<ID>' oder 'cite/<ID>', sonst nichts."""
    if not RE_PFAD.fullmatch(pfad):
        raise Fehler("Ungültige ID. Erlaubt ist nur '<ID>' oder 'cite/<ID>'.")
    datei = _ablage(pfad)
    async with _schloss:
        await asyncio.sleep(0)  # auch bei vielen Treffern im Zwischenspeicher erreichbar bleiben
        alt = json.loads(datei.read_text("utf-8")) if datei.exists() else None
        if _nur_cache.get():
            if alt:
                return alt
            raise Fehler("Diese Fassung fehlt im lokalen Cache.")
        if alt and not neu:
            frist = FRISCH_ALT if alt.get("alte_fassung") else FRISCH
            if _bestand.get() or time.time() - alt["zeit"] < frist:
                return alt
        pause = DATEN / "abrufpause"
        if pause.exists():
            _stand["gesperrt_bis"] = max(_stand["gesperrt_bis"], float(pause.read_text()))
        if time.time() < _stand["gesperrt_bis"]:
            raise Stoerung("Abrufpause bis " + datetime.fromtimestamp(_stand["gesperrt_bis"], ZoneInfo("Europe/Berlin")).isoformat(timespec="seconds"))
        antwort = await _anfrage(f"{BASIS}/browse/document/{pfad}")
        seite = {"pfad": pfad, "url": str(antwort.url), "zeit": time.time(), "html": antwort.text}
        geparst = parse(seite)
        seite["alte_fassung"] = any(f.id == geparst.id and f.art == "alte" for f in geparst.fassungen)
        if alt and not pfad.startswith("cite/"):
            vorher = parse(alt).text
            if vorher and geparst.text != vorher:  # gleiche ID, anderer Text: darf nicht unbemerkt bleiben
                with (DATEN / "warnungen.txt").open("a", encoding="utf-8") as f:
                    f.write(f"{datetime.now():%Y-%m-%d %H:%M} Text zu ID {pfad} hat sich geändert\n")
        datei.parent.mkdir(parents=True, exist_ok=True)
        temp = datei.with_suffix(".tmp")
        temp.write_text(json.dumps(seite, ensure_ascii=False), "utf-8")
        temp.replace(datei)
        return seite


async def _anfrage(url):
    grund = ""
    for versuch in range(3):
        pause = max(PAUSE, 10 if _archiv.get() else 1)
        await asyncio.sleep(max(0, _stand["zuletzt"] + pause * (1 + 2 * versuch) - time.time()))
        _stand["zuletzt"], _stand["abrufe"] = time.time(), _stand["abrufe"] + 1
        try:
            async with httpx.AsyncClient(timeout=20, follow_redirects=True) as c:
                r = await c.get(url, headers={"User-Agent": "ni-recht-mcp/1.0 (privates Lesewerkzeug)", "Accept": "text/html"})
        except httpx.HTTPError as e:
            grund = f"Verbindungsfehler ({type(e).__name__})"
            continue
        if not str(r.url).startswith(BASIS + "/"):
            raise Fehler(f"Das Portal leitet auf eine fremde Adresse um: {r.url.host}")
        warten = _wartezeit(r.headers.get("Retry-After"))
        if r.status_code in (401, 403, 429) or (r.status_code == 503 and warten > 0):
            _sperre(time.time() + max(3600, warten))
            raise Stoerung(f"Das Portal meldet Status {r.status_code}. Abrufpause für mindestens eine Stunde.")
        if r.status_code == 200:
            return r
        grund = f"Status {r.status_code}"
        if r.status_code < 500:
            raise Fehler(f"Diese Seite liefert das Portal nicht: {grund}")
    raise Stoerung(f"Das Portal ist nicht erreichbar: {grund}")


# --- 3 Parser: orientiert sich an Adressen und Beschriftungen, nicht am Layout --
RE_DOK = re.compile(rf"/browse/document/({UUID})(?:[/?#].*)?$")
RE_CITE = re.compile(rf"/browse/document/cite/({UUID})")
_TAG = r"(\d{1,2}\.\s?\d{1,2}\.\s?\d{4})"
RE_FASSUNG = re.compile(rf"(?:ab\s+)?{_TAG}(?:\s*(?:-|bis)\s*{_TAG})?\s*\(?\s*(aktuelle|alte|zukünftige)\s+Fassung\s*\)?", re.I)
RE_BEREICH = re.compile(r"(?:§§?\s*)?(\d+) ?[a-z]? ?(bis|-|und) ?(\d+) ?[a-z]?", re.I)  # "1 bis 31", "176 und 177"
RE_REDANM = re.compile(r"^(?:\(?[\d*]+\)?\s*)?Red\. ?Anm\.")
BLOCK = {"p", "div", "li", "dd", "dt", "aside", "footer", "section", "tr", "td", "th", "h2", "h3", "h4", "h5"}
ERLAUBT = BLOCK - {"div", "aside", "footer", "section"} | {"ul", "ol", "dl", "table", "thead", "tbody", "caption", "sup", "sub", "strong", "b", "em", "i", "u"}


@dataclass
class Fassung:
    id: str
    von: date
    bis: date | None
    art: str

    def __str__(self):
        return f"{self.von:%d.%m.%Y} bis {self.bis:%d.%m.%Y}" if self.bis else f"ab {self.von:%d.%m.%Y}"


@dataclass
class Seite:
    roh: str = ""
    id: str = ""
    cite: str = ""
    titel: str = ""
    abkuerzung: str = ""
    nummer: str = ""
    fassungen: list = field(default_factory=list)
    text: str = ""
    html: str = ""
    teile: list = field(default_factory=list)       # aus der Inhaltsübersicht
    bereiche: list = field(default_factory=list)    # Zeilen wie "1 bis 31": Überschriften, keine Teile
    nachbarn: list = field(default_factory=list)    # voriger und nächster Teil derselben Vorschrift
    widerspruch: str = ""                           # Das Portal nennt für diese Fassung zwei Zeiträume
    warnungen: list = field(default_factory=list)


def glatt(s):
    """Vereinheitlicht Leerzeichen, Trennzeichen und Striche."""
    s = re.sub(r"[\u00ad\u200b\ufeff]", "", s).replace("\u2013", "-").replace("\u2212", "-")
    return re.sub(r"\s+", " ", s).strip()


def txt(k):
    return glatt(k.get_text(" ", strip=False)) if k else ""


def _datum(s):
    return datetime.strptime(s.replace(" ", ""), "%d.%m.%Y").date()


def parse(roh: dict) -> Seite:
    suppe, s = BeautifulSoup(roh["html"], "html.parser"), Seite(roh=roh["html"])
    # ID auf zwei Wegen: Adresse nach der Umleitung und Feld "ausgewählten Stand teilen"
    aus_url = RE_DOK.search(roh["url"])
    felder = [str(f.get("value") or f.string or "") for f in suppe.find_all(["input", "textarea"])]
    aus_feld = next((m[1] for f in felder if (m := RE_DOK.search(f))), "")
    s.id = aus_url[1] if aus_url else aus_feld
    if aus_url and aus_feld and aus_url[1] != aus_feld:
        s.warnungen.append("Adresse und Teilen-Feld nennen verschiedene IDs")
    s.cite = next((m[1] for f in felder if (m := RE_CITE.search(f))), "")
    if not s.cite and (m := RE_CITE.search(roh["url"]) or re.search(rf"cite/({UUID})", roh["pfad"])):
        s.cite = m[1]

    artikel = next((a for a in suppe.find_all("article") if a.find("h1")), None)
    if artikel is None:  # Ersatzweg: kleinster Bereich mit Überschrift, "Bibliographie" und Text
        marke = suppe.find(lambda t: t.name in ("h2", "h3") and txt(t) == "Bibliographie")
        kopf_ = next((p for p in marke.parents if p.find("h1")), None) if marke else None
        artikel = next((p for p in marke.parents if p.find("h1") and len(txt(p)) > len(txt(kopf_)) + 15), None) if marke else None
        if artikel is not None:
            s.warnungen.append("Kein <article> gefunden, Ersatzweg benutzt")
    s.fassungen = _fassungen(suppe, s)
    if artikel is None:
        s.warnungen.append("Kein Dokumenttext erkannt")
        return s

    s.titel = txt(artikel.find("h1"))
    kopf = _bibliographie(artikel)
    s.abkuerzung = re.sub(r",\s?NI$", "", kopf.get("Amtliche Abkürzung") or kopf.get("Redaktionelle Abkürzung") or "")
    s.nummer = re.sub(r"\D", "", kopf.get("Gliederungs-Nr.", ""))
    if not kopf:
        s.warnungen.append("Bibliographie nicht erkannt")
    s.teile, s.bereiche = _teile(artikel)
    if s.abkuerzung:
        muster, gesehen = re.compile(rf"(?<![\w-]){re.escape(s.abkuerzung)}(?![\w-])"), {s.id}
        # Nur "voriger/nächster Teil" vor dem Text. Links dahinter sind Zitierungen, die quer durch das Recht springen.
        for a in reversed(artikel.find_all_previous("a", href=RE_DOK)):
            id_ = RE_DOK.search(a["href"])[1]
            if id_ not in gesehen and muster.search(txt(a)):
                gesehen.add(id_)
                s.nachbarn.append({"titel": txt(a), "pfad": id_})
    _wortlaut(artikel, s)
    weggefallen = "weggefallen" in (s.titel + s.text).lower()
    if weggefallen and not s.text:
        s.html = s.text = "(weggefallen)"
    if len(s.text) < 15 and not weggefallen:
        s.warnungen.append("Wortlaut fehlt oder ist auffällig kurz")
    return s


def _fassungen(suppe, s):
    fs, ohne_id = {}, []
    for knoten in suppe.find_all(string=re.compile(r"Fassung")):
        traeger = knoten.parent
        m = RE_FASSUNG.fullmatch(txt(traeger))
        while not m and traeger.parent is not None and len(txt(traeger)) < 60:
            traeger = traeger.parent
            m = RE_FASSUNG.fullmatch(txt(traeger))
        if not m:
            continue
        try:
            f = Fassung("", _datum(m[1]), _datum(m[2]) if m[2] else None, m[3].lower())
        except ValueError:
            continue
        # ID: umgebender Link, sonst einziger Link im selben Listeneintrag
        link = traeger if traeger.name == "a" else traeger.find_parent("a") or traeger.find("a", href=RE_DOK)
        if not link and (li := traeger.find_parent("li")) and len(li.find_all("a", href=RE_DOK)) == 1:
            link = li.find("a", href=RE_DOK)
        if link and (d := RE_DOK.search(link.get("href") or "")):
            f.id = d[1]
            fs.setdefault(f.id, f)
        else:
            ohne_id.append(f)
    # Die Anzeige ohne Link beschreibt die geöffnete Fassung
    for f in ohne_id:
        if s.id and s.id not in fs and not any((f.von, f.bis) == (g.von, g.bis) for g in fs.values()):
            f.id = s.id
            fs[s.id] = f
    liste = sorted(fs.values(), key=lambda f: f.von)
    if not liste:
        s.warnungen.append("Versionsverlauf nicht erkannt")
    for a, b in zip(liste, liste[1:]):
        if a.bis is None and a.von < b.von:
            a.bis = b.von - timedelta(days=1)
        if a.bis and b.von != a.bis + timedelta(days=1):
            art = "überschneiden sich" if b.von <= a.bis else "haben eine Lücke"
            s.warnungen.append(f"Zeiträume {art}: {a} / {b}")
    return liste


def _bibliographie(artikel):
    kopf = {}
    for name in ("Titel", "Amtliche Abkürzung", "Redaktionelle Abkürzung", "Normtyp", "Normgeber", "Gliederungs-Nr."):
        for k in artikel.find_all(["dt", "th", "span", "strong", "div"]):
            if txt(k).rstrip(":") == name and (wert := k.find_next_sibling()):
                kopf[name] = txt(wert)
                break
    return kopf


def _teile(artikel):
    """Liest die Inhaltsübersicht: Tabellenzeilen mit cite-Link in der letzten Zelle.
    Zeilen für mehrere Paragrafen ("1 bis 31") sind Gliederung und kommen getrennt zurück."""
    teile, bereiche = [], []
    for tr in artikel.find_all("tr"):
        zellen = tr.find_all(["td", "th"], recursive=False)
        if len(zellen) < 2 or tr.find("tr"):
            continue
        titel = re.sub(r"\s*\(?\d*\*?\)$", "", txt(zellen[0])) if zellen[0].find("a") else txt(zellen[0])
        links = zellen[-1].find_all("a", href=RE_CITE)
        if m := RE_BEREICH.fullmatch(txt(zellen[-1])):
            von, bis = int(m[1]), int(m[3])
            bereiche.append({"nummer": m[0], "titel": titel, "zahlen": [von, bis] if m[2].lower() == "und" else list(range(von, bis + 1))})
            continue
        for a in links:
            teile.append({"nummer": txt(a), "titel": titel, "pfad": "cite/" + RE_CITE.search(a["href"])[1]})
        if not links and re.fullmatch(r"\d+ ?[a-z]?|Anlage(?: \d+ ?[a-z]?)?", nr := txt(zellen[-1])):
            teile.append({"nummer": nr, "titel": titel, "pfad": ""})  # ohne Link: als Lücke melden
    return teile, bereiche


def _wortlaut(artikel, s):
    a = BeautifulSoup(str(artikel), "html.parser").find()
    for k in a.find_all(["script", "style", "button", "form", "svg", "nav", "template", "noscript", "iframe", "h1"]):
        k.decompose()
    for k in a.find_all("dl"):
        if "Normgeber" in (t := txt(k)) and "Gliederungs-Nr." in t:
            k.decompose()
    for k in a.find_all(["h2", "h3"]):
        if txt(k) == "Bibliographie":
            k.decompose()
    # Redaktionelle Anmerkungen weglassen. Im Zweifel bleibt der Block stehen.
    ziele = {l["href"][1:] for l in a.find_all("a", href=re.compile("^#."))}
    weg, anzahl = set(), 0
    for k in a.find_all(list(BLOCK)):
        if k.decomposed or not RE_REDANM.match(txt(k)):
            continue
        if k.get("id") in ziele or not k.find(list(BLOCK)):
            weg |= {k.get("id")} | {x["id"] for x in k.find_all(id=True)}
            k.decompose()
            anzahl += 1
    for l in a.find_all("a", href=re.compile("^#.")):
        if l["href"][1:] in weg:
            l.decompose()
    if anzahl:
        s.warnungen.append(f"{anzahl} redaktionelle Anmerkung(en) weggelassen")
    for b in a.find_all(["img", "math", "object", "canvas"]):
        b.replace_with("[Bild oder Formel: bitte im Original ansehen]")
        s.warnungen.append("Enthält ein Bild oder eine Formel, siehe Original")
    # Nur lokale Fußnotenziele übernehmen. Präfix verhindert Kollisionen zwischen Teilen.
    ids = {x["id"] for x in a.find_all(id=True) if x["id"] in ziele and re.fullmatch(r"[\w.-]+",x["id"])}
    s.html = _sauber(a, {i: f"fn-{s.id}-{i}" for i in ids})
    s.text = _klartext(s.html)


def _sauber(k, anker=None):
    """Nur harmlose Formatierung übernehmen, alles andere auf reinen Text eindampfen."""
    anker = anker or {}
    aus = []
    for c in k.children:
        if getattr(c, "attrs", None) and c.get("id") in anker:
            aus.append(f'<span id="{anker[c["id"]]}"></span>')
        if isinstance(c, PreformattedString):  # Kommentare usw.
            continue
        if isinstance(c, NavigableString):
            aus.append(html.escape(re.sub(r"\s+", " ", c.replace("\u00ad", "").replace("\u200b", ""))))
        elif c.name == "br":
            aus.append("<br>")
        elif c.name in ERLAUBT:
            attr = "".join(f' {n}="{c[n]}"' for n in ("colspan", "rowspan") if str(c.get(n, "")).isdigit())
            aus.append(f"<{c.name}{attr}>{_sauber(c, anker)}</{c.name}>")
        elif c.name == "a" and (ziel := c.get("href","")).startswith("#") and ziel[1:] in anker:
            aus.append(f'<a href="#{anker[ziel[1:]]}">{_sauber(c, anker)}</a>')
        elif c.name == "a" and re.fullmatch(r"https://[a-zA-Z0-9.-]+/[a-zA-Z0-9_./%-]+\.pdf", c.get("href",""), re.I):
            aus.append(f'<a href="{c["href"]}">{_sauber(c, anker)}</a>')
        elif c.name == "a" and (m := RE_CITE.search(c.get("href") or "")):
            aus.append(f'<a href="{BASIS}/browse/document/cite/{m[1]}" title="Das Portal, heutige Fassung">{_sauber(c, anker)}</a>')
        else:
            aus.append(_sauber(c, anker) + ("\n" if c.name in BLOCK else ""))
    return "".join(aus)


def _klartext(h):
    h = re.sub(r"\s+", " ", h)
    h = re.sub(r"<sup>\s*(\d+)\s*</sup>\s*", r"\1 ", h)          # Satznummern lesbar halten
    h = re.sub(r"</t[dh]>\s*(?=<t[dh])", " | ", h)
    h = re.sub(r"<br>|</?(?:p|li|dt|tr|table|ul|ol|dl|h[2-5]|caption)\b[^>]*>", "\n", h)
    t = html.unescape(re.sub(r"<[^>]+>", "", h))
    t = re.sub(r"[ \t]*\n\s*", "\n", re.sub(r"[ \t]+", " ", t)).strip()
    return re.sub(r"(?m)^((?:\d+\s?[a-z]?\.|[a-z]{1,2}\)|-|•))\n", r"\1 ", t)  # "1." und Text in eine Zeile


# --- 4 Stichtag: Fassung wählen und danach noch einmal prüfen -----------------
def tag_aus(stichtag: str) -> date:
    if not stichtag:
        return datetime.now(ZoneInfo("Europe/Berlin")).date()
    for muster in ("%Y-%m-%d", "%d.%m.%Y"):
        try:
            return datetime.strptime(stichtag.strip(), muster).date()
        except ValueError:
            pass
    raise Fehler("Stichtag bitte als JJJJ-MM-TT oder TT.MM.JJJJ angeben.")


def lies_ab(standard: str, einzeln: str) -> dict:
    """Ab-Datum je Vorschrift. standard: Datum oder "alle". einzeln: "NSchG=2010-08-01,NBG=alle"."""
    datum = lambda wert: "" if wert.strip().lower() == "alle" else str(date.fromisoformat(wert.strip()))
    try:
        ab = dict.fromkeys(VORSCHRIFTEN, datum(standard))
        for eintrag in filter(str.strip, einzeln.split(",")):
            kurz, _, wert = eintrag.partition("=")
            ab[kuerzel(kurz)] = datum(wert)
    except ValueError:
        raise Fehler("Ab-Datum bitte als JJJJ-MM-TT oder 'alle' angeben. "
                     "Beispiel: AB_DATUM=2015-08-01 und AB_DATUM_EINZELN=NSchG=2010-08-01,NBG=alle") from None
    return {ablage.name(k): v for k, v in ab.items() if v}


def pruefe_ab(kurz, tag):
    if (ab := ablage.AB.get(ablage.name(kurz))) and str(tag) < ab:
        raise Fehler(f"{kurz} ist hier erst ab {date.fromisoformat(ab):%d.%m.%Y} erfasst, gefragt ist {tag:%d.%m.%Y}. "
                     "Das ist so eingestellt und sagt nichts darüber, was damals galt. Ändern: AB_DATUM in data/config/.env.")


def waehle(fassungen, tag):
    passend = [f for f in fassungen if f.von <= tag and (f.bis is None or f.bis >= tag)]
    return max(passend, key=lambda f: f.von, default=None)


async def fassung_laden(s: Seite, f: Fassung) -> Seite:
    """Lädt Fassung f. Ihr Zeitraum kommt aus dem Versionsverlauf von s, der heutigen Fassung desselben Teils."""
    verlauf, cite = s.fassungen, s.cite
    if f.id != s.id:
        s = parse(await hole(f.id))
        if s.id != f.id:
            raise Fehler("Das Portal liefert eine andere Fassung als angefordert")
        if cite and s.cite and s.cite != cite:
            raise Fehler("Die Fassung gehört im Portal zu einem anderen Teil")
        eigene = next((g for g in s.fassungen if g.id == s.id), None)
        if eigene is None:
            s.warnungen.append("Zeitraum auf der Seite nicht noch einmal bestätigt")
        elif eigene.von != f.von:
            raise Fehler(f"Zeitraum widersprüchlich: Liste {f}, Seite {eigene}")
        elif eigene.bis != f.bis:
            # Der Text ist über die ID eindeutig, nur das Ende ist strittig (§ 133 NBG). Text behalten, Widerspruch zeigen.
            s.widerspruch = f"Das Portal widerspricht sich beim Zeitraum: Die Seite selbst nennt „{eigene}“, der Versionsverlauf der heutigen Fassung „{f}“. Verwendet wird der Versionsverlauf."
            s.warnungen.append(s.widerspruch)
    s.fassungen = verlauf
    return s


async def fassung_am(pfad: str, tag: date) -> tuple[Seite, Fassung]:
    """Öffnet die Fassung, die am Stichtag galt."""
    s = parse(await hole(pfad))
    if s.cite and not any(f.art == "aktuelle" for f in s.fassungen):  # alte Fassung geöffnet: zur aktuellen
        s = parse(await hole("cite/" + s.cite))
    f = waehle(s.fassungen, tag)
    if f is None:
        if not s.fassungen:
            raise Fehler("Versionsverlauf nicht erkannt")
        luecke, grund = ablage.ohne_fassung([(x.von, x.bis) for x in s.fassungen], tag)
        raise (Fehler if luecke else GiltNicht)(grund)
    return await fassung_laden(s, f), f


def _norm(kurz):
    return re.sub(r"[^a-z0-9]", "", kurz.lower())


def lies_vorschriften(umgebung):
    """Nummerierte Einträge in der Reihenfolge ihrer Nummer übernehmen."""
    liste, gesehen = {}, {}
    eintraege = []
    for key, wert in umgebung.items():
        if key.startswith("VORSCHRIFT_"):
            if not re.fullmatch(r"VORSCHRIFT_[0-9]+", key):
                raise Fehler(f"{key}: Nummer erwartet, z. B. VORSCHRIFT_01.")
            eintraege.append((int(key.split("_")[1]), key, wert.strip()))
    for _, key, wert in sorted(eintraege):
        # Bei --env-file können die äußeren Anführungszeichen erhalten bleiben.
        if len(wert) >= 2 and wert[0] == wert[-1] and wert[0] in ('"', "'"):
            wert = wert[1:-1]
        felder = [teil.strip() for teil in wert.split("|")]
        if len(felder) != 3 or not all(felder):
            raise Fehler(f"{key}: Abkürzung|Dokument-ID|Titel erwartet.")
        kurz, uid, titel = felder
        if not _norm(kurz) or any(c in kurz for c in "/?#%\\"):
            raise Fehler(f"{key}: Ungültige Abkürzung.")
        if _norm(kurz) in gesehen:
            raise Fehler(f"{key}: Doppelte Abkürzung {kurz} wie in {gesehen[_norm(kurz)]}.")
        if not re.fullmatch(UUID, uid.lower()):
            raise Fehler(f"{key}: Ungültige Dokument-ID der Übersicht.")
        gesehen[_norm(kurz)] = key
        liste[kurz] = (titel, uid.lower())
    if not liste:
        raise Fehler("Keine Vorschrift aktiv. VORSCHRIFT_01 in data/config/.env eintragen.")
    return liste


def kuerzel(name: str) -> str:
    for k in VORSCHRIFTEN:
        if _norm(k) == _norm(name):
            return k
    raise Fehler(f"Unbekannte Vorschrift '{name}'. Bekannt: {', '.join(VORSCHRIFTEN)}")


async def uebersicht(kurz: str, tag: date) -> tuple[Seite, Fassung, list, list]:
    """Übersicht und Teile einer Vorschrift am Stichtag.

    Das Portal hat drei Arten von Übersichten: mit jedem Paragrafen, nur mit Bereichen ("1 bis 31", NSchG 2002 bis 2007)
    oder ohne Teile (NSchG 2001, NVwVfG, EB-BbS). In den letzten beiden Fällen kommen die Teile aus anderen
    Übersichten oder vom Blättern und tragen das Kennzeichen "ersatz": Ob sie am Stichtag galten, zeigt erst ihr Verlauf.
    """
    heute = parse(await hole(VORSCHRIFTEN[kurz][1]))
    if heute.cite:  # Nur die cite-Adresse führt sicher zur heutigen Fassung. Die Seite selbst kann das falsch angeben.
        try:
            heute = parse(await hole("cite/" + heute.cite))
        except Stoerung:
            raise
        except Fehler:
            if not _nur_cache.get():
                raise
    f = waehle(heute.fassungen, tag)
    if f is None:
        s, f = await fassung_am(heute.id, tag)  # meldet den Grund
    s = await fassung_laden(heute, f)
    ablage.speichern(DATEN, kurz, VORSCHRIFTEN[kurz][0], s, f, "Übersicht")
    teile = [dict(t) for t in s.teile] if any(t["pfad"] for t in s.teile) else []  # Tabelle ganz ohne Links (EB-BbS) hilft nicht
    warnungen = list(s.warnungen)
    for t in teile:
        if not t["pfad"] and t["nummer"].startswith("Anlage") and heute.abkuerzung:
            titel = t["nummer"] + " " + heute.abkuerzung
            kandidaten = {n["pfad"] for n in heute.nachbarn if n["titel"].split(",")[0].removesuffix(" (weggefallen)") == titel}
            if len(kandidaten) == 1:
                t.update(pfad=kandidaten.pop(), hinweis="Link zur Anlage aus der Portalnavigation")
    offen = [t for t in teile if not t["pfad"]]
    if offen or s.bereiche or not teile:
        ersatz = await _andere_uebersichten(kurz, heute, f)
        if not ersatz and not teile:
            ersatz, hinweis = await _blaettern(heute)
            warnungen += ["Keine Inhaltsübersicht im Portal: Teile durch Blättern ermittelt, früher aufgehobene Teile können fehlen"] + hinweis
        elif s.bereiche or not teile:
            warnungen.append(("Die Übersicht dieses Stands nennt nur Bereiche" if s.bereiche else "Die Übersicht dieses Stands nennt keine Teile")
                             + ": Teile aus anderen Übersichten ermittelt, bis dahin aufgehobene Teile können fehlen")
        nach_name = {ablage.teilname(t["nummer"])[0]: t for t in ersatz}
        for t in offen:
            if e := nach_name.get(ablage.teilname(t["nummer"])[0]):
                t |= {"pfad": e["pfad"], "hinweis": "In der Übersicht dieses Stands ohne Link, Teil über eine andere Übersicht gefunden"}
        if s.bereiche or not teile:
            da = {t["pfad"] for t in teile} | {ablage.teilname(t["nummer"])[0] for t in teile}
            teile += [t | {"ersatz": True} for t in ersatz if t["pfad"] not in da and ablage.teilname(t["nummer"])[0] not in da]
            teile.sort(key=lambda t: ablage.reihenfolge(t["nummer"]))
    if not teile:
        raise Fehler("Keine Teile erkannt. Bitte 'diagnose' mit der ID der Übersicht aufrufen.")
    ablage.ordnung(DATEN, kurz, f, teile, warnungen, s.bereiche)
    return s, f, teile, warnungen


async def _andere_uebersichten(kurz: str, heute: Seite, f: Fassung) -> list:
    """Teile aus den zeitlich nächsten Übersichten (danach und davor), die jeden Teil einzeln nennen, und aus der heutigen."""
    spaeter = [x for x in heute.fassungen if x.von > f.von]
    frueher = [x for x in heute.fassungen if x.von < f.von and ablage.erfasst(kurz, x.bis)][::-1]
    gefunden = {}
    for reihe in (spaeter, frueher, [x for x in heute.fassungen if x.id == heute.id and x.id != f.id]):
        for x in reihe:
            try:
                u = await fassung_laden(heute, x)
            except Stoerung:
                raise
            except Fehler:
                continue
            if any(t["pfad"] for t in u.teile) and not u.bereiche:
                for t in u.teile:
                    if t["pfad"]:
                        gefunden.setdefault(t["pfad"], dict(t))
                break
    return list(gefunden.values())


async def _blaettern(heute: Seite, grenze=400) -> tuple[list, list]:
    """Folgt "voriger/nächster Teil" durch die ganze Vorschrift. Fremde Seiten (Vorschriftenkatalog) zählen nicht."""
    teile, offen, gesehen, hinweise = [], list(heute.nachbarn), {heute.id}, []
    while offen and len(gesehen) < grenze:
        n = offen.pop(0)
        if n["pfad"] in gesehen:
            continue
        gesehen.add(n["pfad"])
        try:
            b = parse(await hole(n["pfad"]))
        except Stoerung:
            raise
        except Fehler as x:
            hinweise.append(f"Beim Blättern nicht geladen: {n['titel']} ({x})")
            continue
        if b.nummer != heute.nummer or not b.cite or not b.fassungen:
            continue
        kopf, _, rest = b.titel.partition(" - ")
        nummer = kopf.replace(heute.abkuerzung, "").replace(",NI", "").replace("(weggefallen)", "")
        teile.append({"nummer": glatt(nummer), "titel": rest, "pfad": n["pfad"]})
        offen += b.nachbarn
    rest = [n for n in offen if n["pfad"] not in gesehen]
    if rest:
        hinweise.append(f"Blättern nach {grenze} Seiten abgebrochen: Teile fehlen")
    return teile, hinweise


def nummer_passt(nummer: str, titel: str) -> bool:
    """§ 6 darf nicht als § 6a oder § 61 durchgehen."""
    n = re.sub(r"\s+", "", nummer.replace("§", "")).lower()
    t = re.sub(r"\s+", " ", titel).lower()
    m = re.match(r"(?:§|art\.|abschnitt|nr\.)\s*(\d+(?: ?[a-z](?![\w]))?)", t)
    if m and re.fullmatch(r"\d+[a-z]?", n):
        return m[1].replace(" ", "") == n
    if re.fullmatch(r"anlage\d+", n) and re.match(r"anlage(?! ?\d)", t):
        return True  # NBG 2023: Die Übersicht sagt "Anlage 1", der Teil heißt "Anlage"
    t = t.replace(" ", "")
    return t.startswith(n) and not (n[-1:].isdigit() and t[len(n):len(n) + 1].isdigit())


async def lade_teil(teil: dict, tag: date, nummer="", kurz="") -> dict:
    """Ergebnis mit status "text", "gilt_nicht" (Grund in hinweis) oder "fehlt" (Grund in fehler).
    Nur "fehlt" ist eine Lücke."""
    e = {"nummer": teil["nummer"], "titel": teil["titel"], "status": "fehlt", "fehler": "", "warnungen": []}
    try:
        if not teil["pfad"]:
            raise Fehler("In der Inhaltsübersicht ohne Link")
        s, f = await fassung_am(teil["pfad"], tag)
        if not s.text:
            raise Fehler("Kein Wortlaut erkannt")
        if teil.get("hinweis"):
            s.warnungen.append(teil["hinweis"])
        if not nummer_passt(teil["nummer"], s.titel):
            s.warnungen.append(f"Überschrift '{s.titel}' passt nicht zur Nummer '{teil['nummer']}'")
        if nummer and s.nummer and s.nummer != nummer:
            s.warnungen.append(f"Andere Gliederungsnummer ({s.nummer}) als die Übersicht ({nummer})")
        if kurz:
            if not nummer_passt(teil["nummer"], s.titel) or (nummer and s.nummer and s.nummer != nummer):
                raise Fehler("Teil oder Gliederungsnummer stimmt nicht mit der Übersicht überein.")
            if s.abkuerzung and s.abkuerzung != kurz:  # NVwVfG hieß früher "Nds. VwVfG". Der Teil steht über die cite-ID fest.
                s.warnungen.append(f"Das Portal nennt für diese Fassung die Abkürzung '{s.abkuerzung}'")
            ablage.speichern(DATEN, kurz, VORSCHRIFTEN[kurz][0], s, f, teil["nummer"])
        e |= {"status": "text", "ueberschrift": s.titel, "gueltig": str(f), "id": s.id, "cite_id": s.cite, "html": s.html, "text": s.text,
              "original": f"{BASIS}/browse/document/{s.id}", "warnungen": s.warnungen}
    except GiltNicht as x:
        e |= {"status": "gilt_nicht", "hinweis": str(x) + ("" if teil.get("ersatz") else " Die Übersicht nennt den Teil bereits oder noch.")}
    except (Fehler, ValueError) as x:
        e["fehler"], e["stoerung"] = str(x), isinstance(x, Stoerung)
    return e


# --- 5 Werkzeuge --------------------------------------------------------------
mcp = MCPServer("ni-recht-mcp", version="1.0", instructions=(
    "Niedersächsisches Schulrecht aus dem Portal zu einem Stichtag. Wortlaut immer unverändert wiedergeben, "
    "Gültigkeitszeitraum und Link nennen, Fehler und Warnungen nie verschweigen, nichts aus dem Gedächtnis ergänzen."))
NUR_LESEN = ToolAnnotations(readOnlyHint=True, openWorldHint=True)


def werkzeug(f):
    """Meldet erwartete Fehler als lesbaren Text statt als Absturz."""
    import functools

    @functools.wraps(f)
    async def huelle(*a, **k):
        try:
            return await f(*a, **k)
        except Fehler as x:
            return {"fehler": str(x)}
    return mcp.tool(annotations=NUR_LESEN, structured_output=False)(huelle)


@werkzeug
async def vorschriften() -> dict:
    """Listet alle Vorschriften, die dieser Server kennt, mit ihrem Kürzel."""
    ab = lambda k: ablage.AB.get(ablage.name(k))
    return {k: v[0] + " · " + ablage.klasse(KLASSEN, k) + (f" (erfasst ab {date.fromisoformat(ab(k)):%d.%m.%Y})" if ab(k) else "") for k, v in VORSCHRIFTEN.items()}


@werkzeug
async def inhalt(vorschrift: str, stichtag: str = "", begriff: str = "") -> dict:
    """Inhaltsübersicht einer Vorschrift am Stichtag (JJJJ-MM-TT, leer = heute).
    Mit begriff nur Treffer: Überschriften immer, Wortlaut nur, wenn die Lesefassung schon geladen ist."""
    kurz, tag = kuerzel(vorschrift), tag_aus(stichtag)
    pruefe_ab(kurz, tag)
    s, f, teile, warnungen = await uebersicht(kurz, tag)
    ablage.zeitraeume(DATEN, kurz, stichtage=False)
    liste = [f"{t['nummer']}: {t['titel']}" for t in teile]
    aus = {"vorschrift": kurz, "stichtag": f"{tag:%d.%m.%Y}", "uebersicht_gueltig": str(f), "anzahl_teile": len(teile),
           "original": f"{BASIS}/browse/document/{s.id}", "warnungen": warnungen}
    if not begriff:
        return aus | {"teile": liste}
    b, auftrag = begriff.lower(), AUFTRAEGE.get((kurz, tag))
    im_text = [f"{e['nummer']}: {e['titel']}" for e in (auftrag["teile"] if auftrag else []) if b in e.get("text", "").lower()]
    return aus | {"treffer_ueberschrift": [z for z in liste if b in z.lower()],
                  "treffer_wortlaut": im_text if auftrag and auftrag["fertig"] else "Lesefassung nicht geladen, Wortlaut nicht durchsucht"}


@werkzeug
async def wortlaut(vorschrift: str, teil: str, stichtag: str = "", ab_zeichen: int = 0, als_html: bool = False) -> dict:
    """Unveränderter Wortlaut eines Paragrafen, Abschnitts oder einer Anlage am Stichtag.
    als_html=true liefert HTML in text. Bei langen Fragmenten alle Stücke vor dem Parsen zusammenfügen.
    teil: Nummer wie in 'inhalt', z. B. '61', '§ 35a', 'Anlage 1'. Lange Texte mit ab_zeichen weiterlesen."""
    kurz, tag = kuerzel(vorschrift), tag_aus(stichtag)
    pruefe_ab(kurz, tag)
    s, _, teile, _ = await uebersicht(kurz, tag)
    norm = lambda x: re.sub(r"[\s§]|abschnitt(?=\s*\d)", "", x.lower())
    gefunden = [t for t in teile if norm(t["nummer"]) == norm(teil)]
    if len(gefunden) != 1:
        raise Fehler(f"'{teil}' ist {'mehrfach' if gefunden else 'nicht'} in der Übersicht von {kurz} am {tag:%d.%m.%Y}. "
                     f"Vorhanden: {', '.join(t['nummer'] for t in teile)}")
    e = await lade_teil(gefunden[0], tag, s.nummer, kurz)
    ablage.zeitraeume(DATEN, kurz, stichtage=False)
    fragment = e.pop("html", None)
    if e["status"] != "text":
        return e | {"stichtag": f"{tag:%d.%m.%Y}"}
    ganz, ab = (fragment if als_html else e["text"]), max(0, ab_zeichen)
    e["format"] = "html" if als_html else "text"
    e["text"] = ganz[ab:ab + MAX_ZEICHEN]
    e |= {"stichtag": f"{tag:%d.%m.%Y}", "zeichen_gesamt": len(ganz)}
    if ab + MAX_ZEICHEN < len(ganz):
        e["weiter_mit_ab_zeichen"] = ab + MAX_ZEICHEN
    return e


@werkzeug
async def archiv_html(vorschrift: str, stichtag: str = "", teil: str = "", ab_zeichen: int = 0) -> dict:
    """Lokale HTML-Lesefassung ohne Portalabruf. Optional ein Teil, z. B. § 61 oder Anlage 2.
    Bei langen Ausgaben alle Stücke mit weiter_mit_ab_zeichen vor der HTML-Auswertung aneinanderfügen."""
    import lesehtml
    kurz, tag = kuerzel(vorschrift), tag_aus(stichtag)
    pruefe_ab(kurz,tag)
    try:
        pfad,auftrag,uid = ablage.zeitraeume(DATEN,kurz,einzeltag=str(tag))
    except (StopIteration,FileNotFoundError,KeyError,ValueError) as exc:
        raise Fehler(f"Kein eindeutiger lokaler Stand für {kurz} am {tag}. Archiv prüfen. {exc}") from exc
    quelle = pfad.read_text()
    teile = auftrag["teile"]
    ergebnis = {"vorschrift":kurz,"stichtag":str(tag),"uebersicht_id":uid,
                "warnungen":auftrag["warnungen"],
                "luecken":[t["teil"] for t in teile if t["status"]=="fehlt"]}
    if teil:
        key = lesehtml.anker(ablage.teilname(teil)[1])
        treffer = [t for t in teile if key==lesehtml.anker(t["teil"]) or teil==t.get("cite_id")
                   or (teil.isdigit() and t["teil"]=="Abschnitt "+teil)]
        if not treffer:
            raise Fehler(f"Teil {teil} ist in der örtlichen Lesefassung vom {tag} nicht aufgeführt")
        if len(treffer)!=1:
            raise Fehler(f"Teil {teil} nicht eindeutig in der örtlichen Lesefassung")
        t = treffer[0]
        if t["status"]!="text":
            kennungen = {k:t[k] for k in ("id","cite_id","original") if k in t}
            return ergebnis | kennungen | {"status":t["status"],"grund":t.get("hinweis") or t["fehler"]}
        key = lesehtml.anker(t["teil"])
        start = quelle.index(f'<article id="{key}"')
        quelle = quelle[start:quelle.index("</article>",start)+len("</article>")]
        ergebnis.update(id=t["id"],cite_id=t["cite_id"],gueltig=t["gueltig"],
                        original=t["original"],warnungen=auftrag["warnungen"]+t["warnungen"])
    ab = max(0,ab_zeichen)
    ergebnis.update(html=quelle[ab:ab+MAX_ZEICHEN],zeichen_gesamt=len(quelle))
    if ab+MAX_ZEICHEN < len(quelle):
        ergebnis["weiter_mit_ab_zeichen"] = ab+MAX_ZEICHEN
    return ergebnis


AUFTRAEGE: dict = {}
_laufend: set = set()


def starte(kurz, tag):
    pruefe_ab(kurz, tag)
    schluessel = (kurz, tag)
    a = AUFTRAEGE.get(schluessel)
    if a:  # mit Lücken nach zehn Minuten neu versuchen, sonst nach einem Tag
        lueckig = a["fehler"] or any(t["fehler"] for t in a["teile"])
        if not a["fertig"] or time.time() - a["zeit"] < (600 if lueckig else FRISCH):
            return a
    if sum(not x["fertig"] for x in AUFTRAEGE.values()) >= 2:
        raise Fehler("Es laden schon zwei Lesefassungen. Bitte warten, bis eine fertig ist.")
    while len(AUFTRAEGE) >= 10:  # Speicher klein halten
        AUFTRAEGE.pop(next(k for k, x in AUFTRAEGE.items() if x["fertig"]))
    AUFTRAEGE.pop(schluessel, None)
    a = AUFTRAEGE[schluessel] = {"fertig": False, "gesamt": 0, "teile": [], "fehler": "", "warnungen": [], "gueltig": "", "zeit": time.time()}

    async def lauf():
        try:
            s, f, teile, a["warnungen"] = await uebersicht(kurz, tag)
            a["gueltig"], a["gesamt"] = str(f), len(teile)
            for i, t in enumerate(teile):
                a["teile"].append(await lade_teil(t, tag, s.nummer, kurz))
                if a["teile"][-1].get("stoerung"):
                    a["fehler"] = a["teile"][-1]["fehler"]
                    a["teile"] += [{**u, "status": "fehlt", "fehler": "Nicht geladen, weil abgebrochen wurde", "warnungen": []} for u in teile[i + 1:]]
                    break
            if not a["fehler"]:
                a["teile"] = ablage.mit_fehlenden(a["teile"], s.bereiche, any(t.get("ersatz") for t in teile))
                a["gesamt"] = len(a["teile"])
            a["datei"] = ablage.lesefassung(DATEN, kurz, tag, a, s.id)
            ablage.zeitraeume(DATEN, kurz, stichtage=False)
        except Fehler as x:
            a["fehler"] = str(x)
        except Exception as x:  # Programmfehler sichtbar machen statt still abzubrechen
            a["fehler"] = f"Programmfehler: {type(x).__name__}: {x}"
        finally:
            a["fertig"], a["zeit"] = True, time.time()
    aufgabe = asyncio.create_task(lauf())
    _laufend.add(aufgabe)
    aufgabe.add_done_callback(_laufend.discard)
    return a


@werkzeug
async def lesefassung(vorschrift: str, stichtag: str = "") -> dict:
    """Lädt die ganze Vorschrift zum Stichtag im Hintergrund und nennt den Stand.
    Das Ergebnis liest der Mensch als eine Webseite unter der angegebenen Adresse auf dem eigenen Server."""
    kurz, tag = kuerzel(vorschrift), tag_aus(stichtag)
    a = starte(kurz, tag)
    luecken = [f"{t['nummer']}: {t['fehler']}" for t in a["teile"] if t["fehler"]]
    return {"seite": f"/seite/{kurz}/{tag}".replace(" ", "%20"), "datei": a.get("datei"), "html_datei": str(Path(a["datei"]).with_suffix(".html")) if a.get("datei") else None, "fertig": a["fertig"], "geladen": f"{len(a['teile'])} von {a['gesamt'] or '?'}",
            "fehler": a["fehler"], "luecken": luecken,
            "am_stichtag_nicht_gueltig": [f"{t['nummer']}: {t['hinweis']}" for t in a["teile"] if t["status"] == "gilt_nicht"],
            "warnungen": a["warnungen"]}


ARCHIV = {}


async def anlagen_laden(kurz):
    """Nur PDF-Anlagen aus dem eigenen Archiv und vom konfigurierten Medienhost."""
    import lesehtml
    from urllib.parse import urlsplit
    ziel = Path(os.environ.get("NI_RECHT_SAMMLUNG") or DATEN / "lesefassungen") / "anlagen"
    host = os.environ.get("NI_RECHT_PDF_HOST", "").lower()
    basis = ablage.verzeichnis(DATEN, kurz)
    urls = {u for p in basis.glob("*/*.html") for u in lesehtml.PDF.findall(p.read_text())}
    fehler = []
    for url in sorted(urls):
        pfad = ziel / lesehtml.pdfname(url)
        if pfad.exists() and pfad.read_bytes().startswith(b"%PDF-"):
            continue
        if _nur_cache.get() or not host or urlsplit(url).netloc.lower() != host:
            fehler.append(f"{kurz}: PDF nicht lokal, Cache oder Medienhost prüfen: {url}")
            continue
        async with _schloss:
            await asyncio.sleep(max(0, _stand["zuletzt"] + PAUSE - time.time()))
            _stand["zuletzt"] = time.time()
            try:
                async with httpx.AsyncClient(timeout=45, follow_redirects=False) as client:
                    antwort = await client.get(url)
                    antwort.raise_for_status()
                if not antwort.content.startswith(b"%PDF-") or b"%%EOF" not in antwort.content[-2048:]:
                    raise ValueError("Keine vollständige PDF")
                ziel.mkdir(exist_ok=True, parents=True)
                tmp = pfad.with_suffix(".part")
                tmp.write_bytes(antwort.content)
                tmp.replace(pfad)
            except (httpx.HTTPError, ValueError) as exc:
                fehler.append(f"{kurz}: {url} {exc}")
    return fehler


def fragmente(kurz):
    """Ältere Archive ohne HTML migrieren. Nur bei gleichem Klartext übernehmen."""
    basis = ablage.verzeichnis(DATEN, kurz)
    for p in basis.glob("*/*_*.md"):
        ziel = p.with_suffix(".html")
        if ziel.exists() or p.parent.name == "uebersicht":
            continue
        uid = p.stem.split("_",1)[1]
        roh = DATEN/"roh"/(uid+".html")
        if not roh.exists():
            continue
        seite = parse({"url":f"{BASIS}/browse/document/{uid}", "pfad":uid, "html":roh.read_text()})
        if seite.text.strip() == p.read_text().split("\n---\n\n",1)[1].strip():
            ablage.schreiben(ziel,seite.html)


async def _archivieren(auswahl, *, abgleich=False):
    _archiv.set(True)
    stand = DATEN / "import.json"
    def protokoll():
        ablage.schreiben(stand, json.dumps(ARCHIV, ensure_ascii=False, indent=2))

    def melden(text):
        if text not in ARCHIV["luecken"]:
            ARCHIV["luecken"].append(text)
        protokoll()

    try:
        for kurz in auswahl:
            ARCHIV["vorschrift"] = kurz
            print("Archiv:", kurz, flush=True)
            protokoll()
            try:
                _bestand.set(False)
                if abgleich:
                    # Nur bei unveränderter Übersicht bereits geladene Teile wiederverwenden.
                    start = _ablage(VORSCHRIFTEN[kurz][1])
                    if start.is_file():
                        cid = parse(json.loads(start.read_text())).cite
                        if cid:
                            pfad = "cite/" + cid
                            cache = _ablage(pfad)
                            alt = parse(json.loads((cache if cache.exists() else start).read_text()))
                            jetzt = parse(await hole(pfad, neu=True))
                            if jetzt.cite != cid:
                                raise Fehler("Die Übersicht hat eine abweichende cite-ID")
                            gleich = bool(alt and alt.id == jetzt.id and alt.fassungen == jetzt.fassungen
                                          and alt.teile == jetzt.teile and alt.text == jetzt.text)
                            _bestand.set(gleich)
                            ARCHIV.setdefault("abgleich", {})[kurz] = {"id":jetzt.id,"teile_aus_cache":gleich}
                s, _, _, _ = await uebersicht(kurz, tag_aus(""))
                gesehen = set()
                ab = ablage.AB.get(ablage.name(kurz))
                for ueb in reversed([u for u in s.fassungen if ablage.erfasst(kurz, u.bis)]):
                    ARCHIV["uebersicht"] = str(ueb.von)
                    try:
                        _, _, teile, _ = await uebersicht(kurz, max(ueb.von, date.fromisoformat(ab)) if ab else ueb.von)
                    except Stoerung:
                        raise
                    except (Fehler, ValueError) as x:
                        melden(f"{kurz} Übersicht {ueb.von}: {x}")
                        continue
                    for teil in teile:
                        pfad = teil["pfad"]
                        if not pfad:
                            melden(f"{kurz} {teil['nummer']}: kein Link in Übersicht {ueb.von}")
                            continue
                        if pfad in gesehen:
                            continue
                        ARCHIV["teil"] = teil["nummer"]
                        try:
                            # Alle Fassungen des Teils laden, gleich ob er am Datum dieser Übersicht schon galt
                            seite = parse(await hole(pfad))
                            f = next((v for v in seite.fassungen if v.id == seite.id), None)
                            if not f:
                                raise Fehler("Versionsverlauf nicht erkannt")
                            if not nummer_passt(teil["nummer"], seite.titel) or seite.nummer != s.nummer:
                                raise Fehler("Nummer oder Titel weicht ab")
                            ablage.speichern(DATEN, kurz, VORSCHRIFTEN[kurz][0], seite, f, teil["nummer"])
                            gesehen.add(pfad)
                            for alt in reversed(seite.fassungen):
                                # Entscheidend ist das Ende: Was vor dem Ab-Datum begann, kann danach noch gelten
                                if not ablage.erfasst(kurz, alt.bis) or ablage.hat_text(DATEN, kurz, alt):
                                    continue
                                try:
                                    roh = await fassung_laden(seite, alt)
                                    if roh.nummer != s.nummer:
                                        raise Fehler("Kennungen stimmen nicht überein")
                                    ablage.speichern(DATEN, kurz, VORSCHRIFTEN[kurz][0], roh, alt, teil["nummer"])
                                    ARCHIV["neu"] += 1
                                    protokoll()
                                except Stoerung:
                                    raise
                                except (Fehler, ValueError) as x:
                                    melden(f"{kurz} {teil['nummer']} {alt.id}: {x}")
                        except Stoerung:
                            raise
                        except (Fehler, ValueError) as x:
                            melden(f"{kurz} {teil['nummer']}: {x}")
                    ablage.index(DATEN)
                fragmente(kurz)
                for fehler in await anlagen_laden(kurz):
                    melden(fehler)
                ablage.zeitraeume(DATEN, kurz)
            except Stoerung:
                raise
            except (Fehler, ValueError) as x:
                melden(f"{kurz}: {x}")
        # Alle Verzeichnisse liegen jetzt vor. Auch Links in früher erzeugten Ständen auflösen.
        for kurz in auswahl:
            if any((DATEN/"recht").glob(f"*/{ablage.name(kurz)}/uebersicht/teil.json")):
                ablage.zeitraeume(DATEN, kurz, stichtage=False)
        ARCHIV["status"] = "mit Lücken" if ARCHIV["luecken"] else "abgeschlossen"
    except Stoerung as x:
        ARCHIV["status"] = "pausiert"
        melden(str(x))
    except Exception as x:
        ARCHIV["status"] = "abgebrochen"
        melden(f"{type(x).__name__}: {x}")
    finally:
        _bestand.set(False)
        ARCHIV["fehlende_texte"] = ablage.index(DATEN)
        protokoll()


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=False, openWorldHint=True))
async def archivieren(vorschrift: str = "", starten: bool = False) -> dict:
    """Status des lokalen Archivs. Mit starten=true alle Fassungen einer Vorschrift laden, mit '*' alle bekannten Vorschriften."""
    stand = DATEN / "import.json"
    if not ARCHIV and stand.exists():
        ARCHIV.update(json.loads(stand.read_text()))
        if ARCHIV["status"] == "läuft":
            ARCHIV["status"] = "unterbrochen"
    if starten and ARCHIV.get("status") != "läuft":
        auswahl = list(VORSCHRIFTEN) if vorschrift == "*" else [kuerzel(vorschrift)]
        ARCHIV.clear()
        ARCHIV.update(status="läuft", auswahl=auswahl, neu=0, luecken=[])
        aufgabe = asyncio.create_task(_archivieren(auswahl))
        _laufend.add(aufgabe)
        aufgabe.add_done_callback(_laufend.discard)
    return {**ARCHIV, "luecken": ARCHIV.get("luecken", [])[-5:]}


@werkzeug
async def selbsttest() -> dict:
    """Prüft an bekannten Fassungen, ob der Parser noch zum Portal passt. Bei Abweichung Ergebnisse nicht verwenden."""
    aus, alles_ok = [], True
    for name, pfad, tag, soll in SELBSTTEST:
        try:
            s, f = await fassung_am(pfad, date.fromisoformat(tag))
            ok = f.id == soll and s.titel.startswith(name) and len(s.text) > 50 and bool(s.nummer)
            aus.append({"test": f"{name} am {tag}", "ok": ok, "gefunden": f.id, "erwartet": soll, "titel": s.titel, "warnungen": s.warnungen})
        except Fehler as x:
            ok = False
            aus.append({"test": f"{name} am {tag}", "ok": False, "fehler": str(x)})
            if isinstance(x, Stoerung):
                alles_ok = False
                break
        alles_ok &= ok
    w = DATEN / "warnungen.txt"
    return {"alles_ok": alles_ok, "tests": aus, "abrufe_seit_start": _stand["abrufe"],
            "textaenderungen": w.read_text("utf-8").splitlines()[-10:] if w.exists() else []}


@werkzeug
async def diagnose(pfad: str, suche: str = "", neu_laden: bool = False) -> dict:
    """Zur Fehlersuche: zeigt, was der Parser auf einer Quellseite erkennt, und den Quelltext dazu.
    pfad: '<ID>' oder 'cite/<ID>'. suche: Text im HTML, dessen Umgebung gezeigt wird (leer = Seitengerüst)."""
    roh = await hole(pfad.strip(), neu=neu_laden)
    s, q = parse(roh), roh["html"]
    aus = {"url": roh["url"], "abgerufen": f"{datetime.fromtimestamp(roh['zeit']):%d.%m.%Y %H:%M}", "html_zeichen": len(q),
           "sha256": hashlib.sha256(q.encode()).hexdigest()[:16], "id": s.id, "cite": s.cite, "titel": s.titel,
           "abkuerzung": s.abkuerzung, "nummer": s.nummer, "fassungen": [f"{f} ({f.art}) {f.id}" for f in s.fassungen],
           "teile": len(s.teile), "nachbarn": s.nachbarn[:5], "text_anfang": s.text[:300], "warnungen": s.warnungen}
    if suche:
        stellen = [m.start() for m in re.finditer(re.escape(suche), q)]
        aus["treffer"] = len(stellen)
        aus["html"] = [q[max(0, p - 400):p + 600] for p in stellen[:4]]
    else:
        aus["geruest"] = _geruest(BeautifulSoup(q, "html.parser").body)
    return aus


def _geruest(k, tiefe=0, zeilen=None):
    """Kurzfassung des HTML-Baums: Tags, Klassen, IDs, Textanfang."""
    zeilen = [] if zeilen is None else zeilen
    for c in k.find_all(True, recursive=False) if k else []:
        if len(zeilen) >= 250:
            break
        if c.name in ("script", "style", "svg", "link", "meta"):
            continue
        eigen = glatt("".join(x for x in c.find_all(string=True, recursive=False)))[:50]
        zeilen.append("  " * min(tiefe, 20) + c.name + ("#" + c["id"] if c.get("id") else "")
                      + "".join("." + x for x in (c.get("class") or [])[:3]) + (f" „{eigen}“" if eigen else ""))
        _geruest(c, tiefe + 1, zeilen)
    return "\n".join(zeilen) if tiefe == 0 else None


# --- 6 Lesefassung: eine ganze Seite zum Gegenlesen --------------------------
STIL = """body{font:17px/1.55 Georgia,serif;max-width:46rem;margin:0 auto;padding:1rem;color:#1b1b1b;background:#fff}
h1{font-size:1.5rem}h2{font-size:1.15rem;margin:2.2rem 0 .3rem;border-top:1px solid #ccc;padding-top:1rem}
.info{font:14px/1.45 system-ui,sans-serif;color:#555}.rot{background:#fde8e8;border-left:5px solid #b00020;color:#7a0016;padding:.6rem .8rem;margin:.8rem 0}
.gelb{background:#fff6d6;border-left:5px solid #a77b00;padding:.4rem .8rem;margin:.5rem 0}table{border-collapse:collapse;display:block;overflow-x:auto}
td,th{border:1px solid #bbb;padding:.25rem .5rem;text-align:left;vertical-align:top}sup{font-size:.7em}a{color:#0b4f8a}ul,ol{list-style:none;padding-left:1.4rem}li>p{margin:.2rem 0}li>span+p{display:inline;margin-left:.4rem}
@media print{h2{break-after:avoid}}"""


def _huelle(titel, inhalt_, neu=False):
    e = html.escape
    auffrischen = '<meta http-equiv="refresh" content="5">' if neu else ""
    return HTMLResponse(f'<!DOCTYPE html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
                        f'<meta name="robots" content="noindex">{auffrischen}<title>{e(titel)}</title><style>{STIL}</style></head><body>{inhalt_}</body></html>',
                        headers={"Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'", "Referrer-Policy": "no-referrer", "Cache-Control": "no-store"})


@mcp.custom_route("/", methods=["GET"])
async def start_seite(request):
    e = html.escape
    if v := request.query_params.get("v"):
        try:
            ziel = f"/seite/{kuerzel(v)}/{tag_aus(request.query_params.get('tag', ''))}"
        except Fehler as x:
            return _huelle("Fehler", f'<p class="rot">{e(str(x))}</p>')
        from starlette.responses import RedirectResponse
        return RedirectResponse(ziel, 303)
    wahl = "".join(f'<option value="{e(k)}">{e(k)}: {e(n)}</option>' for k, (n, _) in VORSCHRIFTEN.items())
    return _huelle("Schulrecht zum Stichtag", f'<h1>Schulrecht zum Stichtag</h1><form><p><label>Vorschrift<br><select name="v" style="max-width:100%;font-size:1rem">{wahl}</select></label></p>'
                   f'<p><label>Stichtag<br><input type="date" name="tag" value="{tag_aus("")}" style="font-size:1rem"></label></p><p><button style="font-size:1rem;padding:.4rem 1rem">Laden</button></p></form>')


@mcp.custom_route("/seite/{kurz}/{tag}", methods=["GET"])
async def lese_seite(request):
    e = html.escape
    try:
        kurz, tag = kuerzel(request.path_params["kurz"]), tag_aus(request.path_params["tag"])
        a = starte(kurz, tag)
    except Fehler as x:
        return _huelle("Fehler", f'<p class="rot">{e(str(x))}</p>')
    fehlt = [t for t in a["teile"] if t["fehler"]]
    ruht = [t for t in a["teile"] if t["status"] == "gilt_nicht"]
    kopf = f'<h1>{e(VORSCHRIFTEN[kurz][0])}</h1><p class="info">{e(kurz)}, Stand {tag:%d.%m.%Y}. {"Übersicht gültig " + e(a["gueltig"]) + ". " if a["gueltig"] else ""}Keine amtliche Fassung, maßgeblich ist die Verkündung.</p>'
    if not a["fertig"]:
        rest = f', noch etwa {int((a["gesamt"] - len(a["teile"])) * PAUSE * 2 / 60) + 1} min' if a["gesamt"] else ""
        return _huelle(f"{kurz} wird geladen", kopf + f'<p class="gelb">Lädt: {len(a["teile"])} von {a["gesamt"] or "?"} Teilen{rest}. Die Seite aktualisiert sich selbst.</p>', neu=True)
    if a["fehler"]:
        kopf += f'<p class="rot"><b>Abgebrochen:</b> {e(a["fehler"])}</p>'
    if fehlt:
        kopf += f'<p class="rot"><b>Nicht vollständig: {len(fehlt)} von {a["gesamt"]} Teilen fehlen</b> ({e(", ".join(t["nummer"] for t in fehlt))})</p>'
    elif not a["fehler"]:
        kopf += f'<p class="info">Vollständig: {a["gesamt"] - len(ruht)} Teile mit Text.</p>'
    if ruht:
        kopf += f'<p class="info">Am Stichtag nicht gültig: {len(ruht)}. Der Grund steht am Ende.</p>'
    kopf += "".join(f'<p class="gelb">{e(w)}</p>' for w in a["warnungen"])
    stuecke = []
    for t in a["teile"]:
        if t["status"] == "gilt_nicht":
            continue
        titel = f'{t["nummer"]} {t["titel"]}'
        if t["fehler"]:
            stuecke.append(f'<h2>{e(titel)}</h2><p class="rot"><b>Fehlt:</b> {e(t["fehler"])}</p>')
            continue
        hinweise = "".join(f'<p class="gelb info">{e(w)}</p>' for w in t["warnungen"])
        stuecke.append(f'<h2>{e(t["ueberschrift"])}</h2><p class="info">{e(t["gueltig"])} · <a href="{t["original"]}" target="_blank" rel="noreferrer">Originalquelle</a></p>{hinweise}{t["html"]}')
    if ruht:
        stuecke.append("<h2>Am Stichtag nicht gültig (keine Lücke)</h2><ul>" + "".join(f'<li>{e(t["nummer"])}: {e(t["hinweis"])}</li>' for t in ruht) + "</ul>")
    return _huelle(f"{kurz} am {tag:%d.%m.%Y}", kopf + "".join(stuecke))


# --- 7 Start: ohne gültiges Token kommt niemand hinein -----------------------
def browser_code(zweck, dauer):
    ablauf = str(int(time.time()) + dauer)
    signatur = hmac.digest(TOKEN.encode(), f"{zweck}:{ablauf}".encode(), "sha256")
    return f"{ablauf}.{signatur.hex()}"


def gueltig(code, zweck):
    ablauf, _, signatur = code.partition(".")
    if not ablauf.isascii() or not ablauf.isdigit() or len(ablauf) > 12 or int(ablauf) <= time.time():
        return False
    erwartet = hmac.digest(TOKEN.encode(), f"{zweck}:{ablauf}".encode(), "sha256")
    return hmac.compare_digest(signatur.encode(), erwartet.hex().encode())


async def browser_login(request):
    if request.method == "GET":
        return HTMLResponse("""<!doctype html><meta charset="utf-8">
<title>NI-Recht-Anmeldung</title>
<form method="post"><input type="hidden" name="code"></form>
<script>
const code = location.hash.slice(1);
history.replaceState(null, "", "/login");
if (code) {
    document.forms[0].elements.code.value = code;
    document.forms[0].submit();
} else location.replace("/");
</script>""", headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer",
                        "Content-Security-Policy": "default-src 'none'; script-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'"})
    form = await request.form()
    code = form.get("code", "")
    if not isinstance(code, str) or not gueltig(code, "login"):
        return PlainTextResponse("Link ungültig oder abgelaufen. Bitte test.sh erneut starten.", 401)
    antwort = RedirectResponse("/", status_code=303)
    antwort.set_cookie("ni_recht_browser", browser_code("browser", 3600), max_age=3600,
                       httponly=True, samesite="strict", secure=request.url.scheme == "https")
    return antwort


def nur_mit_token(app):
    def erlaubt(pfad, kopf):
        art, _, wert = kopf.partition(" ")
        if art.lower() == "bearer":
            return hmac.compare_digest(wert.strip().encode(), TOKEN.encode())
        if art.lower() == "basic" and not pfad.startswith("/mcp"):  # Browser: beliebiger Name, Token als Passwort
            try:
                return hmac.compare_digest(base64.b64decode(wert).partition(b":")[2], TOKEN.encode())
            except ValueError:
                return False
        return False

    async def huelle(scope, receive, send):
        if scope["type"] == "http" and scope["path"] != "/gesund":
            request = Request(scope, receive)
            if scope["path"] == "/login" and request.method in ("GET", "POST"):
                return await (await browser_login(request))(scope, receive, send)
            if (scope["path"] == "/" or scope["path"].startswith("/seite/")) and gueltig(
                    request.cookies.get("ni_recht_browser", ""), "browser"):
                return await app(scope, receive, send)
            kopf = dict(scope["headers"]).get(b"authorization", b"").decode("latin-1")
            if not erlaubt(scope["path"], kopf):
                zusatz = {} if scope["path"].startswith("/mcp") else {"WWW-Authenticate": 'Basic realm="Schulrecht"'}
                return await PlainTextResponse("Zugang nur mit Token\n", 401, zusatz)(scope, receive, send)
        await app(scope, receive, send)
    return huelle


@mcp.custom_route("/gesund", methods=["GET"])
async def gesund(request):
    return PlainTextResponse("ok")


try:
    VORSCHRIFTEN = lies_vorschriften(os.environ)
    KLASSEN = ablage.vorschriftsklassen(os.environ)
    ablage.AB = lies_ab(os.environ.get("AB_DATUM") or AB_STANDARD, os.environ.get("AB_DATUM_EINZELN", ""))
except Fehler as x:
    raise SystemExit(str(x))


def baue_app():
    if len(TOKEN) < 24:
        raise SystemExit("TOKEN fehlt oder ist kürzer als 24 Zeichen. Erzeugen: openssl rand -hex 32")
    # Der Host-Schutz ist für Server ohne Anmeldung gedacht. Hier schützt das Token, davor steht ein Proxy.
    return nur_mit_token(mcp.streamable_http_app(stateless_http=True, json_response=True, host="0.0.0.0",
                                                 transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False)))


async def cache_import(kurz, tag):
    _nur_cache.set(True)
    a = starte(kuerzel(kurz), tag_aus(tag))
    while not a["fertig"]:
        await asyncio.sleep(.1)
    print(a.get("datei"), a["gesamt"], "Teile,", sum(bool(t["fehler"]) for t in a["teile"]), "Lücken")
    if a["fehler"]:
        raise SystemExit(a["fehler"])
    for t in a["teile"]:
        if t["fehler"]:
            print(t["nummer"], t["fehler"])


async def neu_auswerten(vorschrift):
    """Wertet die schon gespeicherten Seiten neu aus und schreibt die Lesefassungen neu. Ruft das Portal nicht auf."""
    _nur_cache.set(True)
    ARCHIV.clear()
    ARCHIV.update(status="läuft", auswahl=list(VORSCHRIFTEN) if vorschrift == "*" else [kuerzel(vorschrift)], neu=0, luecken=[])
    await _archivieren(ARCHIV["auswahl"])
    print("Status:", ARCHIV["status"], "| neue Texte:", ARCHIV["neu"], "| Texte ohne Datei:", ARCHIV["fehlende_texte"])
    print(*ARCHIV["luecken"], sep="\n")


if __name__ == "__main__":
    import sys
    if len(sys.argv) == 3 and sys.argv[1] == "--neu-auswerten":
        asyncio.run(neu_auswerten(sys.argv[2]))
        sys.exit()
    if len(sys.argv) == 4 and sys.argv[1] == "--cache":
        asyncio.run(cache_import(*sys.argv[2:]))
        sys.exit()
    import uvicorn
    uvicorn.run(baue_app(), host="0.0.0.0", port=8000, log_level="info", server_header=False)
