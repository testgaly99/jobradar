-- Nachhärtung bestehender Tabellen. Nur lokal vorbereitet, NICHT live ausführen.
-- Keine Daten löschen; übergroße Alt-Ergebnisse bleiben lesbar (NOT VALID).
begin;
revoke truncate, references, trigger on all tables in schema public from public, anon, authenticated;

create or replace function public.cv_begruendungen_begrenzt(daten jsonb) returns boolean
language sql immutable security invoker as $$
  select not exists (
    select 1 from jsonb_array_elements(case when jsonb_typeof(daten)='array' then daten else '[]'::jsonb end) a
    cross join lateral jsonb_each(case when jsonb_typeof(a->'je_cv')='object' then a->'je_cv' else '{}'::jsonb end) c
    where length(c.value->>'begruendung') > 500
  )
$$;
revoke all on function public.cv_begruendungen_begrenzt(jsonb) from public, anon, authenticated;
grant execute on function public.cv_begruendungen_begrenzt(jsonb) to authenticated, service_role;
alter table public.cv_ergebnisse drop constraint if exists cv_ergebnisse_groesse_check;
alter table public.cv_ergebnisse add constraint cv_ergebnisse_groesse_check check (
  octet_length(anforderungen::text) <= 1048576 and public.cv_begruendungen_begrenzt(anforderungen)
) not valid;
commit;
