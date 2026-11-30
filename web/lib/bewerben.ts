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
