// Isoliertes Inhalts-Skript: vor Freigabe durch den Hintergrund werden keine Formularfelder gelesen.
(() => {
  if(globalThis.__jobradarHelferGestartet)return;
  globalThis.__jobradarHelferGestartet=true;
  const sende=m=>chrome.runtime.sendMessage(m).then(r=>{if(r?.fehler)throw Error(r.fehler);return r;});
  const klar=s=>String(s??'').replace(/([a-z])([A-Z])/g,'$1 $2').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/linked in/g,'linkedin').replace(/[-_*✱:]/g,' ').replace(/\s+/g,' ').trim();
  const sichtbar=e=>{
    if(e.disabled||e.readOnly||e.closest('[hidden],[inert]'))return false;
    if(e.getClientRects().length>0&&getComputedStyle(e).visibility!=='hidden')return true;
    // Upload-Inputs sind oft hinter einem sichtbaren zugeordneten Label verborgen; keine fremden Knöpfe klicken.
    return e.type==='file'&&[...(e.labels??[])].some(l=>!l.closest('[hidden],[inert]')&&l.getClientRects().length>0&&getComputedStyle(l).visibility!=='hidden');
  };
  function beschriftung(e){return [e.getAttribute('aria-label'),...(e.labels??[]),...(e.getAttribute('aria-labelledby')??'').split(/\s+/).map(id=>document.getElementById(id))].map(x=>typeof x==='string'?x:x?.textContent).filter(Boolean).join(' ').slice(0,1000);}
  function merkmal(e){return [e.getAttribute('aria-label'),...(e.labels??[])].map(x=>typeof x==='string'?x:x?.textContent).concat([beschriftung(e),e.name,e.id]).map(klar).filter(Boolean);}
  const felder={vorname:/^(vorname|first name|given name|firstname)$/,nachname:/^(nachname|last name|family name|surname|lastname)$/,
    name:/^(name|full name|vollstandiger name|vor und nachname|your name)$/,email:/^(e mail|email|email address|e-mail(?:-adresse)?|e mail adresse)$/,
    telefon:/^(telefon|telefonnummer|phone|phone number|mobile|mobile phone)$/,strasse:/^(stra(ss|ß)e(?: und hausnummer)?|street(?: address)?|address|anschrift)$/,
    hausnummer:/^(hausnummer|house number)$/,plz:/^(plz|postleitzahl|postal code|zip|zip code)$/,ort:/^(ort|wohnort|city|town|current location)$/,
    linkedin:/^(linkedin|linkedin url|linkedin profile|linkedin profil)$/,gehalt_wunsch:/^(gehaltswunsch|gehaltsvorstellung|gehaltsvorstellungen|salary|salary expectations|expected salary)$/,
    kuendigungsfrist_text:/^(kundigungsfrist|notice period)$/,fruehester_start:/^(fruhester (?:eintrittstermin|start)|earliest start(?: date)?|start date|available from|availability)$/};
  function art(e){
    const m=merkmal(e);if(m.some(s=>/referr(?:er|al)|empfehler|your manager|name of|company name/.test(s)))return null;
    for(const [k,re] of Object.entries(felder))if(m.some(s=>re.test(s)))return k;
    const auto=e.autocomplete?.split(/\s+/).at(-1);
    return {'given-name':'vorname','family-name':'nachname',name:'name',email:'email',tel:'telefon','street-address':'strasse','postal-code':'plz','address-level2':'ort'}[auto]??null;
  }
  function formular(e){
    const f=e.closest('form,[role=form]');if(!f)return false;
    return !!f.querySelector('input[type=file],input[type=password]')||[...f.querySelectorAll('button,input[type=submit]')].some(b=>/bewerb|apply|submit application|register|registrier|sign in|log in|anmelden/i.test(b.textContent||b.value));
  }
  function dateiArt(e){
    const s=merkmal(e).join(' ');
    if(/anschreiben|cover.?letter|motivation/.test(s))return 'anschreiben';
    if(/lebenslauf|resume|(?:^|\s)cv(?:\s|$)/.test(s))return 'cv';
    if(/zeugnis|reference/.test(s))return 'zeugnis';
    if(/zertifikat|certificat/.test(s))return 'zertifikat';
    if(/weitere|additional|other|sonstige|anlagen/.test(s))return 'sonstiges';
    if(/dokument|document|attachment/.test(s))return 'alle';
    return null;
  }
  function danke(){
    const text=document.body.innerText.replace(/\s+/g,' ').trim();
    if([...document.querySelectorAll('input,select,textarea')].some(e=>sichtbar(e)&&e.willValidate&&!e.validity.valid))return false;
    if(/bitte.{0,80}pflichtfelder|please.{0,80}required fields|bewerbung.{0,40}nicht.{0,30}(?:gesendet|ubermittelt|übermittelt)|application.{0,40}(?:not submitted|failed)/i.test(text)||[...document.querySelectorAll('[aria-invalid=true],.error,[role=alert]')].some(e=>sichtbar(e)&&e.textContent.trim()))return false;
    return istDankeSeite(location.href,text)&&(/vielen dank|bewerbung ist eingegangen|thank you for applying|application has been submitted/i.test(text)||![...document.querySelectorAll('form input:not([type=hidden])')].some(sichtbar));
  }
  async function starten(){
    const hallo=await sende({art:'HELFER_HELLO'});
    if(hallo?.rolle==='app'){
      window.addEventListener('message',async e=>{
        if(e.source!==window||e.origin!==location.origin||e.data?.jobradar!=='bewerben')return;
        const id=e.data.paket?.bewerbung?.id;
        try{const r=await sende({art:'HELFER_START',paket:e.data.paket});window.postMessage({jobradar:'bewerben-ok',id:r.id},location.origin);}
        catch(err){window.postMessage({jobradar:'bewerben-abgelehnt',id,fehler:err.message},location.origin);}
      });return;
    }
    if(hallo?.rolle!=='ziel'||!hallo.paket)return;
    let paket=hallo.paket,laeuft=false,ende=false,timer,gefuellt=0,erkannt=false,geste=null,letztesSubmit=null,profilSeite=null;
    const gefuelltFelder=new WeakSet(),hinweise=new Set();
    const host=document.createElement('aside');host.id='jobradar-ausfuellhilfe';
    Object.assign(host.style,{position:'fixed',right:'12px',bottom:'12px',zIndex:'2147483647',maxWidth:'calc(100vw - 24px)'});
    const shadow=host.attachShadow({mode:'open'}),style=document.createElement('style');
    style.textContent=':host{font:14px/1.4 system-ui;color:#17211d}section{background:#fff;border:2px solid #18734a;border-radius:8px;padding:12px;width:310px;max-width:calc(100vw - 52px);max-height:40vh;overflow:auto;box-shadow:0 2px 14px #0003}p{margin:0 0 8px}button,input{font:inherit;max-width:100%;margin:3px 0;padding:6px}button{cursor:pointer}';
    const box=document.createElement('section');box.setAttribute('aria-label','Jobradar Ausfüllhilfe');box.setAttribute('aria-live','polite');
    shadow.append(style,box);document.body.append(host);
    const status=document.createElement('p'),notiz=document.createElement('p'),konto=document.createElement('div');box.append(status,notiz);
    const knopf=(text,fn)=>{const b=document.createElement('button');b.type='button';b.textContent=text;b.addEventListener('click',async e=>{if(!e.isTrusted)return;b.disabled=true;try{await fn();}catch(err){notiz.textContent=err.message;}finally{b.disabled=false;}});box.append(b);return b;};
    const melden=(ereignis,daten={})=>sende({art:'HELFER_MELDUNG',ereignis,daten});
    const rueck=knopf('Rückgängig',async()=>{await melden('rueckgaengig');notiz.textContent='Wieder als gemerkt gespeichert.';rueck.hidden=true;erkannt=false;});rueck.hidden=true;
    knopf('Abgeschickt → als beworben markieren',async()=>{await melden('abgeschickt');notiz.textContent='Als beworben gespeichert.';});
    function freigeben(dateien){
      const seite=location.href,u=new URL(seite);
      const daten=dateien?'Ausgewählte Lebensläufe (CV), Anschreiben und Anlagen anhängen? Die Seite kann Dateien dabei sofort hochladen.':'Profilwerte wie Name, Anschrift, E-Mail, Telefon und Gehaltswunsch ausfüllen? Die Seite kann diese Werte sofort lesen.';
      // Der Seitencode kann unseren sichtbaren Knopf verändern; der native Dialog läuft in der isolierten Erweiterungswelt.
      if(window.confirm(`Jobradar: ${daten}\n\nZiel: ${u.host}${u.pathname}`)&&seite===location.href)return pruefen(dateien?{dateien:true}:{fuellen:true});
    }
    knopf('Jetzt ausfüllen',()=>freigeben(false));
    knopf('Dateien anhängen',()=>freigeben(true));
    knopf('Felder erneut prüfen',()=>{hinweise.clear();return pruefen();});
    knopf('Ausfüllhilfe beenden',async()=>{await melden('stop');beenden();});box.append(konto);
    function beenden(){ende=true;clearTimeout(timer);observer.disconnect();document.removeEventListener('click',geklickt,true);document.removeEventListener('submit',abgesendet,true);document.removeEventListener('keydown',taste,true);host.remove();}
    function kontoFrage(){
      if(konto.childNodes.length){if(paket.submitArt==='konto'&&!paket.konto)konto.querySelector('p').textContent='Konto angelegt?';return;}
      const text=document.createElement('p');text.textContent=paket.konto?'Konto vorhanden – Chrome füllt dein Passwort':paket.submitArt==='konto'?'Konto angelegt?':'Hast du hier ein Konto?';konto.append(text);
      if(paket.konto)return;
      const email=document.createElement('input');email.type='email';email.value=profilSeite===location.href?paket.profil.email||'':'';email.setAttribute('aria-label','E-Mail für Konto-Merker');konto.append(email);
      const ja=document.createElement('button');ja.type='button';ja.textContent='Ja, merken';ja.addEventListener('click',async e=>{if(!e.isTrusted)return;ja.disabled=true;try{await melden('konto',{email:email.value.trim()});text.textContent='Konto-Merker gespeichert.';}catch(err){notiz.textContent=err.message;}finally{ja.disabled=false;}});konto.append(ja);
      const nein=document.createElement('button');nein.type='button';nein.textContent='Nein, registrieren';nein.addEventListener('click',()=>{text.textContent='Bitte den Registrieren-Link der Karriereseite selbst wählen. Passwort und Einwilligungen trägst du selbst ein.';});konto.append(nein);
    }
    async function holeDatei(index){
      const teile=[];let offset=0,typ,name;
      for(;;){const r=await sende({art:'HELFER_DATEI',index,offset});if(typeof r?.base64!=='string'||r.groesse>50*1024*1024)throw Error('Unterlagen konnten nicht geladen werden.');
        const text=atob(r.base64),bytes=Uint8Array.from(text,c=>c.charCodeAt(0));teile.push(bytes);offset+=bytes.length;typ=r.typ;name=r.name;
        if(r.ende)break;if(!bytes.length||offset>50*1024*1024)throw Error('Unterlagen konnten nicht geladen werden.');
      }
      return new File(teile,name,{type:typ});
    }
    async function pruefen({fuellen=false,dateien=false}={}){
      if(laeuft||ende)return;laeuft=true;
      const seite=location.href;
      try{
        const r=await sende({art:'HELFER_PAKET'});if(!r?.paket){beenden();return;}paket=r.paket;
        if(seite!==location.href)return;
        if(profilSeite!==null&&profilSeite!==seite){profilSeite=null;konto.replaceChildren();}
        if(fuellen){profilSeite=seite;konto.replaceChildren();}
        if(document.querySelector('script[src*="smartrecruiters.com"],script[src*="myworkdayjobs.com"],iframe[src*="smartrecruiters.com"],iframe[src*="myworkdayjobs.com"]')){notiz.textContent='Ausfüllhilfe für dieses System noch nicht freigegeben.';return;}
        const liste=[...document.querySelectorAll('input,select,textarea')].filter(e=>sichtbar(e)&&formular(e));
        const reserviert=new Set(liste.filter(e=>e.type==='file').map(dateiArt).filter(a=>a&&a!=='alle'&&a!=='sonstiges'));
        const haus=liste.some(e=>art(e)==='hausnummer'),adresse=(paket.profil.strasse||'').match(/^(.*?)\s+(\d+\S*)$/);
        for(const e of liste){
          if(ende||seite!==location.href)return;
          if(['password','hidden','checkbox','radio','submit','button','reset','image'].includes(e.type))continue;
          if(e.type==='file'){
            if(!dateien)continue;
            if(e.files.length)continue;
            const a=dateiArt(e);if(!a)continue;
            let ds=paket.dateien.map((d,index)=>({...d,index})).filter(d=>a==='alle'?!reserviert.has(d.art):a==='sonstiges'?['zeugnis','zertifikat','sonstiges'].includes(d.art)&&!reserviert.has(d.art):d.art===a);
            if(a==='alle'&&!e.multiple){ds=ds.filter(d=>d.art==='cv');if(paket.dateien.length>1)hinweise.add('Weitere Dokumente bitte selbst hinzufügen.');}
            if(!e.multiple&&ds.length>1){hinweise.add('Mehrere passende Dokumente: bitte selbst auswählen.');continue;}
            if(!ds.length)continue;
            try{const transfer=new DataTransfer();for(const d of ds){const f=await holeDatei(d.index),accept=e.accept.toLowerCase().split(',').map(s=>s.trim()).filter(Boolean);
                if(accept.length&&!accept.some(s=>s.startsWith('.')?f.name.toLowerCase().endsWith(s):s.endsWith('/*')?f.type.startsWith(s.slice(0,-1)):s===f.type))throw Error('Dateiformat passt nicht zum Upload-Feld. Bitte manuell prüfen.');transfer.items.add(f);}
              if(ende||seite!==location.href||!e.isConnected)continue;
              e.files=transfer.files;
            }catch(err){hinweise.add(err.message);continue;}
          }else{
            if(!fuellen)continue;
            if(String(e.value).trim()||e.getAttribute('role')==='combobox')continue;
            const a=art(e);let wert=a==='name'?[paket.profil.vorname,paket.profil.nachname].filter(Boolean).join(' '):a==='hausnummer'?(adresse?.[2]||''):a==='strasse'&&haus?(adresse?.[1]||''):paket.profil[a];
            if(!a||wert==null||wert==='')continue;wert=String(wert);
            if(e.tagName==='SELECT'){const o=[...e.options].find(o=>!o.disabled&&(klar(o.textContent)===klar(wert)||o.value===wert));if(!o)continue;e.value=o.value;}
            else{if(e.type==='date'&&!/^\d{4}-\d{2}-\d{2}$/.test(wert))continue;const proto=e.tagName==='TEXTAREA'?HTMLTextAreaElement.prototype:HTMLInputElement.prototype;Object.getOwnPropertyDescriptor(proto,'value').set.call(e,wert);}
          }
          e.dispatchEvent(new Event('input',{bubbles:true}));e.dispatchEvent(new Event('change',{bubbles:true}));
          if(!gefuelltFelder.has(e)){gefuelltFelder.add(e);gefuellt++;}e.classList.add('jobradar-gefuellt');e.classList.remove('jobradar-pflicht-leer');e.style.outline='2px solid #18734a';
        }
        let leer=0;for(const e of liste)if(e.required&&(e.type==='checkbox'?!e.checked:e.type==='file'?!e.files.length:!String(e.value).trim())){leer++;e.classList.add('jobradar-pflicht-leer');if(!gefuelltFelder.has(e))e.style.outline='2px solid #b66a00';}else e.classList.remove('jobradar-pflicht-leer');
        status.textContent=`Jobradar hat ${gefuellt} Felder ausgefüllt · ${leer} Pflichtfelder leer · Ausfüllen und Dateien jeweils per Klick freigeben, dann prüfen und selbst absenden`;
        if(hinweise.size)notiz.textContent=[...hinweise].join(' ');
        if(liste.some(e=>e.type==='password')||paket.konto||paket.submitArt==='konto')kontoFrage();
        if(!erkannt&&paket.submitArt==='bewerbung'&&paket.submitBis>=Date.now()&&!(paket.submitVorherDanke&&paket.submitVorherUrl===location.href.split('#')[0])&&danke()){
          erkannt=true;try{await melden('erkannt');notiz.textContent='Als beworben gespeichert (automatisch erkannt)';rueck.hidden=false;}catch(err){erkannt=false;notiz.textContent=err.message;}
        }
      }catch(err){notiz.textContent=err.message;}finally{laeuft=false;}
    }
    function submit(f){
      if(letztesSubmit?.form===f&&Date.now()-letztesSubmit.zeit<500)return;
      letztesSubmit={form:f,zeit:Date.now()};
      const typ=f.querySelector('input[type=password]')?'konto':'bewerbung';
      void melden('submit',{art:typ,warDanke:danke()}).then(()=>{paket.submitArt=typ;paket.submitBis=Date.now()+60000;if(typ==='konto')kontoFrage();setTimeout(pruefen,200);}).catch(err=>{notiz.textContent=err.message;});
    }
    function geklickt(e){if(!e.isTrusted||host.contains(e.target))return;const b=e.target.closest('button,input[type=submit]'),f=b?.closest('form');if(f&&(b.type==='submit'||/^(?:bewerbung senden|absenden|submit application|apply)$/i.test((b.textContent||b.value).trim()))){geste={form:f,zeit:Date.now()};submit(f);}}
    function taste(e){if(e.isTrusted&&e.key==='Enter'&&e.target.tagName!=='TEXTAREA'&&e.target.closest('form'))geste={form:e.target.closest('form'),zeit:Date.now()};}
    function abgesendet(e){if(e.isTrusted&&geste?.form===e.target&&Date.now()-geste.zeit<1500&&!host.contains(e.target))submit(e.target);}
    const observer=new MutationObserver(ms=>{if(ms.every(m=>m.target===host||host.contains(m.target)))return;clearTimeout(timer);timer=setTimeout(pruefen,150);});
    observer.observe(document.body,{childList:true,subtree:true});
    document.addEventListener('click',geklickt,true);document.addEventListener('submit',abgesendet,true);document.addEventListener('keydown',taste,true);
    await pruefen();
  }
  void starten().catch(()=>{});
})();
