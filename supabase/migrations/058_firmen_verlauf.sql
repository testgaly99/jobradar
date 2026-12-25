-- Migration 058: firmen_verlauf(p_firma) (23.12.2026). Im Supabase SQL Editor ausführen (mehrfach ausführbar). Erst einspielen, dann die Website.
-- Die Stellen-Detailseite brauchte für die Einstellungs-Kurve einer Firma bisher den kompletten Bericht von 120 Läufen (jeder mit allen Firmen).
-- Diese Funktion liefert nur den Eintrag der einen Firma je Lauf (neueste zuerst, höchstens 120). Läuft mit den Rechten des Aufrufers (RLS gilt, nur Angemeldete).
create or replace function public.firmen_verlauf(p_firma text) returns table(datum date, eintrag jsonb)
language sql stable security invoker set search_path = '' as $$
  select l.datum, e
  from (select datum, bericht from public.laeufe order by datum desc limit 120) l,
       lateral jsonb_array_elements(case when jsonb_typeof(l.bericht->'firmen') = 'array' then l.bericht->'firmen' else '[]'::jsonb end) e
  where e->>'name' = p_firma
  order by l.datum desc;
$$;

revoke all on function public.firmen_verlauf(text) from public, anon;
grant execute on function public.firmen_verlauf(text) to authenticated;
