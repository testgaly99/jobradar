-- Phase 5: Filterwerte je Stelle, Firmenangaben, Dubletten, KI-Version; Sperrliste, Synonymgruppen,
-- gespeicherte Suchen, "Mein Abschluss". Mehrfach ausführbar. Neue Tabellen: backup.yml sichert das ganze
-- public-Schema, braucht also keine Änderung. Kontolöschung: owner_id ... on delete cascade.
-- Gäste (anon) bekommen keine der neuen Spalten (Q130): anon hat auf jobs/companies nur Spaltenrechte (007),
-- neue Spalten sind damit automatisch gesperrt.
begin;

-- ---------- jobs: Filterwerte (scraper/filterwerte.py), Schätzung, Dubletten, KI-Version ----------
alter table public.jobs
  add column if not exists f_gehalt_min integer,
  add column if not exists f_gehalt_max integer,
  add column if not exists f_erfahrung smallint,
  add column if not exists f_abschluss smallint,
  add column if not exists f_fuehrung boolean,
  add column if not exists f_vertrieb text,
  add column if not exists f_buerotage smallint,
  add column if not exists f_remote_gebiet text,
  add column if not exists f_workation boolean,
  add column if not exists f_befristet boolean,
  add column if not exists f_urlaubstage smallint,
  add column if not exists f_variabel boolean,
  add column if not exists f_vermittler boolean,
  add column if not exists f_kundenbranche text[],
  add column if not exists f_ghost text[],
  add column if not exists f_schaetz_min integer,
  add column if not exists f_schaetz_max integer,
  add column if not exists f_schaetz_quelle text,
  add column if not exists f_schaetz_anzahl smallint,
  add column if not exists dublette_von text references public.jobs(id) on delete set null,
  add column if not exists gruppe_staedte text[],
  add column if not exists gruppe_remote boolean,
  add column if not exists ki_version smallint;

-- Werte wie in scraper/ki.py (_NEU_ERLAUBT) und web/lib/filter.ts; ein falscher Wert scheitert laut statt still.
alter table public.jobs drop constraint if exists jobs_filterwerte_check;
alter table public.jobs add constraint jobs_filterwerte_check check (
  (f_abschluss is null or f_abschluss between 1 and 4)
  and (f_vertrieb is null or f_vertrieb in ('kein','etwas','ueberwiegend'))
  and (f_buerotage is null or f_buerotage between 0 and 5)
  and (f_remote_gebiet is null or f_remote_gebiet in ('de','eu','welt'))
  and (f_urlaubstage is null or f_urlaubstage between 15 and 40)
  and (f_ghost is null or f_ghost <@ array['lange_online','wieder_neu']::text[])
  and (f_schaetz_quelle is null or f_schaetz_quelle in ('firma','aehnlich'))
  and (dublette_von is null or dublette_von <> id)
);

-- ---------- companies: Eigentümer (Wikidata + Anzeigen + Korrekturen) und Geschäftsmodell ----------
alter table public.companies
  add column if not exists eigentuemer text[],
  add column if not exists geschaeftsmodell text;
alter table public.companies drop constraint if exists companies_eigentuemer_check;
alter table public.companies add constraint companies_eigentuemer_check check (
  (eigentuemer is null or eigentuemer <@ array['boersennotiert','konzerntochter','oeffentlich','familie']::text[])
  and (geschaeftsmodell is null
       or geschaeftsmodell in ('hersteller','zulieferer','dienstleister','beratung','handel','software','finanz'))
);

-- ---------- Nutzerdaten: nur eigene Zeilen ----------
create table if not exists public.sperrliste (
  owner_id uuid not null default auth.uid() references auth.users on delete cascade,
  unternehmen text not null references public.companies(name) on update cascade on delete cascade,
  erstellt_am timestamptz not null default now(),
  primary key (owner_id, unternehmen)
);
create table if not exists public.synonymgruppen (
  id bigint generated always as identity primary key,
  owner_id uuid not null default auth.uid() references auth.users on delete cascade,
  begriffe text[] not null check (cardinality(begriffe) between 2 and 10 and array_ndims(begriffe) = 1
    and array_position(begriffe, null) is null and length(array_to_string(begriffe, '')) <= 1000)
);
create table if not exists public.suchen (
  id bigint generated always as identity primary key,
  owner_id uuid not null default auth.uid() references auth.users on delete cascade,
  name text not null check (length(btrim(name)) between 1 and 60),
  adresse text not null check (adresse like '/stellen%' and length(adresse) <= 2000),
  erstellt timestamptz not null default now()
);
create table if not exists public.such_einstellung (
  owner_id uuid primary key default auth.uid() references auth.users on delete cascade,
  abschluss smallint check (abschluss between 1 and 4)
);

-- Obergrenzen je Konto, auch bei direktem API-Zugriff; Sperre je Konto und Tabelle gegen parallele Einfügungen
-- (Muster wichtige_punkte_limit, 005). Fehlertext "nutzerdaten_limit", Hinweis LIMIT_<n> für die Website.
create or replace function public.nutzerdaten_limit() returns trigger
language plpgsql security invoker set search_path = '' as $$
declare grenze integer := tg_argv[0]::integer; n integer;
begin
  perform pg_advisory_xact_lock(hashtextextended(tg_table_name || new.owner_id::text, 0));
  -- Upsert eines vorhandenen Merkers legt keine zusätzliche Zeile an, auch am Limit.
  if tg_table_name = 'bewerberkonten' and exists (
    select 1 from public.bewerberkonten where owner_id = new.owner_id and host = to_jsonb(new)->>'host'
  ) then return new; end if;
  execute format('select count(*) from public.%I where owner_id = $1', tg_table_name) into n using new.owner_id;
  if n >= grenze then
    raise exception 'nutzerdaten_limit' using errcode = 'P0001', hint = 'LIMIT_' || grenze;
  end if;
  return new;
end $$;
drop trigger if exists bewerberkonten_limit on public.bewerberkonten;
create trigger bewerberkonten_limit before insert on public.bewerberkonten
  for each row execute function public.nutzerdaten_limit('500');
drop trigger if exists sperrliste_limit on public.sperrliste;
create trigger sperrliste_limit before insert on public.sperrliste
  for each row execute function public.nutzerdaten_limit('200');
drop trigger if exists synonymgruppen_limit on public.synonymgruppen;
create trigger synonymgruppen_limit before insert on public.synonymgruppen
  for each row execute function public.nutzerdaten_limit('50');
drop trigger if exists suchen_limit on public.suchen;
create trigger suchen_limit before insert on public.suchen
  for each row execute function public.nutzerdaten_limit('30');

alter table public.sperrliste enable row level security;
alter table public.synonymgruppen enable row level security;
alter table public.suchen enable row level security;
alter table public.such_einstellung enable row level security;
revoke all on public.sperrliste, public.synonymgruppen, public.suchen, public.such_einstellung from public, anon, authenticated;
grant select, insert, update, delete on public.sperrliste, public.synonymgruppen, public.suchen, public.such_einstellung
  to authenticated, service_role;

drop policy if exists sperrliste_eigene on public.sperrliste;
-- Nur Firmen, die das Konto selbst sieht: sonst verriete der Fremdschlüssel private Zusatzfirmen anderer (016).
create policy sperrliste_eigene on public.sperrliste for all to authenticated
  using (owner_id = (select auth.uid()))
  with check (owner_id = (select auth.uid()) and exists (select 1 from public.companies c where c.name = unternehmen));
drop policy if exists synonymgruppen_eigene on public.synonymgruppen;
create policy synonymgruppen_eigene on public.synonymgruppen for all to authenticated
  using (owner_id = (select auth.uid())) with check (owner_id = (select auth.uid()));
drop policy if exists suchen_eigene on public.suchen;
create policy suchen_eigene on public.suchen for all to authenticated
  using (owner_id = (select auth.uid())) with check (owner_id = (select auth.uid()));
drop policy if exists such_einstellung_eigene on public.such_einstellung;
create policy such_einstellung_eigene on public.such_einstellung for all to authenticated
  using (owner_id = (select auth.uid())) with check (owner_id = (select auth.uid()));

-- ---------- stellen_passung neu: j.* wird beim Anlegen festgeschrieben (027), erst jetzt mit den neuen Spalten ----------
drop view if exists public.stellen_passung;
create view public.stellen_passung with (security_invoker = true) as
  select j.*,
    (select e.passung_sortwert from public.cv_ergebnisse e
      where e.owner_id = auth.uid() and e.job_id = j.id) as passung_sortwert
  from public.jobs j;
revoke all on public.stellen_passung from public, anon, authenticated;
grant select on public.stellen_passung to authenticated, service_role;

-- ---------- ranking_stellen aus 028 plus alle neuen Spalten auf oberster Ebene (web/lib/stellen.ts filtert dort) ----------
drop function if exists public.ranking_stellen(text[],text[]);
create function public.ranking_stellen(p_listen text[] default '{}', p_kategorien text[] default '{}')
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
)
language plpgsql stable security invoker set search_path = '' as $$
declare eine_liste boolean;
begin
  if p_listen is null or p_kategorien is null
     or cardinality(p_listen)>100 or cardinality(p_kategorien)>7
     or cardinality(p_listen)+cardinality(p_kategorien)=0
     or (cardinality(p_listen)>0 and array_ndims(p_listen)<>1)
     or (cardinality(p_kategorien)>0 and array_ndims(p_kategorien)<>1)
     or array_position(p_listen,null) is not null or array_position(p_kategorien,null) is not null then
    raise exception using errcode='22023', message='Bitte gültige Listen oder Kategorien auswählen.';
  end if;
  if exists(select 1 from unnest(p_kategorien) k where k not in
      ('Top-Arbeitgeber','Beliebt bei Studierenden','Große Unternehmen','Börsennotiert','Innovation','Wachstum & Startups','Top-Gehalt Tech')) then
    raise exception using errcode='22023', message='Unbekannte Ranglisten-Kategorie.';
  end if;
  if exists(select 1 from unnest(p_listen) gewaehlt(id)
    where not exists(select 1 from public.ranking_listen l join public.ranking_ausgaben a on a.liste_id=l.id
                      where l.id=gewaehlt.id and public.ranking_ausgabe_aktuell(a.id))) then
    raise exception using errcode='22023', message='Eine ausgewählte Liste ist unbekannt oder nicht mehr verfügbar.';
  end if;
  select count(distinct g.id)=1 into eine_liste from unnest(p_listen) g(id);
  return query
    select j.id,j.unternehmen,j.titel,j.ort,j.staedte,j.remote,j.arbeitsmodell,j.vertragsart,j.abteilung,
      j.erfahrungslevel,j.url,j.erstmals_gesehen,j.text,j.land,c.groesse_klasse,c.kategorie,
      jsonb_build_object('groesse_klasse',c.groesse_klasse,'kategorie',c.kategorie,'groesse_rang',c.groesse_rang,
        'groesse_sort',c.groesse_sort,'mitarbeitende_ca',c.mitarbeitende_ca,'eigentuemer',c.eigentuemer,
        'geschaeftsmodell',c.geschaeftsmodell),
      case when eine_liste then zuordnung.rang else null::integer end,j.deutsch_stufe,
      (select e.passung_sortwert from public.cv_ergebnisse e
        where e.owner_id = auth.uid() and e.job_id = j.id),
      j.f_gehalt_min,j.f_gehalt_max,j.f_erfahrung,j.f_abschluss,j.f_fuehrung,j.f_vertrieb,j.f_buerotage,
      j.f_remote_gebiet,j.f_workation,j.f_befristet,j.f_urlaubstage,j.f_variabel,j.f_vermittler,j.f_kundenbranche,
      j.f_ghost,j.f_schaetz_min,j.f_schaetz_max,j.f_schaetz_quelle,j.f_schaetz_anzahl,j.dublette_von,
      j.gruppe_staedte,j.gruppe_remote,c.mitarbeitende_ca,c.eigentuemer,c.geschaeftsmodell
    from public.jobs j join public.companies c on c.name=j.unternehmen and c.aktiv
    join lateral (
      select count(*) anzahl,min(f.rang) rang from public.ranking_firmen f
      join public.ranking_ausgaben a on a.id=f.ausgabe_id
      where f.unternehmen=j.unternehmen and a.liste_id=any(p_listen) and public.ranking_ausgabe_aktuell(a.id)
    ) zuordnung on cardinality(p_listen)=0 or zuordnung.anzahl>0
    where j.status='offen' and j.sichtbar
      and (cardinality(p_kategorien)=0 or exists(
        select 1 from public.ranking_kategorien(array[j.unternehmen]) k where k.kategorie=any(p_kategorien)
      ));
end $$;
revoke all on function public.ranking_stellen(text[],text[]) from public, anon, authenticated;
grant execute on function public.ranking_stellen(text[],text[]) to authenticated, service_role;

-- ---------- facetten(): Gäste wie 005, Angemeldete mit neuen Gruppen, nur Haupteinträge, ohne gesperrte Firmen ----------
-- plpgsql statt sql: PostgreSQL plant nur den ausgeführten Zweig, der Gast-Zweig berührt so keine Spalte, die anon nicht
-- lesen darf. Dubletten zählen über den Haupteintrag mit den Städten der ganzen Gruppe (wie der Stadt-Filter der Website).
-- Schlüssel wie die Adresse der Website: fuehrung "mit"/"ohne", abschluss "1".."4".
create or replace function public.facetten() returns jsonb
language plpgsql stable security invoker set search_path = '' as $$
declare erg jsonb;
begin
  if auth.uid() is null or current_user = 'anon' then  -- doppelt: die Rolle allein reicht, Gäste nie in den neuen Zweig
    with j as (
      select c.groesse_klasse, c.kategorie, j.erfahrungslevel, j.arbeitsmodell, j.vertragsart,
             j.abteilung, j.unternehmen, j.staedte, j.remote, j.land
      from public.jobs j join public.companies c on c.name = j.unternehmen
      where j.status = 'offen' and j.sichtbar and c.aktiv
    ),
    r as (
      select 'groesse' g, groesse_klasse w, count(*) n from j group by 2
      union all select 'kategorie', w, count(*) from j, unnest(j.kategorie) w group by w
      union all select 'level', erfahrungslevel, count(*) from j group by 2
      union all select 'modell', arbeitsmodell, count(*) from j group by 2
      union all select 'vertrag', vertragsart, count(*) from j group by 2
      union all select 'bereich', abteilung, count(*) from j group by 2
      union all select 'firma', unternehmen, count(*) from j group by 2
      union all select 'stadt', w, count(*) from j, unnest(j.staedte) w group by w
      union all select 'stadt', 'Remote', count(*) from j where remote having count(*) > 0
      union all select 'land', land, count(*) from j group by 2
    )
    select coalesce(jsonb_object_agg(g, o), '{}'::jsonb) into erg
    from (select g, jsonb_object_agg(w, n) o from r
          where w is not null and w <> '' and lower(w) <> 'unbekannt' group by g) s;
    return erg;
  end if;
  with j as (
    select c.groesse_klasse, c.kategorie, j.erfahrungslevel, j.arbeitsmodell, j.vertragsart,
           j.abteilung, j.unternehmen, coalesce(j.gruppe_staedte, j.staedte) staedte,
           j.remote or coalesce(j.gruppe_remote, false) remote, j.land,
           j.f_vertrieb, j.f_fuehrung, j.f_abschluss, c.eigentuemer, c.geschaeftsmodell, j.f_kundenbranche,
           j.f_remote_gebiet
    from public.jobs j join public.companies c on c.name = j.unternehmen
    where j.status = 'offen' and j.sichtbar and c.aktiv and j.dublette_von is null
      and not exists (select 1 from public.sperrliste s where s.owner_id = auth.uid() and s.unternehmen = j.unternehmen)
  ),
  r as (
    select 'groesse' g, groesse_klasse w, count(*) n from j group by 2
    union all select 'kategorie', w, count(*) from j, unnest(j.kategorie) w group by w
    union all select 'level', erfahrungslevel, count(*) from j group by 2
    union all select 'modell', arbeitsmodell, count(*) from j group by 2
    union all select 'vertrag', vertragsart, count(*) from j group by 2
    union all select 'bereich', abteilung, count(*) from j group by 2
    union all select 'firma', unternehmen, count(*) from j group by 2
    union all select 'stadt', w, count(*) from j, unnest(j.staedte) w group by w
    union all select 'stadt', 'Remote', count(*) from j where remote having count(*) > 0
    union all select 'land', land, count(*) from j group by 2
    union all select 'vertrieb', f_vertrieb, count(*) from j group by 2
    union all select 'fuehrung', case f_fuehrung when true then 'mit' when false then 'ohne' end, count(*) from j group by 2
    union all select 'abschluss', f_abschluss::text, count(*) from j group by 2
    union all select 'eigentuemer', w, count(*) from j, unnest(j.eigentuemer) w group by w
    union all select 'geschaeftsmodell', geschaeftsmodell, count(*) from j group by 2
    union all select 'kundenbranche', w, count(*) from j, unnest(j.f_kundenbranche) w group by w
    union all select 'remote_gebiet', f_remote_gebiet, count(*) from j group by 2
  )
  select coalesce(jsonb_object_agg(g, o), '{}'::jsonb) into erg
  from (select g, jsonb_object_agg(w, n) o from r
        where w is not null and w <> '' and lower(w) <> 'unbekannt' group by g) s;
  return erg;
end $$;
grant execute on function public.facetten() to anon, authenticated;

commit;
