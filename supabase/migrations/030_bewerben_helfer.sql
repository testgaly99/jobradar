-- Bewerben-Helfer: Profilwerte und eigene Konto-Merker. Setzt 023 voraus.
begin;
alter table public.briefkopf
  add column if not exists gehalt_wunsch integer,
  add column if not exists kuendigung_menge integer,
  add column if not exists kuendigung_einheit text,
  add column if not exists kuendigung_termin text;
alter table public.briefkopf
  drop constraint if exists briefkopf_gehalt_wunsch_check,
  drop constraint if exists briefkopf_kuendigung_menge_check,
  drop constraint if exists briefkopf_kuendigung_einheit_check,
  drop constraint if exists briefkopf_kuendigung_termin_check;
alter table public.briefkopf
  add constraint briefkopf_gehalt_wunsch_check check (gehalt_wunsch between 1 and 10000000),
  add constraint briefkopf_kuendigung_menge_check check (kuendigung_menge between 0 and 24),
  add constraint briefkopf_kuendigung_einheit_check check (kuendigung_einheit in ('wochen','monate')),
  add constraint briefkopf_kuendigung_termin_check check (kuendigung_termin in ('beliebig','monatsende','quartalsende','sofort'));

alter table public.applications
  add column if not exists helfer_geoeffnet_am timestamptz,
  add column if not exists abgeschickt_quelle text;
alter table public.applications drop constraint if exists applications_abgeschickt_quelle_check;
alter table public.applications add constraint applications_abgeschickt_quelle_check
  check (abgeschickt_quelle in ('knopf','erkannt','nachfrage','hand','mail'));

create table if not exists public.bewerberkonten (
  owner_id uuid not null default auth.uid() references auth.users on delete cascade,
  host text not null check (length(host) between 1 and 253
    and host ~ '^[a-z0-9]([a-z0-9.-]*[a-z0-9])?$' and host not like '%..%'),
  email text check (length(email) between 3 and 254 and email ~ '^[^[:space:]@]+@[^[:space:]@]+\.[^[:space:]@]+$'),
  angelegt_am date not null default current_date,
  quelle text not null check (quelle in ('helfer','hand')),
  primary key (owner_id, host)
);
alter table public.bewerberkonten enable row level security;
revoke all on public.bewerberkonten from public, anon, authenticated;
grant select, insert, update, delete on public.bewerberkonten to authenticated, service_role;
drop policy if exists bewerberkonten_own on public.bewerberkonten;
create policy bewerberkonten_own on public.bewerberkonten for all to authenticated
  using (owner_id = (select auth.uid())) with check (owner_id = (select auth.uid()));
commit;
