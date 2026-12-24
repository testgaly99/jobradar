'use server';
import { redirect } from 'next/navigation';
import { revalidatePath } from 'next/cache';
import { aktuellerNutzer } from '@/lib/nutzer';
import { createClient } from '@/lib/supabase/server';
import { pendelStartSpeichernMit } from '@/lib/pendel-daten';
import { fehlerAdresse } from '@/lib/fehler-meldung';

export async function pendelnSpeichern(form: FormData) {
  if (!await aktuellerNutzer()) redirect('/login');
  const id = form.get('haltestelle_id');
  if (typeof id !== 'string') redirect(fehlerAdresse('/konto', 'Bitte eine Haltestelle auswählen.'));
  const fehler = await pendelStartSpeichernMit(await createClient(), id, form.get('fussweg_min'));
  if (fehler) redirect(fehlerAdresse('/konto', fehler));
  revalidatePath('/konto'); revalidatePath('/stellen');
  redirect('/konto?hinweis=' + encodeURIComponent('Pendeln gespeichert. Neue Werte ab der nächsten Nacht.'));
}

export async function pendelnDeaktivieren() {
  if (!await aktuellerNutzer()) redirect('/login');
  const fehler = await pendelStartSpeichernMit(await createClient(), null, '0');
  if (fehler) redirect(fehlerAdresse('/konto', fehler));
  revalidatePath('/konto'); revalidatePath('/stellen');
  redirect('/konto?hinweis=' + encodeURIComponent('Pendeln deaktiviert.'));
}
