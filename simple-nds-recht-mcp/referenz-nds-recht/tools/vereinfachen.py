"""Verlustarme Ausgabe und Einzelprotokoll der manuellen Gesamtexporte."""
from lxml import html

PRAEFIXE = ("dc:", "dcterms:", "skos:", "frbr:", "pci-core:")


def ausgabe(doc):
    return html.tostring(doc, encoding="utf-8", doctype="<!doctype html>")


def struktur(doc):
    # Textpositionen und Verschachtelung aller fachlichen Elemente mitprüfen.
    def folge(e):
        if not isinstance(e.tag, str):
            return
        sichtbar = e.tag != "span" or bool(e.attrib)
        if sichtbar:
            yield (e.tag, sorted(e.attrib.items()))
        if e.text:
            yield e.text
        for kind in e:
            yield from folge(kind)
            if kind.tail:
                yield kind.tail
        if sichtbar:
            yield ("/", e.tag)

    teile = []
    for wert in folge(doc.find("body")):
        if isinstance(wert, str) and teile and isinstance(teile[-1], str):
            teile[-1] += wert
        else:
            teile.append(wert)
    return teile


def vereinfachen(doc, meta, css):
    alt = ausgabe(doc)
    doc = html.fromstring(alt)
    stil, = doc.xpath("//head/style")
    if stil.text != css:
        raise ValueError(f"{meta['kuerzel']}: abweichendes Stylesheet")
    stil.getparent().replace(stil, html.Element("link", rel="stylesheet", href="../recht.css"))
    body = doc.find("body")
    text = body.text_content()
    for e in body.iter():
        for key in ("property", "rel", "typeof"):
            if (e.get(key) or "").startswith(PRAEFIXE):
                del e.attrib[key]
    soll = struktur(doc)
    for e in doc.xpath('//comment()[starts-with(.,"Last transformed at ") or starts-with(.,"Last stylesheet update:")]'):
        e.drop_tree()
    for span in doc.xpath("//article//span[not(@*)]"):
        span.drop_tag()
    neu = ausgabe(doc)
    kontrolle = html.fromstring(neu)
    if text != kontrolle.find("body").text_content() or struktur(kontrolle) != soll:
        raise ValueError(f"{meta['kuerzel']}: Text oder Struktur verändert")
    zeile = (meta['kuerzel'], len(doc.xpath('//article')), len(doc.xpath('//table')),
             len(doc.xpath('//a[@href]')), len(meta['pdf']), len(alt), len(neu))
    return neu, zeile


def bericht(zeilen, css):
    alt = sum(z[-2] for z in zeilen)
    neu = sum(z[-1] for z in zeilen) + len(css)
    liste = [
        "# HTML-Vereinfachung je Vorschrift",
        "",
        f"{len(zeilen)} Exporte vom 29.12.2026. Gesamtgröße einschließlich einmaligem Stylesheet "
        f"({len(css)} Byte) von {alt} auf {neu} Byte gesunken. Ersparnis {(1-neu/alt)*100:.1f} %.",
        "",
        "Die Einzelgrößen enthalten nur HTML. Die Artikelzahl schließt die Übersicht ein. "
        "Geprüft sind Wortlaut und Elementfolge einschließlich Tabellenzellen, Satznummern, "
        "Fußnoten, IDs und Linkzielen im Vergleich zur Fassung vor der Vereinfachung. "
        "Die separate Bestandsprüfung kontrolliert die Erreichbarkeit der Ziele und PDF-Prüfsummen.",
        "",
        "| Vorschrift | Artikel | Tabellen | Links | PDFs | Byte vorher | Byte nachher | Ersparnis | Struktur |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for z in sorted(zeilen):
        liste.append("| " + " | ".join(map(str, z)) + f" | {(1-z[-1]/z[-2])*100:.1f} % | OK |")
    return "\n".join(liste) + "\n"
