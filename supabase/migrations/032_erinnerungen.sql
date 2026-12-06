-- Erinnerungen: Nachfassen (einstellbar) und Antwortfrist beim Angebot. Wiederholbar.
begin;
create table if not exists public.erinnerung_einstellungen (
  owner_id uuid primary key default auth.uid() references auth.users on delete cascade,
  nachfass_an boolean not null default true,
  nachfass_tage integer not null default 30 check (nachfass_tage between 7 and 90)
);
alter table public.erinnerung_einstellungen enable row level security;
revoke all on public.erinnerung_einstellungen from public, anon, authenticated;
grant select, insert, update, delete on public.erinnerung_einstellungen to authenticated, service_role;
drop policy if exists erinnerung_einstellungen_own on public.erinnerung_einstellungen;
create policy erinnerung_einstellungen_own on public.erinnerung_einstellungen for all to authenticated
  using (owner_id = (select auth.uid())) with check (owner_id = (select auth.uid()));

alter table public.applications
  add column if not exists nachfass_erledigt_am date,
  add column if not exists angebot_antwort_bis date;
commit;
