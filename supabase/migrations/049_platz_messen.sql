-- Migration 049 – Platz messen (Plan „Datenbank verkleinern“, Task 1)
-- Zweck: public.platz_messen() liefert die echte Größe (alle Datenbanken, wie Supabase zählt) und den freien,
--   wiederverwendbaren Platz der großen Tabellen (pgstattuple_approx, Haupttabelle + TOAST). Löscht nichts.
-- Reihenfolge: nach 048. Mehrfach ausführbar. Nur service_role (und supabase_read_only_user) darf aufrufen.
-- Schlägt eine Messung fehl (z. B. fehlende Rechte), werden frei/belegt = null; physisch bleibt (Signal für „Plan B“).
begin;

create extension if not exists pgstattuple with schema extensions;

create or replace function public.platz_messen() returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
  t text; rel regclass; toast_rel oid; f bigint; ft bigint;
  tab jsonb := '{}'::jsonb; summe bigint := 0; ok boolean := true; toast_ok boolean;
  phys bigint := (select sum(pg_database_size(datname)) from pg_database);
begin
  foreach t in array array['public.jobs','public.pendel_haltestellen','public.verworfene_stellen',
                           'public.verworfene_seiten','public.cv_ergebnisse'] loop
    rel := to_regclass(t);
    continue when rel is null;
    select reltoastrelid into toast_rel from pg_class where oid = rel;
    f := null; toast_ok := false;
    begin
      select approx_free_space + dead_tuple_len into f from extensions.pgstattuple_approx(rel);
      if toast_rel <> 0 then
        select approx_free_space + dead_tuple_len into ft from extensions.pgstattuple_approx(toast_rel);
        f := f + ft; toast_ok := true;
      end if;
      summe := summe + f;
    exception when others then
      f := null; ok := false; toast_ok := false;  -- nie an pgstattuple scheitern
    end;
    tab := tab || jsonb_build_object(t, jsonb_build_object('gesamt', pg_total_relation_size(rel), 'frei', f, 'toast', toast_ok));
  end loop;
  return jsonb_build_object('physisch', phys,
    'frei', case when ok then summe end,
    'belegt', case when ok then phys - summe end,
    'je_tabelle', tab, 'gemessen_am', now());
end $$;

revoke all on function public.platz_messen() from public, anon, authenticated;
grant execute on function public.platz_messen() to service_role;
do $$ begin
  if exists (select 1 from pg_roles where rolname = 'supabase_read_only_user') then
    grant execute on function public.platz_messen() to supabase_read_only_user;
  end if;
end $$;

commit;
