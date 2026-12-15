'use server';
import { notFound, redirect } from 'next/navigation';
import { revalidatePath } from 'next/cache';
import { aktuellerNutzer } from '@/lib/nutzer';
import { createClient } from '@/lib/supabase/server';
import { istUuid } from '@/lib/bewerbung';
import { normalisiereDomains } from '@/lib/automatik';
async function start(id:string) { const n=await aktuellerNutzer();if(!n?.admin||!istUuid(id))notFound();return {n,sb:await createClient()}; }
function fertig(id:string,fehler=false):never {revalidatePath(`/bewerbung/${id}`);revalidatePath('/bewerbungen');redirect(`/bewerbung/${id}${fehler?'?fehler=Die%20%C3%84nderung%20konnte%20nicht%20gespeichert%20werden.':''}`);}
export async function rueckgaengig(id:string,aenderungId:number) {
  const {sb}=await start(id);if(!Number.isSafeInteger(aenderungId)||aenderungId<1)notFound();
  const {data:zeile}=await sb.from('automatik_aenderungen').select('id').eq('id',aenderungId).eq('application_id',id).maybeSingle();
  if(!zeile)notFound();
  const r=await sb.rpc('google_rueckgaengig',{p_id:aenderungId});fertig(id,!!r.error||r.data!==true);
}
export async function mailZuordnen(id:string,mailId:string) {
  const {sb}=await start(id);if(!istUuid(mailId))notFound();
  const r=await sb.rpc('google_mail_zuordnen',{p_mail:mailId,p_application:id});fertig(id,!!r.error||r.data!==true);
}
export async function domainsSpeichern(id:string,f:FormData) {
  const {n,sb}=await start(id);let domains:string[];
  try {const wert=f.get('firma_domains');if(typeof wert!=='string')throw new Error();domains=normalisiereDomains(wert);}catch{fertig(id,true);}
  const r=await sb.from('applications').update({firma_domains:domains!}).eq('id',id).eq('owner_id',n.id).select('id');fertig(id,!!r.error||!r.data?.length);
}
