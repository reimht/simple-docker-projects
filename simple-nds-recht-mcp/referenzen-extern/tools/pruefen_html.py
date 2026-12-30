"""Prüft die Ausgabe und erzeugt bei der Aufbereitung das Einzelprotokoll."""
from hashlib import sha256
from pathlib import Path
from urllib.parse import unquote, urlsplit
import json
from lxml import html

BASIS = Path(__file__).resolve().parents[1]
ROOT = BASIS / "html"


def struktur(art):
    def werte(e):
        if not isinstance(e.tag, str):
            return
        if e.tag in ('p','dl','dt','dd','ol','ul','li','tr','td','th','table','br','sup','sub','b','i','u','hr'):
            yield (e.tag, tuple(e.get(k) for k in ('colspan','rowspan','start','value','type')))
        if e.text:
            yield e.text
        for kind in e:
            yield from werte(kind)
            if kind.tail:
                yield kind.tail
        if e.tag in ('td','th','tr','table','sup','sub','li','p','dt','dd','b','i','u'):
            yield '/' + e.tag,
    teile = []
    for x in werte(art):
        if isinstance(x,str) and teile and isinstance(teile[-1],str):
            teile[-1] += x
        else:
            teile.append(x)
    return teile


def pruefen(ziel=ROOT, basis=ROOT):
    katalog = json.loads((ziel/'katalog.json').read_text())['dokumente']
    quellen = json.loads((basis/'quellen.json').read_text())
    if len(katalog) != len(quellen) or len({m['datei'] for m in katalog}) != len(katalog):
        raise ValueError('Umfang oder doppelte Dateinamen')
    original = (basis.parent/'lokal').exists() and any((basis.parent/'lokal').glob('*.htm'))
    if original:
        from aufbereiten import quelle
    dateien = {m['datei']:m for m in katalog}
    if set(dateien) != {str(p.relative_to(ziel)) for p in ziel.glob('*/*.html') if p.parent.name!='lokal'}:
        raise ValueError('Abweichender HTML-Bestand')
    ids, links, zeilen = {}, [], []
    for m, q in zip(katalog, quellen, strict=True):
        if any(m.get(k)!=v for k,v in q.items()):
            raise ValueError(m['datei'])
    for name,m in [('index.html',None), *dateien.items()]:
        p = ziel/name
        doc = html.fromstring(p.read_bytes())
        if doc.xpath('//script|//*[@src]|//iframe|//object|//base|//form') or any(
                k.startswith('on') for e in doc.iter() for k in e.attrib):
            raise ValueError(f'Aktive Inhalte in {name}')
        anker = doc.xpath('//*[@id]/@id')
        if len(set(anker)) != len(anker):
            raise ValueError(f'Doppelte ID in {name}')
        ids[p.resolve()] = set(anker)
        css, = doc.xpath('//link/@href')
        if (p.parent/css).resolve() != (ziel/'recht.css').resolve() or not (ziel/'recht.css').is_file():
            raise ValueError(f'Stylesheet in {name}')
        hrefs = doc.xpath('//a/@href')
        links.extend((p,h) for h in hrefs)
        if not m:
            if sorted(hrefs)!=sorted(dateien):
                raise ValueError('Inhaltsverzeichnis')
            continue
        art, = doc.xpath('//article')
        if original:
            soll = quelle(m)
            if struktur(soll)!=struktur(art):
                raise ValueError(f'Text oder Struktur in {name}')
        if 'anlage' in m:
            pdf = p.parent/m['pdf']
            if m['pdf'] not in hrefs or sha256(pdf.read_bytes()).hexdigest()!=m['pdf_sha256']:
                raise ValueError(str(pdf))
            ids[pdf.resolve()] = set()
        if sha256(p.read_bytes()).hexdigest() != m['sha256']:
            raise ValueError(f'Prüfsumme {name}')
        werte = [len(art.xpath('.//'+tag)) for tag in ('table','tr','td','sup','li')]
        zeilen.append([f"[{m['kuerzel']} · {m['dokumentdatum']}](html/{name})", *werte,
                       len(hrefs)-1,len(m['offen']),m['links'].get('nicht_verfolgt',0)])
    for p,h in links:
        url = urlsplit(h)
        z = (p.parent/unquote(url.path)).resolve() if url.path else p.resolve()
        if url.scheme or url.netloc or z not in ids or (url.fragment and unquote(url.fragment) not in ids[z]):
            raise ValueError(f'{p}: {h}')
    print(f'{len(katalog)} HTML-Dateien, {len(links)} lokale Links, Originalvergleich {original}')
    if original and ziel != basis:
        bericht = ['# Prüfung der historischen HTML-Fassungen', '',
                   f'{len(zeilen)} Dokumente mit den lokalen Originalen abgeglichen. {len(links)} lokale Links einschließlich Navigation geprüft.',
                   '', 'Die Spalte Links enthält interne Sprünge, Querverweise und PDF-Links ohne Navigation. Offen zählt nicht zugeordnete Verweise, übersprungen die ausgehenden Verweise der Nebenverordnungen.',
                   '', '| Dokument | Tabellen | Zeilen | Zellen | Hochstellungen | Listeneinträge | Links | Offen | Übersprungen |',
                   '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
        bericht.extend('| '+' | '.join(map(str,z))+' |' for z in zeilen)
        (ziel/'stand.md').write_text('\n'.join(bericht)+'\n')


if __name__ == '__main__':
    pruefen()
