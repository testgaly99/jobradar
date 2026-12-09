"""Pendelzeit-Oberfläche mit ausschließlich künstlichen Daten und lokaler API."""
from playwright.sync_api import expect


def pruefe_pendeln(browser, width, context, session, base, log):
    for mode in ['pendel-normal-', 'pendel-ohne036-', 'pendel-ohne-start-', 'pendel-rpcfehlt-']:
        ctx = context(browser, width)
        session(ctx, mode + str(width))
        page = ctx.new_page()
        page.goto(base + '/stellen?pendel_max=30&pendel_bekannt=1')
        if mode == 'pendel-normal-':
            # 8 Stellen bis 30 Min. plus die Remote-Stelle (Q526: Remote bleibt bei „nur bekannte“ sichtbar)
            expect(page.locator('#stellenliste > li')).to_have_count(9)
            expect(page.locator('#stellenliste > li').first).to_contain_text('Pendelstelle 55')
            expect(page.locator('#stellenliste > li', has_text='Pendelstelle 64')).to_have_count(1)
            expect(page.locator('#stellenliste .pendelzeit').first).to_have_text('🚆 20 Min. · 1 Umstieg nach Garching')
            expect(page.get_by_text('9 Treffer', exact=False)).to_be_visible()
            page.goto(base + '/stellen?sort=rangliste&pendel_max=30&pendel_bekannt=1')
            expect(page.locator('.kachel-name')).to_have_count(1)
            expect(page.locator('.kachel-kopf')).to_contain_text('9 Stellen')
            page.locator('.kachel > summary').click()
            expect(page.locator('.kachel .stelle')).to_have_count(9)
            expect(page.locator('.kachel .pendelzeit').first).to_contain_text('20 Min.')
            page.goto(base + '/stellen/Testfirma%20A%3Apendel055')
            expect(page.locator('.pendelzeit')).to_have_text('🚆 20 Min. · 1 Umstieg nach Garching')
        elif mode == 'pendel-rpcfehlt-':
            expect(page.get_by_role('status').filter(has_text='ohne Pendelfilter')).to_be_visible()
            expect(page.get_by_label('Pendelzeit höchstens', exact=True)).to_have_count(0)
            expect(page.locator('#stellenliste > li')).to_have_count(50)
        else:
            expect(page.get_by_label('Pendelzeit höchstens', exact=True)).to_have_count(0)
            expect(page.locator('.pendelzeit')).to_have_count(0)
        page.goto(base + '/konto')
        if mode == 'pendel-ohne036-':
            expect(page.get_by_text('Pendeln geht erst nach Migration 036.', exact=True)).to_be_visible()
        elif mode == 'pendel-normal-':
            page.get_by_label('Haltestelle oder Ort', exact=True).fill('Beispiel')
            page.get_by_role('button', name='Haltestellen suchen', exact=True).click()
            expect(page.get_by_role('status').filter(has_text='2 Haltestellen gefunden')).to_be_visible()
            auswahl = page.get_by_label('Start-Haltestelle', exact=True)
            expect(auswahl.locator('option')).to_have_count(3)  # Platzhalter + 2 Haltestellen statt 25 Steige
            expect(auswahl.locator('option', has_text='Beispiel Bahnhof')).to_have_count(1)
            page.get_by_label('Start-Haltestelle', exact=True).select_option('pendel-zwei')
            page.get_by_label('Fußweg zur Haltestelle (Minuten)', exact=True).fill('7')
            page.get_by_role('button', name='Pendeln speichern', exact=True).click()
            expect(page.get_by_role('status').filter(has_text='Pendeln gespeichert')).to_be_visible()
            expect(page.get_by_label('Start-Haltestelle', exact=True)).to_have_value('pendel-zwei')
            page.get_by_role('button', name='Pendeln deaktivieren', exact=True).click()
            expect(page.get_by_role('status').filter(has_text='Pendeln deaktiviert')).to_be_visible()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'Horizontaler Überlauf bei Pendeln'
        ctx.close()
    admin = context(browser, width)
    session(admin, 'pendel-admin-' + str(width))
    page = admin.new_page()
    page.goto(base + '/stellen/Testfirma%20A%3Apendel055')
    page.get_by_label('Stadt des Büros', exact=True).select_option('Garching')
    page.get_by_label('Büroadresse', exact=True).fill('Beispielweg 5')
    page.get_by_role('button', name='Büroadresse eintragen/ändern', exact=True).click()
    expect(page.get_by_role('status').filter(has_text='wird heute Nacht verortet')).to_be_visible()
    expect(page.get_by_text('Beispielweg 5 · Garching – wird heute Nacht verortet', exact=True)).to_be_visible()
    admin.close()
    print(f'OK {width}px: Pendeln global vor Pagination, Ranking/aufgeklappte Karten, fehlende 036/RPC, Haltestellensuche, Speichern/Deaktivieren, Handadresse', flush=True)
