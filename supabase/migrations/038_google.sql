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
  add column if not exists quelle_event_id text check (quelle_event_id ~ '^[A-Za-z0-9_-]{1,128}$'),
  add column if not exists ende timestamptz,
  add column if not exists quelle text not null default 'hand';
alter table public.interviews drop constraint if exists interviews_quelle_check;
alter table public.interviews add constraint interviews_quelle_check check (quelle in ('hand','mail','kalender'));

-- Zusammengesetzte Verweise schützen Besitzergrenzen auch bei service_role (RLS wird dort umgangen).
create unique index if not exists applications_owner_id_id_key on public.applications(owner_id, id);
create unique index if not exists interviews_owner_id_id_key on public.interviews(owner_id, id);

create table if not exists public.google_verbindung (
  owner_id uuid primary key references auth.users on delete cascade,
  google_email text not null check (length(google_email) between 3 and 254 and google_email !~ '[[:cntrl:]]'),
  google_sub text not null default '' check (google_sub ~ '^[A-Za-z0-9_-]{0,255}$'),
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
  google_sub text not null default '' check (google_sub ~ '^[A-Za-z0-9_-]{0,255}$'),
  gmail_id text not null check (gmail_id ~ '^[A-Za-z0-9_-]{1,128}$'),
  thread_id text check (thread_id ~ '^[A-Za-z0-9_-]{1,128}$'),
  von text check (length(von) <= 1024),
  betreff text check (length(betreff) <= 1000),
  datum timestamptz,
  text text check (octet_length(text) <= 200000),
  art text check (art in ('eingang','einladung','absage','angebot','rueckfrage','sonstiges')),
  ausgewertet boolean not null default false,
  benachrichtigt boolean not null default false,
  kandidaten uuid[] not null default '{}'
    check (cardinality(kandidaten) between 1 and 500 and array_ndims(kandidaten) = 1),
  unique (owner_id, google_sub, gmail_id),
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
  owner_id uuid not null references auth.users on delete cascade,
  liste_id text not null check (length(btrim(liste_id)) between 1 and 120),
  gemeldet_am date not null,
  primary key (owner_id, liste_id)
);
-- Gelöschte Mails werden bei der nächsten überlappenden Suche nicht wieder eingelesen.
create table if not exists public.google_mail_geloescht (
  owner_id uuid not null references auth.users on delete cascade,
  google_sub text not null default '' check (google_sub ~ '^[A-Za-z0-9_-]{0,255}$'),
  gmail_id text not null check (gmail_id ~ '^[A-Za-z0-9_-]{1,128}$'),
  primary key (owner_id, google_sub, gmail_id)
);
alter table public.google_verbindung add column if not exists google_sub text not null default '';
alter table public.bewerbung_mails add column if not exists google_sub text not null default '';
-- Erfolglose Auswertungen; ab 3 geht die Mail nicht mehr automatisch an Claude (Zuordnen von Hand setzt zurück).
alter table public.bewerbung_mails add column if not exists versuche smallint not null default 0;
alter table public.google_mail_geloescht add column if not exists google_sub text not null default '';
alter table public.bewerbung_mails drop constraint if exists bewerbung_mails_owner_id_gmail_id_key;
create unique index if not exists bewerbung_mails_postfach_key on public.bewerbung_mails(owner_id,google_sub,gmail_id);
alter table public.google_mail_geloescht drop constraint if exists google_mail_geloescht_pkey;
alter table public.google_mail_geloescht add primary key(owner_id,google_sub,gmail_id);
alter table public.google_mail_geloescht enable row level security;
revoke all on public.google_mail_geloescht from public, anon, authenticated;
grant select, insert, delete on public.google_mail_geloescht to service_role;

create or replace function public.google_mail_nicht_neu_laden() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended(new.owner_id::text,0));
  if exists(select 1 from public.google_mail_geloescht g where g.owner_id=new.owner_id and g.google_sub=new.google_sub and g.gmail_id=new.gmail_id) then return null; end if;
  return new;
end $$;
revoke all on function public.google_mail_nicht_neu_laden() from public, anon, authenticated;
drop trigger if exists google_mail_nicht_neu_laden on public.bewerbung_mails;
create trigger google_mail_nicht_neu_laden before insert on public.bewerbung_mails
  for each row execute function public.google_mail_nicht_neu_laden();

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

-- Ein gemeinsamer Snapshot schützt auch eigene Interviewnotizen beim Rückgängigmachen.
create or replace function public.google_interview_snapshot(i public.interviews) returns jsonb
language sql stable security invoker set search_path = '' as $$
  select jsonb_build_object('id',i.id,'datum',i.datum,'ende',i.ende,'format',i.format,'teilnehmer',i.teilnehmer,
    'fragen_gestellt',i.fragen_gestellt,'eigene_fragen',i.eigene_fragen,'eindruck',i.eindruck,
    'aufgabe',i.aufgabe,'aufgabe_frist',i.aufgabe_frist,'quelle',i.quelle,'quelle_event_id',i.quelle_event_id)
$$;
revoke all on function public.google_interview_snapshot(public.interviews) from public, anon, authenticated;
grant execute on function public.google_interview_snapshot(public.interviews) to service_role;

-- Service erhält kein frei ausführbares SQL: drei fachliche Änderungen mit Vergleich des Vorzustands.
drop function if exists public.google_automatik_anwenden(uuid,uuid,uuid,jsonb,text);
create or replace function public.google_automatik_anwenden(p_owner uuid,p_application uuid,p_mail uuid,
  p_aenderungen jsonb,p_art text default null,p_token text default null) returns jsonb
language plpgsql security invoker set search_path = '' as $$
declare
  a public.applications; m public.bewerbung_mails; i public.interviews;
  c jsonb; n jsonb; aktuell jsonb; vor jsonb; ausgabe jsonb:='[]'; ident uuid;
  felder text[]:='{}'; quelle text:=case when p_mail is null then 'kalender' else 'mail' end;
begin
  if p_token is not null then
    perform 1 from public.google_verbindung where owner_id=p_owner and token_verschluesselt=p_token and status='ok' for share;
    if not found then raise exception using errcode='23514',message='Verbindung inzwischen geändert.'; end if;
  end if;
  if jsonb_typeof(p_aenderungen) is distinct from 'array' or jsonb_array_length(p_aenderungen)>3
    or not exists(select 1 from public.admins where user_id=p_owner) then
    raise exception using errcode='23514',message='Ungültige Automatik.';
  end if;
  select * into a from public.applications where owner_id=p_owner and id=p_application for update;
  if not found then raise exception using errcode='23514',message='Ungültige Automatik.'; end if;
  if p_mail is not null then
    select * into m from public.bewerbung_mails where owner_id=p_owner and id=p_mail for update;
    if not found or not (p_application=any(m.kandidaten)) or (m.application_id is not null and m.application_id<>p_application)
      or p_art is null or p_art not in ('eingang','einladung','absage','angebot','rueckfrage','sonstiges') then
      raise exception using errcode='23514',message='Ungültige Mailzuordnung.';
    end if;
    if p_token is not null and m.google_sub is distinct from (select google_sub from public.google_verbindung where owner_id=p_owner) then
      raise exception using errcode='23514',message='Fremdes Postfach.';
    end if;
    if m.ausgewertet then return jsonb_build_object('neu',false,'aenderungen','[]'::jsonb); end if;
  end if;
  if a.status::text not in ('gemerkt','beworben','eingang_bestaetigt','im_gespraech','angebot')
    or (a.status::text='gemerkt' and (p_mail is null or a.helfer_geoeffnet_am is null
      or a.helfer_geoeffnet_am<now()-interval '14 days' or a.helfer_geoeffnet_am>now() or m.datum<a.helfer_geoeffnet_am)) then
    if p_mail is not null then update public.bewerbung_mails set ausgewertet=true where id=p_mail and owner_id=p_owner; end if;
    return jsonb_build_object('neu',false,'aenderungen','[]'::jsonb);
  end if;
  -- Vor Anlage des Verlaufs muss die Mail zugeordnet sein (zusammengesetzter Besitzer-FK).
  if p_mail is not null then
    update public.bewerbung_mails set application_id=p_application,art=p_art where owner_id=p_owner and id=p_mail;
  end if;
  for c in select value from jsonb_array_elements(p_aenderungen) loop
    if jsonb_typeof(c) is distinct from 'object' or c - array['feld','vorher','nachher'] <> '{}'
      or not(c ?& array['feld','vorher','nachher']) or c->>'feld' not in ('status','interview','naechster_schritt')
      or (c->>'feld')=any(felder) or (p_mail is null and c->>'feld'<>'interview') then
      raise exception using errcode='23514',message='Ungültige Änderung.';
    end if;
    felder:=array_append(felder,c->>'feld'); n:=c->'nachher'; vor:=c->'vorher';
    if jsonb_typeof(n) is distinct from 'object' or octet_length(n::text)>65536 then
      raise exception using errcode='23514',message='Ungültige Änderung.';
    end if;
    if c->>'feld'='status' then
      aktuell:=jsonb_build_object('status',a.status,'ergebnis',a.ergebnis,'beworben_am',a.beworben_am,'abgeschickt_quelle',a.abgeschickt_quelle);
      if aktuell is distinct from vor then continue; end if;
      if n - array['status','ergebnis','beworben_am','abgeschickt_quelle'] <> '{}'
        or not(n ?& array['status','ergebnis','beworben_am','abgeschickt_quelle'])
        or not((n->>'status'='abgeschlossen' and n->>'ergebnis'='absage' and p_art='absage')
          or ((case n->>'status' when 'beworben' then 1 when 'im_gespraech' then 2 when 'angebot' then 3 else -1 end)
              >(case a.status::text when 'gemerkt' then 0 when 'beworben' then 1 when 'eingang_bestaetigt' then 1 when 'im_gespraech' then 2 when 'angebot' then 3 else 99 end)
            and n->>'status'=case p_art when 'eingang' then 'beworben' when 'einladung' then 'im_gespraech' when 'angebot' then 'angebot' end
            and n->'ergebnis'=aktuell->'ergebnis'))
        or (a.status::text<>'gemerkt' and (n->'beworben_am'<>aktuell->'beworben_am' or n->'abgeschickt_quelle'<>aktuell->'abgeschickt_quelle')) then
        raise exception using errcode='23514',message='Ungültiger Statuswechsel.';
      end if;
      update public.applications set status=(n->>'status')::public.application_status,ergebnis=n->>'ergebnis',
        beworben_am=(n->>'beworben_am')::date,abgeschickt_quelle=n->>'abgeschickt_quelle'
        where id=p_application and owner_id=p_owner returning * into a;
      n:=jsonb_build_object('status',a.status,'ergebnis',a.ergebnis,'beworben_am',a.beworben_am,'abgeschickt_quelle',a.abgeschickt_quelle);
    elsif c->>'feld'='naechster_schritt' then
      aktuell:=jsonb_build_object('naechster_schritt',a.naechster_schritt,'naechster_schritt_faellig',a.naechster_schritt_faellig);
      if aktuell is distinct from vor then continue; end if;
      if n - array['naechster_schritt','naechster_schritt_faellig'] <> '{}'
        or not(n ?& array['naechster_schritt','naechster_schritt_faellig'])
        or length(btrim(coalesce(n->>'naechster_schritt','')))=0 or length(n->>'naechster_schritt')>2000 then
        raise exception using errcode='23514',message='Ungültiger nächster Schritt.';
      end if;
      if a.naechster_schritt is not null and not(coalesce((n->>'naechster_schritt_faellig')::date>a.naechster_schritt_faellig,
        a.naechster_schritt_faellig is null and n->>'naechster_schritt_faellig' is not null)) then continue; end if;
      update public.applications set naechster_schritt=n->>'naechster_schritt',naechster_schritt_faellig=(n->>'naechster_schritt_faellig')::date
        where id=p_application and owner_id=p_owner returning * into a;
      n:=jsonb_build_object('naechster_schritt',a.naechster_schritt,'naechster_schritt_faellig',a.naechster_schritt_faellig);
    else
      if vor is distinct from 'null'::jsonb or n - array['id','datum','ende','format','teilnehmer','fragen_gestellt','eigene_fragen','eindruck','aufgabe','aufgabe_frist','quelle','quelle_event_id']<>'{}'
        or n->>'quelle' is distinct from quelle or n->>'datum' is null
        or (quelle='kalender' and (n->>'quelle_event_id' is null or n->>'quelle_event_id' !~ '^[A-Za-z0-9_-]{1,128}$'))
        or (n->>'format' is not null and n->>'format' not in ('vor_ort','video','telefon'))
        or (n->>'ende' is not null and (n->>'ende')::timestamptz<=(n->>'datum')::timestamptz) then
        raise exception using errcode='23514',message='Ungültiges Interview.';
      end if;
      -- Ein Quelltermin wird nur einmal übernommen: nach „Rückgängig“ wie nach Löschen von Hand.
      if quelle='kalender' and exists(select 1 from public.automatik_aenderungen z
        where z.owner_id=p_owner and z.quelle='kalender' and z.feld='interview'
          and z.nachher->>'quelle_event_id'=n->>'quelle_event_id') then continue; end if;
      if exists(select 1 from public.interviews where owner_id=p_owner and application_id=p_application
        and datum between (n->>'datum')::timestamptz-interval '30 minutes' and (n->>'datum')::timestamptz+interval '30 minutes') then continue; end if;
      ident:=(n->>'id')::uuid;
      insert into public.interviews(id,owner_id,application_id,datum,ende,format,teilnehmer,quelle,quelle_event_id,fragen_gestellt,eigene_fragen,eindruck,aufgabe,aufgabe_frist)
        values(ident,p_owner,p_application,(n->>'datum')::timestamptz,(n->>'ende')::timestamptz,n->>'format',n->>'teilnehmer',quelle,
          n->>'quelle_event_id',n->>'fragen_gestellt',n->>'eigene_fragen',n->>'eindruck',n->>'aufgabe',(n->>'aufgabe_frist')::date) returning * into i;
      n:=public.google_interview_snapshot(i);
    end if;
    insert into public.automatik_aenderungen(owner_id,application_id,quelle,mail_id,feld,vorher,nachher)
      values(p_owner,p_application,quelle,p_mail,c->>'feld',nullif(vor,'null'),n);
    ausgabe:=ausgabe||jsonb_build_array(jsonb_build_object('feld',c->>'feld','vorher',vor,'nachher',n));
  end loop;
  if p_mail is not null then
    update public.bewerbung_mails set ausgewertet=true where id=p_mail and owner_id=p_owner;
  end if;
  if p_mail is not null or jsonb_array_length(ausgabe)>0 then
    insert into public.application_events(owner_id,application_id,notiz) values(p_owner,p_application,
      case when p_mail is null then 'Automatisch aus Kalender' else 'Automatisch aus Mail vom '||to_char(m.datum at time zone 'Europe/Berlin','DD.MM.')||'.' end);
  end if;
  return jsonb_build_object('neu',true,'aenderungen',ausgabe);
end $$;
revoke all on function public.google_automatik_anwenden(uuid,uuid,uuid,jsonb,text,text) from public, anon, authenticated;
grant execute on function public.google_automatik_anwenden(uuid,uuid,uuid,jsonb,text,text) to service_role;

create or replace function public.google_rueckgaengig(p_id bigint) returns boolean
language plpgsql security definer set search_path = '' as $$
declare c public.automatik_aenderungen; a public.applications; i public.interviews; aktuell jsonb; n jsonb;
begin
  if not public.ist_admin() then return false; end if;
  -- Dieselbe Sperr-Reihenfolge wie beim Anwenden: Bewerbung vor Mail/Verlauf/Interview.
  select * into c from public.automatik_aenderungen where id=p_id and owner_id=auth.uid();
  if not found then return false; end if;
  select * into a from public.applications where id=c.application_id and owner_id=auth.uid() for update;
  if not found then return false; end if;
  select * into c from public.automatik_aenderungen where id=p_id and owner_id=auth.uid() for update;
  if not found or c.rueckgaengig_am is not null then return false; end if;
  n:=c.vorher;
  if c.feld='status' then
    aktuell:=jsonb_build_object('status',a.status,'ergebnis',a.ergebnis,'beworben_am',a.beworben_am,'abgeschickt_quelle',a.abgeschickt_quelle);
    if aktuell is distinct from c.nachher or jsonb_typeof(n) is distinct from 'object'
      or not(n ?& array['status','ergebnis','beworben_am','abgeschickt_quelle']) then return false; end if;
    update public.applications set status=(n->>'status')::public.application_status,ergebnis=n->>'ergebnis',
      beworben_am=(n->>'beworben_am')::date,abgeschickt_quelle=n->>'abgeschickt_quelle' where id=a.id and owner_id=auth.uid();
  elsif c.feld='naechster_schritt' then
    aktuell:=jsonb_build_object('naechster_schritt',a.naechster_schritt,'naechster_schritt_faellig',a.naechster_schritt_faellig);
    if aktuell is distinct from c.nachher or jsonb_typeof(n) is distinct from 'object'
      or not(n ?& array['naechster_schritt','naechster_schritt_faellig']) then return false; end if;
    update public.applications set naechster_schritt=n->>'naechster_schritt',naechster_schritt_faellig=(n->>'naechster_schritt_faellig')::date
      where id=a.id and owner_id=auth.uid();
  elsif c.feld='interview' then
    select * into i from public.interviews where id=(c.nachher->>'id')::uuid and application_id=a.id and owner_id=auth.uid() for update;
    if not found or public.google_interview_snapshot(i) is distinct from c.nachher then return false; end if;
    delete from public.interviews where id=i.id and owner_id=auth.uid();
  else return false; end if;
  update public.automatik_aenderungen set rueckgaengig_am=now() where id=p_id and owner_id=auth.uid();
  insert into public.application_events(owner_id,application_id,notiz) values(auth.uid(),a.id,'Automatik rückgängig gemacht');
  return true;
end $$;
revoke all on function public.google_rueckgaengig(bigint) from public, anon, authenticated;
grant execute on function public.google_rueckgaengig(bigint) to authenticated;

create or replace function public.google_mail_zuordnen(p_mail uuid,p_application uuid) returns boolean
language plpgsql security definer set search_path = '' as $$
begin
  if not public.ist_admin() then return false; end if;
  perform 1 from public.applications where id=p_application and owner_id=auth.uid() for update;
  if not found then return false; end if;
  update public.bewerbung_mails set application_id=p_application,ausgewertet=false,versuche=0
    where id=p_mail and owner_id=auth.uid() and p_application=any(kandidaten) and application_id is null;
  return found;
end $$;
revoke all on function public.google_mail_zuordnen(uuid,uuid) from public, anon, authenticated;
grant execute on function public.google_mail_zuordnen(uuid,uuid) to authenticated;

create or replace function public.google_mails_loeschen() returns bigint
language plpgsql security definer set search_path = '' as $$
declare anzahl bigint;
begin
  if not public.ist_admin() then return 0; end if;
  perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended(auth.uid()::text,0));
  insert into public.google_mail_geloescht(owner_id,google_sub,gmail_id) select owner_id,google_sub,gmail_id from public.bewerbung_mails
    where owner_id=auth.uid() on conflict do nothing;
  delete from public.bewerbung_mails where owner_id=auth.uid();
  get diagnostics anzahl=row_count;
  return anzahl;
end $$;
revoke all on function public.google_mails_loeschen() from public, anon, authenticated;
grant execute on function public.google_mails_loeschen() to authenticated;

-- Schmaler Service-Pfad: alte Läufe schreiben nach Trennen/Neuverbinden keine abgeleiteten Daten.
create or replace function public.google_lauf_speichern(p_owner uuid,p_token text,p_art text,p_id uuid,p_daten jsonb) returns boolean
language plpgsql security invoker set search_path = '' as $$
declare g public.google_verbindung;
begin
  select * into g from public.google_verbindung where owner_id=p_owner and token_verschluesselt=p_token and status='ok' for share;
  if not found or not exists(select 1 from public.admins where user_id=p_owner) then return false; end if;
  if jsonb_typeof(p_daten) is distinct from 'object' then raise exception using errcode='23514',message='Ungültige Laufdaten.'; end if;
  case p_art
  when 'mail' then
    if p_daten->>'google_sub' is distinct from g.google_sub then return false; end if;
    insert into public.bewerbung_mails(owner_id,google_sub,gmail_id,thread_id,von,betreff,datum,text,kandidaten)
      values(p_owner,g.google_sub,p_daten->>'gmail_id',p_daten->>'thread_id',p_daten->>'von',p_daten->>'betreff',
        (p_daten->>'datum')::timestamptz,p_daten->>'text',array(select jsonb_array_elements_text(p_daten->'kandidaten'))::uuid[])
      on conflict(owner_id,google_sub,gmail_id) do nothing;
  when 'unassigned' then
    -- Nur im gelesenen Zuordnungsstand: eine zwischenzeitliche Handzuordnung wird erneut ausgewertet.
    update public.bewerbung_mails set art=p_daten->>'art',ausgewertet=true
      where owner_id=p_owner and google_sub=g.google_sub and id=p_id
        and application_id is not distinct from (p_daten->>'application_id')::uuid and not ausgewertet;
  when 'versuch' then
    update public.bewerbung_mails set versuche=versuche+1
      where owner_id=p_owner and google_sub=g.google_sub and id=p_id and not ausgewertet;
  when 'notified' then
    update public.bewerbung_mails set benachrichtigt=true where owner_id=p_owner and google_sub=g.google_sub and id=p_id;
  when 'domains' then
    update public.applications set firma_domains=array(select jsonb_array_elements_text(p_daten->'firma_domains')) where owner_id=p_owner and id=p_id;
  when 'briefing' then
    insert into public.briefings(owner_id,interview_id,fragen) values(p_owner,p_id,p_daten->'fragen') on conflict(interview_id) do nothing;
  when 'briefing_sent' then
    if not exists(select 1 from public.interviews where id=p_id and owner_id=p_owner) then return false; end if;
    insert into public.briefing_gesendet(interview_id,art) values(p_id,p_daten->>'art') on conflict do nothing;
  when 'calendar_id' then
    update public.interviews set kalender_event_id=p_daten->>'kalender_event_id' where owner_id=p_owner and id=p_id;
  else raise exception using errcode='23514',message='Ungültige Laufaktion.';
  end case;
  return true;
end $$;
revoke all on function public.google_lauf_speichern(uuid,text,text,uuid,jsonb) from public, anon, authenticated;
grant execute on function public.google_lauf_speichern(uuid,text,text,uuid,jsonb) to service_role;
commit;
