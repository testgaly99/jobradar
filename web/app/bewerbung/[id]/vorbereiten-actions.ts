'use server';
import {revalidatePath} from 'next/cache';
import {createClient} from '@/lib/supabase/server';
import {vorbereitungSpeichernMit} from '@/lib/bewerben-vorbereiten';

export async function vorbereitungSpeichern(id:string,f:FormData):Promise<{fehler?:string}>{
  const sb=await createClient(),{data,error}=await sb.auth.getClaims();
  const owner=data?.claims?.sub;
  if(error||typeof owner!=='string')return {fehler:'Bitte melde dich an.'};
  try {
    const r=await vorbereitungSpeichernMit(sb,owner,id,f);
    if(!r.fehler)revalidatePath('/bewerbung/'+id);
    return r;
  }catch{return {fehler:'Vorbereitung konnte nicht gespeichert werden. Bitte erneut versuchen.'};}
}
