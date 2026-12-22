-- Migration 056 Teil A (Task 12): Spalten jobs.entfernung_km / gekuerzt_am und Ansicht ortsverzeichnis.
-- Nur künstliches lokales Wegwerf-Postgres nach 001-055 und 056 (zweimal); keine echte Datenbank.
-- Prüft: Spalten da, mehrdeutiger Ortsname fehlt, Mittelwert, Kleinschreibung, Rechte (anon/authenticated 42501, service_role liest).
\set ON_ERROR_STOP on
begin;
do $$ begin
  if current_database()<>'jobradar_ranking_test'
     or current_setting('jobradar.testdatenbank',true) is distinct from 'nur-kuenstliche-daten'
     or current_setting('jobradar.offline_test',true) is distinct from 'rollieren' then
    raise exception 'Isolierte persistente Testkennung fehlt';
  end if;
end $$;

insert into public.pendel_haltestellen(id,name,ort,lat,lon) values
  ('Offline-R-n1','Offline-R-Markt','Neustadt',50.0,8.0),
  ('Offline-R-n2','Offline-R-Markt','Neustadt',48.0,12.0),
  ('Offline-R-g1','Offline-R-Bahnhof','Garching',48.2000,11.6000),
  ('Offline-R-g2','Offline-R-Platz','GARCHING',48.2400,11.6400),
  ('Offline-R-o1','Offline-R-Ohne',null,48.0,11.0),
  ('Offline-R-o2','Offline-R-Leer','  ',48.0,11.0);

do $$ declare n int; r record; begin
  select count(*) into n from information_schema.columns
   where table_schema='public' and table_name='jobs' and column_name in ('entfernung_km','gekuerzt_am');
  if n is distinct from 2 then raise exception 'Spalten entfernung_km/gekuerzt_am: % von 2 da', n; end if;
  if (select data_type from information_schema.columns where table_schema='public' and table_name='jobs' and column_name='entfernung_km')
       is distinct from 'smallint' then raise exception 'entfernung_km ist nicht smallint'; end if;

  if exists (select 1 from public.ortsverzeichnis where ort = 'neustadt') then
    raise exception 'Neustadt (Haltestellen weit auseinander) darf nicht im Verzeichnis stehen';
  end if;
  select * into r from public.ortsverzeichnis where ort = 'garching';
  if r.ort is null then raise exception 'garching fehlt im Verzeichnis'; end if;
  if abs(r.lat - 48.22) > 1e-9 or abs(r.lon - 11.62) > 1e-9 then raise exception 'garching: Mittelwert % / % statt 48.22 / 11.62', r.lat, r.lon; end if;
  if (select count(*) from public.ortsverzeichnis where ort = 'garching') is distinct from 1 then raise exception 'garching nicht genau einmal'; end if;
  if exists (select 1 from public.ortsverzeichnis where ort is null or btrim(ort) = '') then
    raise exception 'Haltestellen ohne Ort dürfen nicht im Verzeichnis stehen';
  end if;
end $$;

-- Rechte
do $$ declare n int; begin
  set local role anon;
  begin
    select count(*) into n from public.ortsverzeichnis;
    raise exception 'anon liest ortsverzeichnis';
  exception when insufficient_privilege then null;
  end;
  set local role authenticated;
  begin
    select count(*) into n from public.ortsverzeichnis;
    raise exception 'authenticated liest ortsverzeichnis';
  exception when insufficient_privilege then null;
  end;
  set local role service_role;
  select count(*) into n from public.ortsverzeichnis where ort = 'garching';
  if n is distinct from 1 then raise exception 'service_role liest garching nicht (n=%)', n; end if;
  reset role;
end $$;
rollback;
