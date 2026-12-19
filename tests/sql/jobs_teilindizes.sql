-- Nur künstliches lokales Wegwerf-Postgres nach 046 (zweimal); keine echte Datenbank. Prüft: 4 Teilindizes, Planer nutzt sie.
\set ON_ERROR_STOP on
begin;
do $$ begin
  if current_database()<>'jobradar_ranking_test'
     or current_setting('jobradar.testdatenbank',true) is distinct from 'nur-kuenstliche-daten'
     or current_setting('jobradar.offline_test',true) is distinct from 'jobs-teilindizes' then
    raise exception 'Isolierte persistente Testkennung fehlt';
  end if;
end $$;
do $$ declare n int; begin
  select count(*) into n from pg_indexes where schemaname='public' and tablename='jobs'
    and indexname in ('jobs_offen_id_idx','jobs_nein_sichtbar_idx','jobs_ohne_deutsch_idx','jobs_titel_offen_idx');
  if n<>4 then raise exception 'erwartet 4 Indizes, gefunden %', n; end if;
end $$;

insert into public.companies(name,aktiv,fuer_alle) values ('Offline-9-Firma',true,true);
-- Mischung: g%20=0: 100 offene, 1.900 geschlossene Zeilen, studium nein/ja/null, mit/ohne deutsch, damit Teilindizes klein sind.
insert into public.jobs(id,unternehmen,titel,status,sichtbar,erstmals_gesehen,studium,ki_modell,steckbrief)
select 'Offline-9-Firma:'||lpad(g::text,5,'0'), 'Offline-9-Firma', 'Analyst',
       case when g%20=0 then 'offen' else 'geschlossen' end,
       g%40<>0,
       '2026-11-01',
       case g%3 when 0 then 'nein' when 1 then 'ja' else null end,
       case when g%7=0 then 'titel' else null end,
       case when g%11=0 then '{"deutsch":"B2"}'::jsonb else '{}'::jsonb end
from generate_series(1,2000) g;
analyze public.jobs;
set local enable_seqscan = off;

create function pg_temp.plan(q text) returns text language plpgsql as $$
declare r text; t text := '';
begin for r in execute 'explain '||q loop t := t||r||E'\n'; end loop; return t; end $$;

do $$ declare p text; begin
  p := pg_temp.plan($q$select id, abschnitte from public.jobs where status = 'offen' and id > '' order by id limit 1000$q$);
  if p not like '%jobs_offen_id_idx%' then raise exception 'Keyset-Seite nutzt jobs_offen_id_idx nicht: %', p; end if;
  p := pg_temp.plan($q$select id from public.jobs j where j.studium = 'nein' and j.status = 'offen' and j.sichtbar$q$);
  if p not like '%jobs_nein_sichtbar_idx%' then raise exception 'nein_ausblenden nutzt jobs_nein_sichtbar_idx nicht: %', p; end if;
  p := pg_temp.plan($q$select id,text,abschnitte,steckbrief from public.jobs where status = 'offen' and text <> '' and (steckbrief -> 'deutsch') is null order by id limit 1000$q$);
  if p not like '%jobs_ohne_deutsch_idx%' then raise exception 'stellen_ohne_deutsch nutzt jobs_ohne_deutsch_idx nicht: %', p; end if;
  p := pg_temp.plan($q$select id,titel,unternehmen from public.jobs where status = 'offen' and sichtbar = true and studium is null and ki_modell is null and text <> '' order by id limit 1000$q$);
  if p not like '%jobs_titel_offen_idx%' then raise exception 'titel_kandidaten nutzt jobs_titel_offen_idx nicht: %', p; end if;
end $$;
rollback;
