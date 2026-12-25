'use server';
import { aktuellerNutzer } from '@/lib/nutzer';
import { createClient } from '@/lib/supabase/server';
import { createAdminClient } from '@/lib/supabase/admin';
import { leseListe } from '@/lib/listen-import';
import { baueAusgabe, eingabeAusLink, ergaenzeReihenfolge } from '@/lib/listen-speichern';
import type { Eintrag } from '@/lib/listen-import';
import { revalidatePath } from 'next/cache';

export type Zustand={meldung:string;eintraege:Eintrag[];neu:string[];zuordnung:{unternehmen:string;rang:number|null}[];reihenfolge?:boolean};
export async function listeAktion(_alt:Zustand, form:FormData):Promise<Zustand> {
  const leer:Zustand={meldung:'',eintraege:[],neu:[],zuordnung:[]};
  const n=await aktuellerNutzer(); if(!n?.admin) return {...leer,meldung:'Nicht berechtigt.'};
  const sb=await createClient(); const admin=await sb.rpc('ist_admin');
  if(admin.error||admin.data!==true) return {...leer,meldung:'Ranglisten-Verwaltung noch nicht eingerichtet. Migration 015 und Admin-Eintrag prüfen.'};
  try {
    const linkId=String(form.get('link')??'');
    if(!/^[1-9]\d*$/.test(linkId)||!Number.isSafeInteger(Number(linkId))) throw new Error('Bitte eine Liste aus der Linksammlung auswählen.');
    const service=createAdminClient();
    const ladeNamen=async():Promise<string[]|null>=>{
      const namen:string[]=[];
      for(let von=0;;von+=500) {
        const {data,error}=await service.from('companies').select('name').order('name').range(von,von+499);
        if(error) return null;
        namen.push(...(data??[]).map(z=>String(z.name))); if((data??[]).length<500) break;
      }
      return namen;
    };
    // Link und Firmennamen sind unabhängige Lesezugriffe (beide erst nach der Admin-Prüfung): parallel; die Meldungen bleiben in alter Reihenfolge.
    const [{data:link,error:linkFehler},namen]=await Promise.all([
      sb.from('stoebern_links').select('id,titel,url,kategorie,herausgeber').eq('id',Number(linkId)).eq('art','einfuegen').maybeSingle(),
      ladeNamen(),
    ]);
    if(linkFehler||!link) return {...leer,meldung:'Listen-Link konnte nicht geladen werden. Migration 029 und Linksammlung prüfen.'};
    const heute=new Date().toISOString().slice(0,10);
    const eingabe=eingabeAusLink(link,heute);
    if(!namen) return {...leer,meldung:'Firmen konnten nicht geprüft werden.'};
    const speichern=form.get('absicht')==='speichern';
    let eintraege:Eintrag[];
    let hinweis:string|null=null;
    let reihenfolge=speichern&&form.get('reihenfolge')==='ja';
    if(speichern) {
      const json=String(form.get('vorschau')??''); if(json.length>100000) throw new Error('Vorschau zu groß.');
      eintraege=JSON.parse(json);
    } else {
      const gelesen=await leseListe(String(form.get('text')??''));
      if(gelesen.hinweis&&!gelesen.eintraege.length) return {...leer,meldung:gelesen.hinweis};
      hinweis=gelesen.hinweis;
      reihenfolge=!!gelesen.reihenfolge;
      eintraege=gelesen.eintraege;
    }
    let ausgabe=baueAusgabe(eingabe,eintraege,namen,heute);
    if(reihenfolge) {
      const {data:bestand,error}=await service.from('ranking_firmen').select('unternehmen,rang').eq('ausgabe_id',ausgabe.ausgabe.id).limit(200);
      if(error) return {...leer,meldung:'Bestehender Listenteil konnte nicht geprüft werden.'};
      eintraege=ergaenzeReihenfolge(ausgabe.firmen.map(z=>({firma:z.unternehmen,rang:z.rang})),bestand??[]);
      ausgabe=baueAusgabe(eingabe,eintraege,namen,heute);
    }
    if(speichern) {
      const {error}=await service.rpc('speichere_handliste',{p_daten:ausgabe});
      if(error) return {...leer,meldung:'Nicht gespeichert. Ausgabe oder Ränge stehen im Konflikt mit vorhandenen Daten, oder die Einrichtung fehlt. Bitte mit Claude prüfen; vorhandene Daten bleiben erhalten.'};
      revalidatePath('/stellen'); revalidatePath('/admin/ranglisten');
      return {...leer,meldung:'Liste gespeichert. Weitere Teile derselben Ausgabe werden ergänzt.'};
    }
    return {meldung:hinweis??'Bitte Namen, Ränge und Zuordnungen sorgfältig prüfen, dann speichern.',eintraege,neu:ausgabe.neueFirmen,zuordnung:ausgabe.firmen,reihenfolge};
  } catch(e) { return {...leer,meldung:e instanceof Error && !(e instanceof SyntaxError)?e.message:'Ungültige Vorschau. Bitte erneut einlesen.'}; }
}
