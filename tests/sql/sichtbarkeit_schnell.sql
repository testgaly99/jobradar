-- Nur künstliches lokales Wegwerf-Postgres nach 043 (zweimal); keine echte Datenbank. Gleiche Sichtbarkeit wie 016, nur schneller.
\set ON_ERROR_STOP on
begin;
do $$ begin
  if current_database()<>'jobradar_ranking_test'
     or current_setting('jobradar.testdatenbank',true) is distinct from 'nur-kuenstliche-daten'
     or current_setting('jobradar.offline_test',true) is distinct from 'sichtbarkeit' then
    raise exception 'Isolierte persistente Testkennung fehlt';
  end if;
end $$;
insert into auth.users(id) values ('00000000-0000-4000-8000-000000004301'),('00000000-0000-4000-8000-000000004302');
insert into public.companies(name,aktiv,fuer_alle) values ('Offline-7-Oeffentlich',true,true),('Offline-7-Privat',true,false);
insert into public.jobs(id,unternehmen,titel,status,sichtbar,erstmals_gesehen) values
  ('Offline-7-Oeffentlich:1','Offline-7-Oeffentlich','Analyst','offen',true,'2026-11-01'),
  ('Offline-7-Privat:1','Offline-7-Privat','Analyst','offen',true,'2026-11-01'),
  ('Offline-7-Privat:2','Offline-7-Privat','Analyst','offen',false,'2026-11-01');
insert into public.firmen_sichtbar(unternehmen,owner_id) values ('Offline-7-Privat','00000000-0000-4000-8000-000000004301');
insert into public.applications(owner_id,job_id,firma,titel) values ('00000000-0000-4000-8000-000000004301','Offline-7-Privat:2','Offline-7-Privat','Analyst');

select set_config('request.jwt.claim.sub','00000000-0000-4000-8000-000000004301',true);
set local role authenticated;
do $$ declare n int; begin
  select count(*) into n from public.companies where name like 'Offline-7-%';
  if n<>2 then raise exception 'Konto 4301 sieht % statt 2 Firmen (eigene private Firma freigeschaltet)', n; end if;
  select count(*) into n from public.jobs where unternehmen like 'Offline-7-%';
  if n<>3 then raise exception 'Konto 4301 sieht % statt 3 Stellen (unsichtbare Stelle nur über eigene Bewerbung)', n; end if;
end $$;
reset role;
select set_config('request.jwt.claim.sub','00000000-0000-4000-8000-000000004302',true);
set local role authenticated;
do $$ declare n int; begin
  select count(*) into n from public.companies where name like 'Offline-7-%';
  if n<>1 then raise exception 'Konto 4302 sieht % statt 1 Firma (private Firma fremd)', n; end if;
  select count(*) into n from public.jobs where unternehmen like 'Offline-7-%';
  if n<>1 then raise exception 'Konto 4302 sieht % statt 1 Stelle', n; end if;
end $$;
reset role;
select set_config('request.jwt.claim.sub','',true);
set local role anon;
do $$ declare n int; begin
  begin
    perform public.sichtbare_firmen();
    raise exception 'anon darf sichtbare_firmen() aufrufen' using errcode='P0002';
  exception when insufficient_privilege then null; end;
  select count(*) into n from public.jobs where unternehmen like 'Offline-7-%';
  if n<>1 then raise exception 'Gast sieht % statt 1 Stelle (nur öffentliche Firma, nur sichtbar)', n; end if;
end $$;
reset role;
rollback;
