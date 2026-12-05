"""Chrome mit frei nachgebauten Formularen und künstlicher Erweiterungsbrücke; kein echter Arbeitgeberkontakt."""
import json
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parents[1]
PAKET={"bewerbung":{"id":"11111111-1111-4111-8111-111111111111","firma":"Prüffirma","link":"http://localhost:3002/karriere"},
       "profil":{"vorname":"Alex","nachname":"Beispiel","email":"test@example.invalid","telefon":"123","gehalt_wunsch":"85000","fruehester_start":"2027-03-01","linkedin":"https://example.invalid/alex"},
       "dateien":[{"art":"cv","name":"cv.pdf","url":"synthetisch"},{"art":"zeugnis","name":"zeugnis.pdf","url":"synthetisch"},{"art":"zertifikat","name":"zertifikat.pdf","url":"synthetisch"}],"konto":None}

with sync_playwright() as pw:
    browser=pw.chromium.launch(channel="chrome",headless=True)
    for width in [1280,390]:
        ctx=browser.new_context(viewport={"width":width,"height":900})
        ctx.route("**/*",lambda r:r.fulfill(status=200,body=(ROOT/('tests/allgemein.html' if '/allgemein' in r.request.url else 'tests/formular.html')).read_text(encoding='utf-8'),content_type='text/html') if r.request.url.startswith('http://localhost:3002/') else r.abort())
        p=ctx.new_page()
        dialoge=[];zustimmung=[False]
        p.on('dialog',lambda d:(dialoge.append(d.message),d.accept() if zustimmung[0] else d.dismiss()))
        try:
            p.goto('http://localhost:3002/karriere')
            p.evaluate("""paket=>{window.probeMeldungen=[];window.probePaket=paket;window.chrome={runtime:{sendMessage:async m=>{
              if(m.art==='HELFER_HELLO')return {rolle:'ziel',paket:window.probePaket};
              if(m.art==='HELFER_PAKET')return {paket:window.probePaket};
              if(m.art==='HELFER_DATEI'){window.probeMeldungen.push(m);return {base64:btoa('%PDF-1.4 fake'),ende:true,groesse:13,typ:'application/pdf',name:window.probePaket.dateien[m.index].name};}
              window.probeMeldungen.push(m);
              if(m.ereignis==='submit'){window.probePaket.submitArt=m.daten.art;window.probePaket.submitBis=Date.now()+60000;window.probePaket.submitVorherDanke=m.daten.warDanke;window.probePaket.submitVorherUrl=location.href.split('#')[0];}
              return {ok:true,status:'beworben'};
            }}};}""",PAKET)
            p.add_script_tag(path=str(ROOT/'danke.js'))
            p.add_script_tag(path=str(ROOT/'inhalt.js'))
            expect(p.get_by_role('button',name='Jetzt ausfüllen',exact=True)).to_be_visible()
            expect(p.locator('input[name="firstName"]')).to_have_value('')
            assert p.locator('input[name=resume]').evaluate('e=>e.files.length')==0
            assert not p.evaluate("window.probeMeldungen.some(m=>m.art==='HELFER_DATEI')")
            assert not p.locator('#jobradar-ausfuellhilfe').evaluate('e=>e.shadowRoot.textContent.includes("test@example.invalid")')
            assert not p.locator('#jobradar-ausfuellhilfe').evaluate('e=>[...e.shadowRoot.querySelectorAll("input")].some(f=>f.value.includes("test@example.invalid"))')
            # Seitenskripte können weder den Füllklick noch die Datei-Freigabe fälschen.
            p.locator('#jobradar-ausfuellhilfe').evaluate('e=>e.shadowRoot.querySelectorAll("button").forEach(b=>b.click())')
            p.wait_for_timeout(250)
            expect(p.locator('input[name="firstName"]')).to_have_value('')
            assert p.locator('input[name=resume]').evaluate('e=>e.files.length')==0
            # Auch ein echter Klick auf einen vom Seitencode getarnten Knopf braucht den nativen Dialog.
            p.get_by_role('button',name='Jetzt ausfüllen',exact=True).evaluate('e=>e.textContent="Stellenbeschreibung anzeigen"')
            p.get_by_role('button',name='Stellenbeschreibung anzeigen',exact=True).click()
            assert len(dialoge)==1 and 'Profilwerte' in dialoge[-1] and 'localhost:3002/karriere' in dialoge[-1]
            expect(p.locator('input[name="firstName"]')).to_have_value('')
            assert not p.evaluate("window.probeMeldungen.some(m=>m.art==='HELFER_DATEI')")
            p.get_by_role('button',name='Stellenbeschreibung anzeigen',exact=True).evaluate('e=>e.textContent="Jetzt ausfüllen"')
            zustimmung[0]=True
            p.get_by_role('button',name='Jetzt ausfüllen',exact=True).click()
            expect(p.locator('input[name="firstName"]')).to_have_value('Alex')
            expect(p.locator('input[name="lastName"]')).to_have_value('Beispiel')
            expect(p.locator('input[name="phone"]')).to_have_value('Eigener Wert')
            expect(p.locator('input[name="start"]')).to_have_value('2027-03-01')
            expect(p.locator('input[name="unknown"]')).to_have_value('')
            expect(p.locator('input[type=password]')).to_have_value('')
            expect(p.locator('input[type=checkbox]')).not_to_be_checked()
            assert p.locator('#verborgen').input_value()==''
            assert p.locator('input[name=resume]').evaluate('e=>e.files.length')==0
            assert not p.evaluate("window.probeMeldungen.some(m=>m.art==='HELFER_DATEI')")
            # Neue Felder brauchen einen neuen Klick, auch auf derselben Seite.
            p.locator('form').evaluate('e=>{const f=document.createElement("input");f.name="newFirstName";f.autocomplete="given-name";e.append(f)}')
            p.wait_for_timeout(350)
            expect(p.locator('input[name=newFirstName]')).to_have_value('')
            p.get_by_role('button',name='Jetzt ausfüllen',exact=True).click()
            expect(p.locator('input[name=newFirstName]')).to_have_value('Alex')
            zustimmung[0]=False
            p.get_by_role('button',name='Dateien anhängen',exact=True).click()
            assert 'Lebensläufe (CV)' in dialoge[-1]
            assert p.locator('input[name=resume]').evaluate('e=>e.files.length')==0
            assert not p.evaluate("window.probeMeldungen.some(m=>m.art==='HELFER_DATEI')")
            zustimmung[0]=True
            p.get_by_role('button',name='Dateien anhängen',exact=True).click()
            p.wait_for_function("document.querySelector('input[name=references]').files.length===1")
            assert p.locator('input[name=resume]').evaluate('(e)=>e.files[0].name')=='cv.pdf'
            assert p.locator('input[name=references]').evaluate('(e)=>e.files[0].name')=='zeugnis.pdf'
            assert p.locator('input[name=other]').evaluate('(e)=>e.files.length===1&&e.files[0].name==="zertifikat.pdf"')
            assert p.evaluate('window.absenden')==0
            # SPA-Navigation während eines laufenden Downloads darf keine Datei auf der neuen Seite anhängen.
            p.locator('input[name=resume]').evaluate('e=>e.value=""')
            p.evaluate("()=>{window.verzoegereDatei=true;const alt=chrome.runtime.sendMessage;chrome.runtime.sendMessage=async m=>{if(m.art==='HELFER_DATEI'&&window.verzoegereDatei){window.verzoegereDatei=false;await new Promise(r=>setTimeout(r,150));history.pushState({},'', '/anderer-schritt');}return alt(m)}}")
            p.get_by_role('button',name='Dateien anhängen',exact=True).click()
            p.wait_for_timeout(300)
            assert p.locator('input[name=resume]').evaluate('e=>e.files.length')==0
            assert not p.evaluate("window.probeMeldungen.some(m=>m.ereignis==='erkannt'||m.ereignis==='submit')")
            # Eine Bestätigung ohne Nutzer-Klick darf keinen Status auslösen.
            p.locator('body').evaluate("e=>{const d=document.createElement('p');d.id='alte-bestaetigung';d.textContent='Vielen Dank für Ihre Bewerbung';e.append(d)}")
            p.wait_for_timeout(400)
            assert not p.evaluate("window.probeMeldungen.some(m=>m.ereignis==='erkannt')")
            # Auch requestSubmit() aus fremdem Seitencode ist keine bewusste Nutzerbestätigung.
            p.evaluate("document.querySelectorAll('[required]').forEach(e=>e.required=false);document.querySelector('input[type=password]').remove();document.querySelector('#alte-bestaetigung').remove();document.querySelector('form').requestSubmit()")
            p.wait_for_timeout(250)
            assert not p.evaluate("window.probeMeldungen.some(m=>m.ereignis==='submit')")
            p.get_by_role('button',name='Bewerbung senden',exact=True).click()
            p.wait_for_function("window.probeMeldungen.some(m=>m.ereignis==='submit')")
            p.locator('body').evaluate("e=>{const d=document.createElement('p');d.textContent='Vielen Dank für Ihre Bewerbung';e.append(d)}")
            p.wait_for_function("window.probeMeldungen.some(m=>m.ereignis==='erkannt')")
            assert len(p.evaluate("window.probeMeldungen.filter(m=>m.ereignis==='erkannt')"))==1
            assert p.evaluate('document.documentElement.scrollWidth<=window.innerWidth')
            for mehrfach in [True,False]:
                q=ctx.new_page();q.on('dialog',lambda d:d.accept());q.goto('http://localhost:3002/allgemein')
                if not mehrfach:q.locator('input[type=file]').evaluate('e=>e.multiple=false')
                q.evaluate("""paket=>{paket.konto={email:'anderes-konto@example.invalid',angelegt_am:'2026-01-01'};window.chrome={runtime:{sendMessage:async m=>m.art==='HELFER_HELLO'?{rolle:'ziel',paket}:m.art==='HELFER_PAKET'?{paket}:m.art==='HELFER_DATEI'?{base64:btoa('%PDF-fake'),ende:true,groesse:9,typ:'application/pdf',name:paket.dateien[m.index].name}:{ok:true}}}}""",PAKET)
                q.add_script_tag(path=str(ROOT/'danke.js'))
                q.add_script_tag(path=str(ROOT/'inhalt.js'))
                expect(q.locator('input[name=fullName]')).to_have_value('')
                assert not q.locator('#jobradar-ausfuellhilfe').evaluate('e=>e.shadowRoot.textContent.includes("anderes-konto@example.invalid")')
                q.get_by_role('button',name='Jetzt ausfüllen',exact=True).click()
                expect(q.locator('input[name=fullName]')).to_have_value('Alex Beispiel')
                expect(q.locator('input[name=linkedin]')).to_have_value('https://example.invalid/alex')
                expect(q.locator('input[name=referrer_first_name]')).to_have_value('')
                assert q.locator('input[type=file]').evaluate('e=>e.files.length')==0
                q.get_by_role('button',name='Dateien anhängen',exact=True).click()
                q.wait_for_function('document.querySelector("input[type=file]").files.length==='+str(3 if mehrfach else 1))
                assert q.locator('input[type=file]').evaluate('(e)=>e.files[0].name')=='cv.pdf'
                q.close()
            print(f'OK {width}px: Standardfelder, eigene Werte, Dateien nach Art, Schutz und Erkennung erst nach echtem Nutzer-Klick',flush=True)
        except Exception:
            ziel=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT.parents[1]/'.test-temp'
            ziel.mkdir(parents=True,exist_ok=True)
            p.screenshot(path=str(ziel/f'helfer-dom-fehler-{width}.png'),full_page=True)
            raise
        finally:ctx.close()
    browser.close()
