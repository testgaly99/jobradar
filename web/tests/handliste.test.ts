import test from 'node:test';
import assert from 'node:assert/strict';
import { laden } from './attrappe-helfer.ts';
import { baueAusgabe, eingabeAusLink,ergaenzeReihenfolge } from '../lib/listen-speichern.ts';
import { leseListe } from '../lib/listen-import.ts';

const link={id:7,titel:'Beispiel 2026',url:'https://example.invalid/liste',kategorie:'Innovation',herausgeber:null as string|null};
test('Metadaten aus Link, feste Admin-Sichtbarkeit und Jahr-Fallback',()=>{
  const e=eingabeAusLink(link,'2026-11-28');
  assert.equal(e.herausgeber,'example.invalid'); assert.equal(e.jahr,2026);
  assert.equal(e.sichtbarkeit,'admin'); assert.equal(e.lizenz,'Hand-Liste, nur Admin');
  assert.equal(eingabeAusLink({...link,titel:'Beispiel'},'2027-01-01').jahr,2027);
});
test('Listen-ID hängt nur am Link: Herausgeber nachgetragen oder neues Jahr = dieselbe Liste',()=>{
  const a=baueAusgabe(eingabeAusLink(link,'2026-11-28'),[{firma:'Zeta AG',rang:1}],[],'2026-11-28');
  const b=baueAusgabe(eingabeAusLink({...link,herausgeber:'Beispiel-Verlag'},'2026-11-28'),[{firma:'Zeta AG',rang:1}],[],'2026-11-28');
  const c=baueAusgabe(eingabeAusLink({...link,titel:'Beispiel 2027'},'2027-02-01'),[{firma:'Zeta AG',rang:1}],[],'2027-02-01');
  assert.equal(a.liste.id,'hand-link-7'); assert.equal(b.liste.id,a.liste.id); assert.equal(c.liste.id,a.liste.id);
  assert.equal(a.liste.name,'Beispiel'); assert.equal(c.liste.name,a.liste.name);
  assert.equal(a.ausgabe.id,'hand-link-7-2026'); assert.equal(c.ausgabe.id,'hand-link-7-2027');
});
test('Rest einer nummernlosen Liste setzt fort und erhält bereits gespeicherte Ränge',()=>{
  assert.deepEqual(ergaenzeReihenfolge([{firma:'Zeta AG',rang:1},{firma:'Alpha AG',rang:2}], [{unternehmen:'Zeta AG',rang:17}]).map(z=>z.rang),[17,18]);
  assert.deepEqual(ergaenzeReihenfolge([{firma:'Beispiel AG',rang:1},{firma:'Beispiel GmbH',rang:2}], [{unternehmen:'Beispiel AG',rang:7}]).map(z=>z.rang),[7,8]);
});

function action(admin=true,kategorie:string|null='Innovation',teil=false,bestand:{unternehmen:string;rang:number|null}[]=[]) {
  const writes:unknown[]=[];
  const sb={rpc:async()=>({data:true}),from:(t:string)=>{
    const q:any={};
    for(const name of ['select','eq','order','range','limit']) q[name]=()=>q;
    q.maybeSingle=async()=>({data:{...link,kategorie}});
    q.then=(resolve:Function)=>resolve({data:t==='ranking_firmen'?bestand:bestand.map(z=>({name:z.unternehmen}))});
    return q;
  }};
  const a=laden('../app/admin/ranglisten/actions.ts',{
    '@/lib/nutzer':{aktuellerNutzer:async()=>({admin})},
    '@/lib/supabase/server':{createClient:async()=>sb},
    '@/lib/supabase/admin':{createAdminClient:()=>({...sb,rpc:async(_n:string,p:unknown)=>{writes.push(p);return {error:null};}})},
    '@/lib/listen-import':{leseListe:teil?async()=>({eintraege:[{firma:'Zeta AG',rang:1}],hinweis:'Nur ein Teil erkannt (1 Firmen). Bitte den Rest später erneut einfügen.'}):leseListe},
    '@/lib/listen-speichern':{baueAusgabe,eingabeAusLink,ergaenzeReihenfolge},'next/cache':{revalidatePath:()=>{}},
  }) as unknown as {listeAktion:Function};
  const form=new FormData();
  for(const [k,v] of Object.entries({link:'7',text:'1. Zeta AG',name:'Manipuliert',kategorie:'Top-Arbeitgeber',sichtbarkeit:'angemeldet'})) form.set(k,v);
  return {run:()=>a.listeAktion({},form),form,writes};
}
test('Action ignoriert manipulierte Metadaten und speichert nur Linkwerte',async()=>{
  const a=action();a.form.set('absicht','speichern');a.form.set('vorschau','[{"firma":"Zeta AG","rang":1}]');
  const r=await a.run(); assert.match(r.meldung,/gespeichert/);
  const p=(a.writes[0] as any).p_daten;
  assert.equal(p.liste.name,'Beispiel');assert.equal(p.liste.id,'hand-link-7');assert.equal(p.liste.kategorie,'Innovation');assert.equal(p.ausgabe.sichtbarkeit,'admin');
});
test('Nicht-Admin und fehlende Kategorie speichern nichts',async()=>{
  for(const a of [action(false),action(true,null)]) {
    const r=await a.run();assert.match(r.meldung,/Nicht berechtigt|Kategorie fehlt/); assert.equal(a.writes.length,0);
  }
});
test('Teilerkennung bleibt als prüfbare Vorschau erhalten',async()=>{
  const a=action(true,'Innovation',true);const r=await a.run();
  assert.equal(r.zuordnung.length,1);assert.match(r.meldung,/Nur ein Teil erkannt/); assert.equal(a.writes.length,0);
});
test('Action ergänzt nummernlose Teile hinter dem gespeicherten Bestand',async()=>{
  const a=action(true,'Innovation',false,[{unternehmen:'Zeta AG',rang:17}]);
  a.form.set('absicht','speichern');a.form.set('reihenfolge','ja');
  a.form.set('vorschau','[{"firma":"Zeta AG","rang":1},{"firma":"Alpha AG","rang":2}]');
  assert.match((await a.run()).meldung,/gespeichert/);
  assert.deepEqual((a.writes[0] as any).p_daten.firmen.map((z:any)=>z.rang),[17,18]);
});
