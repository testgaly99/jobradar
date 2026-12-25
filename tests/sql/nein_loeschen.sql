-- Nur künstliches lokales Wegwerf-Postgres nach 001-052 und 053 (zweimal); keine echte Datenbank.
-- Probe für Migration 053: „nein“ löschen (nein_loeschen), kurzer Schlüssel (abdruck), verworfene_seiten, whitelist_setzen.
-- Daten-Migration: der Altbestand in verworfene_stellen steht vor der Markierung und wird vom Helfer VOR 053 fest eingespielt.
\set ON_ERROR_STOP on
do $$ begin
  if current_database()<>'jobradar_ranking_test'
     or current_setting('jobradar.testdatenbank',true) is distinct from 'nur-kuenstliche-daten'
     or current_setting('jobradar.offline_test',true) is distinct from 'nein_loeschen' then
    raise exception 'Isolierte persistente Testkennung fehlt';
  end if;
end $$;

-- Altbestand in alter Form; 053 muss ihn als Fingerabdruck übernehmen (neuestes Datum je Schlüssel)
insert into public.verworfene_stellen(firma, ext_id, verworfen_am) values ('F', 'x/2', date '2026-11-01');

-- @nach-migration
begin;

create function pg_temp.pruefe(ok boolean, hinweis text) returns void
language plpgsql as $$ begin
  if ok is distinct from true then raise exception 'Fehlgeschlagen: %', hinweis; end if;
end $$;

do $$ begin
  -- Fingerabdruck: feste Werte, gleich wie Python (tests/test_db.py::test_abdruck_wie_sql)
  perform pg_temp.pruefe(public.abdruck('beispiel/123') = 1621676215457214811, 'abdruck beispiel/123');
  perform pg_temp.pruefe(public.abdruck('stelle-ä-ß/9') = 100996587435297642, 'abdruck stelle-ä-ß/9');
  perform pg_temp.pruefe(public.abdruck('x/2') = -8143269266934118851, 'abdruck x/2');
  -- Altbestand übernommen, Datum erhalten
  perform pg_temp.pruefe((select verworfen_am from public.verworfene_seiten where firma = 'F' and schluessel = -8143269266934118851)
                         = date '2026-11-01', 'Altbestand (F, x/2) fehlt oder falsches Datum in verworfene_seiten');
  perform pg_temp.pruefe((select count(*) from public.verworfene_seiten where firma = 'F') = 1, 'genau ein Altbestand-Eintrag für F');
end $$;

insert into auth.users(id) values ('00000000-0000-4000-8000-000000009001');
insert into public.companies(name, aktiv) values ('Offline-N-A', true), ('Offline-N-W', true), ('Offline-N-G', true);
insert into public.jobs(id, unternehmen, titel, studium, status, sichtbar) values
  ('Offline-N-A:weg',     'Offline-N-A', 'weg',       'nein', 'offen',       true),   -- wird gelöscht
  ('Offline-N-A:bew',     'Offline-N-A', 'mit Bew.',  'nein', 'offen',       true),   -- Bewerbung: bleibt, ausgeblendet
  ('Offline-N-A:ja',      'Offline-N-A', 'ja',        'ja',   'offen',       true),   -- bleibt
  ('Offline-N-A:zu',      'Offline-N-A', 'geschl.',   'nein', 'geschlossen', false),  -- nicht offen: bleibt
  ('fremd/7',             'Offline-N-A', 'Präfix',    'nein', 'offen',       true),   -- fremdes Präfix: bleibt, ausgeblendet
  ('Offline-N-A:dub',     'Offline-N-A', 'Dublette',  'ja',   'offen',       true),
  ('Offline-N-W:wl',      'Offline-N-W', 'Whitelist', 'nein', 'offen',       true);   -- Whitelist: bleibt sichtbar
update public.jobs set dublette_von = 'Offline-N-A:weg' where id = 'Offline-N-A:dub';
update public.companies set whitelist = true where name = 'Offline-N-W';
insert into public.applications(owner_id, job_id, status) values ('00000000-0000-4000-8000-000000009001', 'Offline-N-A:bew', 'beworben');
insert into public.cv_ergebnisse(owner_id, job_id, weg, empfohlen, geprueft, anforderungen, anforderungs_hash, cv_hashes)
  values ('00000000-0000-4000-8000-000000009001', 'Offline-N-A:weg', 'claude', '{}', '{}', '[]', 'ah', '{}');

do $$ declare n integer; begin
  n := public.nein_loeschen();
  perform pg_temp.pruefe(n = 1, 'nein_loeschen meldet genau 1 gelöschte Stelle, war ' || coalesce(n::text, 'null'));
  perform pg_temp.pruefe(not exists (select 1 from public.jobs where id = 'Offline-N-A:weg'), 'nein ohne Bewerbung muss gelöscht sein');
  perform pg_temp.pruefe(exists (select 1 from public.verworfene_seiten where firma = 'Offline-N-A'
                                 and schluessel = public.abdruck('weg') and verworfen_am = current_date),
                         'verworfene_seiten braucht abdruck(ext_id) mit heutigem Datum');
  perform pg_temp.pruefe((select count(*) from public.verworfene_seiten where firma = 'Offline-N-A') = 1, 'nur die gelöschte Stelle wird gemerkt');
  perform pg_temp.pruefe(not exists (select 1 from public.cv_ergebnisse where job_id = 'Offline-N-A:weg'), 'cv_ergebnisse der gelöschten Stelle weg');
  perform pg_temp.pruefe((select dublette_von is null from public.jobs where id = 'Offline-N-A:dub'), 'Dublette zeigt nach dem Löschen auf null');
  perform pg_temp.pruefe((select sichtbar is distinct from true from public.jobs where id = 'Offline-N-A:bew'), 'nein mit Bewerbung bleibt, sichtbar = false');
  perform pg_temp.pruefe(exists (select 1 from public.jobs where id = 'Offline-N-A:bew'), 'nein mit Bewerbung darf nicht gelöscht werden');
  perform pg_temp.pruefe((select sichtbar is distinct from true from public.jobs where id = 'fremd/7'), 'fremdes Präfix: bleibt, ausgeblendet');
  perform pg_temp.pruefe((select sichtbar from public.jobs where id = 'Offline-N-W:wl') is not distinct from true, 'Whitelist-Firma bleibt sichtbar');
  perform pg_temp.pruefe((select sichtbar from public.jobs where id = 'Offline-N-A:ja') is not distinct from true, 'ja bleibt sichtbar');
  perform pg_temp.pruefe(exists (select 1 from public.jobs where id = 'Offline-N-A:zu'), 'geschlossene nein-Stelle bleibt');
  perform pg_temp.pruefe(public.nein_loeschen() = 0, 'zweiter Aufruf löscht nichts mehr');
end $$;

-- whitelist_setzen löscht nur die Einträge der Firma
insert into public.verworfene_seiten(firma, schluessel) values ('Offline-N-G', 1), ('Offline-N-G', 2);
do $$ begin
  perform public.whitelist_setzen('Offline-N-G', true);
  perform pg_temp.pruefe(not exists (select 1 from public.verworfene_seiten where firma = 'Offline-N-G'), 'Whitelist an: Einträge der Firma gelöscht');
  perform pg_temp.pruefe(exists (select 1 from public.verworfene_seiten where firma = 'F') and exists (select 1 from public.verworfene_seiten where firma = 'Offline-N-A'),
                         'Whitelist an: Einträge anderer Firmen bleiben');
  insert into public.verworfene_seiten(firma, schluessel) values ('Offline-N-G', 3);
  perform public.whitelist_setzen('Offline-N-G', false);
  perform pg_temp.pruefe(exists (select 1 from public.verworfene_seiten where firma = 'Offline-N-G'), 'Whitelist aus: Einträge bleiben');
end $$;

-- Indexe für die Fremdschlüssel-Aktionen (sonst voller Scan je gelöschter Stelle)
do $$ declare i text; begin
  foreach i in array array['jobs_dublette_von_idx','cv_ergebnisse_job_id_idx','pendelzeiten_job_id_idx','digest_versand_job_id_idx'] loop
    perform pg_temp.pruefe(exists (select 1 from pg_indexes where schemaname = 'public' and indexname = i), 'Index fehlt: ' || i);
  end loop;
end $$;

-- Rechte: nein_loeschen nur für service_role; Tabelle für anon/authenticated gesperrt
do $$ declare r text; begin
  foreach r in array array['anon','authenticated'] loop
    execute format('set local role %I', r);
    begin
      perform public.nein_loeschen();
      reset role;
      raise exception '% darf nein_loeschen (Rechte offen)', r using errcode = 'P0002';
    exception when insufficient_privilege then reset role;
    end;
    execute format('set local role %I', r);
    begin
      perform 1 from public.verworfene_seiten;
      reset role;
      raise exception '% darf verworfene_seiten lesen (Rechte offen)', r using errcode = 'P0002';
    exception when insufficient_privilege then reset role;
    end;
  end loop;
end $$;

rollback;
