"""Lokale HTML-Quellen prüfen und ohne Netzwerk in eine Lesesammlung überführen."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from urllib.parse import unquote, urlsplit
import json
import re
import sys
from lxml import html

BASIS = Path(__file__).resolve().parents[1]
ROOT = BASIS / "html"
sys.path.insert(0, str(BASIS.parent))
import ablage


def laden(name, checksum):
    daten = (BASIS / 'lokal' / name).read_bytes()
    if sha256(daten).hexdigest() != checksum:
        raise ValueError(f'Original prüfen: {name}')
    return daten


def klar(e):
    return ' '.join(e.text_content().split())


def quelle(m):
    daten = laden(m['original'], m['original_sha256'])
    body = html.fromstring(daten.decode('cp1252')).find('body')
    fuss, = body.xpath('.//table[@class="tu"]')
    if body[0].tag != 'table' or not klar(body[1]).startswith('Startseite'):
        raise ValueError(m['original'])
    for e in [body[0], body[1], fuss]:
        e.drop_tree()
    for bild in body.xpath('.//img'):
        name = Path(bild.get('src')).stem
        if name in ('pgup', 'pfeil_o'):
            bild.tag = 'span'
            bild.attrib.clear()
            bild.text = '↑'
        else:
            bild.tag = 'span'
            bild.text = '☐' if name == 'quadrat10' else bild.attrib['alt']
            bild.attrib.clear()
    # Einige ältere numerische Zeichenreferenzen verwenden Windows-1252.
    for e in body.iter():
        for feld in ('text', 'tail'):
            s = getattr(e, feld)
            if s:
                s = re.sub(r'[\x80-\x9f]', lambda t: t[0].encode('latin1').decode('cp1252'), s)
                setattr(e, feld, re.sub(r'\b[A-Z]{5}(?=\s+\d{5}\b)', 'Gliederungsnummer', s))
    body.tag = 'article'
    body.attrib.clear()
    return body


def vorbereiten(m):
    artikel = quelle(m)
    # Nur am jeweiligen Original geprüfte Korrekturen von Sprungzielen.
    k = m['kuerzel']
    if k == 'NSchG':
        paragraph, = [e for e in artikel.xpath('.//p') if klar(e) == '§ 1 Geltungsbereich']
        paragraph.set('id', '1')
    if k == 'NPersVG':
        vierter, = [e for e in artikel.xpath('.//a[@name="T1K5A3"]')
                    if klar(e.getparent()).startswith('V i e r t e r')]
        vierter.set('name', 'T1K5A4')
    if m['original'] == '22410_eb-bbs-alt.htm':
        for nummer, anfang in [('a1-1','1. Allgemeine Hinweise zur Ausbildung'),
                                ('a1-6.15','6.15 Stundentafel für die Berufsfachschule Sozialassistentin')]:
            e, = [x for x in artikel.xpath('.//p') if klar(x).startswith(anfang)]
            e.set('id', nummer)
    belegt = {'top'}
    for e in artikel.iter():
        if not isinstance(e.tag, str):
            continue
        anker = e.get('id') or e.get('name')
        for key in list(e.attrib):
            if key not in ('href','colspan','rowspan','type','start','value','align','valign',
                           'border','style','title','width','class'):
                del e.attrib[key]
        if anker:
            if anker in belegt:
                anker += '-kopie'
            e.set('id', anker)
            belegt.add(anker)
        if e.tag == 'font':
            e.tag = 'span'
        if e.tag == 'center':
            e.tag = 'div'
            e.set('align','center')
        if e.get('style') and re.search(r'url\s*\(|expression|@import', e.get('style'), re.I):
            raise ValueError(m['original'])
    for e in artikel.xpath('.//span[not(@*)]'):
        e.drop_tag()
    for t in artikel.xpath('.//table[not(ancestor::table)]'):
        rahmen = html.Element('div', {'class':'tabellenrahmen'})
        t.addprevious(rahmen)
        rahmen.append(t)
    return artikel, belegt


def seite(titel, css):
    doc = html.fromstring('<html lang="de"><head><meta charset="utf-8"></head><body id="top"></body></html>')
    head = doc.find('head')
    html.etree.SubElement(head,'title').text = titel
    html.etree.SubElement(head,'meta',name='viewport',content='width=device-width, initial-scale=1')
    html.etree.SubElement(head,'link',rel='stylesheet',href=css)
    return doc


def speichern(pfad, doc):
    pfad.parent.mkdir(parents=True, exist_ok=True)
    pfad.write_bytes(html.tostring(doc, encoding='utf-8', doctype='<!doctype html>'))


def verlinken(m, artikel, ziele, ziel):
    ordner = m['original'].split('_', 1)[0]
    zaehler = Counter()
    m['offen'] = []
    for a in artikel.xpath('.//a[@href]'):
        url = urlsplit(a.attrib.pop('href'))
        pfad = unquote(url.path)
        fragment = unquote(url.fragment)
        if not url.scheme and not url.netloc and not url.query:
            if (pfad and m.get('anlage') == ordner + '_' + pfad) or (not pfad and fragment == 'anl3' and 'anlage' in m):
                daten = laden(m['anlage'], m['pdf_sha256'])
                if not daten.startswith(b'%PDF'):
                    raise ValueError(m['anlage'])
                m['pdf'] = 'anlagen/3-5.pdf'
                p = (ziel / m['datei']).parent / m['pdf']
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(daten)
                a.set('href', m['pdf'])
                zaehler['pdf'] += 1
                continue
            if not pfad:
                key = m['original']
            elif '/' not in pfad:
                key = ordner + '_' + pfad
            else:
                key = pfad.removeprefix('../').removeprefix('aa/').replace('/', '_')
            if key in ziele:
                andere, ids = ziele[key]
                intern = andere == m['datei']
                if intern:
                    alias = {'NSchG': {'p26':'26', '55':'p55'},
                             'VerKultRdErl': {'anl9':'anm9'},
                             'EB-VO-GO': {'nr7.1a':'nr7.1'},
                             'EB-BbS': {'a1-12':'a1-10.12'}}
                    fragment = alias.get(m['kuerzel'], {}).get(fragment, fragment)
                if (intern or m['klasse']=='Schwerpunktverordnung') and (not fragment or fragment in ids):
                    prefix = '' if intern else '../' + andere
                    a.set('href', prefix + ('#' + fragment if fragment else '#top'))
                    zaehler['intern' if intern else 'quer'] += 1
                    continue
        if m['klasse']=='Nebenverordnung' and (pfad or url.netloc):
            zaehler['nicht_verfolgt'] += 1
        else:
            m['offen'].append(dict(text=klar(a), ziel=Path(pfad).name, anker=fragment))
        if not a.get('id'):
            a.drop_tag()
    m['links'] = dict(zaehler)


def erstellen(ziel):
    daten = json.loads((ROOT/'quellen.json').read_text())
    config = BASIS.parent/'data/config/.env'
    if not config.exists():
        config = BASIS.parent/'.env.example'
    env = dict(re.findall(r'^(SCHWERPUNKTVERORDNUNGEN|NEBENVERORDNUNGEN)="([^"]*)"', config.read_text(), re.M))
    klassen = ablage.vorschriftsklassen(env)
    if not klassen:
        raise ValueError('Klassenlisten in der Konfiguration prüfen')
    ziele, artikel = {}, {}
    for m in daten:
        k = m['kuerzel']
        m['klasse'] = ablage.klasse(klassen, k)
        m['datei'] = f"{ablage.name(k)}/{m['dokumentdatum']}.html"
        if m['datei'] in artikel or m['original'] in ziele:
            raise ValueError(m['datei'])
        artikel[m['datei']], ids = vorbereiten(m)
        ziele[m['original']] = (m['datei'], ids)

    index = seite('Historische Vergleichstexte', 'recht.css')
    body = index.find('body')
    elem = html.etree.SubElement
    elem(body,'h1').text = 'Historische Vergleichstexte'
    elem(body,'p').text = f"{len(daten)} Dokumentstände zu {len(set(m['kuerzel'] for m in daten))} Vorschriften. Der Vergleichstag ist eine Stichprobe. Die Geltung einzelner Teile ist gesondert zu prüfen."
    for klasse in ('Schwerpunktverordnung','Nebenverordnung'):
        elem(body,'h2').text = klasse + 'en'
        t = elem(elem(body,'div',{'class':'tabellenrahmen'}),'table',{'class':'uebersicht'})
        kopf = elem(t,'tr')
        for label in ('Vorschrift','Dokumentdatum','Vergleichstag'):
            elem(kopf,'th').text = label
        for m in sorted(daten,key=lambda x:x['datei'].casefold()):
            if m['klasse'] != klasse:
                continue
            k, datum = m['kuerzel'],m['dokumentdatum']
            zeile = elem(t,'tr')
            elem(elem(zeile,'td'),'a',href=m['datei']).text = k
            elem(zeile,'td').text = datum
            elem(zeile,'td').text = m['vergleichstag']
            doc = seite(f'{k} · {datum}', '../recht.css')
            b = doc.find('body')
            nav = elem(b,'nav')
            elem(nav,'a',href='../index.html').text = 'Alle Vorschriften'
            elem(nav,'span').text = klasse
            elem(b,'h1').text = f'{k} · {datum}'
            elem(b,'p',{'class':'hinweis'}).text = f"Vergleichstag (Stichprobe) {m['vergleichstag']}. {m['hinweis']}".strip()
            art = artikel[m['datei']]
            verlinken(m, art, ziele, ziel)
            b.append(art)
            speichern(ziel/m['datei'],doc)
            m['sha256'] = sha256((ziel/m['datei']).read_bytes()).hexdigest()
    speichern(ziel/'index.html',index)
    (ziel/'katalog.json').write_text(json.dumps(dict(dokumente=daten),ensure_ascii=False,indent=2)+'\n')


if __name__ == '__main__':
    from tempfile import TemporaryDirectory
    from shutil import copyfile
    from pruefen_html import pruefen
    with TemporaryDirectory() as tmp:
        ziel = Path(tmp)
        copyfile(ROOT/'recht.css', ziel/'recht.css')
        erstellen(ziel)
        pruefen(ziel, ROOT)
        for f in ziel.rglob('*'):
            if f.is_file() and f.name != 'recht.css':
                p = (BASIS if f.name == 'stand.md' else ROOT) / f.relative_to(ziel)
                p.parent.mkdir(exist_ok=True,parents=True)
                copyfile(f,p)
