-- Nur künstliches lokales Wegwerf-Postgres nach 043 und 045 (zweimal); keine echte Datenbank.
-- Kennzeichnungsprobe: facetten() muss für Angemeldete exakt dasselbe JSON liefern wie die Fassung aus 033 (hier als facetten_alt()).
-- Stand 048: facetten() liest den Vorrat, daher nach den Probedaten facetten_vorrat_auffrischen(); der Gast-Zweig weicht seit 047/048 gewollt ab und ist nicht mehr Teil des Vergleichs.
begin;
do $$ begin
  if current_database()<>'jobradar_ranking_test'
     or current_setting('jobradar.testdatenbank',true) is distinct from 'nur-kuenstliche-daten'
     or current_setting('jobradar.offline_test',true) is distinct from 'facetten' then
    raise exception 'Isolierte persistente Testkennung fehlt';
  end if;
end $$;

-- Fassung aus 033 unverändert, nur umbenannt
create or replace function public.facetten_alt() returns jsonb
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
grant execute on function public.facetten_alt() to anon, authenticated;

insert into auth.users(id) values ('00000000-0000-4000-8000-000000004501'),('00000000-0000-4000-8000-000000004502');
insert into public.companies(name,aktiv,fuer_alle,groesse_klasse,kategorie,eigentuemer,geschaeftsmodell) values
  ('Offline-F-A',true,true,'klein',array['IT','Handel'],array['familie','oeffentlich'],'beratung'),
  ('Offline-F-B',true,true,'gross',array['IT'],array['oeffentlich'],'hersteller'),
  ('Offline-F-C',true,true,'',array['unbekannt','Industrie'],array['boersennotiert'],'software'),
  ('Offline-F-D',true,true,null,null,null,null),
  ('Offline-F-E',true,true,'mittel',array['Finanzen'],array['konzerntochter'],'beratung'),
  ('Offline-F-Aus',false,true,'klein',array['Exot'],array['familie'],'handel'),      -- inaktiv: nirgends zählen
  ('Offline-F-Privat',true,false,'mittel',array['Privat'],array['konzerntochter'],'beratung');  -- nicht für alle sichtbar
insert into public.firmen_sichtbar(unternehmen,owner_id) values ('Offline-F-Privat','00000000-0000-4000-8000-000000004501');
insert into public.sperrliste(owner_id,unternehmen) values ('00000000-0000-4000-8000-000000004501','Offline-F-E');

insert into public.jobs(id,unternehmen,titel,status,sichtbar,staedte,remote,arbeitsmodell,vertragsart,abteilung,erfahrungslevel,land,
                        f_vertrieb,f_fuehrung,f_abschluss,f_kundenbranche,f_remote_gebiet,erstmals_gesehen) values
  ('Offline-F-A:1','Offline-F-A','T','offen',true,array['München','Berlin'],true,'Vollzeit','unbefristet','IT','Einstieg','Deutschland','kein',true,1,array['Bank','Auto'],'de','2026-11-01'),
  ('Offline-F-A:2','Offline-F-A','T','offen',true,array['München'],false,'Teilzeit','befristet','HR','Senior','Deutschland','etwas',false,2,array['Bank'],'eu','2026-11-01'),
  ('Offline-F-A:3','Offline-F-A','T','geschlossen',true,array['Köln'],true,'Vollzeit','unbefristet','IT','Einstieg','Österreich','kein',true,3,array['Exot'],'de','2026-11-01'),
  ('Offline-F-A:4','Offline-F-A','T','offen',false,array['Köln'],true,'Vollzeit','unbefristet','IT','Einstieg','Österreich','kein',true,3,array['Exot'],'de','2026-11-01'),
  ('Offline-F-B:1','Offline-F-B','T','offen',true,array['Berlin','Hamburg','München'],false,'Hybrid','unbefristet','Finanzen','Berufserfahren','Deutschland','kein',null,4,array['Auto',''],null,'2026-11-01'),
  ('Offline-F-B:2','Offline-F-B','T','offen',true,array['Hamburg'],false,'','','','','',null,false,null,array['unbekannt'],null,'2026-11-01'),
  ('Offline-F-C:1','Offline-F-C','T','offen',true,array['Unbekannt',''],false,'Unbekannt','UNBEKANNT','Unbekannt','unbekannt','Unbekannt','ueberwiegend',true,1,null,null,'2026-11-01'),
  ('Offline-F-D:1','Offline-F-D','T','offen',true,null,true,null,null,null,null,null,null,null,null,null,null,'2026-11-01'),
  ('Offline-F-D:2','Offline-F-D','T','offen',true,null,false,null,null,null,null,null,null,null,null,null,null,'2026-11-01'),
  ('Offline-F-E:1','Offline-F-E','T','offen',true,array['Stuttgart'],false,'Vollzeit','befristet','IT','Senior','Schweiz','etwas',true,2,array['Pharma'],'eu','2026-11-01'),
  ('Offline-F-Aus:1','Offline-F-Aus','T','offen',true,array['Exot'],true,'Exot','Exot','Exot','Exot','Exot','kein',true,4,array['Exot'],null,'2026-11-01'),
  ('Offline-F-Privat:1','Offline-F-Privat','T','offen',true,array['Dresden'],false,'Vollzeit','unbefristet','IT','Senior','Deutschland','kein',true,4,array['Privat'],'de','2026-11-01');
-- Dublette (nur für Angemeldete ausgeblendet) und Gruppen-Städte/-Remote
insert into public.jobs(id,unternehmen,titel,status,sichtbar,staedte,remote,arbeitsmodell,land,dublette_von,erstmals_gesehen) values
  ('Offline-F-A:5','Offline-F-A','T','offen',true,array['Leipzig'],true,'Remote','Deutschland','Offline-F-A:1','2026-11-01');
update public.jobs set gruppe_staedte=array['München','Berlin','Leipzig'], gruppe_remote=true where id='Offline-F-A:1';
update public.jobs set gruppe_staedte=array['Hamburg'], gruppe_remote=false where id='Offline-F-B:2';
select public.facetten_vorrat_auffrischen();  -- seit 048 liest facetten() den Vorrat

do $$ declare a jsonb; b jsonb; k text; rolle text; sub text; begin
  foreach rolle in array array['authenticated','authenticated2'] loop  -- Gast bewusst ohne: seit 047/048 liefert er den Vorrat (nur 9 Gruppen, ohne Dubletten), Abdeckung in dubletten_gast.sql und facetten_vorrat.sql
    sub := case rolle when 'anon' then '' when 'authenticated' then '00000000-0000-4000-8000-000000004501' else '00000000-0000-4000-8000-000000004502' end;
    perform set_config('request.jwt.claim.sub', sub, true);
    execute 'set local role ' || case when rolle='anon' then 'anon' else 'authenticated' end;
    a := public.facetten(); b := public.facetten_alt();
    execute 'reset role';
    if a is distinct from b then
      for k in select distinct key from (select jsonb_object_keys(a) key union select jsonb_object_keys(b)) x order by 1 loop
        if a->k is distinct from b->k then
          raise exception 'facetten() weicht ab (%), Schlüssel %: neu % alt %', rolle, k, a->k, b->k;
        end if;
      end loop;
      raise exception 'facetten() weicht ab (%): neu % alt %', rolle, a, b;
    end if;
    if rolle <> 'anon' and not a ? 'vertrieb' then raise exception 'Angemeldeter Lauf (%) nahm nicht den angemeldeten Zweig', rolle; end if;
    if jsonb_array_length(jsonb_path_query_array(a, '$.keyvalue().key')) < 5 then
      raise exception 'Probe zu dünn (%): %', rolle, a;
    end if;
    raise notice '% ok: %', rolle, a;
  end loop;
end $$;
rollback;
