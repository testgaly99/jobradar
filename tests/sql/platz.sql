-- Nur künstliches lokales Wegwerf-Postgres nach 001-048 und 049 (zweimal); keine echte Datenbank.
-- Probe für public.platz_messen() (049): Schlüssel, Rechenregel belegt = physisch - frei, Größe je Tabelle, TOAST, Rechte.
-- Lokal ist pgstattuple eine Attrappe; echte Rechte/Messwerte von Supabase sind damit nicht geprüft.
\set ON_ERROR_STOP on
begin;
do $$ begin
  if current_database()<>'jobradar_ranking_test'
     or current_setting('jobradar.testdatenbank',true) is distinct from 'nur-kuenstliche-daten'
     or current_setting('jobradar.offline_test',true) is distinct from 'platz' then
    raise exception 'Isolierte persistente Testkennung fehlt';
  end if;
end $$;

insert into public.companies(name,aktiv,fuer_alle) values ('Offline-P-A',true,true);
-- 200 KB kaum komprimierbarer Text: landet sicher im TOAST
insert into public.jobs(id,unternehmen,titel,status,sichtbar,text,erstmals_gesehen)
select 'Offline-P-A:1','Offline-P-A','T','offen',true,
       (select string_agg(md5(i::text || random()::text) || md5(random()::text || i::text), '') from generate_series(1, 3200) i),
       '2026-11-01';

-- (a) Schlüssel und Rechenregel
do $$ declare r jsonb; begin
  r := public.platz_messen();
  if (r->>'frei') is null or (r->>'belegt') is null or (r->>'physisch') is null then  -- null würde alle Vergleiche still bestehen lassen
    raise exception 'physisch/frei/belegt sind null: %', r;
  end if;
  if not (r ? 'physisch' and r ? 'frei' and r ? 'belegt' and r ? 'je_tabelle' and r ? 'gemessen_am') then
    raise exception 'Schlüssel fehlen: %', r;
  end if;
  if (r->>'physisch')::bigint <= 0 then raise exception 'physisch nicht > 0: %', r; end if;
  if (r->>'frei')::bigint < 0 then raise exception 'frei negativ: %', r; end if;
  if (r->>'belegt')::bigint <> (r->>'physisch')::bigint - (r->>'frei')::bigint then
    raise exception 'belegt <> physisch - frei: %', r;
  end if;
  if (r->>'physisch')::bigint < (select sum(pg_database_size(datname)) from pg_database) * 0.99 then
    raise exception 'physisch deckt nicht alle Datenbanken: %', r->>'physisch';
  end if;
  if not r->'je_tabelle' ? 'public.pendel_haltestellen' and to_regclass('public.pendel_haltestellen') is not null then
    raise exception 'pendel_haltestellen fehlt in je_tabelle';
  end if;
end $$;

-- (b) Größe je Tabelle, (c) TOAST gemessen
do $$ declare r jsonb; begin
  r := public.platz_messen();
  if r->'je_tabelle'->'public.jobs'->>'gesamt' <> pg_total_relation_size('public.jobs')::text then
    raise exception 'gesamt(jobs) weicht ab: % <> %', r->'je_tabelle'->'public.jobs'->>'gesamt', pg_total_relation_size('public.jobs');
  end if;
  if r->'je_tabelle'->'public.jobs'->>'toast' is distinct from 'true' then
    raise exception 'toast(jobs) nicht true: %', r->'je_tabelle'->'public.jobs';
  end if;
  if (r->'je_tabelle'->'public.jobs'->>'frei')::bigint is null then raise exception 'frei(jobs) fehlt'; end if;
end $$;

-- (e) Fehlerzweig: Ersatz für die Attrappe (gleiche OUT-Signatur), die für eine per Einstellung gewählte OID wirft.
create or replace function extensions.pgstattuple_approx(reloid regclass,
  out table_len bigint, out scanned_percent float8, out approx_tuple_count bigint, out approx_tuple_len bigint,
  out approx_tuple_percent float8, out dead_tuple_count bigint, out dead_tuple_len bigint, out dead_tuple_percent float8,
  out approx_free_space bigint, out approx_free_percent float8) language plpgsql as $f$
begin
  if reloid::oid::text = current_setting('platz.fehler_oid', true) then raise exception 'Probefehler pgstattuple'; end if;
  table_len := pg_relation_size(reloid); approx_free_space := table_len / 10; dead_tuple_len := 0;
end $f$;
do $$ declare r jsonb; j jsonb; fall text; oid_ text; begin
  foreach fall in array array['haupt','toast'] loop
    select case fall when 'haupt' then c.oid else c.reltoastrelid end::text into oid_ from pg_class c where c.oid = 'public.jobs'::regclass;
    perform set_config('platz.fehler_oid', oid_, true);
    r := public.platz_messen();  -- darf selbst nie scheitern
    j := r->'je_tabelle'->'public.jobs';
    if r->'frei' is distinct from 'null'::jsonb or r->'belegt' is distinct from 'null'::jsonb then
      raise exception 'Fehler (%): frei/belegt nicht JSON-null: %', fall, r;
    end if;
    if (r->>'physisch')::bigint is null or (r->>'physisch')::bigint <= 0 then raise exception 'Fehler (%): physisch fehlt: %', fall, r; end if;
    if j->'frei' is distinct from 'null'::jsonb or j->'toast' is distinct from 'false'::jsonb then
      raise exception 'Fehler (%): jobs-Eintrag falsch: %', fall, j;
    end if;
    if (j->>'gesamt')::bigint <> pg_total_relation_size('public.jobs') then raise exception 'Fehler (%): gesamt fehlt', fall; end if;
  end loop;
  perform set_config('platz.fehler_oid', '', true);
  if (public.platz_messen()->>'frei') is null then raise exception 'Ohne Fehler wieder null'; end if;
end $$;

-- (d) Rechte
do $$ declare rolle text; ok boolean; begin
  foreach rolle in array array['anon','authenticated'] loop
    execute 'set local role ' || rolle;
    ok := false;
    begin perform public.platz_messen();
    exception when insufficient_privilege then ok := true; end;
    execute 'reset role';
    if not ok then raise exception 'Rechte: % darf platz_messen()', rolle; end if;
  end loop;
  foreach rolle in array array['service_role','supabase_read_only_user'] loop
    execute 'set local role ' || rolle;
    if (public.platz_messen()->>'physisch') is null then raise exception 'Rechte: % ohne Ergebnis', rolle; end if;
    execute 'reset role';
  end loop;
end $$;

rollback;
