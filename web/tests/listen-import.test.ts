import { test } from 'node:test';
import assert from 'node:assert/strict';
import { leseListe, leseRangZeilen } from '../lib/listen-import.ts';
import { baueAusgabe } from '../lib/listen-speichern.ts';
import { erkenneListe, PROMPT_LISTE } from '../lib/groq-kern.ts';
import { readFileSync } from 'node:fs';

test('fünf Rangformate bleiben exakt erhalten', () => {
  assert.deepEqual(leseRangZeilen('1. Beispiel A\n2) Beispiel B\n3 Beispiel C\nPlatz 4: Beispiel D\n#5 Beispiel E').map(z=>z.rang), [1,2,3,4,5]);
});
test('80 Prozent, lange Texte und doppelte Firmen', async () => {
  assert.equal(leseRangZeilen('1. A\n2. B\nÜberschrift').length, 0);
  let calls=0;
  const groq=async()=>{ calls++; return [{rang:4,firma:'Beispiel AG'},{rang:2,firma:'Beispiel AG'}]; };
  assert.equal((await leseListe('Fließtext',groq)).eintraege[0].rang,2);
  assert.equal((await leseListe('x'.repeat(12001),groq)).eintraege.length,1);
  assert.equal(calls,4);
});

test('Ballast entfernen, namenlose Ränge aus Reihenfolge oder Alphabet ableiten',async()=>{
  let roh='';
  const groq=async(text:string)=>{roh=text; return text.split('\n').map(firma=>({firma,rang:null}));};
  const a=await leseListe('Zeta AG\nZeta logo\n2026\n$396M\n€1,2 Mrd.\n15%\nTechnology 42\nAlpha AG',groq);
  assert.equal(roh,'Zeta AG\nAlpha AG');
  assert.deepEqual(a.eintraege.map(z=>z.rang),[1,2]);
  const alpha=Array.from({length:10},(_,i)=>`Firma ${String.fromCharCode(65+i)} AG`).join('\n');
  const b=await leseListe(alpha,groq);
  assert.ok(b.eintraege.every(z=>z.rang===null)); assert.equal(b.reihenfolge,false);
  // Kurzer Nachtrag, zufällig alphabetisch: bleibt Reihenfolge, damit er hinter den Bestand angehängt wird
  const k=await leseListe('alpha AG\nBeta AG',groq);
  assert.deepEqual(k.eintraege.map(z=>z.rang),[1,2]); assert.equal(k.reihenfolge,true);
});

test('Stücke bleiben klein, 429 wird einmal wiederholt und danach Teilvorschau geliefert',async()=>{
  let calls=0,wartet=0;
  const groq=async(text:string)=>{
    assert.ok(text.length<=6000); calls++;
    if(calls>1) throw Object.assign(new Error('Limit'),{status:429,warteMs:10});
    return [{firma:'Zeta AG',rang:null}];
  };
  const a=await leseListe(('Zeile '.repeat(500)+'\n').repeat(3),groq,async()=>{wartet++;});
  assert.equal(calls,3); assert.equal(wartet,1);
  assert.equal(a.eintraege.length,1); assert.match(a.hinweis!,/Nur ein Teil erkannt \(1 Firmen\)/);
});

test('Nach 45 Sekunden keine weiteren Stücke: Teilvorschau',async()=>{
  let calls=0, uhr=0;
  const groq=async()=>{calls++; uhr+=30000; return [{firma:`Firma ${calls} AG`,rang:null}];};
  const a=await leseListe('Zeile Z\n'.repeat(3000),groq,async()=>{},()=>uhr);
  assert.equal(calls,2); assert.match(a.hinweis!,/Nur ein Teil erkannt \(2 Firmen\)/);
});
test('Höchstens 200 eindeutige Firmen; keine weiteren Groq-Aufrufe',async()=>{
  let calls=0;
  const a=await leseListe(('Text '.repeat(1000)+'\n').repeat(3),async()=>{
    calls++; return Array.from({length:200},(_,i)=>({firma:'Firma '+i,rang:null}));
  });
  assert.equal(calls,1); assert.equal(a.eintraege.length,200);
});

test('Groq reicht 429 mit begrenzter Wartezeit an den Import weiter',async()=>{
  await assert.rejects(()=>erkenneListe('Beispiel AG',async()=>new Response('',{status:429,headers:{'retry-after':'3600'}}),'synthetisch'),
    (e:unknown)=>!!e&&typeof e==='object'&&'warteMs' in e&&e.warteMs===30000);
});
const eingabe={name:'Beispiel Liste',herausgeber:'Beispiel',jahr:2026,quelle_url:'https://example.org/list',lizenz:'Eigene Freigabe',sichtbarkeit:'admin',kategorie:'Innovation'};
test('Zuordnung ist eindeutig; Jahr und Kategorie werden validiert',()=>{
  const a=baueAusgabe(eingabe,[{rang:1,firma:'Beispiel AG'},{rang:201,firma:'Andere AG'}],['Beispiel AG'],'2026-11-20');
  assert.equal(a.firmen.length,1); assert.deepEqual(a.neueFirmen,[]);
  assert.equal(a.ausgabe.gueltig_bis,'2027-11-20');
  assert.throws(()=>baueAusgabe({...eingabe,jahr:NaN},[],[],'2026-11-20'));
  assert.throws(()=>baueAusgabe({...eingabe,kategorie:'Erfunden'},[],[],'2026-11-20'));
  assert.throws(()=>baueAusgabe(eingabe,[{rang:1,firma:'Beispiel'}],['Beispiel AG','Beispiel GmbH'],'2026-11-20'),/mehrdeutig/);
});
test('manipulierte Vorschau wird vor Schreibaufruf validiert',()=>{
  for(const rang of [-1,0,1.5,Infinity]) assert.throws(()=>baueAusgabe(eingabe,[{rang,firma:'A'}],[],'2026-11-20'));
  assert.throws(()=>baueAusgabe({...eingabe,quelle_url:'javascript:alert(1)'},[{rang:1,firma:'A'}],[],'2026-11-20'));
  assert.equal(baueAusgabe(eingabe,[{rang:1,firma:'A'},{rang:1,firma:'B'}],[],'2026-11-20').firmen.length,2);
});
test('Groq-Anleitung identisch; erfundene Firmennamen werden verworfen',async()=>{
  assert.equal(PROMPT_LISTE.trim(),readFileSync(new URL('../../scraper/ki_prompt_liste.md',import.meta.url),'utf8').replace(/\r\n/g,'\n').trim()); // Windows-Checkout kann CRLF liefern
  const holen=async()=>new Response(JSON.stringify({choices:[{message:{content:JSON.stringify({eintraege:[{rang:1,firma:'Erfunden'}]})}}]}));
  assert.equal(await erkenneListe('1. Beispiel AG',holen,'synthetisch'),null);
});
test('ähnliche Rechtsformen werden nicht still zu einer Firma zusammengezogen',async()=>{
  const a=await leseListe('1. Beispiel AG\n2. Beispiel GmbH');
  assert.equal(a.eintraege.length,0); assert.ok(a.hinweis);
});
test('KI darf keine unbelegten Ränge oder rechtlich andere Firma zuordnen',async()=>{
  const holen=async()=>new Response(JSON.stringify({choices:[{message:{content:'{"eintraege":[{"rang":99,"firma":"Beispiel AG"}]}'}}]}));
  assert.equal(await erkenneListe('1. Beispiel AG',holen,'synthetisch'),null);
  assert.equal(await erkenneListe('Beispiel AG ohne Rang',holen,'synthetisch'),null);
  assert.throws(()=>baueAusgabe(eingabe,[{rang:1,firma:'Beispiel GmbH'}],['Beispiel AG'],'2026-11-20'),/exakten/);
});
