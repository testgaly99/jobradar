import {istUuid} from './bewerbung.ts';
import {istPortal} from './jobportale.ts';
import {ANLAGE_ARTEN} from './dokumente.ts';
export type FristEinheit='wochen'|'monate';
export type FristTermin='beliebig'|'monatsende'|'quartalsende'|'sofort';

export function fruehesterStart(heute:Date,menge:number,einheit:FristEinheit,termin:FristTermin):Date {
  if(!Number.isFinite(+heute)||!Number.isInteger(menge)||menge<0||menge>24||
    !['wochen','monate'].includes(einheit)||!['beliebig','monatsende','quartalsende','sofort'].includes(termin))
    throw new Error('Ungültige Kündigungsfrist.');
  const ende=new Date(heute.getFullYear(),heute.getMonth(),heute.getDate());
  if(termin==='sofort') return ende;
  if(einheit==='wochen') ende.setDate(ende.getDate()+menge*7);
  else {
    const monat=ende.getMonth()+menge;
    const letzter=new Date(ende.getFullYear(),monat+1,0).getDate();
    ende.setMonth(monat,Math.min(ende.getDate(),letzter));
  }
  if(termin==='monatsende') ende.setMonth(ende.getMonth()+1,0);
  if(termin==='quartalsende') ende.setMonth(Math.floor(ende.getMonth()/3)*3+3,0);
  ende.setDate(ende.getDate()+1);
  return ende;
}

export function vorauswahl(empfohlen:string[]|null,cvIds:string[],anlagen:{id:string}[]) {
  const eigene=[...new Set(empfohlen??[])].filter(id=>cvIds.includes(id));
  return {cv:eigene[0]??null,alternative:eigene[1]??null,anlagen:[...new Set(anlagen.map(a=>a.id))],mussAbgleichen:empfohlen===null};
}

export function nachfrageNoetig(a:{status:string;helfer_geoeffnet_am:string|null},jetzt:Date):boolean {
  if(a.status!=='gemerkt'||!a.helfer_geoeffnet_am) return false;
  const zeit=Date.parse(a.helfer_geoeffnet_am);
  return Number.isFinite(zeit)&&Number.isFinite(+jetzt)&&+jetzt-zeit>=30*60*1000;
}

export function darfRueckgaengig(a:{status:string;abgeschickt_quelle:string|null}):boolean {
  return a.status==='beworben'&&a.abgeschickt_quelle==='erkannt';
}

const datum=(d:Date)=>`${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`;

export function helferLink(wert:unknown):string|null {
  if(typeof wert!=='string'||wert.length>4096)return null;
  try {const u=new URL(wert);return u.protocol==='https:'&&!u.username&&!u.password?u.href:null;}catch{return null;}
}
export function kontoHost(wert:unknown):string|null {
  if(typeof wert!=='string')return null;
  const host=wert.trim().toLowerCase();
  return host.length<=253&&host.split('.').length>=2&&host.split('.').every(t=>/^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$/.test(t))?host:null;
}
export function profilFuerHelfer(kopf:Record<string,unknown>,app:Record<string,unknown>,heute=new Date()) {
  const text=(k:string)=>typeof kopf[k]==='string'?kopf[k] as string:'';
  const namen=text('name').trim().split(/\s+/),plzOrt=text('plz_ort').match(/^(\d{4,5})\s+(.+)$/);
  let start:string|null=null,frist='';
  const menge=kopf.kuendigung_menge,einheit=kopf.kuendigung_einheit,termin=kopf.kuendigung_termin;
  if(typeof menge==='number'&&['wochen','monate'].includes(String(einheit))&&['beliebig','monatsende','quartalsende','sofort'].includes(String(termin))){
    start=datum(fruehesterStart(heute,menge,einheit as FristEinheit,termin as FristTermin));
    frist=termin==='sofort'?'Sofort':`${menge} ${einheit==='wochen'?'Wochen':'Monate'}${termin==='monatsende'?' zum Monatsende':termin==='quartalsende'?' zum Quartalsende':''}`;
  }
  return {vorname:namen.length>1?namen.slice(0,-1).join(' '):'',nachname:namen.at(-1)??'',strasse:text('strasse'),plz:plzOrt?.[1]??'',ort:plzOrt?.[2]??text('plz_ort'),telefon:text('telefon'),email:text('email'),linkedin:text('linkedin'),
    gehalt_wunsch:app.gehalt_wunsch??kopf.gehalt_wunsch??null,kuendigungsfrist_text:app.kuendigungsfrist??frist,fruehester_start:app.starttermin??start};
}

export function vorbereitungBereit(cv:string|null,wartet:boolean,link:unknown):boolean {
  const url=helferLink(link);
  return !!cv&&istUuid(cv)&&!wartet&&!!url&&!istPortal(new URL(url).hostname);
}

// Q420: Wo die Erweiterung nicht ausfüllen darf (z. B. Workday), zeigt der Dialog, was der Nutzer selbst hochlädt und einträgt.
export function unterlagenUebersicht(paket:{dateien?:{art:string;name:string;url:string}[];profil?:Record<string,unknown>}) {
  const arten:Record<string,string>={cv:'CV',anschreiben:'Anschreiben',...ANLAGE_ARTEN},rang=(a:string)=>a==='cv'?0:a==='anschreiben'?1:2;
  const dateien=[...paket.dateien??[]].sort((a,b)=>rang(a.art)-rang(b.art)).map(d=>({art:arten[d.art]??'Dokument',name:d.name,url:d.url}));
  const p=paket.profil??{},start=String(p.fruehester_start??'').replace(/^(\d{4})-(\d{2})-(\d{2})$/,'$3.$2.$1');
  const eckdaten=[['Gehaltswunsch',p.gehalt_wunsch!=null&&String(p.gehalt_wunsch).trim()?`${p.gehalt_wunsch} € brutto/Jahr`:''],['Kündigungsfrist',String(p.kuendigungsfrist_text??'')],['Frühester Start',start]]
    .filter(([,w])=>w.trim()).map(([k,w])=>`${k}: ${w}`);
  return {dateien,eckdaten};
}
