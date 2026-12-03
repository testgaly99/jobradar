import { test } from 'node:test';
import assert from 'node:assert/strict';
import { leseBloecke, leseListe, leseRangZeilen } from '../lib/listen-import.ts';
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

test('alphabetische Namensliste ohne Ränge kommt ohne Groq aus',async()=>{
  let calls=0; const groq=async()=>{calls++; return null;};
  const namen=['3M Deutschland','ABBVIE INC.','Allianz SE','Becherer • Carl • Scherf mbB','con terra GmbH','die Bayerische','Grünenthal','K&S Seniorenresidenz','SERVICENOW, INC.','TP','Xenium AG'];
  const a=await leseListe(namen.join('\r\n'),groq);
  assert.deepEqual(a.eintraege,namen.map(firma=>({rang:null,firma})));
  assert.equal(a.reihenfolge,false); assert.equal(a.hinweis,null); assert.equal(calls,0);
  // Nicht alphabetisch: Die Reihenfolge kann ein Rang sein, das entscheidet weiter Groq
  await leseListe([...namen].reverse().join('\n'),groq); assert.equal(calls,1);
  // Doppelte Zeilen sind keine Namensliste
  await leseListe([...namen,'Xenium AG'].join('\n'),groq); assert.equal(calls,2);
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

// Tabellen mit mehreren Zeilen je Firma (Rang / Firma / Punktzahl / Branche), Nutzer-Screenshot 2026-12-03; erfundene Namen
const NL='\n';
const bloecke=(rangVorne:boolean)=>['Alpha GmbH','80.1','IT und Telekommunikation','Beta AG','79.5','Handel','Gamma KG','79,4','Gesundheit und Soziales']
  .reduce<string[]>((a,z,i)=>{ if(i%3===0&&rangVorne) a.push(String(i/3+1),''); a.push(z); if(i%3===2&&!rangVorne) a.push(String((i+1)/3),''); return a; },[]).join(NL);
const erwartet=[{rang:1,firma:'Alpha GmbH'},{rang:2,firma:'Beta AG'},{rang:3,firma:'Gamma KG'}];
const zeilen=(...z:string[])=>z;

test('Blockformat ohne KI: Rang vor dem Block (mit Kopfzeilen) und nach dem Block',async()=>{
  const nie=async()=>{throw new Error('Groq darf nicht gefragt werden');};
  assert.deepEqual((await leseListe(['Rang','Arbeitgeber','Score','Branche',bloecke(true)].join(NL),nie)).eintraege,erwartet);
  assert.deepEqual((await leseListe(bloecke(false),nie)).eintraege,erwartet);
});

test('Blockformat: unklare Richtung, unregelmäßige Blöcke oder springende Zahlen werden nicht geraten',()=>{
  // Block vorne und hinten vollständig, Text beginnt mitten in der Liste: Richtung unklar
  assert.deepEqual(leseBloecke(zeilen('Alpha GmbH','80.1','IT','7','Beta AG','79.5','Handel','8','Gamma KG','79.4','Bau','9','Delta SE','78.0','Bau')),[]);
  // Nutzerfall 03.12.: Rang nach dem Block, ab Rang 1, letzter Block ohne Rang (abgeschnitten)
  assert.deepEqual(leseBloecke([...bloecke(false).split(NL).filter(Boolean),'Delta SE','78.0','Bau']),erwartet);
  // Blöcke ungleich gebaut
  assert.deepEqual(leseBloecke(zeilen('Alpha GmbH','80.1','IT','1','Beta AG','Handel','2','Gamma KG','79.4','Bau','mehr','3','Delta','1.0','X','4')),[]);
  // Zahl springt (keine Ränge)
  assert.deepEqual(leseBloecke(zeilen('Alpha GmbH','80.1','IT','1','Beta AG','79.5','Handel','500','Gamma KG','79.4','Bau','7')),[]);
  // Gleichstand bleibt erhalten
  assert.deepEqual(leseBloecke(zeilen('1','Alpha GmbH','80.1','IT','2','Beta AG','80.1','Handel','2','Gamma KG','79.4','Bau')).map(e=>e.rang),[1,2,2]);
});

test('Groq-Tageslimit: kein Warten, eigene Meldung statt „keine verlässlichen Einträge“',async()=>{
  let wartet=0;
  const a=await leseListe(('Fließtext ohne Ränge'+NL).repeat(5),async()=>{throw Object.assign(new Error('Limit'),{status:429,warteMs:30000,tageslimit:true});},async()=>{wartet++;});
  assert.equal(wartet,0); assert.equal(a.eintraege.length,0); assert.match(a.hinweis!,/Tageslimit/);
  await assert.rejects(()=>erkenneListe('Beispiel AG',async()=>new Response('',{status:429,headers:{'retry-after':'3600'}}),'synthetisch'),
    (e:unknown)=>!!e&&typeof e==='object'&&'tageslimit' in e&&e.tageslimit===true);
});
