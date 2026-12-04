-- Pendelzeit-Grundlagen. Nur als Datei vorbereitet; setzt 015/016 voraus, wiederholbar.
begin;

create table if not exists public.firmen_standorte (
  id bigint generated always as identity primary key,
  firma text not null references public.companies(name) on update cascade on delete cascade,
  stadt text not null check (length(btrim(stadt)) > 0),
  adresse text not null check (length(btrim(adresse)) > 0),
  lat double precision not null check (lat between -90 and 90),
  lon double precision not null check (lon between -180 and 180),
  quelle text not null check (quelle in ('anzeige','osm','impressum','wikidata','hand')),
  quelle_url text check (quelle_url ~ '^https://[^[:space:]<>"\\]+$'),
  gefunden_am date not null default current_date,
  unique (firma, stadt, adresse)
);
alter table public.firmen_standorte enable row level security;
revoke all on public.firmen_standorte from public, anon, authenticated;
grant select, insert, update, delete on public.firmen_standorte to authenticated;
grant select, insert, update, delete on public.firmen_standorte to service_role;
revoke all on sequence public.firmen_standorte_id_seq from public, anon, authenticated;
grant usage, select on sequence public.firmen_standorte_id_seq to authenticated, service_role;
drop policy if exists firmen_standorte_lesen on public.firmen_standorte;
create policy firmen_standorte_lesen on public.firmen_standorte for select to authenticated
  using (public.firma_sichtbar(firma));
drop policy if exists firmen_standorte_admin on public.firmen_standorte;
create policy firmen_standorte_admin on public.firmen_standorte for all to authenticated
  using (public.ist_admin() and public.firma_sichtbar(firma))
  with check (public.ist_admin() and public.firma_sichtbar(firma));

create table if not exists public.firmen_standort_suche (
  firma text not null references public.companies(name) on update cascade on delete cascade,
  stadt text not null check (length(btrim(stadt)) > 0),
  versucht_am date not null default current_date,
  ergebnis text not null check (ergebnis in ('gefunden','nicht_gefunden')),
  primary key (firma, stadt)
);
alter table public.firmen_standort_suche enable row level security;
revoke all on public.firmen_standort_suche from public, anon, authenticated;
grant select, insert, update, delete on public.firmen_standort_suche to authenticated;
grant select, insert, update, delete on public.firmen_standort_suche to service_role;
drop policy if exists firmen_standort_suche_lesen on public.firmen_standort_suche;
create policy firmen_standort_suche_lesen on public.firmen_standort_suche for select to authenticated
  using (public.firma_sichtbar(firma));
drop policy if exists firmen_standort_suche_admin on public.firmen_standort_suche;
create policy firmen_standort_suche_admin on public.firmen_standort_suche for all to authenticated
  using (public.ist_admin() and public.firma_sichtbar(firma))
  with check (public.ist_admin() and public.firma_sichtbar(firma));

create table if not exists public.pendel_haltestellen (
  id text primary key check (length(btrim(id)) > 0),
  name text not null check (length(btrim(name)) > 0),
  ort text,
  lat double precision not null check (lat between -90 and 90),
  lon double precision not null check (lon between -180 and 180)
);
alter table public.pendel_haltestellen enable row level security;
revoke all on public.pendel_haltestellen from public, anon, authenticated;
grant select on public.pendel_haltestellen to authenticated;
grant select, insert, update, delete on public.pendel_haltestellen to service_role;
drop policy if exists pendel_haltestellen_lesen on public.pendel_haltestellen;
create policy pendel_haltestellen_lesen on public.pendel_haltestellen for select to authenticated using (true);

create table if not exists public.pendel_start (
  owner_id uuid primary key default auth.uid() references auth.users on delete cascade,
  -- Name/Koordinaten bleiben erhalten, falls ein Fahrplan die Haltestellenkennung ersetzt.
  haltestelle_id text not null check (length(btrim(haltestelle_id)) > 0),
  haltestelle_name text not null check (length(btrim(haltestelle_name)) > 0),
  lat double precision not null check (lat between -90 and 90),
  lon double precision not null check (lon between -180 and 180),
  fussweg_min integer not null default 0 check (fussweg_min between 0 and 60)
);
alter table public.pendel_start enable row level security;
revoke all on public.pendel_start from public, anon, authenticated;
grant select, insert, update, delete on public.pendel_start to authenticated;
grant select, insert, update, delete on public.pendel_start to service_role;
drop policy if exists pendel_start_eigene on public.pendel_start;
create policy pendel_start_eigene on public.pendel_start for all to authenticated
  using (owner_id = auth.uid()) with check (owner_id = auth.uid());

create table if not exists public.pendelzeiten (
  owner_id uuid not null default auth.uid() references auth.users on delete cascade,
  job_id text not null references public.jobs(id) on update cascade on delete cascade,
  minuten integer check (minuten between 0 and 180),
  umstiege integer check (umstiege >= 0),
  standort_id bigint references public.firmen_standorte(id) on delete set null,
  ungefaehr boolean not null default false,
  berechnet_am date not null default current_date,
  primary key (owner_id, job_id)
);
alter table public.pendelzeiten enable row level security;
revoke all on public.pendelzeiten from public, anon, authenticated;
-- Berechnete Werte stammen nur aus dem Nachtlauf, niemals aus einem Browserfeld.
grant select on public.pendelzeiten to authenticated;
grant select, insert, update, delete on public.pendelzeiten to service_role;
drop policy if exists pendelzeiten_eigene_lesen on public.pendelzeiten;
create policy pendelzeiten_eigene_lesen on public.pendelzeiten for select to authenticated
  using (owner_id = auth.uid());

commit;
