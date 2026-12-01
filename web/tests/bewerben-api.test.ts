import test from 'node:test';
import assert from 'node:assert/strict';
import {createClient} from '@supabase/supabase-js';
import {bewerbenAnfrage} from '../lib/bewerben-api.ts';

const OWNER='11111111-1111-4111-8111-111111111111', ID='22222222-2222-4222-8222-222222222222';
const CV='33333333-3333-4333-8333-333333333333', ANLAGE='44444444-4444-4444-8444-444444444444';
const ORIGIN='http://localhost:3002';
function umgebung(werte:Record<string,unknown>={}) {
  const app:Record<string,unknown>={id:ID,owner_id:OWNER,status:'gemerkt',firma:'Prüffirma',titel:'Analyse',link:'https://firma.example.invalid/apply',cv_dokument_id:CV,anschreiben_dokument_id:null,beworben_am:null,bewerbungsweg:null,starttermin:null,abgeschickt_quelle:null,...werte};
  const calls:{path:string;method:string;body:Record<string,unknown>;url:URL}[]=[];
  const sb=createClient('https://synthetisch.example.invalid','synthetisch',{
    auth:{persistSession:false,autoRefreshToken:false,detectSessionInUrl:false},
    global:{fetch:async(input,init)=>{
      const url=new URL(typeof input==='string'?input:input instanceof URL?input.href:input.url),method=init?.method??'GET';
      const body=init?.body?JSON.parse(String(init.body)):{};
      calls.push({path:url.pathname,method,body,url});
      const ok=(data:unknown)=>new Response(JSON.stringify(data),{headers:{'content-type':'application/json'}});
      if(url.pathname.startsWith('/storage/v1/object/sign/'))return ok({signedURL:'/object/sign/dokumente/test.pdf?token=synthetisch'});
      const table=url.pathname.split('/').at(-1);
      if(table==='applications') {
        if(app.owner_id!==OWNER)return ok(method==='GET'?null:[]);
        if(method==='PATCH'){
          const passt=[...url.searchParams].every(([k,v])=>k==='select'||(v==='is.null'?app[k]==null:v.startsWith('eq.')?String(app[k])===v.slice(3):true));
          if(!passt)return ok(null);
          Object.assign(app,body);return ok(app);
        }
        return ok(app);
      }
      if(table==='briefkopf')return ok({name:'Alex Beispiel',plz_ort:'12345 Teststadt',gehalt_wunsch:85000,kuendigung_menge:3,kuendigung_einheit:'monate',kuendigung_termin:'monatsende'});
      if(table==='jobs')return ok({status:'geschlossen'});
      if(table==='bewerbung_anlagen')return ok([{document_id:ANLAGE}]);
      if(table==='documents')return ok([
        {id:CV,owner_id:OWNER,art:'cv',name:'CV',storage_pfad:OWNER+'/cv.pdf'},
        {id:ANLAGE,owner_id:OWNER,art:'anlage',anlage_art:'zeugnis',name:'Zeugnis',storage_pfad:OWNER+'/zeugnis.pdf'},
      ]);
      if(table==='bewerberkonten')return ok(method==='GET'?null:[]);
      throw Error('Unerwarteter Zugriff: '+url.pathname);
    }},
  });
  sb.auth.getClaims=(async()=>({data:{claims:{sub:OWNER}},error:null})) as typeof sb.auth.getClaims;
  const anfrage=(art:Parameters<typeof bewerbenAnfrage>[2],body?:unknown,origin=ORIGIN)=>bewerbenAnfrage(new Request(ORIGIN+'/api/bewerben/'+ID,{
    method:art==='paket'?'GET':'POST',headers:{origin,'content-type':'application/json'},...(art==='paket'?{}:{body:JSON.stringify(body??{})}),
  }),async()=>sb,art,ID);
  return {app,calls,sb,anfrage};
}
test('Paket enthält nur eigene gewählte Dateien, kurzlebige Links und frische Profilwerte',async()=>{
  const u=umgebung(),r=await u.anfrage('paket');assert.equal(r.status,200);
  const d=await r.json();assert.equal(d.profil.vorname,'Alex');assert.equal(d.profil.plz,'12345');
  assert.deepEqual(d.dateien.map((f:{art:string})=>f.art),['cv','zeugnis']);
  assert.equal(u.calls.filter(c=>c.path.startsWith('/storage/')).length,2);
  assert.ok(u.calls.filter(c=>c.path.startsWith('/storage/')).every(c=>c.body.expiresIn===600));
  assert.ok(u.app.helfer_geoeffnet_am);assert.equal(r.headers.get('cache-control'),'no-store');
});
test('Fremde Bewerbung, Portal, falsche Origin und fehlende Sitzung geben kein Paket preis',async()=>{
  const fremd=umgebung({owner_id:'fremd'});assert.equal((await fremd.anfrage('paket')).status,404);
  assert.equal((await umgebung({link:'https://www.indeed.de/viewjob'}).anfrage('paket')).status,400);
  const u=umgebung();assert.equal((await u.anfrage('paket',undefined,'https://fremd.example.invalid')).status,403);assert.equal(u.calls.length,0);
  u.sb.auth.getClaims=(async()=>({data:null,error:null})) as typeof u.sb.auth.getClaims;
  assert.equal((await u.anfrage('paket')).status,401);assert.equal(u.calls.length,0);
});
test('Abgeschickt setzt Status und Quelle zusammen; spätere Stände bleiben unberührt',async()=>{
  const u=umgebung();assert.equal((await u.anfrage('abgeschickt',{quelle:'erkannt'})).status,200);
  assert.equal(u.app.status,'beworben');assert.equal(u.app.abgeschickt_quelle,'erkannt');assert.equal(u.app.bewerbungsweg,'Karriereseite');
  assert.ok(u.calls.some(c=>c.method==='PATCH'&&c.body.status==='beworben'&&c.body.abgeschickt_quelle==='erkannt'&&c.url.searchParams.get('status')==='eq.gemerkt'));
  const spaet=umgebung({status:'im_gespraech',bewerbungsweg:'Persönlich'});
  assert.equal((await spaet.anfrage('abgeschickt',{quelle:'knopf'})).status,200);
  assert.equal(spaet.calls.filter(c=>c.method==='PATCH').length,0);
  assert.equal((await spaet.anfrage('rueckgaengig')).status,409);
});
test('Rückgängig ist bedingt und überschreibt keine manuelle Bestätigung oder vorhandenes Datum',async()=>{
  const u=umgebung({status:'beworben',abgeschickt_quelle:'erkannt',beworben_am:'2026-11-30'});
  assert.equal((await u.anfrage('rueckgaengig')).status,200);assert.equal(u.app.status,'gemerkt');
  const write=u.calls.find(c=>c.method==='PATCH')!;
  assert.equal(write.url.searchParams.get('abgeschickt_quelle'),'eq.erkannt');assert.equal(write.url.searchParams.get('beworben_am'),'eq.2026-11-30');
  assert.equal((await umgebung({status:'beworben',abgeschickt_quelle:'hand'}).anfrage('rueckgaengig')).status,409);
  // Automatisch eingesetzte Werte gehen mit zurück, von Hand geänderte bleiben.
  const auto=umgebung();assert.equal((await auto.anfrage('abgeschickt',{quelle:'erkannt'})).status,200);assert.ok(auto.app.starttermin);
  assert.equal((await auto.anfrage('rueckgaengig')).status,200);assert.equal(auto.app.bewerbungsweg,null);assert.equal(auto.app.starttermin,null);
  const hand=umgebung({status:'beworben',abgeschickt_quelle:'erkannt',beworben_am:'2026-11-30',bewerbungsweg:'Empfehlung',starttermin:'2027-06-01'});
  assert.equal((await hand.anfrage('rueckgaengig')).status,200);assert.equal(hand.app.bewerbungsweg,'Empfehlung');assert.equal(hand.app.starttermin,'2027-06-01');
  const alt=umgebung({beworben_am:'2026-01-01'});assert.equal((await alt.anfrage('abgeschickt',{quelle:'erkannt'})).status,409);
  assert.equal(alt.app.beworben_am,'2026-01-01');
});
test('Unbekannte Quelle und ungültige Konto-Merker werden vor dem Schreiben abgelehnt',async()=>{
  const u=umgebung();assert.equal((await u.anfrage('abgeschickt',{quelle:'mail'})).status,400);
  for(const host of ['https://firma.example.invalid','firma.example.invalid/pfad','localhost','firma..invalid']){
    const r=await bewerbenAnfrage(new Request(ORIGIN+'/api/bewerberkonten',{method:'POST',headers:{origin:ORIGIN,'content-type':'application/json'},body:JSON.stringify({host,email:'test@example.invalid',quelle:'hand'})}),async()=>u.sb,'konto');
    assert.equal(r.status,400);
  }
  assert.equal(u.calls.filter(c=>c.method!=='GET').length,0);
});

test('GET ohne App-Brücke und übergroße JSON-Eingaben öffnen keine Datenbanksitzung',async()=>{
  const u=umgebung();
  assert.equal((await bewerbenAnfrage(new Request(ORIGIN+'/api/bewerben/'+ID),async()=>u.sb,'paket',ID)).status,403);
  const r=await bewerbenAnfrage(new Request(ORIGIN+'/api/bewerberkonten',{method:'POST',headers:{origin:ORIGIN,'content-type':'application/json'},body:JSON.stringify({host:'x'.repeat(33000)})}),async()=>u.sb,'konto');
  assert.equal(r.status,400);assert.equal(u.calls.length,0);
});

test('Konto-Merker normalisiert Host/Leerwerte und setzt den Besitzer ausschließlich aus der Sitzung',async()=>{
  const u=umgebung();
  const r=await bewerbenAnfrage(new Request(ORIGIN+'/api/bewerberkonten',{method:'POST',headers:{origin:ORIGIN,'content-type':'application/json'},body:JSON.stringify({owner_id:'fremd',host:' Karriere.Example.Invalid ',email:'   ',quelle:'hand'})}),async()=>u.sb,'konto');
  assert.equal(r.status,200);
  assert.deepEqual(u.calls.find(c=>c.method==='POST')?.body,{owner_id:OWNER,host:'karriere.example.invalid',email:null,quelle:'hand'});
});

test('Nein leert nur die offene Nachfrage; geschlossene Anzeigen liefern kein privates Paket',async()=>{
  const u=umgebung({helfer_geoeffnet_am:'2026-11-30T10:00:00Z'});
  assert.equal((await u.anfrage('nachfrage-nein')).status,200);assert.equal(u.app.helfer_geoeffnet_am,null);
  const spaet=umgebung({status:'im_gespraech'});assert.equal((await spaet.anfrage('nachfrage-nein')).status,409);
  const offline=umgebung({job_id:'offline'});assert.equal((await offline.anfrage('paket')).status,409);
  assert.ok(!offline.calls.some(c=>c.path.includes('/storage/')));
});

test('Konto-Merker für eingebettete Formulare sind nur in der eigenen App lesbar',async()=>{
  const u=umgebung();
  const r=await bewerbenAnfrage(new Request(ORIGIN+'/api/bewerberkonten?host=jobs.lever.co',{headers:{origin:ORIGIN}}),async()=>u.sb,'konto');
  assert.equal(r.status,200);assert.deepEqual(await r.json(),{konto:null});
  const c=u.calls.find(c=>c.path.endsWith('/bewerberkonten'))!;
  assert.equal(c.url.searchParams.get('owner_id'),'eq.'+OWNER);assert.equal(c.url.searchParams.get('host'),'eq.jobs.lever.co');
});
