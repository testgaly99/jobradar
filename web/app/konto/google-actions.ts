'use server';
import { notFound, redirect } from 'next/navigation';
import { revalidatePath } from 'next/cache';
import { aktuellerNutzer } from '@/lib/nutzer';
import { createAdminClient } from '@/lib/supabase/admin';
import { createClient } from '@/lib/supabase/server';
async function admin() { const n=await aktuellerNutzer();if(!n?.admin)notFound();return n; }
export async function googleTrennen() {
  const n=await admin();
  const r=await createAdminClient().from('google_verbindung').update({status:'trennen'}).eq('owner_id',n.id);
  if(r.error)redirect('/konto?google=fehler');revalidatePath('/konto');
}
export async function mailsLoeschen() {
  await admin();
  const r=await (await createClient()).rpc('google_mails_loeschen');
  if(r.error)redirect('/konto?google=fehler');
  revalidatePath('/konto');revalidatePath('/bewerbung','layout');revalidatePath('/bewerbungen');
  redirect('/konto?google=mails_geloescht');
}
