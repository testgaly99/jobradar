import type {SupabaseClient} from '@supabase/supabase-js';
import {istUuid} from './bewerbung.ts';
export async function bewerbenExportMit(sb:SupabaseClient,owner:string):Promise<Response>{
  if(!istUuid(owner))return new Response('Nicht angemeldet',{status:401});
  try{
    const profil=await sb.from('briefkopf').select('*').eq('owner_id',owner);
    if(profil.error)throw Error();
    const konten:Record<string,unknown>[]=[];
    for(let von=0;;von+=1000){
      const r=await sb.from('bewerberkonten').select('host,email,angelegt_am,quelle').eq('owner_id',owner).order('host').range(von,von+999);
      if(r.error||!r.data)throw Error();konten.push(...r.data);if(r.data.length<1000)break;
    }
    return new Response(JSON.stringify({briefkopf:profil.data,bewerberkonten:konten},null,2),{headers:{'Content-Type':'application/json; charset=utf-8','Cache-Control':'no-store','Content-Disposition':`attachment; filename="jobradar-bewerben-${new Date().toISOString().slice(0,10)}.json"`}});
  }catch{return new Response('Export fehlgeschlagen',{status:500,headers:{'Cache-Control':'no-store'}});}
}
