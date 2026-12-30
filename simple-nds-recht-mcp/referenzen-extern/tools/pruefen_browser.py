"""Optionaler lokaler Darstellungstest mit Playwright und Chromium."""
import json
from pathlib import Path
from shutil import which
from playwright.sync_api import sync_playwright

BASIS = Path(__file__).resolve().parents[1]
ROOT = BASIS / "html"


def pruefen():
    dokumente = json.loads((ROOT/'katalog.json').read_text())['dokumente']
    dateien = ['index.html'] + [m['datei'] for m in dokumente]
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=which('chromium'))
        seite = browser.new_page(offline=True)
        for datei in dateien:
            seite.goto((ROOT/datei).as_uri())
            for breite in (1200, 390):
                seite.set_viewport_size(dict(width=breite, height=810))
                fehler = seite.evaluate("""() => ({
                    ueberbreite: document.documentElement.scrollWidth > innerWidth + 1,
                    anker: Array.from(document.links).filter(a => a.hash &&
                        a.pathname === location.pathname &&
                        !document.getElementById(decodeURIComponent(a.hash.slice(1)))).length,
                    css: document.styleSheets.length !== 1 || getComputedStyle(document.body).color !== 'rgb(25, 47, 62)'
                })""")
                if any(fehler.values()):
                    raise ValueError(f'{datei}, {breite}px: {fehler}')
        browser.close()
    print(f'{len(dateien)} Seiten bei 1200 und 390 Pixeln geprüft')


if __name__ == '__main__':
    pruefen()
