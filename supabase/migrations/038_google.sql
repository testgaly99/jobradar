-- Phase 3, Task 1: nur lokal vorbereitet, NICHT live einspielen. Setzt 015/023/030 voraus.
-- Token und abgeleitete Maildaten schreibt ausschließlich der Server; Browser sehen nur eigene Ausgaben.
begin;

create or replace function public.google_domains_gueltig(daten text[]) returns boolean
language sql immutable strict security invoker set search_path = '' as $$
  select cardinality(daten) <= 50
    and (cardinality(daten) = 0 or array_ndims(daten) = 1)
    and not exists(select 1 from unnest(daten) d where d is null or length(d) > 253
      or d !~ '^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?(\.[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?)+$'
      or d in ('gmail.com','googlemail.com','gmx.de','gmx.net','web.de','outlook.com','hotmail.com',
               'live.com','yahoo.com','yahoo.de','icloud.com','me.com','aol.com'))
$$;
revoke all on function public.google_domains_gueltig(text[]) from public, anon, authenticated;
grant execute on function public.google_domains_gueltig(text[]) to authenticated, service_role;
alter table public.applications add column if not exists firma_domains text[] not null default '{}',
  add column if not exists offline_gemeldet date;
alter table public.applications drop constraint if exists applications_firma_domains_check;
alter table public.applications add constraint applications_firma_domains_check check (public.google_domains_gueltig(firma_domains));
alter table public.interviews add column if not exists kalender_event_id text,
  add column if not exists quelle text not null default 'hand';
alter table public.interviews drop constraint if exists interviews_quelle_check;
alter table public.interviews add constraint interviews_quelle_check check (quelle in ('hand','mail','kalender'));

-- Zusammengesetzte Verweise schützen Besitzergrenzen auch bei service_role (RLS wird dort umgangen).
create unique index if not exists applications_owner_id_id_key on public.applications(owner_id, id);
create unique index if not exists interviews_owner_id_id_key on public.interviews(owner_id, id);

create table if not exists public.google_verbindung (
  owner_id uuid primary key references auth.users on delete cascade,
  google_email text not null check (length(google_email) between 3 and 254 and google_email !~ '[[:cntrl:]]'),
  token_verschluesselt text not null check (length(token_verschluesselt) <= 32768
    and token_verschluesselt ~ '^v1\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]{16}\.[A-Za-z0-9_-]+$'
    and length(split_part(token_verschluesselt,'.',2)) between 512 and 1024
    and length(split_part(token_verschluesselt,'.',4)) between 23 and 22000),
  scopes text[] not null default '{}',
  kalender_id text check (length(kalender_id) between 1 and 1024),
  status text not null default 'ok' check (status in ('ok','unterbrochen','trennen')),
  gemeldet boolean not null default false,
  verbunden_am timestamptz not null default now(),
  letzter_lauf timestamptz,
  check (cardinality(scopes) <= 5 and (cardinality(scopes) = 0 or array_ndims(scopes) = 1)
    and scopes <@ array['openid','email',
    'https://www.googleapis.com/auth/gmail.readonly',
    'https://www.googleapis.com/auth/calendar.events.owned.readonly',
    'https://www.googleapis.com/auth/calendar.app.created']::text[])
);
create table if not exists public.bewerbung_mails (
  id uuid primary key default gen_random_uuid(),
  owner_id uuid not null default auth.uid() references auth.users on delete cascade,
  application_id uuid,
  gmail_id text not null check (gmail_id ~ '^[A-Za-z0-9_-]{1,128}$'),
  thread_id text check (thread_id ~ '^[A-Za-z0-9_-]{1,128}$'),
  von text check (length(von) <= 1024),
  betreff text check (length(betreff) <= 1000),
  datum timestamptz,
  text text check (octet_length(text) <= 200000),
  art text check (art in ('eingang','einladung','absage','angebot','rueckfrage','sonstiges')),
  ausgewertet boolean not null default false,
  kandidaten uuid[] not null default '{}'
    check (cardinality(kandidaten) between 1 and 500 and array_ndims(kandidaten) = 1),
  unique (owner_id, gmail_id),
  unique (owner_id, application_id, id),
  foreign key (owner_id, application_id) references public.applications(owner_id, id) on delete cascade,
  check (application_id is null or application_id = any(kandidaten))
);
create index if not exists bewerbung_mails_owner_datum_idx on public.bewerbung_mails(owner_id, datum desc, id);
create index if not exists bewerbung_mails_application_idx on public.bewerbung_mails(application_id);
create table if not exists public.automatik_aenderungen (
  id bigint generated always as identity primary key,
  owner_id uuid not null default auth.uid() references auth.users on delete cascade,
  application_id uuid not null,
  quelle text not null check (quelle in ('mail','kalender')),
  mail_id uuid,
  feld text not null check (feld in ('status','interview','naechster_schritt')),
  vorher jsonb check (octet_length(vorher::text) <= 65536),
  nachher jsonb not null check (octet_length(nachher::text) <= 65536),
  erstellt timestamptz not null default now(),
  rueckgaengig_am timestamptz,
  foreign key (owner_id, application_id) references public.applications(owner_id, id) on delete cascade,
  -- Beim Löschen gespeicherter Mails bleibt der Änderungsverlauf samt Besitzer erhalten (PostgreSQL 15+).
  foreign key (owner_id, application_id, mail_id)
    references public.bewerbung_mails(owner_id, application_id, id) on delete set null (mail_id)
);
create index if not exists automatik_aenderungen_owner_app_idx on public.automatik_aenderungen(owner_id, application_id, erstellt desc);
create index if not exists automatik_aenderungen_mail_idx on public.automatik_aenderungen(mail_id);
create table if not exists public.briefings (
  interview_id uuid primary key,
  owner_id uuid not null default auth.uid() references auth.users on delete cascade,
  fragen jsonb not null check (jsonb_typeof(fragen) = 'object' and octet_length(fragen::text) <= 20000),
  erstellt timestamptz not null default now(),
  foreign key (owner_id, interview_id) references public.interviews(owner_id, id) on delete cascade
);
create index if not exists briefings_owner_idx on public.briefings(owner_id);
create table if not exists public.briefing_gesendet (
  interview_id uuid not null references public.interviews(id) on delete cascade,
  art text not null check (art in ('vortag','kurz')),
  primary key (interview_id, art)
);
create table if not exists public.hand_quelle_gemeldet (
  liste_id text primary key check (length(btrim(liste_id)) between 1 and 120),
  gemeldet_am date not null
);

-- Ein UUID-Array kann keinen Fremdschlüssel tragen: jede Kandidaten-ID muss derselben Person gehören.
create or replace function public.google_mail_kandidaten_pruefen() returns trigger
language plpgsql security invoker set search_path = '' as $$
declare anzahl integer;
begin
  -- Eine gleichzeitige Bewerbungslöschung darf die gerade geprüften Kandidaten nicht verwaisen lassen.
  perform 1 from public.applications a where a.owner_id = new.owner_id and a.id = any(new.kandidaten)
    order by a.id for key share;
  get diagnostics anzahl = row_count;
  if cardinality(new.kandidaten) <> anzahl then
    raise exception using errcode='23503',message='Ungültige Mail-Kandidaten.';
  end if;
  return new;
end $$;
revoke all on function public.google_mail_kandidaten_pruefen() from public, anon, authenticated;
drop trigger if exists google_mail_kandidaten_pruefen on public.bewerbung_mails;
create trigger google_mail_kandidaten_pruefen before insert or update of owner_id, kandidaten on public.bewerbung_mails
  for each row execute function public.google_mail_kandidaten_pruefen();

-- Auch ein normaler Besitzer darf eine Bewerbung löschen, ohne Schreibrechte auf Server-Mails zu erhalten.
create or replace function public.google_mail_kandidaten_aufraeumen() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  -- Bei Kontolöschung übernehmen die owner_id-Fremdschlüssel sämtliche Ableitungen.
  if not exists(select 1 from auth.users u where u.id = old.owner_id) then return null; end if;
  -- Ein DELETE kann mehrere Kandidaten zugleich entfernen, bevor der erste Row-Trigger läuft.
  delete from public.bewerbung_mails m where m.owner_id = old.owner_id and m.application_id is null
    and old.id = any(m.kandidaten) and not exists(select 1 from public.applications a
      where a.owner_id = m.owner_id and a.id = any(m.kandidaten));
  update public.bewerbung_mails m set kandidaten = array(
    select a.id from unnest(m.kandidaten) with ordinality k(id, ord)
    join public.applications a on a.id = k.id and a.owner_id = m.owner_id order by k.ord
  ) where m.owner_id = old.owner_id and old.id = any(m.kandidaten)
    and (m.application_id is null or exists(select 1 from public.applications a
      where a.owner_id = m.owner_id and a.id = m.application_id));
  return null;
end $$;
revoke all on function public.google_mail_kandidaten_aufraeumen() from public, anon, authenticated;
drop trigger if exists google_mail_kandidaten_aufraeumen on public.applications;
create trigger google_mail_kandidaten_aufraeumen after delete on public.applications
  for each row execute function public.google_mail_kandidaten_aufraeumen();

-- IDs und Besitzer privater Bewerbungen werden fachlich nie geändert; ein bedingter Array-Test wäre
-- bei REPEATABLE READ gegenüber gleichzeitigen Mail-Inserts nicht zuverlässig.
create or replace function public.google_bewerbungsidentitaet_schuetzen() returns trigger
language plpgsql security invoker set search_path = '' as $$
begin
  raise exception using errcode='23503',message='Bewerbungs-ID und Besitzer bleiben unverändert.';
end $$;
revoke all on function public.google_bewerbungsidentitaet_schuetzen() from public, anon, authenticated;
drop trigger if exists google_bewerbungsidentitaet_schuetzen on public.applications;
create trigger google_bewerbungsidentitaet_schuetzen before update of id, owner_id on public.applications
  for each row when (old.id is distinct from new.id or old.owner_id is distinct from new.owner_id)
  execute function public.google_bewerbungsidentitaet_schuetzen();

alter table public.google_verbindung enable row level security;
alter table public.bewerbung_mails enable row level security;
alter table public.automatik_aenderungen enable row level security;
alter table public.briefings enable row level security;
alter table public.briefing_gesendet enable row level security;
alter table public.hand_quelle_gemeldet enable row level security;
revoke all on public.google_verbindung, public.bewerbung_mails, public.automatik_aenderungen,
  public.briefings, public.briefing_gesendet, public.hand_quelle_gemeldet from public, anon, authenticated;
grant select, insert, update, delete on public.google_verbindung, public.bewerbung_mails, public.automatik_aenderungen,
  public.briefings, public.briefing_gesendet, public.hand_quelle_gemeldet to service_role;
grant select on public.bewerbung_mails, public.automatik_aenderungen, public.briefings, public.briefing_gesendet
  to authenticated;
revoke all on sequence public.automatik_aenderungen_id_seq from public, anon, authenticated;
grant usage, select on sequence public.automatik_aenderungen_id_seq to service_role;
drop policy if exists bewerbung_mails_eigene_lesen on public.bewerbung_mails;
create policy bewerbung_mails_eigene_lesen on public.bewerbung_mails for select to authenticated using (owner_id = auth.uid());
drop policy if exists automatik_aenderungen_eigene_lesen on public.automatik_aenderungen;
create policy automatik_aenderungen_eigene_lesen on public.automatik_aenderungen for select to authenticated using (owner_id = auth.uid());
drop policy if exists briefings_eigene_lesen on public.briefings;
create policy briefings_eigene_lesen on public.briefings for select to authenticated using (owner_id = auth.uid());
drop policy if exists briefing_gesendet_eigene_lesen on public.briefing_gesendet;
create policy briefing_gesendet_eigene_lesen on public.briefing_gesendet for select to authenticated
  using (exists(select 1 from public.interviews i where i.id = interview_id and i.owner_id = auth.uid()));

create or replace function public.google_status()
returns table(google_email text, status text, letzter_lauf timestamptz)
language sql stable security definer set search_path = '' as $$
  select g.google_email, g.status, g.letzter_lauf from public.google_verbindung g
    where g.owner_id = auth.uid() and public.ist_admin()
$$;
revoke all on function public.google_status() from public, anon, authenticated;
grant execute on function public.google_status() to authenticated;
commit;
