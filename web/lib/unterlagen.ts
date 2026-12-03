// Prüfung von Briefkopf und Anschreiben-Vorlagen; Anmeldung und Datenbankrechte (RLS) gelten zusätzlich.
import type { Briefkopf } from "./brief-datei.ts";
import type {FristEinheit,FristTermin} from './bewerben.ts';

export type ProfilBriefkopf=Briefkopf & {gehalt_wunsch?:number|null;kuendigung_menge?:number|null;kuendigung_einheit?:FristEinheit|null;kuendigung_termin?:FristTermin|null};

const FELDER = ["name", "strasse", "plz_ort", "telefon", "email", "linkedin"] as const;
export const MAX_VORLAGE = 20000;

export function pruefeBriefkopf(f: FormData): { daten: ProfilBriefkopf } | { fehler: string } {
  const daten = Object.fromEntries(FELDER.map((k) => [k, String(f.get(k) ?? "").trim() || null])) as Briefkopf;
  if (!daten.name) return { fehler: "Bitte gib deinen Namen ein." };
  if (FELDER.some((k) => (daten[k]?.length ?? 0) > 200)) return { fehler: "Ein Feld ist zu lang (höchstens 200 Zeichen)." };
  if (daten.email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(daten.email)) return { fehler: "Bitte gib eine gültige E-Mail-Adresse ein." };
  const werte=pruefeProfilwerte(f);
  return 'fehler'in werte?werte:{daten:{...daten,...werte.daten}};
}

export function pruefeProfilwerte(f:FormData):{daten:Omit<ProfilBriefkopf,keyof Briefkopf>}|{fehler:string} {
  const daten:Omit<ProfilBriefkopf,keyof Briefkopf>={};
  if(f.has('gehalt_wunsch')){
    const roh=String(f.get('gehalt_wunsch')??'').trim();
    if(roh&&!/^(?:\d+|\d{1,3}(?:\.\d{3})+)$/.test(roh))return {fehler:'Gehaltswunsch bitte als ganze Euro pro Jahr angeben.'};
    const n=roh?Number(roh.replaceAll('.','')):null;
    if(n!==null&&(!Number.isSafeInteger(n)||n<1||n>10000000))return {fehler:'Gehaltswunsch muss zwischen 1 und 10.000.000 Euro liegen.'};
    daten.gehalt_wunsch=n;
  }
  if(['kuendigung_menge','kuendigung_einheit','kuendigung_termin'].some(k=>f.has(k))){
    const menge=String(f.get('kuendigung_menge')??'').trim(),einheit=String(f.get('kuendigung_einheit')??''),termin=String(f.get('kuendigung_termin')??'');
    if((einheit&&!['wochen','monate'].includes(einheit))||(termin&&!['beliebig','monatsende','quartalsende','sofort'].includes(termin)))return {fehler:'Bitte eine gültige Kündigungsfrist wählen.'};
    if(!menge&&termin!=='sofort')Object.assign(daten,{kuendigung_menge:null,kuendigung_einheit:null,kuendigung_termin:null});
    else {
      const n=termin==='sofort'?0:Number(menge);
      if(!Number.isInteger(n)||n<0||n>24||!einheit||!termin||(!/^\d+$/.test(menge)&&termin!=='sofort'))return {fehler:'Kündigungsfrist: ganze Zahl von 0 bis 24, Einheit und Endtermin angeben.'};
      Object.assign(daten,{kuendigung_menge:n,kuendigung_einheit:einheit,kuendigung_termin:termin});
    }
  }
  return {daten};
}

export function pruefeVorlage(name: string, betreff: string, text: string):
  { daten: { name: string; betreff: string; text: string } } | { fehler: string } {
  if (!name.trim() || name.trim().length > 120) return { fehler: "Der Name muss 1 bis 120 Zeichen lang sein." };
  if (!text.trim()) return { fehler: "Bitte gib den Text der Vorlage ein." };
  if (text.trim().length > MAX_VORLAGE) return { fehler: "Vorlage ist zu lang (höchstens 20 000 Zeichen)." };
  if (betreff.trim().length > 300) return { fehler: "Der Betreff ist zu lang (höchstens 300 Zeichen)." };
  return { daten: { name: name.trim(), betreff: betreff.trim() || "Bewerbung als {{stelle}}", text: text.trim() } };
}
