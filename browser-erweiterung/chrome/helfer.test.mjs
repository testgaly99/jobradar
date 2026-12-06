import test from 'node:test';
import assert from 'node:assert/strict';
import {erstelleHelfer,ausfuellenGesperrt,pruefeHelferPaket} from './helfer.mjs';
const ORIGIN='https://board.example.invalid',ID='11111111-1111-4111-8111-111111111111';
const paket=()=>({bewerbung:{id:ID,firma:'Prüffirma',titel:'Analyse',link:'https://www.firma.example.invalid/apply'},profil:{vorname:'Alex',nachname:'Beispiel',email:'test@example.invalid'},dateien:[],konto:null});
function probe(lade){
  const local={appOrigin:ORIGIN},session={},tabs=new Map([[1,{id:1,url:ORIGIN+'/bewerbung/'+ID}]]),meldungen=[],scripts=new Map();
  let zeit=1000000,nummer=9;
  const chrome={storage:{local:{get:async()=>({...local})},session:{get:async key=>key?{[key]:session[key]}:{...session},set:async v=>Object.assign(session,v),remove:async keys=>{for(const k of Array.isArray(keys)?keys:[keys])delete session[k];}}},
    tabs:{get:async id=>{if(!tabs.has(id))throw Error('Tab geschlossen');return tabs.get(id);},create:async({url})=>{const t={id:++nummer,url};tabs.set(t.id,t);return t;},update:async(id,werte)=>Object.assign(tabs.get(id),werte)},
    scripting:{executeScript:async o=>{meldungen.push(o);return [{frameId:0,result:{ok:true,status:'beworben'}}];},getRegisteredContentScripts:async({ids})=>ids.filter(x=>scripts.has(x)).map(x=>scripts.get(x)),registerContentScripts:async a=>{for(const s of a)scripts.set(s.id,s);},updateContentScripts:async a=>{for(const s of a)scripts.set(s.id,s);},unregisterContentScripts:async({ids})=>{for(const id of ids)scripts.delete(id);}}};
  const h=erstelleHelfer(chrome,{jetzt:()=>zeit,...(lade?{lade}:{})});
  const app={tab:tabs.get(1),frameId:0,url:tabs.get(1).url};
  return {h,app,session,tabs,meldungen,local,zeit:v=>{zeit=v;}};
}
test('Nur die konfigurierte eigene App darf einen Bewerben-Tab binden',async()=>{
  const u=probe();await assert.rejects(u.h.uebernehmen(paket(),{...u.app,url:'https://fremd.example.invalid/'}));
  await assert.rejects(u.h.uebernehmen(paket(),{...u.app,frameId:1}));
  const r=await u.h.uebernehmen(paket(),u.app);assert.equal(r.id,ID);assert.equal(u.tabs.size,2);
  assert.ok(Object.keys(u.session).some(k=>k.startsWith('helfer:')));assert.deepEqual(u.local,{appOrigin:ORIGIN});
});
test('Ziel, vertrauenswürdiger Frame und Ablauf werden vor jedem Paket geprüft',async()=>{
  const u=probe(),r=await u.h.uebernehmen(paket(),u.app);
  assert.ok(await u.h.paketFuer({tab:u.tabs.get(r.tabId),frameId:0,url:paket().bewerbung.link}));
  u.tabs.get(r.tabId).url='https://karriere.firma.example.invalid/schritt-2';
  assert.ok(await u.h.paketFuer({tab:u.tabs.get(r.tabId),frameId:0,url:u.tabs.get(r.tabId).url}));
  assert.ok(await u.h.paketFuer({tab:u.tabs.get(r.tabId),frameId:1,url:'https://boards.greenhouse.io/prueffirma/jobs/1'}));
  assert.equal(await u.h.paketFuer({tab:u.tabs.get(1),frameId:1,url:'https://boards.greenhouse.io/prueffirma/jobs/1'}),null);
  assert.equal(await u.h.paketFuer({tab:u.tabs.get(r.tabId),frameId:1,url:'https://boese.example.invalid/'}),null);
  u.tabs.set(r.tabId,{id:r.tabId,url:'https://boese.example.invalid/'});
  assert.equal(await u.h.paketFuer({tab:u.tabs.get(r.tabId),frameId:1,url:'https://boards.greenhouse.io/prueffirma/jobs/1'}),null);
  u.tabs.set(r.tabId,{id:r.tabId,url:paket().bewerbung.link});u.zeit(1000000+2*60*60*1000);
  assert.equal(await u.h.paketFuer({tab:u.tabs.get(r.tabId),frameId:0,url:paket().bewerbung.link}),null);
});
test('Sperren gelten auch für allgemeine Erkennung und gefälschte Zieladressen',()=>{
  for(const host of ['www.indeed.de','nvidia.wd5.myworkdayjobs.com','jobs.smartrecruiters.com','workday.com'])assert.equal(ausfuellenGesperrt(host),true);
  assert.equal(ausfuellenGesperrt('myworkdayjobs.com.boese.invalid'),false);
  for(const link of ['javascript:alert(1)','http://firma.example.invalid/','https://u:p@firma.example.invalid/','https://jobs.smartrecruiters.com/Firma']){
    assert.throws(()=>pruefeHelferPaket({...paket(),bewerbung:{...paket().bewerbung,link}},ORIGIN));
  }
});
test('Erkennung benötigt vorherigen Nutzer-Absendehinweis, Login zählt nicht und Zeitfenster endet',async()=>{
  const u=probe(),r=await u.h.uebernehmen(paket(),u.app),sender={tab:u.tabs.get(r.tabId),frameId:0,url:paket().bewerbung.link};
  await assert.rejects(u.h.gemeldet(sender,'erkannt',{}));assert.equal(u.meldungen.length,0);
  await u.h.gemeldet(sender,'submit',{art:'bewerbung'});await u.h.gemeldet(sender,'erkannt',{});assert.equal(u.meldungen.length,1);
  await u.h.gemeldet(sender,'submit',{art:'konto'});await assert.rejects(u.h.gemeldet(sender,'erkannt',{}));
  await u.h.gemeldet(sender,'submit',{art:'bewerbung'});u.zeit(1060001);await assert.rejects(u.h.gemeldet(sender,'erkannt',{}));
});
test('Schließen und Wechsel der App-Adresse räumen Paketdaten auf',async()=>{
  const u=probe(),r=await u.h.uebernehmen(paket(),u.app);await u.h.geschlossen(r.tabId);assert.equal(Object.keys(u.session).length,0);
  await u.h.uebernehmen(paket(),u.app);await u.h.verwerfen();assert.equal(Object.keys(u.session).length,0);
});

test('Dateien kommen nur aus signiertem Speicher und gehen in begrenzten Stücken an den gebundenen Tab',async()=>{
  let geladen=0;
  const u=probe(async(url,init)=>{geladen++;assert.equal(init.credentials,'omit');assert.equal(init.redirect,'error');return new Response(new Uint8Array(300000).fill(65),{headers:{'content-type':'application/pdf'}});});
  const p=paket();p.dateien=[{art:'cv',name:'CV',url:'https://probe.supabase.co/storage/v1/object/sign/dokumente/eigen/cv.pdf?token=synthetisch'}];
  const r=await u.h.uebernehmen(p,u.app),sender={tab:u.tabs.get(r.tabId),frameId:0,url:p.bewerbung.link};
  await assert.rejects(u.h.datei({...sender,tab:u.tabs.get(1)},0,0));assert.equal(geladen,0);
  const a=await u.h.datei(sender,0,0);assert.equal(a.ende,false);assert.equal(a.name,'CV.pdf');
  const b=await u.h.datei(sender,0,atob(a.base64).length);assert.equal(b.ende,true);assert.equal(geladen,1);
  assert.equal(atob(a.base64).length+atob(b.base64).length,300000);
  p.dateien[0].url='https://boese.example.invalid/storage/v1/object/sign/dokumente/cv.pdf?token=x';
  assert.throws(()=>pruefeHelferPaket(p,ORIGIN));
});

test('Schon sichtbares Danke zählt erst bei neuer Bestätigungsseite; fremder Lever-Mandant bleibt gesperrt',async()=>{
  const u=probe(),r=await u.h.uebernehmen(paket(),u.app),sender={tab:u.tabs.get(r.tabId),frameId:0,url:paket().bewerbung.link};
  await u.h.gemeldet(sender,'submit',{art:'bewerbung',warDanke:true});
  await assert.rejects(u.h.gemeldet(sender,'erkannt',{}));
  u.tabs.get(r.tabId).url='https://www.firma.example.invalid/thank-you';
  await u.h.gemeldet({...sender,url:u.tabs.get(r.tabId).url},'erkannt',{});
  const v=probe(),p=paket();p.bewerbung.link='https://jobs.eu.lever.co/eigene-firma/abc';
  const t=await v.h.uebernehmen(p,v.app);v.tabs.get(t.tabId).url='https://jobs.eu.lever.co/fremde-firma/abc';
  assert.equal(await v.h.paketFuer({tab:v.tabs.get(t.tabId),frameId:0,url:v.tabs.get(t.tabId).url}),null);
});

test('Pfad-Mandanten bleiben auch bei Ashby, Workable, Manatal und JOIN getrennt',async()=>{
  for(const [eigen,fremd] of [
    ['https://jobs.ashbyhq.com/eigen/1','https://jobs.ashbyhq.com/fremd/2'],
    ['https://apply.workable.com/eigen/j/1','https://apply.workable.com/fremd/j/2'],
    ['https://apply.manatal.com/eigen/job/1','https://apply.manatal.com/fremd/job/2'],
    ['https://join.com/companies/eigen/1','https://join.com/companies/fremd/2'],
  ]){
    const u=probe(),p=paket();p.bewerbung.link=eigen;
    const r=await u.h.uebernehmen(p,u.app);
    assert.ok(await u.h.paketFuer({tab:u.tabs.get(r.tabId),frameId:0,url:eigen}));
    u.tabs.get(r.tabId).url=fremd;
    assert.equal(await u.h.paketFuer({tab:u.tabs.get(r.tabId),frameId:0,url:fremd}),null,fremd);
  }
});

test('Ein fremder ATS-Mandant im Frame umgeht die Zielbindung nicht',async()=>{
  const u=probe(),p=paket();p.bewerbung.link='https://boards.greenhouse.io/eigen/jobs/1';
  const r=await u.h.uebernehmen(p,u.app),tab=u.tabs.get(r.tabId);
  assert.equal(await u.h.paketFuer({tab,frameId:1,url:'https://boards.greenhouse.io/fremd/jobs/1'}),null);
  assert.equal(await u.h.paketFuer({tab,frameId:1,url:'https://jobs.lever.co/fremd/1'}),null);
});

test('Ein abschließender Domainpunkt umgeht die ATS-Sperre nicht',()=>{
  for(const host of ['jobs.smartrecruiters.com.','firma.myworkdayjobs.com.','workday.com.']){
    assert.equal(ausfuellenGesperrt(host),true,host);
    assert.throws(()=>pruefeHelferPaket({...paket(),bewerbung:{...paket().bewerbung,link:'https://'+host+'/apply'}},ORIGIN));
  }
});
