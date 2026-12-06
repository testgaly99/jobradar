import type { SupabaseClient } from '@supabase/supabase-js';
export async function googleExportMit(sb:SupabaseClient,owner:string):Promise<Response> {
  const headers={'Content-Type':'application/json; charset=utf-8','Cache-Control':'no-store'};
  if(!owner)return new Response('Nicht angemeldet',{status:401,headers});
  try{
    const daten:Record<string,unknown[]>={};
    for(const [tabelle,spalten,id] of [
      ['bewerbung_mails','id,application_id,google_sub,gmail_id,thread_id,von,betreff,datum,text,art,ausgewertet,kandidaten','id'],
      ['automatik_aenderungen','id,application_id,quelle,mail_id,feld,vorher,nachher,erstellt,rueckgaengig_am','id'],
      ['briefings','interview_id,fragen,erstellt','interview_id'],
      ['applications','id,firma_domains,offline_gemeldet','id'],
    ]){
      daten[tabelle]=[];
      for(let von=0;;von+=1000){
        const r=await sb.from(tabelle).select(spalten).eq('owner_id',owner).order(id).range(von,von+999);
        if(r.error||!r.data)throw new Error('Export fehlgeschlagen');
        daten[tabelle].push(...r.data);if(r.data.length<1000)break;
      }
    }
    return new Response(JSON.stringify(daten,null,2),{headers:{...headers,'Content-Disposition':`attachment; filename="jobradar-google-daten-${new Date().toISOString().slice(0,10)}.json"`}});
  }catch{return new Response('Export fehlgeschlagen',{status:500,headers});}
}
