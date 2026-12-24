'use server';
import { notFound, redirect } from 'next/navigation';
import { revalidatePath } from 'next/cache';
import { aktuellerNutzer } from '@/lib/nutzer';
import { createClient } from '@/lib/supabase/server';
import { pendelStandortSpeichernMit } from '@/lib/pendel-daten';
import { fehlerAdresse } from '@/lib/fehler-meldung';

export async function pendelStandortSpeichern(job: string, form: FormData) {
  const n = await aktuellerNutzer();
  if (!n?.admin) notFound();
  const fehler = await pendelStandortSpeichernMit(await createClient(), job, form.get('stadt'), form.get('adresse'));
  revalidatePath('/stellen'); revalidatePath('/stellen/' + encodeURIComponent(job));
  const basis = '/stellen/' + encodeURIComponent(job);
  redirect(fehler ? fehlerAdresse(basis, fehler) : basis + '?hinweis=' + encodeURIComponent('Büroadresse gespeichert; wird heute Nacht verortet.'));
}
