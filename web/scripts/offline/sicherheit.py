"""Sicherheitsgrenzen am gebauten UI, ausschließlich synthetische Antworten."""
from playwright.sync_api import expect


def pruefe_vor_javascript(browser, width, context, session, base):
    ctx = context(browser, width, java_script_enabled=False)
    try:
        session(ctx, f'konto-normal-vor-js-{width}')
        page = ctx.new_page()
        origins = []
        page.on('request', lambda r: origins.append(r.headers.get('origin')) if r.method == 'POST' else None)
        page.goto(base + '/konto')
        page.get_by_text('Konto löschen', exact=True).click()
        page.get_by_label('Tippe LÖSCHEN ein', exact=True).fill('falsch')
        page.get_by_role('button', name='Konto endgültig löschen', exact=True).click()
        assert origins == [base], f'Formular vor JavaScript sendet falschen Origin: {origins}'
        expect(page.get_by_text('Bitte tippe LÖSCHEN ein, um das Konto zu löschen.', exact=False)).to_be_visible()
        print(f'OK {width}px: Formular vor JavaScript behält gültigen Origin, keine Fehlerseite', flush=True)
    finally:
        ctx.close()


def pruefe_sicherheit(browser, width, context, session, base, log):
    pruefe_vor_javascript(browser, width, context, session, base)
    ctx = context(browser, width)
    session(ctx, f"bewerben-clipboard-{width}")
    # Keine echte Systemzwischenablage überschreiben: nur den Browser-Aufruf aufzeichnen.
    page = ctx.new_page()
    response = page.goto(base + "/bewerbung/00000000-0000-4000-8000-000000000031")
    assert response.headers["x-frame-options"] == "DENY"
    assert "frame-ancestors 'none'" in response.headers["content-security-policy"]
    assert response.headers["referrer-policy"] == "same-origin"
    if page.get_by_role("button", name="Alle Felder zeigen", exact=True).count():
        page.get_by_role("button", name="Alle Felder zeigen", exact=True).click()
    page.evaluate("""() => {
      window.probeClipboard = null;
      Object.defineProperty(navigator, 'clipboard', {configurable:true, value:{writeText:async text => {window.probeClipboard=text;}}});
    }""")
    button = page.get_by_role("button", name="Mit Claude bearbeiten", exact=True)
    expect(button).to_be_enabled()
    assert page.evaluate("window.probeClipboard") is None
    expect(page.locator('a[href^="https://claude.ai/new?q="]')).to_have_count(0)
    button.click()
    link = page.get_by_role("link", name="Claude öffnen", exact=False)
    expect(link).to_have_attribute("href", "https://claude.ai/new")
    copied = page.evaluate("window.probeClipboard")
    assert "Alex Beispiel" in copied and "Künstliches Anschreiben" in copied
    assert page.url.startswith(base + "/bewerbung/")
    page.evaluate("""() => {navigator.clipboard.writeText=async()=>{throw Error('synthetisch verweigert');};}""")
    button.click()
    expect(page.get_by_role("alert").filter(has_text="Auftrag konnte nicht kopiert werden")).to_be_visible()
    expect(link).to_have_count(0)
    ctx.close()
    print(f"OK {width}px: Schutzheader, Clipboard erst nach Klick, persönliche Texte ohne URL-Parameter, Kopierfehler")
