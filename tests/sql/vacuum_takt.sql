-- Migration 062 (VACUUM-Takt): nur isolierte lokale Testdatenbank. Niemals mit der Live-Datenbank verbinden.
\set ON_ERROR_STOP on
do $$ begin
  if pg_catalog.current_database() <> 'jobradar_ranking_test'
     or pg_catalog.current_setting('jobradar.testdatenbank', true) is distinct from 'nur-kuenstliche-daten'
     or pg_catalog.current_setting('jobradar.offline_test', true) is distinct from 'vacuum_takt' then
    raise exception 'Nur für ausdrücklich eingerichtete isolierte Testdatenbank';
  end if;
end $$;
-- @nach-migration
do $$ begin
  if current_setting('jobradar.vacuum_takt', true) is distinct from 'FEHLT: pg_cron nicht verfügbar' then
    raise exception 'Ersatzzweig ohne pg_cron nicht durchlaufen';
  end if;
end $$;
