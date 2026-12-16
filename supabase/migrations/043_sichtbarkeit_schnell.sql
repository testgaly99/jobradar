-- Migration 043: Sichtbarkeitsregel für Angemeldete einmal je Abfrage statt je Zeile (Ladezeit, 15.12.2026).
-- Bisher rief die RLS-Policy auf jobs/companies public.firma_sichtbar() für jede Zeile auf (30.000 Aufrufe je Listenseite,
-- lokal gemessen 0,8 s statt 0,04 s). Gleiche Regel, andere Form: die Menge sichtbarer Firmen wird einmal berechnet
-- (uncorrelated Subquery → hashed SubPlan). firma_sichtbar() bleibt für die übrigen Policies (017, 036) unverändert.
-- Im Supabase SQL Editor ausführen; mehrfach ausführbar.
begin;

create or replace function public.sichtbare_firmen() returns setof text
language sql stable security definer set search_path = '' as $$
  select c.name from public.companies c where c.fuer_alle
  union
  select f.unternehmen from public.firmen_sichtbar f where f.owner_id = auth.uid()
$$;
revoke all on function public.sichtbare_firmen() from public, anon, authenticated;
grant execute on function public.sichtbare_firmen() to authenticated, service_role;

drop policy if exists companies_select on public.companies;
create policy companies_select on public.companies for select to authenticated
  using (name in (select public.sichtbare_firmen()));

drop policy if exists jobs_select on public.jobs;
create policy jobs_select on public.jobs for select to authenticated using (
  (sichtbar = true or exists(select 1 from public.applications a
                            where a.job_id = jobs.id and a.owner_id = (select auth.uid())))
  and unternehmen in (select public.sichtbare_firmen())
);

-- Listenseite 1 (neueste zuerst) ohne Sortierlauf über alle offenen Stellen: lokal 40 ms → 2 ms. Greift nur für Angemeldete
-- (nur ihr Pfad filtert dublette_von is null, web/lib/stellen.ts) und nur beim Sortieren, nicht bei count: "exact".
create index if not exists jobs_offen_neueste_idx on public.jobs (erstmals_gesehen desc, id)
  where status = 'offen' and sichtbar and dublette_von is null;

commit;
