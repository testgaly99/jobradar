-- Pendelzeit. Nur als Datei vorbereitet; setzt insbesondere 015/016/033 voraus, wiederholbar.
begin;

alter table public.jobs add column if not exists arbeitsorte jsonb not null default '[]';
alter table public.jobs drop constraint if exists jobs_arbeitsorte_check;
alter table public.jobs add constraint jobs_arbeitsorte_check
  check (jsonb_typeof(arbeitsorte) = 'array' and jsonb_array_length(arbeitsorte) <= 20);

create table if not exists public.firmen_standorte (
  id bigint generated always as identity primary key,
  firma text not null references public.companies(name) on update cascade on delete cascade,
  stadt text not null check (length(btrim(stadt)) > 0),
  adresse text not null check (length(btrim(adresse)) > 0),
  lat double precision check (lat between -90 and 90),
  lon double precision check (lon between -180 and 180),
  quelle text not null check (quelle in ('anzeige','osm','impressum','wikidata','hand')),
  quelle_url text check (quelle_url ~ '^https://[^[:space:]<>"\\]+$'),
  gefunden_am date not null default current_date,
  unique (firma, stadt, adresse)
);
-- Handadressen werden erst im Nachtlauf verortet; alle anderen Quellen brauchen Koordinaten.
alter table public.firmen_standorte alter column lat drop not null, alter column lon drop not null;
alter table public.firmen_standorte drop constraint if exists firmen_standorte_koordinaten_check;
alter table public.firmen_standorte add constraint firmen_standorte_koordinaten_check
  check ((lat is not null and lon is not null) or (quelle = 'hand' and lat is null and lon is null));
alter table public.firmen_standorte enable row level security;
revoke all on public.firmen_standorte from public, anon, authenticated;
grant select on public.firmen_standorte to authenticated;
grant select, insert, update, delete on public.firmen_standorte to service_role;
revoke all on sequence public.firmen_standorte_id_seq from public, anon, authenticated;
grant usage, select on sequence public.firmen_standorte_id_seq to service_role;
drop policy if exists firmen_standorte_lesen on public.firmen_standorte;
create policy firmen_standorte_lesen on public.firmen_standorte for select to authenticated
  using (public.firma_sichtbar(firma));
drop policy if exists firmen_standorte_admin on public.firmen_standorte;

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
grant select on public.pendel_start to authenticated;
grant select, insert, update, delete on public.pendel_start to service_role;
drop policy if exists pendel_start_eigene on public.pendel_start;
create policy pendel_start_eigene on public.pendel_start for select to authenticated
  using (owner_id = auth.uid());

create table if not exists public.pendelzeiten (
  owner_id uuid not null default auth.uid() references auth.users on delete cascade,
  job_id text not null references public.jobs(id) on update cascade on delete cascade,
  minuten integer check (minuten between 0 and 180),
  umstiege integer check (umstiege >= 0),
  standort_id bigint references public.firmen_standorte(id) on delete set null,
  ungefaehr boolean not null default false,
  berechnet_am date not null default current_date,
  stadt text,
  eingaben_hash text check (eingaben_hash ~ '^[0-9a-f]{64}$'),
  primary key (owner_id, job_id)
);
alter table public.pendelzeiten add column if not exists stadt text,
  add column if not exists eingaben_hash text check (eingaben_hash ~ '^[0-9a-f]{64}$');
alter table public.pendelzeiten enable row level security;
revoke all on public.pendelzeiten from public, anon, authenticated;
-- Berechnete Werte stammen nur aus dem Nachtlauf, niemals aus einem Browserfeld.
grant select on public.pendelzeiten to authenticated;
grant select, insert, update, delete on public.pendelzeiten to service_role;
drop policy if exists pendelzeiten_eigene_lesen on public.pendelzeiten;
create policy pendelzeiten_eigene_lesen on public.pendelzeiten for select to authenticated
  using (owner_id = auth.uid() and exists
    (select 1 from public.jobs j where j.id = job_id and public.firma_sichtbar(j.unternehmen)));

-- Nur diese beiden RPCs schreiben Browser-Eingaben und verwerfen abgeleitete Zeiten atomar.
create or replace function public.pendel_start_setzen(p_haltestelle_id text, p_fussweg_min integer)
returns void language plpgsql security definer set search_path = '' as $$
declare eig uuid := auth.uid(); h public.pendel_haltestellen%rowtype; n integer;
begin
  if eig is null then raise insufficient_privilege using message = 'Bitte anmelden.'; end if;
  perform pg_advisory_xact_lock(hashtextextended('pendel:' || eig::text, 0));
  if p_haltestelle_id is null then
    delete from public.pendel_start where owner_id = eig;
    delete from public.pendelzeiten where owner_id = eig;
    return;
  end if;
  if p_fussweg_min is null or p_fussweg_min not between 0 and 60 then
    raise exception using errcode = '22023', message = 'Bitte einen Fußweg von 0 bis 60 Minuten angeben.';
  end if;
  select * into h from public.pendel_haltestellen where id = p_haltestelle_id;
  if not found then raise exception using errcode = '22023', message = 'Bitte eine gültige Haltestelle wählen.'; end if;
  insert into public.pendel_start as s(owner_id, haltestelle_id, haltestelle_name, lat, lon, fussweg_min)
    values(eig, h.id, h.name, h.lat, h.lon, p_fussweg_min)
    on conflict(owner_id) do update set haltestelle_id=excluded.haltestelle_id,
      haltestelle_name=excluded.haltestelle_name, lat=excluded.lat, lon=excluded.lon, fussweg_min=excluded.fussweg_min
    where (s.haltestelle_id,s.haltestelle_name,s.lat,s.lon,s.fussweg_min)
      is distinct from (excluded.haltestelle_id,excluded.haltestelle_name,excluded.lat,excluded.lon,excluded.fussweg_min);
  get diagnostics n = row_count;
  if n > 0 then delete from public.pendelzeiten where owner_id = eig; end if;
end $$;
revoke all on function public.pendel_start_setzen(text,integer) from public, anon, authenticated;
grant execute on function public.pendel_start_setzen(text,integer) to authenticated;

create or replace function public.pendel_standort_setzen(p_job_id text, p_stadt text, p_adresse text)
returns void language plpgsql security definer set search_path = '' as $$
declare j public.jobs%rowtype;
begin
  if auth.uid() is null or not public.ist_admin() then
    raise insufficient_privilege using message = 'Nur für Administratoren.';
  end if;
  select * into j from public.jobs where id=p_job_id;
  if not found or not coalesce(public.firma_sichtbar(j.unternehmen),false) then
    raise insufficient_privilege using message = 'Stelle nicht verfügbar.';
  end if;
  if p_stadt is null or not coalesce(p_stadt = any(j.staedte) or p_stadt = j.ort,false)
     or p_adresse is null or length(btrim(p_adresse)) not between 1 and 300 then
    raise exception using errcode='22023', message='Bitte Stadt der Stelle und eine Büroadresse angeben.';
  end if;
  perform pg_advisory_xact_lock(hashtextextended('pendel-buero:' || j.unternehmen, 0));
  -- Eine manuelle Korrektur ersetzt frühere manuelle Angaben derselben Firma/Stadt.
  delete from public.firmen_standorte where firma=j.unternehmen and stadt=p_stadt and quelle='hand'
    and adresse<>btrim(p_adresse);
  insert into public.firmen_standorte(firma,stadt,adresse,lat,lon,quelle)
    values(j.unternehmen,p_stadt,btrim(p_adresse),null,null,'hand')
    on conflict(firma,stadt,adresse) do update set lat=null,lon=null,quelle='hand',quelle_url=null,gefunden_am=current_date;
  delete from public.pendelzeiten p using public.jobs jobs
    where p.job_id=jobs.id and jobs.unternehmen=j.unternehmen;
end $$;
revoke all on function public.pendel_standort_setzen(text,text,text) from public, anon, authenticated;
grant execute on function public.pendel_standort_setzen(text,text,text) to authenticated;

-- Snapshotvergleich unter denselben Sperren wie die Einstellungs-RPCs verhindert verspätete alte Ergebnisse.
create or replace function public.speichere_pendelzeiten(p_owner uuid,p_start jsonb,p_standorte jsonb,p_zeilen jsonb)
returns boolean language plpgsql security invoker set search_path = '' as $$
declare firma text; aktuelle_standorte jsonb; erwartete_standorte jsonb;
begin
  if jsonb_typeof(p_zeilen) is distinct from 'array' or jsonb_array_length(p_zeilen)>20000
     or jsonb_typeof(p_standorte) is distinct from 'array' then
    raise exception using errcode='22023',message='Ungültiger Berechnungssnapshot.';
  end if;
  perform pg_advisory_xact_lock(hashtextextended('pendel:' || p_owner::text,0));
  if (select to_jsonb(s) from public.pendel_start s where s.owner_id=p_owner) is distinct from p_start
     or p_start is null then return false; end if;
  for firma in select distinct j.unternehmen from jsonb_to_recordset(p_zeilen) as z(job_id text)
    join public.jobs j on j.id=z.job_id order by j.unternehmen loop
    perform pg_advisory_xact_lock(hashtextextended('pendel-buero:' || firma,0));
  end loop;
  select coalesce(jsonb_agg(to_jsonb(s) order by s.id),'[]'::jsonb) into aktuelle_standorte
    from public.firmen_standorte s where s.firma in
      (select j.unternehmen from jsonb_to_recordset(p_zeilen) as z(job_id text) join public.jobs j on j.id=z.job_id);
  select coalesce(jsonb_agg(s order by (s->>'id')::bigint),'[]'::jsonb) into erwartete_standorte
    from jsonb_array_elements(p_standorte) s;
  if aktuelle_standorte is distinct from erwartete_standorte then return false; end if;
  insert into public.pendelzeiten(owner_id,job_id,minuten,umstiege,standort_id,ungefaehr,berechnet_am,stadt,eingaben_hash)
    select p_owner,z.job_id,z.minuten,z.umstiege,z.standort_id,z.ungefaehr,z.berechnet_am,z.stadt,z.eingaben_hash
    from jsonb_to_recordset(p_zeilen) as z(job_id text,minuten integer,umstiege integer,standort_id bigint,
      ungefaehr boolean,berechnet_am date,stadt text,eingaben_hash text)
    join public.jobs j on j.id=z.job_id join public.companies c on c.name=j.unternehmen
    where j.status='offen' and j.sichtbar and c.aktiv
      and (c.fuer_alle or exists(select 1 from public.firmen_sichtbar f where f.unternehmen=c.name and f.owner_id=p_owner))
      and (z.standort_id is null or exists(select 1 from public.firmen_standorte s
        where s.id=z.standort_id and s.firma=j.unternehmen))
    on conflict(owner_id,job_id) do update set minuten=excluded.minuten,umstiege=excluded.umstiege,
      standort_id=excluded.standort_id,ungefaehr=excluded.ungefaehr,berechnet_am=excluded.berechnet_am,
      stadt=excluded.stadt,eingaben_hash=excluded.eingaben_hash;
  return true;
end $$;
revoke all on function public.speichere_pendelzeiten(uuid,jsonb,jsonb,jsonb) from public, anon, authenticated;
grant execute on function public.speichere_pendelzeiten(uuid,jsonb,jsonb,jsonb) to service_role;

-- Der Filter läuft in SQL vor Zählung/Pagination, auch in erweiterten Ranglisten.
create or replace function public.pendel_passt(p_job_id text, p_max integer, p_nur_bekannt boolean)
returns boolean language sql stable security invoker set search_path = '' as $$
  select not exists(select 1 from public.pendel_start where owner_id=auth.uid())
    or coalesce((select case when p.minuten is null then not p_nur_bekannt
                     else p_max is null or p.minuten<=p_max end
                 from public.pendelzeiten p where p.owner_id=auth.uid() and p.job_id=p_job_id),not p_nur_bekannt)
    or coalesce((select j.remote from public.jobs j where j.id=p_job_id),false) -- Remote: niemand pendelt, bleibt immer sichtbar
$$;
revoke all on function public.pendel_passt(text,integer,boolean) from public, anon, authenticated;
grant execute on function public.pendel_passt(text,integer,boolean) to authenticated, service_role;

create or replace function public.pendelfilter_gueltig(p_max integer, p_nur_bekannt boolean)
returns boolean language plpgsql stable security invoker set search_path = '' as $$
begin
  if (p_max is not null and p_max not in (15,30,45,60,90)) or p_nur_bekannt is null then
    raise exception using errcode='22023',message='Ungültiger Pendelfilter.';
  end if;
  return true;
end $$;
revoke all on function public.pendelfilter_gueltig(integer,boolean) from public, anon, authenticated;
grant execute on function public.pendelfilter_gueltig(integer,boolean) to authenticated, service_role;

create or replace function public.pendel_stellen(p_max integer, p_nur_bekannt boolean)
returns setof public.stellen_passung language sql stable security invoker as $$
  -- Ohne SET-Klausel inlinefähig: PostgREST-Filter/LIMIT greifen vor der vollständigen Materialisierung.
  -- Die stabile Prüfung ist unabhängig von der Stelle; ungültige Filter bleiben ein Eingabefehler.
  select s.* from public.stellen_passung s
    where s.status = 'offen' and s.sichtbar and public.pendel_passt(s.id,p_max,p_nur_bekannt)
      and public.pendelfilter_gueltig(p_max,p_nur_bekannt)
$$;
revoke all on function public.pendel_stellen(integer,boolean) from public, anon, authenticated;
grant execute on function public.pendel_stellen(integer,boolean) to authenticated, service_role;

create or replace function public.ranking_pendel_stellen(p_listen text[],p_kategorien text[],p_max integer,p_nur_bekannt boolean)
returns table(
  id text, unternehmen text, titel text, ort text, staedte text[], remote boolean,
  arbeitsmodell text, vertragsart text, abteilung text, erfahrungslevel text, url text,
  erstmals_gesehen date, text text, land text, groesse_klasse text, kategorie text[],
  companies jsonb, rang integer, deutsch_stufe smallint, passung_sortwert integer,
  f_gehalt_min integer, f_gehalt_max integer, f_erfahrung smallint, f_abschluss smallint, f_fuehrung boolean,
  f_vertrieb text, f_buerotage smallint, f_remote_gebiet text, f_workation boolean, f_befristet boolean,
  f_urlaubstage smallint, f_variabel boolean, f_vermittler boolean, f_kundenbranche text[], f_ghost text[],
  f_schaetz_min integer, f_schaetz_max integer, f_schaetz_quelle text, f_schaetz_anzahl smallint,
  dublette_von text, gruppe_staedte text[], gruppe_remote boolean,
  mitarbeitende_ca integer, eigentuemer text[], geschaeftsmodell text
) language plpgsql stable security invoker set search_path = '' as $$
begin
  if (p_max is not null and p_max not in (15,30,45,60,90)) or p_nur_bekannt is null then
    raise exception using errcode='22023',message='Ungültiger Pendelfilter.';
  end if;
  return query select r.* from public.ranking_stellen(p_listen, p_kategorien) r
    where public.pendel_passt(r.id,p_max,p_nur_bekannt);
end $$;
revoke all on function public.ranking_pendel_stellen(text[],text[],integer,boolean) from public, anon, authenticated;
grant execute on function public.ranking_pendel_stellen(text[],text[],integer,boolean) to authenticated, service_role;

commit;
