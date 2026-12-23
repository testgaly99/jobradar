-- Migration 056 Teil A (Task 12): Spalten jobs.entfernung_km / gekuerzt_am und Ansicht ortsverzeichnis; Teil B (Task 13): Platzwart.
-- Nur künstliches lokales Wegwerf-Postgres nach 001-055 und 056 (zweimal); keine echte Datenbank.
-- Teil B: Schwellen relativ zur gemessenen Größe; kürzt genau 300 km und 50 km (nicht 600 km mit Bewerbung, remote, unbekannt), Rechte;
-- leere Abschnitte ('[]', 'null') mit text '' sind nie Kandidat (Inhaltsprüfung per pg_column_size, Final-Review I3).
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

-- ===== Teil B: Platzwart =====
insert into auth.users(id) values ('00000000-0000-4000-8000-000000005b01');
insert into public.companies(name,aktiv,fuer_alle) values ('Offline-R-F',true,true);
insert into public.jobs(id,unternehmen,titel,status,sichtbar,remote,entfernung_km,erstmals_gesehen,text,text_hash,abschnitte,steckbrief,anforderungsliste,anforderungs_hash,ki,ki_hash)
select 'Offline-R-F:'||k, 'Offline-R-F', 'Titel '||k, 'offen', true, r, km, '2026-11-01', repeat(md5(k), n), 'th-'||k,
       '[{"titel":"A","punkte":["x"]}]'::jsonb, '{"a":1}'::jsonb, '["Anf"]'::jsonb, 'ah-'||k, '{"s":"ki"}'::jsonb, 'kh-'||k
from (values ('600',false,600,5),('300',false,300,5),('50',false,50,4),('rem',true,700,3),('unb',false,null,3)) v(k,r,km,n);
insert into public.applications(owner_id,job_id,status) values ('00000000-0000-4000-8000-000000005b01','Offline-R-F:600','beworben');

do $$ declare m jsonb; b bigint; g300 bigint; res jsonb; j public.jobs; ids text;
begin
  m := public.platz_messen();
  b := (m->>'belegt')::bigint;
  if b is null then raise exception 'platz_messen liefert kein belegt: %', m; end if;

  -- belegt <= Auslöser und p_weiter = false: nichts gekürzt
  res := public.platzwart(false, 2000, b, b - 1000000000);
  if (res->>'gekuerzt')::int is distinct from 0 or (res->>'weiter')::boolean is distinct from false
     or exists (select 1 from public.jobs where gekuerzt_am is not null) then
    raise exception 'unter dem Auslöser wurde gekürzt: %', res;
  end if;

  -- Hauptfall: Bedarf = Größe der 300-km-Stelle + 1 -> 300 km und 50 km fallen, der Rest bleibt
  select pg_column_size(text) + pg_column_size(abschnitte) into g300 from public.jobs where id = 'Offline-R-F:300';
  if g300 is null then raise exception '300-km-Stelle ohne Größe'; end if;
  res := public.platzwart(false, 2000, b - 1, b - g300 - 1);
  if (res->>'gekuerzt')::int is distinct from 2 then raise exception 'gekuerzt statt 2: %', res; end if;
  if (res->>'grenze_km')::int is distinct from 50 then raise exception 'grenze_km statt 50: %', res; end if;
  if (res->>'weiter')::boolean is distinct from false then raise exception 'weiter statt false (Bedarf gedeckt): %', res; end if;
  select string_agg(id, ',' order by id) into ids from public.jobs where id like 'Offline-R-F:%' and gekuerzt_am = current_date;
  if ids is distinct from 'Offline-R-F:300,Offline-R-F:50' then raise exception 'gekürzt wurden: %', ids; end if;
  select * into j from public.jobs where id = 'Offline-R-F:300';
  if j.text is not null or j.abschnitte is not null then raise exception '300: Text/Abschnitte nicht leer'; end if;
  if j.titel is distinct from 'Titel 300' or j.steckbrief is distinct from '{"a":1}'::jsonb or j.anforderungsliste is distinct from '["Anf"]'::jsonb
     or j.anforderungs_hash is distinct from 'ah-300' or j.ki is distinct from '{"s":"ki"}'::jsonb or j.ki_hash is distinct from 'kh-300'
     or j.text_hash is distinct from 'th-300' or j.entfernung_km is distinct from 300::smallint then
    raise exception '300: andere Felder verändert: %', to_jsonb(j);
  end if;
  if (select count(*) from public.jobs where id in ('Offline-R-F:600','Offline-R-F:rem','Offline-R-F:unb')
        and gekuerzt_am is null and text is not null and abschnitte is not null) is distinct from 3 then
    raise exception '600 (Bewerbung), remote oder unbekannt wurden angefasst';
  end if;

  -- p_max_zeilen = 1 mit p_weiter = true unter dem Auslöser: höchstens eine Zeile (remote vor unbekannt: gleiche Rangzahl 0, id)
  res := public.platzwart(true, 1, b + 1000000000000, b - 1000000000);
  if (res->>'gekuerzt')::int is distinct from 1 or (res->>'weiter')::boolean is distinct from true then
    raise exception 'p_max_zeilen=1: gekürzt statt 1 oder weiter nicht true: %', res;
  end if;
  if (select gekuerzt_am from public.jobs where id = 'Offline-R-F:rem') is null
     or (select gekuerzt_am from public.jobs where id = 'Offline-R-F:unb') is not null then
    raise exception 'Reihenfolge remote/unbekannt falsch';
  end if;
end $$;

-- Inhalt ohne Entpacken (Final-Review I3): '[]' bzw. 'null' mit text '' sind nie Kandidat, ein Abschnitt (text null) schon.
insert into public.jobs(id,unternehmen,titel,status,sichtbar,remote,entfernung_km,erstmals_gesehen,text,abschnitte) values
  ('Offline-R-F:leer','Offline-R-F','Titel leer','offen',true,false,900,'2026-11-01','','[]'),
  ('Offline-R-F:njs','Offline-R-F','Titel njs','offen',true,false,850,'2026-11-01','','null'),
  ('Offline-R-F:abs','Offline-R-F','Titel abs','offen',true,false,800,'2026-11-01',null,'[{"titel":"A","punkte":["x"]}]');

do $$ declare b bigint; res jsonb; begin
  b := (public.platz_messen()->>'belegt')::bigint;
  res := public.platzwart(true, 2000, b + 1000000000000, b - 1000000000);  -- Bedarf riesig: jeder Kandidat fällt
  if exists (select 1 from public.jobs where id in ('Offline-R-F:leer','Offline-R-F:njs') and gekuerzt_am is not null) then
    raise exception 'leere Abschnitte ([] bzw. null) mit text '''' wurden als Inhalt gekürzt: %', res;
  end if;
  if (select gekuerzt_am from public.jobs where id = 'Offline-R-F:abs') is null then
    raise exception 'Stelle mit einem Abschnitt (text null) wurde nicht gekürzt: %', res;
  end if;
  if (res->>'nichts_mehr')::boolean is distinct from true then
    raise exception 'nichts_mehr statt true (leere Stelle zählt als Rest): %', res;
  end if;
end $$;

-- Rechte
do $$ declare r jsonb; begin
  set local role anon;
  begin
    perform public.platzwart();
    raise exception 'anon ruft platzwart auf';
  exception when insufficient_privilege then null;
  end;
  set local role authenticated;
  begin
    perform public.platzwart();
    raise exception 'authenticated ruft platzwart auf';
  exception when insufficient_privilege then null;
  end;
  set local role service_role;
  r := public.platzwart(false, 1, 1000000000000, 0);
  if r is null or (r->>'gekuerzt')::int is distinct from 0 then raise exception 'service_role: %', r; end if;
  reset role;
end $$;
rollback;
