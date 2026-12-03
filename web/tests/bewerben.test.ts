import test from 'node:test';
import assert from 'node:assert/strict';
import {fruehesterStart,vorauswahl,nachfrageNoetig,darfRueckgaengig,unterlagenUebersicht} from '../lib/bewerben.ts';
import {istDankeSeite} from '../../browser-erweiterung/chrome/danke.mjs';
const datum=(d:Date)=>[d.getFullYear(),d.getMonth()+1,d.getDate()];
test('Startdatum: Monate, Wochen, Jahreswechsel und Endtermine',()=>{
  const heute=new Date(2026,10,19);
  for(const [termin,soll] of [['beliebig',[2027,2,20]],['monatsende',[2027,3,1]],['quartalsende',[2027,4,1]],['sofort',[2026,11,19]]] as const)
    assert.deepEqual(datum(fruehesterStart(heute,3,'monate',termin)),soll);
  assert.deepEqual(datum(fruehesterStart(new Date(2026,11,20),4,'wochen','beliebig')),[2027,1,18]);
  assert.deepEqual(datum(fruehesterStart(new Date(2027,0,31),1,'monate','beliebig')),[2027,3,1]);
  assert.deepEqual(datum(fruehesterStart(new Date(2028,0,31),1,'monate','beliebig')),[2028,3,1]);
  assert.deepEqual(datum(heute),[2026,11,19]);
  assert.throws(()=>fruehesterStart(new Date('ungueltig'),3,'monate','beliebig'));
  assert.throws(()=>fruehesterStart(heute,-1,'monate','beliebig'));
});
test('Vorauswahl bleibt bei eigenen IDs, Anlagen standardmäßig alle, kein doppelter CV',()=>{
  assert.deepEqual(vorauswahl(['b','a'],['a','b'],[{id:'z'}]),{cv:'b',alternative:'a',anlagen:['z'],mussAbgleichen:false});
  assert.deepEqual(vorauswahl(null,['a'],[]),{cv:null,alternative:null,anlagen:[],mussAbgleichen:true});
  assert.equal(vorauswahl(['fremd'],['a'],[]).cv,null);
  assert.equal(vorauswahl(['a','a'],['a'],[]).alternative,null);
});
test('Nachfrage ab 30 Minuten ausschließlich bei gemerkter Bewerbung; kein Rückschritt aus späterem Status',()=>{
  const jetzt=new Date('2026-11-30T11:00:00Z');
  const a={status:'gemerkt',helfer_geoeffnet_am:'2026-11-30T10:30:00Z'};
  assert.equal(nachfrageNoetig(a,jetzt),true);
  for(const t of ['2026-11-30T10:31:00Z','2026-11-30T12:00:00Z','ungueltig',null])
    assert.equal(nachfrageNoetig({...a,helfer_geoeffnet_am:t},jetzt),false);
  assert.equal(nachfrageNoetig({...a,status:'beworben'},jetzt),false);
  assert.equal(darfRueckgaengig({status:'beworben',abgeschickt_quelle:'erkannt'}),true);
  assert.equal(darfRueckgaengig({status:'im_gespraech',abgeschickt_quelle:'erkannt'}),false);
  assert.equal(darfRueckgaengig({status:'beworben',abgeschickt_quelle:'hand'}),false);
});
test('Danke-Merkmale: nur Bewerbungsbestätigung, keine Formularfehler, Hostname genügt nicht',()=>{
  assert.equal(istDankeSeite('https://example.invalid/jobs/1/thank-you',''),true);
  assert.equal(istDankeSeite('https://example.invalid/apply','Vielen Dank für Ihre Bewerbung'),true);
  assert.equal(istDankeSeite('https://example.invalid/apply','Your application has been submitted'),true);
  assert.equal(istDankeSeite('https://example.invalid/apply','Bitte füllen Sie alle Pflichtfelder aus'),false);
  assert.equal(istDankeSeite('https://example.invalid/thank-you','Please fill in all required fields'),false);
  assert.equal(istDankeSeite('https://success.example.invalid/apply',''),false);
  assert.equal(istDankeSeite('javascript:alert(1)','Vielen Dank für Ihre Bewerbung'),false);
});

test('Unterlagen-Übersicht bei gesperrter Ausfüllhilfe (Q420): CV zuerst, leere Eckdaten weg', () => {
  const u=unterlagenUebersicht({dateien:[
    {art:'zeugnis',name:'Zeugnis Uni',url:'https://x/1'},{art:'cv',name:'CV Finanzen 2026',url:'https://x/2'},
    {art:'anschreiben',name:'Anschreiben',url:'https://x/3'},{art:'unbekannt',name:'X',url:'https://x/4'}],
    profil:{gehalt_wunsch:75000,kuendigungsfrist_text:'',fruehester_start:'2027-03-01'}});
  assert.deepEqual(u.dateien.map(d=>`${d.art}: ${d.name}`),['CV: CV Finanzen 2026','Anschreiben: Anschreiben','Zeugnis: Zeugnis Uni','Dokument: X']);
  assert.deepEqual(u.eckdaten,['Gehaltswunsch: 75000 € brutto/Jahr','Frühester Start: 01.03.2027']);
  assert.deepEqual(unterlagenUebersicht({}),{dateien:[],eckdaten:[]});
});
