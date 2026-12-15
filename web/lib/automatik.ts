export type Automatik = {id?:number; feld?:string; quelle?:string; erstellt?:string; rueckgaengig_am: string | null; vorher?:unknown; nachher:unknown};
const obj=(x:unknown):x is Record<string,unknown>=>!!x&&typeof x==='object'&&!Array.isArray(x);
function gleich(a:unknown,b:unknown):boolean {
  if(a===b)return true;
  if(Array.isArray(a)&&Array.isArray(b))return a.length===b.length&&a.every((v,i)=>gleich(v,b[i]));
  return obj(a)&&obj(b)&&Object.keys(a).length===Object.keys(b).length&&Object.keys(a).every(k=>Object.hasOwn(b,k)&&gleich(a[k],b[k]));
}
export function kannRueckgaengig(a:Automatik,aktuell:unknown):boolean {return !a.rueckgaengig_am&&gleich(a.nachher,aktuell);}
export const PRIVAT_DOMAINS=new Set(['gmail.com','googlemail.com','gmx.de','gmx.net','web.de','outlook.com','hotmail.com','live.com','yahoo.com','yahoo.de','icloud.com','me.com','aol.com']);
export function normalisiereDomains(wert:string):string[] {
  const domains=[...new Set(wert.split(',').map(d=>d.trim().toLowerCase()).filter(Boolean))];
  if(domains.length>50 || domains.some(d=>d.length>253||PRIVAT_DOMAINS.has(d)||!/^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?(\.[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?)+$/.test(d)))throw new Error('Bitte nur Firmen-Domains eingeben, etwa firma.example, ohne Adresse oder E-Mail.');
  return domains;
}
export const gmailLink=(id:unknown):string|null=>typeof id==='string'&&/^[A-Za-z0-9_-]{1,128}$/.test(id)?'https://mail.google.com/mail/u/0/#all/'+id:null;
export function aktuellerAutomatikWert(a:Automatik,bewerbung:Record<string,unknown>,interviews:Record<string,unknown>[]):unknown {
  if(!obj(a.nachher))return undefined;
  const quelle=a.feld==='interview'?interviews.find(i=>i.id===(a.nachher as Record<string,unknown>).id):bewerbung;
  if(!quelle)return undefined;
  return Object.fromEntries(Object.keys(a.nachher).map(k=>[k,quelle[k]??null]));
}
