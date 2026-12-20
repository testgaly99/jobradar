-- Nur künstliches lokales Wegwerf-Postgres nach 047 (zweimal; 045 vorher); keine echte Datenbank. Gäste sehen keine Dubletten (Q869).
\set ON_ERROR_STOP on
begin;
do $$ begin
  if current_database()<>'jobradar_ranking_test'
     or current_setting('jobradar.testdatenbank',true) is distinct from 'nur-kuenstliche-daten'
     or current_setting('jobradar.offline_test',true) is distinct from 'dubletten' then
    raise exception 'Isolierte persistente Testkennung fehlt';
  end if;
end $$;
insert into public.companies(name,aktiv,fuer_alle) values ('Offline-6-A',true,true);
insert into public.jobs(id,unternehmen,titel,status,sichtbar,staedte,erstmals_gesehen) values
  ('Offline-6-A:1','Offline-6-A','Analyst','offen',true,array['München'],'2026-11-01'),
  ('Offline-6-A:2','Offline-6-A','Analyst','offen',true,array['Berlin'],'2026-11-02');
update public.jobs set dublette_von='Offline-6-A:1' where id='Offline-6-A:2';
-- Q953: Haupteintrag München, Dublette Berlin; die Gruppe trägt beide Städte (wie der Abgleich der Pipeline sie setzt).
insert into public.companies(name,aktiv,fuer_alle) values ('Offline-6-B',true,true);
insert into public.jobs(id,unternehmen,titel,status,sichtbar,staedte,erstmals_gesehen) values
  ('Offline-6-B:1','Offline-6-B','Controller','offen',true,array['München'],'2026-11-01'),
  ('Offline-6-B:2','Offline-6-B','Controller','offen',true,array['Berlin'],'2026-11-02');
update public.jobs set dublette_von='Offline-6-B:1' where id='Offline-6-B:2';
update public.jobs set gruppe_staedte=array['München','Berlin'] where id='Offline-6-B:1';

select set_config('request.jwt.claim.sub','',true);  -- Gäste haben keine Kennung
set local role anon;
do $$ declare n int; f jsonb; begin
  select count(*) into n from public.jobs where unternehmen='Offline-6-A' and dublette_von is null;  -- der Web-Filter des Gastes
  if n<>1 then raise exception 'Gast-Filter dublette_von is null liefert % statt 1', n; end if;
  f := public.facetten();
  if (f->'firma'->>'Offline-6-A')::int<>1 then raise exception 'Gast-Facette zählt Dubletten mit: %', f->'firma'->>'Offline-6-A'; end if;
  -- Q953: Gast-Filter "Berlin" (wie web/lib/stellen.ts: staedte ODER gruppe_staedte, nur Haupteinträge) findet B:1 über die Gruppe
  select count(*) into n from public.jobs where unternehmen='Offline-6-B' and dublette_von is null
    and (staedte && array['Berlin'] or gruppe_staedte && array['Berlin']);
  if n<>1 then raise exception 'Gast-Stadtfilter Berlin findet % statt 1 (Haupteintrag München, Dublette Berlin)', n; end if;
  if (f->'stadt'->>'Berlin')::int is distinct from 1 then raise exception 'Gast-Facette Berlin zählt % statt 1', f->'stadt'->>'Berlin'; end if;
  if (f->'stadt'->>'München')::int is distinct from 2 then raise exception 'Gast-Facette München zählt % statt 2', f->'stadt'->>'München'; end if;
  begin
    perform f_gehalt_min from public.jobs limit 1;
    raise exception 'anon liest weiterhin gesperrte Spalten' using errcode='P0002';
  exception when insufficient_privilege then null; end;
end $$;
reset role;
rollback;
