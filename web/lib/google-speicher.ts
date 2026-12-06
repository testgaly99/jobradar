import type { SupabaseClient } from '@supabase/supabase-js';
import type { GoogleVorher } from './google-http.ts';
import type { verbindeGoogle } from './google-verbindung.ts';
export async function googleSpeichernMit(sb:SupabaseClient,owner:string,daten:Awaited<ReturnType<typeof verbindeGoogle>>,vorher:GoogleVorher) {
  // Ein später OAuth-Rücksprung darf ein zwischenzeitliches Trennen/Neuverbinden nicht überschreiben.
  const q=vorher?sb.from('google_verbindung').update(daten).eq('owner_id',owner).eq('token_verschluesselt',vorher.token_verschluesselt).eq('status',vorher.status):
    sb.from('google_verbindung').insert({...daten,owner_id:owner});
  const r=await q.select('owner_id');
  if(r.error||r.data?.length!==1)throw new Error('Verbindung wurde inzwischen geändert.');
}
