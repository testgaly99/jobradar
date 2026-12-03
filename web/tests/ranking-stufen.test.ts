import test from 'node:test';
import assert from 'node:assert/strict';
import { rangStufe,rankingWerte,vergleicheRanking,rankingStufenText,rankingKategorien,type RankingZuordnung } from '../lib/rankings.ts';
const kat=new Map([['a','Innovation'],['b','Innovation'],['c','Top-Arbeitgeber']]);
const z=(liste_id:string,rang:number|null)=>({liste_id,rang} as RankingZuordnung);
test('alle Stufengrenzen und alphabetischer Rang',()=>{
  assert.deepEqual([1,3,4,10,11,20,21,50,51,100,101,200,null].map(rangStufe),[3,3,10,10,20,20,50,50,100,100,200,200,200]);
});
test('mehrere Listen oben vor einer, Rest und ohne Liste; Kategorie begrenzt Bewertung',()=>{
  const firmen=[['Rest',[z('a',20)]],['Ohne',[]],['Eine',[z('a',1)]],['Mehrere',[z('a',10),z('b',9)]]] as [string,RankingZuordnung[]][];
  const werte=firmen.map(([firma,zu])=>({firma,...rankingWerte(zu,kat)}));
  assert.deepEqual(werte.sort(vergleicheRanking).map(w=>w.firma),['Mehrere','Eine','Rest','Ohne']);
  assert.equal(rankingWerte([z('a',3),z('c',2)],kat,['Innovation']).oben,1);
  assert.equal(rankingWerte([z('a',3),z('c',2)],kat).oben,2);
  assert.equal(vergleicheRanking({...werte[0],firma:'A'},{...werte[0],firma:'B'})<0,true);
});
test('Anzeige ohne Listennamen und exakter Platz nur bei Einzelliste',()=>{
  assert.deepEqual(rankingStufenText([z('a',2),z('b',9)],kat),['Innovation · Top 3 (2 Listen)']);
  assert.deepEqual(rankingStufenText([z('a',null)],kat),['Innovation · Top 200']);
  assert.deepEqual(rankingStufenText([z('a',8)],kat,[],'a'),['Platz 8']);
});

test('Freunde: nur Kategorien in fester Reihenfolge, ohne Stufe oder Platz',()=>{
  assert.deepEqual(rankingKategorien([z('c',1),z('a',3),z('b',null),z('x',5)],kat),['Top-Arbeitgeber','Innovation']);
});
