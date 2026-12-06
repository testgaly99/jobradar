"""Google-Oberfläche mit vollständig künstlichen Antworten am isolierten Server."""
from playwright.sync_api import expect

APP='00000000-0000-4000-8000-000000003951'
IV='00000000-0000-4000-8000-000000003952'

def pruefe_google(browser,width,context,session,base,log):
    for mode,text in [('leer','Nicht verbunden'),('unterbrochen','Verbindung unterbrochen'),('trennen','Wird beim nächsten Abgleich'),('fehlt','noch nicht verfügbar')]:
        ctx=context(browser,width);session(ctx,f'google-admin-{mode}-{width}');p=ctx.new_page();p.goto(base+'/konto')
        expect(p.get_by_text(text,exact=False).first).to_be_visible();ctx.close()
    ctx=context(browser,width);session(ctx,f'google-admin-{width}');p=ctx.new_page();fehler=[];p.on('pageerror',lambda e:fehler.append(str(e)))
    p.goto(base+'/konto');expect(p.get_by_text('Verbunden mit post@example.com',exact=False)).to_be_visible()
    p.goto(base+'/bewerbung/'+APP)
    p.get_by_text('Einladung zur Analyse',exact=False).click()
    expect(p.get_by_text('Nur künstlicher Mailtext',exact=False)).to_be_visible()
    expect(p.locator('img[data-google-xss]')).to_have_count(0)
    expect(p.get_by_role('link',name='In Gmail öffnen').first).to_have_attribute('href','https://mail.google.com/mail/u/0/#all/abc1')
    p.get_by_text('Mehrdeutige Bewerbungsmail',exact=False).click()
    p.get_by_role('button',name='Mail dieser Bewerbung zuordnen').click()
    expect(p.get_by_role('button',name='Mail dieser Bewerbung zuordnen')).to_have_count(0)
    p.get_by_role('button',name='Rückgängig',exact=True).click();expect(p.get_by_text('Rückgängig gemacht',exact=True)).to_be_visible()
    p.goto(base+f'/bewerbung/{APP}/briefing/{IV}')
    expect(p.get_by_role('heading',name='Briefing: Prüffirma Google')).to_be_visible()
    expect(p.get_by_text('Künstliche Vorbereitungsfrage',exact=True)).to_be_visible()
    p.goto(base+'/konto')
    with p.expect_download() as download:p.get_by_role('link',name='Google-Mails und Automatik exportieren',exact=True).click()
    assert download.value.suggested_filename.endswith('.json')
    p.goto(base+'/konto');p.get_by_role('button',name='Trennen',exact=True).click()
    expect(p.get_by_text('Wird beim nächsten Abgleich',exact=False)).to_be_visible()
    p.on('dialog',lambda d:d.accept());p.get_by_role('button',name='Gespeicherte Mails löschen').click()
    expect(p.get_by_role('status').filter(has_text='Gespeicherte Mails gelöscht')).to_be_visible()
    p.goto(base+'/bewerbung/'+APP);expect(p.get_by_text('Noch keine Mails.',exact=True)).to_be_visible()
    assert not fehler,fehler
    ctx.close()
    ctx=context(browser,width);p=ctx.new_page()
    assert p.goto(base+'/api/google/start').status==404
    ctx.close()
    ctx=context(browser,width);session(ctx,f'google-freund-{width}');p=ctx.new_page();p.goto(base+'/konto')
    expect(p.get_by_role('heading',name='Google (Gmail und Kalender)',exact=True)).to_have_count(0)
    for ziel in ['/api/google/start','/export/google',f'/bewerbung/{APP}/briefing/{IV}']:
        assert p.goto(base+ziel).status==404
    ctx.close()
    print(f'OK {width}px: Google-Zustände, Mails/Zuordnung/Undo, Briefing/Export, Trennen/Löschen und Nicht-Admin-Grenzen')
