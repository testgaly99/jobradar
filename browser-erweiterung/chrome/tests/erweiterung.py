"""Echte entpackte Erweiterung im isolierten Chrome; eigener künstlicher Server, keine Konten oder Arbeitgeber."""
import json
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parents[1]
ZIEL=Path(sys.argv[1]).resolve()
ZIEL.mkdir(parents=True,exist_ok=True)
ORIGIN='http://localhost:3002'
ID='11111111-1111-4111-8111-111111111111'
PAKET={'bewerbung':{'id':ID,'firma':'Prüffirma','titel':'Künstliche Analyse','link':ORIGIN+'/karriere'},
       'profil':{'vorname':'Alex','nachname':'Beispiel','email':'test@example.invalid','telefon':'123','gehalt_wunsch':'85000','fruehester_start':'2027-03-01'},
       'dateien':[{'art':'cv','name':'CV Probe','url':ORIGIN+'/storage/v1/object/sign/dokumente/probe/cv.pdf?token=synthetisch'}], 'konto':None}
STAND={'status':'gemerkt','meldungen':[]}

class Seite(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def antworte(self,body,typ='text/html; charset=utf-8'):
        b=body if isinstance(body,bytes) else body.encode('utf-8')
        self.send_response(200);self.send_header('Content-Type',typ);self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
    def do_GET(self):
        if self.path.startswith('/storage/'):
            return self.antworte(b'%PDF-1.4\n% rein kuenstlich\n%%EOF','application/pdf')
        if self.path.startswith('/api/bewerberkonten'):
            return self.antworte(json.dumps({'konto':None}),'application/json')
        if self.path=='/app':
            return self.antworte('<!doctype html><meta charset="utf-8"><button id="start">Bewerben</button><p id="antwort"></p><p id="stand"></p><script>const p='+json.dumps(PAKET)+';document.querySelector("#start").onclick=()=>window.postMessage({jobradar:"bewerben",paket:p},location.origin);window.addEventListener("message",e=>{if(e.source===window&&e.origin===location.origin&&e.data?.jobradar==="bewerben-ok")document.querySelector("#antwort").textContent="Erweiterung bestätigt"});window.addEventListener("jobradar:bewerben-geaendert",()=>document.querySelector("#stand").textContent="Stand aktualisiert");</script>')
        if self.path=='/thank-you':return self.antworte('<!doctype html><meta charset="utf-8"><p>Vielen Dank für Ihre Bewerbung</p>')
        body=(ROOT/'tests/formular.html').read_text(encoding='utf-8').split('<script>')[0]
        body=body.replace('<input type="password" aria-label="Passwort">','')
        self.antworte(body+'<script>document.querySelector("form").addEventListener("submit",e=>{e.preventDefault();location.href="/thank-you"});</script>')
    def do_POST(self):
        n=int(self.headers.get('Content-Length','0'))
        assert n<32000
        d=json.loads(self.rfile.read(n))
        STAND['meldungen'].append({'pfad':self.path,'daten':d})
        if self.path.endswith('/abgeschickt'):STAND['status']='beworben'
        elif self.path.endswith('/rueckgaengig'):STAND['status']='gemerkt'
        else:raise AssertionError(self.path)
        self.antworte(json.dumps({'ok':True,'status':STAND['status']}),'application/json')

server=ThreadingHTTPServer(('127.0.0.1',3002),Seite)
thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
try:
    with sync_playwright() as pw:
        profile=tempfile.mkdtemp(prefix='chrome-helfer-',dir=ZIEL)
        ctx=pw.chromium.launch_persistent_context(profile,channel='chrome',headless=True,ignore_default_args=['--disable-extensions'],args=['--enable-unsafe-extension-debugging'],viewport={'width':1280,'height':900})
        p=None
        try:
            cdp=ctx.browser.new_browser_cdp_session()
            ext=cdp.send('Extensions.loadUnpacked',{'path':str(ROOT)})['id']
            # Keine fremden Webseiten: Chrome-Profil ausschließlich künstlich und ohne Anmeldung.
            ctx.route('**/*',lambda r:r.continue_() if r.request.url.startswith(ORIGIN+'/') or r.request.url.startswith('chrome-extension://') else r.abort())
            optionen=ctx.new_page();optionen.goto(f'chrome-extension://{ext}/options.html')
            optionen.get_by_label('Adresse deiner Jobradar-Website',exact=True).fill(ORIGIN)
            optionen.get_by_role('button',name='Verbinden',exact=True).click()
            expect(optionen.get_by_role('status')).to_contain_text('Verbunden')
            worker=ctx.service_workers[0] if ctx.service_workers else ctx.wait_for_event('serviceworker')
            optionen.wait_for_function("async()=> (await chrome.scripting.getRegisteredContentScripts()).some(s=>s.id==='helfer-app')")
            app=ctx.new_page();app.goto(ORIGIN+'/app');app.wait_for_timeout(200)
            with ctx.expect_page() as neu:app.get_by_role('button',name='Bewerben',exact=True).click()
            p=neu.value;p.wait_for_url(ORIGIN+'/karriere')
            dialoge=[];zustimmung=[False]
            p.on('dialog',lambda d:(dialoge.append(d.message),d.accept() if zustimmung[0] else d.dismiss()))
            expect(app.locator('#antwort')).to_have_text('Erweiterung bestätigt')
            expect(p.get_by_role('button',name='Jetzt ausfüllen',exact=True)).to_be_visible()
            expect(p.locator('input[name=firstName]')).to_have_value('')
            assert p.locator('input[name=resume]').evaluate('e=>e.files.length')==0
            p.locator('#jobradar-ausfuellhilfe').evaluate('e=>e.shadowRoot.querySelectorAll("button").forEach(b=>b.click())')
            p.wait_for_timeout(250)
            expect(p.locator('input[name=firstName]')).to_have_value('')
            assert p.locator('input[name=resume]').evaluate('e=>e.files.length')==0
            # Fremder Seitencode benennt den echten Knopf um; der native Dialog bleibt trotzdem verbindlich.
            p.evaluate('window.confirm=()=>true')
            p.get_by_role('button',name='Jetzt ausfüllen',exact=True).evaluate('e=>e.textContent="Stellenbeschreibung anzeigen"')
            p.get_by_role('button',name='Stellenbeschreibung anzeigen',exact=True).click()
            assert len(dialoge)==1 and 'Profilwerte' in dialoge[-1] and 'localhost:3002/karriere' in dialoge[-1]
            expect(p.locator('input[name=firstName]')).to_have_value('')
            p.get_by_role('button',name='Stellenbeschreibung anzeigen',exact=True).evaluate('e=>e.textContent="Jetzt ausfüllen"')
            zustimmung[0]=True
            p.get_by_role('button',name='Jetzt ausfüllen',exact=True).click()
            expect(p.locator('input[name=firstName]')).to_have_value('Alex')
            assert p.locator('input[name=resume]').evaluate('e=>e.files.length')==0
            zustimmung[0]=False
            p.get_by_role('button',name='Dateien anhängen',exact=True).click()
            assert 'Lebensläufe (CV)' in dialoge[-1]
            assert p.locator('input[name=resume]').evaluate('e=>e.files.length')==0
            zustimmung[0]=True
            p.get_by_role('button',name='Dateien anhängen',exact=True).click()
            p.wait_for_function("document.querySelector('input[name=resume]').files.length===1")
            assert p.locator('input[name=resume]').evaluate('e=>e.files[0].name')=='CV Probe.pdf'
            assert STAND['meldungen']==[]
            expect(p.locator('input[type=checkbox]')).not_to_be_checked()
            p.locator('input[name=unknown]').fill('Künstliche Antwort')
            p.locator('input[type=checkbox]').check()
            p.get_by_role('button',name='Bewerbung senden',exact=True).click()
            p.wait_for_url(ORIGIN+'/thank-you')
            expect(p.get_by_text('Als beworben gespeichert (automatisch erkannt)',exact=True)).to_be_visible()
            assert STAND['status']=='beworben' and STAND['meldungen'][-1]['daten']=={'quelle':'erkannt'}
            expect(app.locator('#stand')).to_have_text('Stand aktualisiert')
            p.get_by_role('button',name='Rückgängig',exact=True).click()
            expect(p.get_by_text('Wieder als gemerkt gespeichert.',exact=True)).to_be_visible()
            assert STAND['status']=='gemerkt'
            p.get_by_role('button',name='Ausfüllhilfe beenden',exact=True).click()
            expect(p.locator('#jobradar-ausfuellhilfe')).to_have_count(0)
            daten=worker.evaluate("async()=>({s:await chrome.storage.session.get(null),l:await chrome.storage.local.get(null)})")
            assert not any(k.startswith('helfer:') for k in daten['s'])
            assert daten['l']=={'appOrigin':ORIGIN}
            assert not worker.evaluate("async()=> (await chrome.scripting.getRegisteredContentScripts()).some(s=>s.id.startsWith('helfer-ziel-'))")
            print('OK native Erweiterung: installieren, verbinden, echter App-Tab, eigener Ziel-Tab, Datei, Nutzer-Absenden, Erkennung, Rückgängig, Aufräumen',flush=True)
        except Exception:
            if p and not p.is_closed():p.screenshot(path=str(ZIEL/'helfer-nativ-fehler.png'),full_page=True)
            raise
        finally:ctx.close()
finally:
    server.shutdown();server.server_close();thread.join()
