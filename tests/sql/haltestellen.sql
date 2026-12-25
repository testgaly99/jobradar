-- Nur künstliches lokales Wegwerf-Postgres nach 001-049 und 050/051 (zweimal); keine echte Datenbank.
-- Probe für Migration 051: gleichnamige Haltestellen (gleicher name, ort, Zelle floor(lat*100)/floor(lon*100)) werden zusammengefasst.
-- Daten-Migration: Probedaten stehen vor der Markierung und werden vom Helfer VOR 051 fest eingespielt.
\set ON_ERROR_STOP on
do $$ begin
  if current_database()<>'jobradar_ranking_test'
     or current_setting('jobradar.testdatenbank',true) is distinct from 'nur-kuenstliche-daten'
     or current_setting('jobradar.offline_test',true) is distinct from 'haltestellen' then
    raise exception 'Isolierte persistente Testkennung fehlt';
  end if;
end $$;

insert into auth.users(id) values
  ('00000000-0000-4000-8000-000000006001'),('00000000-0000-4000-8000-000000006002'),
  ('00000000-0000-4000-8000-000000006003');

insert into public.pendel_haltestellen(id,name,ort,lat,lon) values
  -- G1: gleiche Gruppe, keine Referenz → kleinere ID bleibt
  ('Offline-H-b0','Offline-H-Markt','München',48.0010,11.0010),
  ('Offline-H-a1','Offline-H-Markt','München',48.0020,11.0020),
  -- G2: größere ID ist in pendel_start → sie bleibt
  ('Offline-H-c1','Offline-H-Platz','München',48.0010,11.0010),
  ('Offline-H-d0','Offline-H-Platz','München',48.0020,11.0020),
  -- G3: gleicher Name, anderer Ort → beide
  ('Offline-H-e1','Offline-H-Ring','Augsburg',48.0010,11.0010),
  ('Offline-H-e2','Offline-H-Ring','Ulm',48.0010,11.0010),
  -- G4: andere Zelle (lat) und andere Zelle (lon) → alle drei
  ('Offline-H-f1','Offline-H-Tor','München',48.0010,11.0010),
  ('Offline-H-f2','Offline-H-Tor','München',48.0110,11.0010),
  ('Offline-H-f3','Offline-H-Tor','München',48.0010,11.0110),
  -- G5: ort null wie '' → eine bleibt (kleinere ID)
  ('Offline-H-h2','Offline-H-Bahnhof',null,48.0010,11.0010),
  ('Offline-H-h1','Offline-H-Bahnhof','',48.0020,11.0020),
  -- G6: zwei Mitglieder von zwei Konten gewählt → beide bleiben, der unbenutzte geht
  ('Offline-H-i0','Offline-H-Allee','München',48.0010,11.0010),
  ('Offline-H-i1','Offline-H-Allee','München',48.0010,11.0010),
  ('Offline-H-i2','Offline-H-Allee','München',48.0010,11.0010),
  -- G7: Bytereihenfolge: 'Z' (0x5A) kommt vor 'a' (0x61), anders als in der Sprachsortierung
  ('Offline-H-a9','Offline-H-Weg','München',48.0010,11.0010),
  ('Offline-H-Z9','Offline-H-Weg','München',48.0010,11.0010);

insert into public.pendel_start(owner_id,haltestelle_id,haltestelle_name,lat,lon) values
  ('00000000-0000-4000-8000-000000006001','Offline-H-d0','Offline-H-Platz',48.0020,11.0020),
  ('00000000-0000-4000-8000-000000006002','Offline-H-i1','Offline-H-Allee',48.0010,11.0010),
  ('00000000-0000-4000-8000-000000006003','Offline-H-i2','Offline-H-Allee',48.0010,11.0010);

-- @nach-migration
begin;

do $$ declare ids text[]; begin
  select coalesce(array_agg(id order by id collate "C"), '{}') into ids from public.pendel_haltestellen where id like 'Offline-H-%';
  if ids is distinct from array['Offline-H-Z9','Offline-H-a1','Offline-H-d0','Offline-H-e1','Offline-H-e2',
                                'Offline-H-f1','Offline-H-f2','Offline-H-f3','Offline-H-h1','Offline-H-i1','Offline-H-i2'] then
    raise exception 'Haltestellen nach 051 falsch: %', ids;
  end if;
  -- pendel_start unverändert
  if (select count(*) from public.pendel_start where haltestelle_id like 'Offline-H-%') is distinct from 3::bigint then
    raise exception 'pendel_start verändert';
  end if;
  if exists (select 1 from public.pendel_start s where s.haltestelle_id like 'Offline-H-%'
             and not exists (select 1 from public.pendel_haltestellen h where h.id = s.haltestelle_id)) then
    raise exception 'pendel_start zeigt auf gelöschte Haltestelle';
  end if;
end $$;

rollback;
