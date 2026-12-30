"""Offline-Test der HTML-Seiten in Chromium mit Playwright."""
from pathlib import Path
from shutil import which
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent / "html"
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=which("chromium"))
    page = browser.new_page(offline=True)
    dateien = sorted(ROOT.rglob("*.html"))
    probleme = []
    for p in dateien:
        page.goto(p.as_uri())
        for breite in (1280,390):
            page.set_viewport_size(dict(width=breite,height=850))
            result = page.evaluate("""() => ({
              overflow:document.documentElement.scrollWidth > innerWidth+1,
              css:document.styleSheets.length!==1 || getComputedStyle(document.body).color!=='rgb(24, 46, 55)',
              anker:[...document.links].some(a=>a.hash && a.pathname===location.pathname &&
                     !document.getElementById(decodeURIComponent(a.hash.slice(1)))),
              breiteTabellen:[...document.querySelectorAll("table")].some(t=>!t.closest(".breit"))
            })""")
            if any(result.values()):
                probleme.append((p.name,breite,result))
    browser.close()
    print(len(dateien),"Seiten in zwei Ansichten geprüft,",len(probleme),"Befunde")
    if probleme:
        raise SystemExit(str(probleme[:5]))
