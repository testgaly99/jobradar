import type { SupabaseClient } from '@supabase/supabase-js';
import { escapeIlike, ID_FORM } from './filter.ts';
import type { Pendelzeit } from './pendeln.ts';

export type PendelStart = { haltestelle_id: string; haltestelle_name: string; fussweg_min: number };
export type PendelStand = { verfuegbar: boolean; start: PendelStart | null; fehler: boolean };
export const OHNE_PENDEL = 'Pendeln geht erst nach Migration 036.';
export const pendelFehlt = (code?: string | null) => !!code && ['42P01', '42703', 'PGRST202', 'PGRST204', 'PGRST205'].includes(code);

export async function ladePendelStand(sb: SupabaseClient): Promise<PendelStand> {
  const { data, error } = await sb.from('pendel_start').select('haltestelle_id,haltestelle_name,fussweg_min').maybeSingle();
  if (error) return { verfuegbar: !pendelFehlt(error.code), start: null, fehler: !pendelFehlt(error.code) };
  const start = data && typeof data.haltestelle_id === 'string' ? data as PendelStart : null;
  return { verfuegbar: true, start, fehler: false };
}

export async function ladePendelzeiten(sb: SupabaseClient, ids: string[]): Promise<Map<string, Pendelzeit>> {
  const zeiten = new Map<string, Pendelzeit>();
  for (let i = 0; i < ids.length; i += 40) {
    const { data, error } = await sb.from('pendelzeiten').select('job_id,minuten,umstiege,ungefaehr,stadt').in('job_id', ids.slice(i, i + 40));
    if (error) return new Map();
    for (const z of data ?? []) zeiten.set(z.job_id, z as Pendelzeit);
  }
  return zeiten;
}

export async function haltestellenAntwort(request: Request, verbinde: () => Promise<SupabaseClient>): Promise<Response> {
  const antwort = (daten: unknown, status = 200) => Response.json(daten, { status, headers: { 'Cache-Control': 'private, no-store' } });
  const sb = await verbinde();
  const { data } = await sb.auth.getUser();
  if (!data.user) return antwort({ fehler: 'Bitte anmelden.' }, 401);
  const q = new URL(request.url).searchParams.get('q')?.trim() ?? '';
  if (q.length < 2 || q.length > 80 || /[\u0000-\u001f\u007f]/.test(q)) return antwort({ fehler: 'Bitte 2 bis 80 Zeichen eingeben.' }, 400);
  const muster = escapeIlike(q);
  const r = await sb.from('pendel_haltestellen').select('id,name,ort').or(`name.ilike.${muster},ort.ilike.${muster}`).order('name').order('id').limit(20);
  if (r.error) return antwort({ fehler: pendelFehlt(r.error.code) ? OHNE_PENDEL : 'Haltestellen konnten nicht geladen werden.' }, 503);
  return antwort(r.data ?? []);
}

export async function pendelStartSpeichernMit(sb: SupabaseClient, id: unknown, fussweg: unknown): Promise<string | null> {
  if (id !== null && (typeof id !== 'string' || !id.trim() || id.length > 200 || /[\u0000-\u001f\u007f]/.test(id))) return 'Bitte eine Haltestelle auswählen.';
  if (typeof fussweg !== 'string' || !/^\d{1,2}$/.test(fussweg) || Number(fussweg) > 60) return 'Der Fußweg muss zwischen 0 und 60 Minuten liegen.';
  const { error } = await sb.rpc('pendel_start_setzen', { p_haltestelle_id: id, p_fussweg_min: Number(fussweg) });
  return error ? pendelFehlt(error.code) ? OHNE_PENDEL : 'Pendeln konnte nicht gespeichert werden. Bitte Haltestelle erneut auswählen.' : null;
}

export async function pendelStandortSpeichernMit(sb: SupabaseClient, job: unknown, stadt: unknown, adresse: unknown): Promise<string | null> {
  if (typeof job !== 'string' || !ID_FORM.test(job) || typeof stadt !== 'string' || !stadt.trim() || stadt.length > 120 ||
      typeof adresse !== 'string' || !adresse.trim() || adresse.length > 300 || /[\u0000-\u001f\u007f]/.test(stadt + adresse)) return 'Bitte Stadt und Büroadresse prüfen.';
  const { error } = await sb.rpc('pendel_standort_setzen', { p_job_id: job, p_stadt: stadt.trim(), p_adresse: adresse.trim() });
  return error ? pendelFehlt(error.code) ? OHNE_PENDEL : 'Die Büroadresse konnte nicht gespeichert werden.' : null;
}
