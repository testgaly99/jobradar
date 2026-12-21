-- Migration 052 (Task 7): public.volltext(jobs) / volltext(stellen_passung) = coalesce(nullif(text,''), Abschnitte nach Format R1, '').
-- Nur künstliches lokales Wegwerf-Postgres nach 001-051 und 052 (zweimal); keine echte Datenbank.
-- Prüft Werte (gleiches Format wie Python als_text), Suchmuster aus web/lib/filter.ts, Gleichheit jobs/stellen_passung, Leck-Probe für Gäste.
\set ON_ERROR_STOP on
begin;
do $$ begin
  if current_database()<>'jobradar_ranking_test'
     or current_setting('jobradar.testdatenbank',true) is distinct from 'nur-kuenstliche-daten'
     or current_setting('jobradar.offline_test',true) is distinct from 'volltext' then
    raise exception 'Isolierte persistente Testkennung fehlt';
  end if;
end $$;

insert into public.companies(name,aktiv,fuer_alle) values ('Offline-V-A',true,true);
insert into public.jobs(id,unternehmen,titel,status,sichtbar,staedte,erstmals_gesehen,text,abschnitte) values
  ('Offline-V-A:1','Offline-V-A','Nur Punkte','offen',true,array['München'],'2026-11-01',null,
     '[{"titel":"","punkte":["Erfahrung mit \"SAP\" und Bürokommunikation"]}]'),
  ('Offline-V-A:2','Offline-V-A','Nur Text','offen',true,array['München'],'2026-11-01','Alter Anzeigentext',null),
  ('Offline-V-A:3','Offline-V-A','Leer','offen',true,array['München'],'2026-11-01',null,'{}'),
  ('Offline-V-A:4','Offline-V-A','Null','offen',true,array['München'],'2026-11-01',null,null),
  ('Offline-V-A:5','Offline-V-A','Mehrere','offen',true,array['München'],'2026-11-01','',
     '[{"titel":"Aufgaben","punkte":["A","B"]},{"titel":"","punkte":["C"]},{"titel":"Leer","punkte":[]},{"titel":null,"punkte":[]},"kaputt",{"titel":"Ohne Liste"}]'),
  ('Offline-V-A:6','Offline-V-A','Beides','offen',true,array['München'],'2026-11-01','Text gewinnt','[{"titel":"X","punkte":["Y"]}]'),
  ('Offline-V-A:7','Offline-V-A','Kein Array','offen',true,array['München'],'2026-11-01',null,'{"titel":"X"}'),
  ('Offline-V-A:8','Offline-V-A','Ganzwort','offen',true,array['München'],'2026-11-01',null,
     '[{"titel":"SAP","punkte":["SAPPHIRE nein","Kenntnisse in SAP"]}]');

do $$ declare v text; begin
  select public.volltext(j) into v from public.jobs j where id='Offline-V-A:1';
  if v is distinct from E'Erfahrung mit "SAP" und Bürokommunikation' then raise exception 'Punkt: volltext = %', v; end if;
  if not (v ilike '%bürokommunikation%' and v ilike '%"sap"%') then raise exception 'Punkt: ilike trifft nicht'; end if;
  if not (v ~* '(^|[^[:alnum:]_])SAP($|[^[:alnum:]_])') then raise exception 'Punkt: Ganzwort-Muster am Anfang trifft nicht'; end if;

  select public.volltext(j) into v from public.jobs j where id='Offline-V-A:2';
  if v is distinct from 'Alter Anzeigentext' then raise exception 'Nur text: volltext = %', v; end if;

  select public.volltext(j) into v from public.jobs j where id='Offline-V-A:3';
  if v is distinct from '' then raise exception 'abschnitte {}: volltext = %', v; end if;
  select public.volltext(j) into v from public.jobs j where id='Offline-V-A:4';
  if v is distinct from '' then raise exception 'text und abschnitte null: volltext = %', v; end if;
  select public.volltext(j) into v from public.jobs j where id='Offline-V-A:7';
  if v is distinct from '' then raise exception 'abschnitte kein Array: volltext = %', v; end if;

  select public.volltext(j) into v from public.jobs j where id='Offline-V-A:5';
  if v is distinct from E'Aufgaben\nA\nB\n\nC\n\nLeer\n\nOhne Liste' then raise exception 'Format R1: volltext = %', replace(v, E'\n', '|'); end if;

  select public.volltext(j) into v from public.jobs j where id='Offline-V-A:6';
  if v is distinct from 'Text gewinnt' then raise exception 'text vor Abschnitten: volltext = %', v; end if;

  select public.volltext(j) into v from public.jobs j where id='Offline-V-A:8';
  if v is distinct from E'SAP\nSAPPHIRE nein\nKenntnisse in SAP' then raise exception 'Ganzwort-Stelle: volltext = %', replace(v, E'\n', '|'); end if;
  if not (v ~* '(^|[^[:alnum:]_])SAP($|[^[:alnum:]_])') then raise exception 'Ganzwort trifft nicht'; end if;
  if 'SAPPHIRE nein' ~* '(^|[^[:alnum:]_])SAP($|[^[:alnum:]_])' then raise exception 'Ganzwort trifft SAPPHIRE'; end if;
end $$;

-- gleiche Werte über die View (stellen_passung)
do $$ declare n int; z int; begin
  select count(*) into z from public.jobs where id like 'Offline-V-A:%';
  select count(*) into n from public.jobs j join public.stellen_passung s on s.id = j.id
   where j.id like 'Offline-V-A:%' and public.volltext(s) is not distinct from public.volltext(j) and public.volltext(s) is not null;
  if z <> 8 or n <> 8 then raise exception 'volltext(stellen_passung) weicht ab: % von % gleich', n, z; end if;
end $$;

-- Rechte: Gäste lesen keinen Anzeigentext (Migration 007) -> auch nicht über volltext
set local role anon;
do $$ begin
  -- ohne Tabellenzugriff, nur das Ausführungsrecht der Funktionen (die Zeilenprobe unten scheitert schon an der Spalte text)
  begin
    perform public.volltext(null::public.jobs);
    raise exception 'anon darf volltext(jobs) ausführen' using errcode='P0002';
  exception when insufficient_privilege then null;
  end;
  begin
    perform public.volltext(null::public.stellen_passung);
    raise exception 'anon darf volltext(stellen_passung) ausführen' using errcode='P0002';
  exception when insufficient_privilege then null;
  end;
  begin
    perform public.volltext(j) from public.jobs j limit 1;
    raise exception 'anon liest volltext' using errcode='P0002';
  exception when insufficient_privilege then null;
  end;
  begin
    perform public.volltext(s) from public.stellen_passung s limit 1;
    raise exception 'anon liest volltext(stellen_passung)' using errcode='P0002';
  exception when insufficient_privilege then null;
  end;
end $$;
reset role;
set local role authenticated;
do $$ begin perform public.volltext(j) from public.jobs j limit 1; end $$;
reset role;
set local role service_role;
do $$ declare n int; begin
  select count(*) into n from public.jobs j where public.volltext(j) ilike '%bürokommunikation%';
  if n <> 1 then raise exception 'service_role: Suche findet % statt 1', n; end if;
end $$;
reset role;
rollback;
