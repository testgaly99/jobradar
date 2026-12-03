import test from 'node:test';
import assert from 'node:assert/strict';
import {createClient} from '@supabase/supabase-js';
import {vorbereitungSpeichernMit} from '../lib/bewerben-vorbereiten.ts';
import {nachfrageNoetig,vorbereitungBereit} from '../lib/bewerben.ts';
const OWNER='11111111-1111-4111-8111-111111111111',ID='22222222-2222-4222-8222-222222222222',CV='33333333-3333-4333-8333-333333333333',ANLAGE='44444444-4444-4444-8444-444444444444';
test('Vorbereiten wartet auf die CV-Wahl und gibt Portaldaten nicht an eine Erweiterung weiter',()=>{
  assert.equal(vorbereitungBereit(null,false,'https://firma.example.invalid/apply'),false);
  assert.equal(vorbereitungBereit(CV,true,'https://firma.example.invalid/apply'),false);
  assert.equal(vorbereitungBereit(CV,false,'https://www.indeed.de/viewjob'),false);
  assert.equal(vorbereitungBereit(CV,false,'javascript:alert(1)'),false);
  assert.equal(vorbereitungBereit(CV,false,'https://firma.example.invalid/apply'),true);
  assert.equal(nachfrageNoetig({status:'gemerkt',helfer_geoeffnet_am:'2026-11-30T10:00:00Z'},new Date('2026-11-30T10:30:00Z')),true);
});
function db(fremd=false,schreibfehler=false){
  const calls:{table:string;method:string;body:unknown;url:URL}[]=[];
  const sb=createClient('https://synthetisch.example.invalid','synthetisch',{auth:{persistSession:false,autoRefreshToken:false,detectSessionInUrl:false},global:{fetch:async(input,init)=>{
    const url=new URL(typeof input==='string'?input:input instanceof URL?input.href:input.url),table=url.pathname.split('/').at(-1)!,method=init?.method??'GET';
    calls.push({table,method,body:init?.body?JSON.parse(String(init.body)):null,url});
    if(schreibfehler&&method==='PATCH')return new Response(JSON.stringify({code:'XX000',message:'intern'}),{status:500,headers:{'content-type':'application/json'}});
    const daten=table==='applications'?{id:ID,status:'gemerkt',job_id:null}:table==='documents'?[
      {id:CV,art:'cv'},{id:ANLAGE,art:'anlage',anlage_art:'zeugnis'},
    ].filter(d=>!fremd||d.id!==CV):table==='bewerbung_anlagen'?[]:null;
    return new Response(JSON.stringify(daten),{headers:{'content-type':'application/json'}});
  }}});
  return {sb,calls};
}
const form=()=>{const f=new FormData();f.set('cv',CV);f.append('anlagen',ANLAGE);f.set('gehalt_wunsch','85.000');f.set('kuendigungsfrist','3 Monate');f.set('starttermin','2027-03-01');return f;};
test('Vorbereitung validiert eigene Dateien vor allen Änderungen und bewahrt Unterlagen bei Schreibfehlern',async()=>{
  const fremd=db(true);assert.ok((await vorbereitungSpeichernMit(fremd.sb,OWNER,ID,form())).fehler);
  assert.ok(fremd.calls.every(c=>c.method==='GET'));
  const kaputt=db(false,true);assert.ok((await vorbereitungSpeichernMit(kaputt.sb,OWNER,ID,form())).fehler);
  assert.equal(kaputt.calls.filter(c=>c.method==='DELETE').length,0);
  const u=db();assert.deepEqual(await vorbereitungSpeichernMit(u.sb,OWNER,ID,form()),{});
  const patch=u.calls.find(c=>c.method==='PATCH')!;
  assert.equal(patch.url.searchParams.get('status'),'eq.gemerkt');
  assert.equal((patch.body as Record<string,unknown>).gehalt_wunsch,'85000');
  assert.ok(u.calls.some(c=>c.table==='bewerbung_anlagen'&&c.method==='POST'));
});

test('Mit Anschreiben verlangt eine gespeicherte Endfassung statt still ohne Datei fortzufahren',async()=>{
  const u=db(),f=form();f.set('anschreiben','ja');
  assert.ok((await vorbereitungSpeichernMit(u.sb,OWNER,ID,f)).fehler);
  assert.ok(u.calls.every(c=>c.method==='GET'));
});
