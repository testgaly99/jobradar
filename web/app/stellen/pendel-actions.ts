'use server';
import { notFound, redirect } from 'next/navigation';
import { revalidatePath } from 'next/cache';
import { aktuellerNutzer } from '@/lib/nutzer';
import { createClient } from '@/lib/supabase/server';
import { pendelStandortSpeichernMit } from '@/lib/pendel-daten';

export async function pendelStandortSpeichern(job: string, form: FormData) {
  const n = await aktuellerNutzer();
  if (!n?.admin) notFound();
  const fehler = await pendelStandortSpeichernMit(await createClient(), job, form.get('stadt'), form.get('adresse'));
  revalidatePath('/stellen'); revalidatePath('/stellen/' + encodeURIComponent(job));
  redirect('/stellen/' + encodeURIComponent(job) + '?' + (fehler ? 'fehler=' + encodeURIComponent(fehler) : 'hinweis=' + encodeURIComponent('Büroadresse gespeichert; wird heute Nacht verortet.')));
}
