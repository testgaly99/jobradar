import {appOrigin,istPortal} from './kern.mjs';
const PREFIX='helfer:',DAUER=2*60*60*1000,MAX_DATEI=50*1024*1024,STUECK=192*1024;
const UUID=/^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
const domain=(h,d)=>{h=h.toLowerCase().replace(/\.$/,'');return h===d||h.endsWith('.'+d);};
export const ausfuellenGesperrt=h=>istPortal(h)||['myworkdayjobs.com','workday.com','smartrecruiters.com'].some(d=>domain(h.toLowerCase(),d));
const adapterHost=h=>['boards.greenhouse.io','job-boards.greenhouse.io','boards.eu.greenhouse.io','job-boards.eu.greenhouse.io','jobs.lever.co','jobs.eu.lever.co'].includes(h)||['jobs.personio.de','jobs.personio.com'].some(d=>h.endsWith('.'+d));
function ziel(wert,origin){
  const u=new URL(wert);
  u.hostname=u.hostname.replace(/\.$/,'');
  if(u.username||u.password||u.href.length>4096||!(u.protocol==='https:'||(origin==='http://localhost:3002'&&u.origin===origin))||ausfuellenGesperrt(u.hostname))throw Error('Ausfüllhilfe auf dieser Seite nicht freigegeben. Bitte manuell ausfüllen.');
  return u;
}
function mandant(u){
  const p=u.pathname.split('/');
  if(u.hostname==='join.com'||u.hostname==='www.join.com')return p[1]==='companies'?p[2]||'':'';
  if(['boards.greenhouse.io','job-boards.greenhouse.io','boards.eu.greenhouse.io','job-boards.eu.greenhouse.io','jobs.lever.co','jobs.eu.lever.co','jobs.ashbyhq.com','apply.workable.com','apply.manatal.com'].includes(u.hostname))return p[1]||'';
  return null;
}
function gleicheSeite(link,adresse,origin){
  try{
    const a=ziel(link,origin),b=ziel(adresse,origin),basis=a.hostname.replace(/^www\./,'');
    // Kein unsicheres Raten anhand der letzten zwei Namensteile (z. B. co.uk oder geteilte Hosting-Domains).
    if(!domain(b.hostname,basis)||a.port!==b.port)return false;
    if(mandant(a)!==null)return !!mandant(a)&&a.hostname===b.hostname&&mandant(a)===mandant(b);
    return true;
  }catch{return false;}
}
function dateiUrl(wert,origin){
  const u=new URL(wert);
  if(u.username||u.password||u.href.length>12000||!(u.protocol==='https:'&&u.hostname.endsWith('.supabase.co')||(origin==='http://localhost:3002'&&u.origin===origin))||!u.pathname.startsWith('/storage/v1/object/sign/dokumente/')||!u.searchParams.get('token'))throw Error('Ungültiger Unterlagen-Link. Bitte in Jobradar neu vorbereiten.');
  return u.href;
}
export function pruefeHelferPaket(p,origin){
  if(!p||!UUID.test(p.bewerbung?.id)||!Array.isArray(p.dateien)||p.dateien.length>202||!p.profil||typeof p.profil!=='object')throw Error('Ungültige Bewerbungsvorbereitung.');
  const link=ziel(p.bewerbung.link,origin).href;
  const profil={};
  for(const k of ['vorname','nachname','strasse','plz','ort','telefon','email','linkedin','gehalt_wunsch','kuendigungsfrist_text','fruehester_start']){
    const v=p.profil[k];if(v!==null&&v!==undefined&&typeof v!=='string'&&typeof v!=='number')throw Error('Ungültige Profilwerte.');
    profil[k]=v==null?'':String(v).slice(0,1000);
  }
  const dateien=p.dateien.map(d=>{
    if(!['cv','anschreiben','zeugnis','zertifikat','sonstiges'].includes(d?.art)||typeof d.name!=='string'||d.name.length>200)throw Error('Ungültige Unterlagen.');
    return {art:d.art,name:d.name,url:dateiUrl(d.url,origin)};
  });
  const konto=p.konto&&typeof p.konto.email==='string'?{email:p.konto.email.slice(0,254),angelegt_am:String(p.konto.angelegt_am??'').slice(0,10)}:null;
  return {bewerbung:{id:p.bewerbung.id,firma:String(p.bewerbung.firma??'').slice(0,300),titel:String(p.bewerbung.titel??'').slice(0,500),link},profil,dateien,konto};
}

// Ausgeführt ausschließlich im eigenen App-Tab, ohne Erweiterungsdaten oder Cookies an fremde Origins zu schicken.
export async function meldeImApp(origin,id,art,daten){
  if(location.origin!==origin||window.top!==self||!/^[0-9a-f-]{36}$/i.test(id))return {ok:false,fehler:'Jobradar-Tab nicht mehr verfügbar.'};
  const pfade={abgeschickt:'abgeschickt',rueckgaengig:'rueckgaengig'};
  if(!pfade[art]&&!['konto','kontoLesen'].includes(art))return {ok:false};
  const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),15000);
  try{
    const lesen=art==='kontoLesen';
    const r=await fetch(lesen?'/api/bewerberkonten?host='+encodeURIComponent(daten.host):art==='konto'?'/api/bewerberkonten':`/api/bewerben/${id}/${pfade[art]}`,{method:lesen?'GET':'POST',mode:'same-origin',credentials:'same-origin',redirect:'error',headers:{'Content-Type':'application/json','X-Jobradar':'bewerben'},...(lesen?{}:{body:JSON.stringify(daten)}),signal:controller.signal});
    if(!r.headers.get('content-type')?.includes('application/json'))throw Error();
    const d=await r.json();if(!r.ok)return {ok:false,fehler:typeof d.fehler==='string'?d.fehler:'Bitte in Jobradar prüfen.'};
    if(!lesen)window.dispatchEvent(new CustomEvent('jobradar:bewerben-geaendert'));
    return {ok:true,status:d.status,...(lesen?{konto:d.konto}: {})};
  }catch{return {ok:false,fehler:'Speichern nicht bestätigt. Bitte den Stand in Jobradar prüfen.'};}finally{clearTimeout(timer);}
}

export function erstelleHelfer(chrome,{jetzt=Date.now,lade=fetch}={}){
  const starts=new Set(),speicher=new Map();let downloads=0;
  const key=id=>PREFIX+id;
  const config=async()=>appOrigin((await chrome.storage.local.get('appOrigin')).appOrigin??'');
  const alle=async()=>Object.entries(await chrome.storage.session.get(null)).filter(([k])=>k.startsWith(PREFIX));
  async function appPruefen(sender){
    const origin=await config();
    if(sender.frameId!==0||!sender.tab?.id||new URL(sender.url).origin!==origin||new URL((await chrome.tabs.get(sender.tab.id)).url).origin!==origin)throw Error('Übergabe nur aus deinem Jobradar-Tab.');
    return origin;
  }
  async function uebernehmen(roh,sender){
    const origin=await appPruefen(sender),paket=pruefeHelferPaket(roh,origin),s=sender.tab.id+':'+paket.bewerbung.id;
    if(starts.has(s))throw Error('Vorbereitung läuft bereits.');
    starts.add(s);
    try{
      for(const [k,b] of await alle())if(b.bis<=jetzt())await geschlossen(Number(k.slice(PREFIX.length)));
      const bestehend=(await alle()).find(([,b])=>b.origin===origin&&b.paket.bewerbung.id===paket.bewerbung.id);
      if(bestehend){const tabId=Number(bestehend[0].slice(PREFIX.length));try{await chrome.tabs.get(tabId);
        await chrome.storage.session.set({[key(tabId)]:{origin,appTabId:sender.tab.id,paket,bis:jetzt()+DAUER}});
        await registriereSite(tabId,paket.bewerbung.link);
        await chrome.tabs.update(tabId,{active:true,url:paket.bewerbung.link});return {id:paket.bewerbung.id,tabId};
      }catch{await chrome.storage.session.remove(bestehend[0]);}}
      if((await alle()).length+starts.size>10)throw Error('Bitte zuerst einen offenen Bewerben-Tab schließen.');
      // about:blank verhindert, dass das Inhalts-Skript vor der Bindung startet; dorthin gelangt kein Paket.
      const t=await chrome.tabs.create({url:'about:blank'});
      await chrome.storage.session.set({[key(t.id)]:{origin,appTabId:sender.tab.id,paket,bis:jetzt()+DAUER}});
      await registriereSite(t.id,paket.bewerbung.link);
      await chrome.tabs.update(t.id,{url:paket.bewerbung.link});
      return {id:paket.bewerbung.id,tabId:t.id};
    }finally{starts.delete(s);}
  }
  async function bindung(sender){
    const id=sender.tab?.id;if(!Number.isInteger(id))return null;
    const b=(await chrome.storage.session.get(key(id)))[key(id)];if(!b)return null;
    let origin;try{origin=await config();}catch{return null;}
    if(b.origin!==origin||b.bis<=jetzt()||b.bis>jetzt()+DAUER){await geschlossen(id);return null;}
    let tab;try{tab=await chrome.tabs.get(id);}catch{return null;}
    if(!gleicheSeite(b.paket.bewerbung.link,tab.url,origin))return null;
    const start=ziel(b.paket.bewerbung.link,origin),frame=ziel(sender.url,origin);
    if(!gleicheSeite(start.href,frame.href,origin)&&!(sender.frameId>0&&mandant(start)===null&&!adapterHost(start.hostname)&&adapterHost(frame.hostname)))return null;
    return b;
  }
  async function paketFuer(sender){
    const b=await bindung(sender);if(!b)return null;
    const host=new URL(sender.url).hostname;
    b.konten??={[new URL(b.paket.bewerbung.link).hostname]:b.paket.konto};
      if(!Object.hasOwn(b.konten,host)){
        try{const t=await chrome.tabs.get(b.appTabId);if(new URL(t.url).origin===b.origin){const r=await chrome.scripting.executeScript({target:{tabId:b.appTabId,frameIds:[0]},world:'MAIN',func:meldeImApp,args:[b.origin,b.paket.bewerbung.id,'kontoLesen',{host}]});const a=r.find(x=>x.frameId===0)?.result;if(a?.ok){b.konten[host]=a.konto??null;await chrome.storage.session.set({[key(sender.tab.id)]:b});}}}catch{/* Merkerfehler darf keine fremde Seite autorisieren. */}
      }
    const konto=b.konten[host]??null;
    return {...b.paket,konto,submitArt:b.submitArt??null,submitBis:b.submitBis??0,submitVorherDanke:b.submitVorherDanke??false,submitVorherUrl:b.submitVorherUrl??''};
  }
  async function registriereSite(tabId,url){
    const u=ziel(url,await config()),id='helfer-ziel-'+tabId;
    const script={id,matches:[u.origin+'/*'],js:['danke.js','inhalt.js'],allFrames:true,runAt:'document_idle',persistAcrossSessions:false};
    const alt=await chrome.scripting.getRegisteredContentScripts({ids:[id]});
    if(alt.length)await chrome.scripting.updateContentScripts([script]);else await chrome.scripting.registerContentScripts([script]);
  }
  async function fortsetzen(tabId){
    const tab=await chrome.tabs.get(tabId);
    if(!await bindung({tab,frameId:0,url:tab.url}))return;
    await registriereSite(tabId,tab.url);
    await chrome.scripting.executeScript({target:{tabId,frameIds:[0]},world:'ISOLATED',files:['danke.js','inhalt.js']});
  }
  async function datei(sender,index,offset){
    const b=await bindung(sender),d=b?.paket.dateien[index];
    if(!b||!Number.isInteger(index)||!d||!Number.isInteger(offset)||offset<0||offset>MAX_DATEI)throw Error('Unterlagen nicht mehr freigegeben.');
    if(!speicher.has(d.url)){
      if(downloads>=2)throw Error('Unterlagen werden bereits geladen. Bitte danach erneut prüfen.');
      if(speicher.size>=2)speicher.delete(speicher.keys().next().value);
      const promise=(async()=>{
        downloads++;
        const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),30000);
        try{
          const r=await lade(dateiUrl(d.url,b.origin),{credentials:'omit',redirect:'error',cache:'no-store',signal:controller.signal});
          if(!r.ok||!r.body)throw Error('Unterlagen-Link abgelaufen. Bitte neu vorbereiten.');
          const leser=r.body.getReader(),teile=[];let n=0;
          for(;;){const {done,value}=await leser.read();if(done)break;n+=value.byteLength;if(n>MAX_DATEI){await leser.cancel();throw Error('Datei größer als 50 MB. Bitte manuell hochladen.');}teile.push(value);}
          const bytes=new Uint8Array(n);let i=0;for(const t of teile){bytes.set(t,i);i+=t.length;}
          return {bytes,typ:r.headers.get('content-type')?.split(';')[0]||'application/octet-stream'};
        }finally{clearTimeout(timer);downloads--;}
      })();speicher.set(d.url,promise);promise.catch(()=>speicher.delete(d.url));
    }
    const {bytes,typ}=await speicher.get(d.url);
    if(!await bindung(sender))throw Error('Freigabe abgelaufen.');
    const teil=bytes.subarray(offset,offset+STUECK);let text='';for(const c of teil)text+=String.fromCharCode(c);
    const ext=new URL(d.url).pathname.match(/\.(pdf|docx?|png|jpe?g)$/i)?.[0]??'';
    const name=d.name.replace(/[\x00-\x1f/\\]/g,'_').slice(0,120)+(ext&&!d.name.toLowerCase().endsWith(ext.toLowerCase())?ext:'');
    return {base64:btoa(text),ende:offset+teil.length>=bytes.length,groesse:bytes.length,typ,name};
  }
  async function gemeldet(sender,art,daten={}){
    const b=await bindung(sender);if(!b)throw Error('Freigabe abgelaufen.');
    if(art==='stop'){await geschlossen(sender.tab.id);return {ok:true};}
    if(art==='submit'){
      if(!['bewerbung','konto'].includes(daten.art))throw Error('Ungültige Rückmeldung.');
      b.submitArt=daten.art;b.submitBis=jetzt()+60000;b.submitVorherDanke=daten.warDanke===true;b.submitVorherUrl=sender.url.split('#')[0];await chrome.storage.session.set({[key(sender.tab.id)]:b});return {ok:true};
    }
    if(art==='erkannt'&&!(b.submitArt==='bewerbung'&&b.submitBis>=jetzt()))throw Error('Keine zeitnahe Nutzer-Bestätigung.');
    if(art==='erkannt'&&b.submitVorherDanke&&b.submitVorherUrl===sender.url.split('#')[0])throw Error('Keine neue Bewerbungsbestätigung erkannt.');
    let aktion,body;
    if(['abgeschickt','erkannt'].includes(art)){aktion='abgeschickt';body={quelle:art==='erkannt'?'erkannt':'knopf'};}
    else if(art==='rueckgaengig'){aktion='rueckgaengig';body={};}
    else if(art==='konto'){
      if(typeof daten.email!=='string'||daten.email.length>254||!/^\S+@[^\s@]+\.[^\s@]+$/.test(daten.email))throw Error('Bitte die E-Mail-Adresse prüfen.');
      aktion='konto';body={host:new URL(sender.url).hostname,email:daten.email,quelle:'helfer'};
    }else throw Error('Unbekannte Rückmeldung.');
    const tab=await chrome.tabs.get(b.appTabId);if(new URL(tab.url).origin!==b.origin)throw Error('Bitte den Jobradar-Tab geöffnet lassen.');
    const r=await chrome.scripting.executeScript({target:{tabId:b.appTabId,frameIds:[0]},world:'MAIN',func:meldeImApp,args:[b.origin,b.paket.bewerbung.id,aktion,body]});
    const ergebnis=r.find(x=>x.frameId===0)?.result;
    if(!ergebnis?.ok)throw Error(ergebnis?.fehler||'Bitte den Stand in Jobradar prüfen.');
    if(art==='konto'){b.konten??={};delete b.konten[new URL(sender.url).hostname];await chrome.storage.session.set({[key(sender.tab.id)]:b});}
    if(art==='erkannt'){b.submitArt=null;b.submitBis=0;await chrome.storage.session.set({[key(sender.tab.id)]:b});}
    return ergebnis;
  }
  async function geschlossen(tabId){
    for(const [k,b] of await alle())if(k===key(tabId)||b.appTabId===tabId){await chrome.storage.session.remove(k);await chrome.scripting.unregisterContentScripts({ids:['helfer-ziel-'+k.slice(PREFIX.length)]}).catch(()=>{});for(const d of b.paket.dateien)speicher.delete(d.url);}
  }
  async function verwerfen(){for(const [k] of await alle())await geschlossen(Number(k.slice(PREFIX.length)));speicher.clear();}
  return {uebernehmen,paketFuer,datei,gemeldet,geschlossen,verwerfen,appPruefen,fortsetzen};
}
