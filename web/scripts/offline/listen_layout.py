"""CSS-Abnahme der Listenansicht ohne Server, Anmeldung oder Netzwerk.

DOM nach listen-ansicht.tsx/firma-aufklappen.tsx/stellen-karten.tsx (Karten wie bei „Empfohlen“);
nur künstliche Inhalte, die tatsächlichen Styles aus app/ werden geladen.
Aufruf: python -B web/scripts/offline/listen_layout.py
"""
from pathlib import Path

from playwright.sync_api import sync_playwright

WEB = Path(__file__).resolve().parents[2]
CSS = '\n'.join((WEB / 'app' / p).read_text(encoding='utf-8')
                for p in ('globals.css', 'stil/utilitaer.css'))
FIRMA = '''<details class="kachel" open><summary><span class="kachel-kopf">
<span class="firmenlogo firmenlogo-kreis">P</span><span class="kachel-name">Prüffirma mit sehr langem Unternehmensnamen</span>
<span class="gedaempft klein">Platz 12 · 123 Stellen</span></span></summary>
<ul class="stellenliste"><li class="stelle"><span class="firmenlogo firmenlogo-kreis">P</span>
<div class="stelle-text"><h2><a href="#">Fiktive Datenanalyse mit sehr langem Stellentitel</a></h2>
<p class="meta"><span class="firma">Prüffirma</span></p><ul class="kurz"><li>1.000+ Mitarbeitende</li><li>Berlin</li></ul>
<details class="stelle-anzeige"><summary>Anzeige lesen</summary><div class="anzeige">
<h3>Anforderungen</h3><ul><li>Sehr langer künstlicher Anzeigentext ohne Leerzeichen:
abcdefghijklmnopqrstuvwxyzabcdefghijklmnopqrstuvwxyzabcdefghijklmnopqrstuvwxyz</li></ul>
</div></details></div>
<div class="stellen-aktionen"><button class="knopf knopf-rand knopf-schmal">Merken</button>
<button class="knopf knopf-rand knopf-schmal">Bewerbung anlegen</button></div></li></ul></details>'''
HTML = '''<main class="seite"><div class="stellen-layout"><aside>Filter</aside><section>
<div class="listen-ansicht"><details class="listen-block" open><summary><h2>Künstliche Testliste</h2></summary>
<div class="kacheln">''' + FIRMA * 2 + '''</div></details></div></section></div>
<section id="andere"><h2>Anderes Raster</h2><div class="kacheln">
<div class="kachel">Auswertung A</div><div class="kachel">Auswertung B</div></div></section></main>'''


def text_rechts(locator):
    return locator.evaluate('''el => { const r = document.createRange();
      r.selectNodeContents(el); return r.getBoundingClientRect().right; }''')


def pruefe(page, breite):
    page.set_viewport_size({'width': breite, 'height': 900})
    page.set_content('<style>' + CSS + '</style>' + HTML)
    raster = page.locator('.listen-block .kacheln')
    kacheln = raster.locator(':scope > .kachel')
    for kachel in kacheln.all():
        assert abs(kachel.bounding_box()['width'] - raster.bounding_box()['width']) <= 2, 'Firma nicht volle Zeilenbreite'
    a, b = [k.bounding_box() for k in kacheln.all()]
    assert b['y'] >= a['y'] + a['height'], 'Firmen stehen nebeneinander'
    anderes_raster = page.locator('#andere .kacheln')
    assert (len(anderes_raster.evaluate('el => getComputedStyle(el).gridTemplateColumns').split()) > 1) == (breite >= 1000)
    anzeige = page.locator('.stelle-anzeige').first
    knopf = anzeige.locator('summary')
    rechts_zu = text_rechts(knopf)
    knopf.click()
    assert anzeige.get_attribute('open') is not None
    assert abs(text_rechts(knopf) - rechts_zu) <= 2, 'Anzeige lesen rutscht beim Öffnen nach links'
    for element in page.locator('.kachel-kopf, .kachel-name, .stelle-anzeige, .anzeige, .stellen-aktionen').all():
        if not element.is_visible():
            continue
        box = element.bounding_box()
        assert box['x'] >= -1 and box['x'] + box['width'] <= breite + 1, 'Inhalt außerhalb des Bildschirms'
        assert element.evaluate('el => el.scrollWidth <= el.clientWidth + 1'), 'Seitlicher Inhaltsüberlauf'
    knopf.click()
    assert anzeige.get_attribute('open') is None
    assert abs(text_rechts(knopf) - rechts_zu) <= 2, 'Position nach Schließen verändert'
    print(f'OK {breite}px: Firmenzeilen, anderes Raster, Anzeige öffnen/schließen, kein Überlauf', flush=True)


if __name__ == '__main__':
    with sync_playwright() as p:
        browser = p.chromium.launch(channel='chrome', headless=True)
        try:
            context = browser.new_context()
            context.route('**/*', lambda route: route.abort())
            page = context.new_page()
            for breite in (1280, 390):
                pruefe(page, breite)
        finally:
            browser.close()
