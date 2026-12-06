'use server';
import { notFound, redirect } from 'next/navigation';
import { revalidatePath } from 'next/cache';
import { createClient } from '@/lib/supabase/server';
import { aktuellerNutzer } from '@/lib/nutzer';
import { istUuid } from '@/lib/bewerbung';
export async function interviewNotiz(id:string,interview:string,form:FormData) {
  const n=await aktuellerNutzer();if(!n?.admin||!istUuid(id)||!istUuid(interview))notFound();
  const eindruck=form.get('eindruck');if(typeof eindruck!=='string'||eindruck.length>10000)notFound();
  const r=await (await createClient()).from('interviews').update({eindruck:eindruck.trim()||null}).eq('id',interview).eq('application_id',id).eq('owner_id',n.id).select('id');
  if(r.error||!r.data?.length)notFound();
  revalidatePath(`/bewerbung/${id}`);revalidatePath(`/bewerbung/${id}/briefing/${interview}`);redirect(`/bewerbung/${id}/briefing/${interview}`);
}
