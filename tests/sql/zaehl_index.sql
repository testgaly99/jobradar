-- Migration 061 (Zählindex + Städte-Schreibweise): nur isolierte lokale Testdatenbank (Helfer .pruefung/platz_pg_review.py spielt 001-048 einmal,
-- >= 049 zweimal ein). Niemals mit der Live-Datenbank verbinden. Der Teil vor „@nach-migration“ läuft VOR 049-061 (Probedaten für den Datenfix
-- von 061 und bleiben im Wegwerf-Cluster); der Rest läuft danach in einer Transaktion und wird zurückgerollt.
\set ON_ERROR_STOP on
do $$ begin
  if pg_catalog.current_database() <> 'jobradar_ranking_test'
     or pg_catalog.current_setting('jobradar.testdatenbank', true) is distinct from 'nur-kuenstliche-daten'
     or pg_catalog.current_setting('jobradar.offline_test', true) is distinct from 'zaehl_index' then
    raise exception 'Nur für ausdrücklich eingerichtete isolierte Testdatenbank';
  end if;
end $$;
insert into public.companies(name, aktiv, fuer_alle) values ('ZI-Offen', true, true), ('ZI-Intern', true, false);
-- Großschreibung wie live (Costco „BERLIN“, Bouygues „HAMBURG“/„FRANKFURT“): Mischfall, geschlossene Stelle, eine saubere Zeile.
insert into public.jobs(id, unternehmen, titel, status, sichtbar, erstmals_gesehen, staedte) values
  ('ZI-Offen:gross', 'ZI-Offen', 'Großschreibung', 'offen', true, current_date, array['BERLIN', 'Hamburg', 'FRANKFURT']),
  ('ZI-Offen:zu', 'ZI-Offen', 'Geschlossen', 'geschlossen', true, current_date, array['HAMBURG']),
  ('ZI-Offen:sauber', 'ZI-Offen', 'Sauber', 'offen', true, current_date, array['München', 'Köln']);
-- Gruppenspalte (live 3 Zeilen „BERLIN“ in gruppe_staedte): eigene Anweisung in 061.
insert into public.jobs(id, unternehmen, titel, status, sichtbar, erstmals_gesehen, staedte, gruppe_staedte) values
  ('ZI-Offen:gruppe', 'ZI-Offen', 'Gruppe', 'offen', true, current_date, array['Köln'], array['BERLIN', 'Köln']);
-- @nach-migration
begin;
create function pg_temp.pruefe(ok boolean, hinweis text) returns void
language plpgsql as $$ begin
  if ok is distinct from true then raise exception 'Fehlgeschlagen: %', hinweis; end if;
end $$;

-- ---------- 1. Objekt: Teilindex über offene sichtbare Haupteinträge mit allen Filterspalten (32 = Höchstzahl je Index) ----------
select pg_temp.pruefe(exists(select 1 from pg_indexes where schemaname = 'public' and indexname = 'jobs_offen_zaehl_idx'
  and indexdef like '%USING btree (unternehmen) INCLUDE (%' and indexdef like '%dublette_von IS NULL%' and indexdef like '%offen%'),
  'Index jobs_offen_zaehl_idx fehlt, falscher Schlüssel oder nicht partiell');
select pg_temp.pruefe((select indnatts = 32 and indnkeyatts = 1 and indisvalid from pg_index where indexrelid = 'public.jobs_offen_zaehl_idx'::regclass),
  'Index jobs_offen_zaehl_idx: 1 Schlüssel + 31 Zusatzspalten erwartet');
select pg_temp.pruefe((select array_agg(a.attname::text) from pg_attribute a where a.attrelid = 'public.jobs_offen_zaehl_idx'::regclass and a.attnum > 0)
  @> array['unternehmen', 'id', 'status', 'sichtbar', 'dublette_von', 'titel', 'staedte', 'gruppe_staedte', 'remote', 'gruppe_remote', 'land',
           'erfahrungslevel', 'arbeitsmodell', 'vertragsart', 'abteilung', 'deutsch_stufe', 'erstmals_gesehen', 'f_abschluss', 'f_erfahrung',
           'f_fuehrung', 'f_vertrieb', 'f_gehalt_max', 'f_schaetz_max', 'f_befristet', 'f_urlaubstage', 'f_variabel', 'f_buerotage',
           'f_remote_gebiet', 'f_workation', 'f_vermittler', 'f_ghost', 'f_kundenbranche'],
  'Index jobs_offen_zaehl_idx: eine Filter- oder Policy-Spalte fehlt');
-- Zeitplan für die Sichtbarkeitskarte: ohne pg_cron (lokal) läuft der Ersatzzweig ohne Fehler durch und meldet das (live: Job jobs-sichtbarkeit).
select pg_temp.pruefe(current_setting('jobradar.sichtbarkeit_zeitplan', true) = 'FEHLT: pg_cron nicht verfügbar', 'Zeitplan-Zweig ohne pg_cron nicht durchlaufen');
-- 059 bleibt unangetastet.
select pg_temp.pruefe(exists(select 1 from pg_indexes where schemaname = 'public' and indexname = 'jobs_offen_firma_idx'), 'Index jobs_offen_firma_idx (059) fehlt');

-- ---------- 2. Datenfix: Großschreibung kanonisch, Reihenfolge bleibt, geschlossene Stellen auch, saubere Zeilen unberührt ----------
select pg_temp.pruefe((select staedte from public.jobs where id = 'ZI-Offen:gross') = array['Berlin', 'Hamburg', 'Frankfurt'], 'Datenfix: BERLIN/FRANKFURT nicht kanonisch oder Reihenfolge verändert');
select pg_temp.pruefe((select staedte from public.jobs where id = 'ZI-Offen:zu') = array['Hamburg'], 'Datenfix: geschlossene Stelle ausgelassen');
select pg_temp.pruefe((select staedte from public.jobs where id = 'ZI-Offen:sauber') = array['München', 'Köln'], 'Datenfix verändert saubere Zeile');
select pg_temp.pruefe((select gruppe_staedte = array['Berlin', 'Köln'] and staedte = array['Köln'] from public.jobs where id = 'ZI-Offen:gruppe'), 'Datenfix: gruppe_staedte nicht kanonisch oder staedte verändert');
select pg_temp.pruefe((select gruppe_staedte is null from public.jobs where id = 'ZI-Offen:sauber'), 'Datenfix setzt gruppe_staedte bei sauberer Zeile');

-- ---------- 3. Mengenfixture: 20.000 Stellen mit realistischer Zeilenbreite (live ≈ 1,6 kB je Zeile; 53.000 Zeilen, 25.000 offene Haupteinträge) ----------
insert into auth.users(id) values ('00000000-0000-0000-0000-00000000b001');
insert into public.jobs(id, unternehmen, titel, ort, staedte, remote, status, sichtbar, erstmals_gesehen, url, beschreibung_kurz, steckbrief,
                        anforderungsliste, text_hash, erfahrungslevel, arbeitsmodell, deutsch_stufe, f_abschluss)
select 'ZI-' || case when n % 10 = 0 then 'Intern' else 'Offen' end || ':' || n || '-' || md5(n::text),
  case when n % 10 = 0 then 'ZI-Intern' else 'ZI-Offen' end,
  'Stelle ' || n || ' ' || case when n % 6 = 0 then 'Engineer' else 'Manager' end || repeat(' t', 15), 'Ort ' || n,
  case n % 8 when 0 then array['Berlin'] when 1 then array['Hamburg', 'München'] when 2 then null else array['Köln'] end,
  n % 7 = 0, case when n % 5 = 0 then 'geschlossen' else 'offen' end, n % 13 <> 0, current_date - (n % 90),
  'https://example.invalid/stelle/' || n || repeat('u', 70), repeat('b', 300), jsonb_build_object('k', repeat('s', 170)),
  jsonb_build_array(repeat('a', 190)), md5(n::text), case when n % 4 = 0 then 'Senior' else 'Mid' end, 'Vollzeit',
  case when n % 3 = 0 then 3 else null end, case when n % 4 = 0 then 2 else null end
from generate_series(1, 20000) n;
update public.jobs set dublette_von = 'ZI-Offen:sauber' where id like 'ZI-Offen:7-%' or id like 'ZI-Offen:15-%';
analyze public.jobs;
-- Sichtbarkeitskarte als aktuell melden: VACUUM (setzt sie) geht in einer Transaktion nicht, deshalb die Planer-Statistik relallvisible direkt
-- (nur Wegwerf-Cluster; live pflegt Autovacuum sie, 24.12. 11.036/11.036 Seiten). Ohne sie rechnet der Planer jeden Treffer als Heap-Zugriff,
-- ein Index-Only-Scan wäre nie billiger als ein Index Scan über den kleineren 059-Index. Gilt für die Abschnitte 4-6.
update pg_class set relallvisible = relpages where oid = 'public.jobs'::regclass;

-- ---------- 4. Richtigkeit: Zählung über den Index = Zählung über den Heap (als Konto, Zeilenrechte aktiv; interne Firma bleibt unsichtbar) ----------
set local role authenticated;
select set_config('request.jwt.claim.sub', '00000000-0000-0000-0000-00000000b001', true);
do $$ declare a bigint; b bigint; firmen text[]; begin
  select count(*) into a from public.jobs where (staedte && '{Berlin}' or gruppe_staedte && '{Berlin}' or remote or gruppe_remote)
    and status = 'offen' and sichtbar and dublette_von is null;
  set local enable_indexonlyscan = off; set local enable_indexscan = off; set local enable_bitmapscan = off;
  select count(*) into b from public.jobs where (staedte && '{Berlin}' or gruppe_staedte && '{Berlin}' or remote or gruppe_remote)
    and status = 'offen' and sichtbar and dublette_von is null;
  reset enable_indexonlyscan; reset enable_indexscan; reset enable_bitmapscan;
  if a <> b or a = 0 then raise exception 'Zählung über den Index weicht ab: % (Index) gegen % (Heap)', a, b; end if;
  select array_agg(distinct unternehmen) into firmen from public.jobs where status = 'offen' and sichtbar and dublette_von is null;
  if firmen <> array['ZI-Offen'] then raise exception 'Zeilenrechte: Konto sieht %', firmen; end if;
end $$;

-- ---------- 5. Plan A (Deckung): Seq- und Bitmap-Scans aus. Index Scans bleiben erlaubt, denn enable_indexscan = off schaltet laut
-- Postgres-Doku auch Index-Only-Scans ab (1. Lauf 24.12. ROT: der Plan nahm einen abgeschalteten Index Scan). Mit voller Sichtbarkeitskarte
-- (Abschnitt 3) ist der Index-Only-Scan über den Zählindex billiger als jeder Index Scan mit Heap-Zugriff; liest die Abfrage eine Spalte,
-- die der Index nicht trägt, bleibt nur ein Index Scan übrig → ROT. ----------
do $$ declare plan text; z record; begin
  set local enable_seqscan = off; set local enable_bitmapscan = off;
  -- Listenansicht mit Stadt-/Remote-Filter in der PostgREST-Form (anzahl:id.count(), ...companies!inner(groesse_rang,logo_url), Lateral-Join,
  -- Gruppierung; Policy jobs_select liest id, sichtbar, unternehmen).
  plan := '';
  for z in execute $q$ explain (costs off)
    select j.unternehmen, count(j.id) as anzahl, c.groesse_rang, c.logo_url
    from public.jobs j
    inner join lateral (select c1.groesse_rang, c1.logo_url from public.companies c1 where c1.aktiv = true and c1.name = j.unternehmen limit 1) c on true
    where (j.staedte && '{Berlin}'::text[] or j.gruppe_staedte && '{Berlin}'::text[] or j.remote = true or j.gruppe_remote = true)
      and j.status = 'offen' and j.sichtbar = true and j.dublette_von is null
    group by j.unternehmen, c.groesse_rang, c.logo_url order by j.unternehmen limit 1000 $q$
  loop plan := plan || z."QUERY PLAN" || E'\n'; end loop;
  if plan not ilike '%Index Only Scan using jobs_offen_zaehl_idx on jobs%' then
    raise exception 'Listenansicht-Aggregat ohne Index-Only-Scan (Spalte fehlt im Index?): %', plan;
  end if;
  -- Trefferzahl der Liste mit den häufigen Filtern: Stadt, Stichwort im Titel, Deutschniveau, gespeicherter Abschluss, Level, „seit“, Sperrliste.
  plan := '';
  for z in execute $q$ explain (costs off)
    select count(*) from public.jobs
    where status = 'offen' and sichtbar = true and dublette_von is null
      and (staedte && '{Berlin}'::text[] or gruppe_staedte && '{Berlin}'::text[] or remote = true or gruppe_remote = true)
      and titel ilike '%engineer%' and (deutsch_stufe is null or deutsch_stufe <= 4) and (f_abschluss is null or f_abschluss <= 2)
      and erfahrungslevel in ('Mid', 'Senior') and erstmals_gesehen >= current_date - 30 and unternehmen not in ('Gesperrt AG') $q$
  loop plan := plan || z."QUERY PLAN" || E'\n'; end loop;
  if plan not ilike '%Index Only Scan using jobs_offen_zaehl_idx on jobs%' then
    raise exception 'Trefferzahl mit Filtern ohne Index-Only-Scan (Spalte fehlt im Index?): %', plan;
  end if;
  reset enable_seqscan; reset enable_bitmapscan;
end $$;
reset role;

-- Gast (Policy jobs_select_anon: sichtbar, status, Firmen für alle; Zeitlimit live 3 s).
set local role anon;
select set_config('request.jwt.claim.sub', '', true);
do $$ declare plan text; z record; n bigint; begin
  select count(*) into n from public.jobs where status = 'offen' and sichtbar and dublette_von is null and staedte && '{Berlin}';
  if n = 0 then raise exception 'Gast zählt keine Berlin-Stellen'; end if;
  set local enable_seqscan = off; set local enable_bitmapscan = off;
  plan := '';
  for z in execute $q$ explain (costs off)
    select count(*) from public.jobs where status = 'offen' and sichtbar = true and dublette_von is null
      and (staedte && '{Berlin}'::text[] or gruppe_staedte && '{Berlin}'::text[] or remote = true or gruppe_remote = true) $q$
  loop plan := plan || z."QUERY PLAN" || E'\n'; end loop;
  if plan not ilike '%Index Only Scan using jobs_offen_zaehl_idx on jobs%' then
    raise exception 'Gast-Zählung ohne Index-Only-Scan: %', plan;
  end if;
  reset enable_seqscan; reset enable_bitmapscan;
end $$;
reset role;

-- ---------- 6. Plan B (Vorzug): ohne Abschalten wählt der Planer den Index-Only-Scan von selbst (Sichtbarkeitskarte seit Abschnitt 3) ----------
set local role authenticated;
select set_config('request.jwt.claim.sub', '00000000-0000-0000-0000-00000000b001', true);
do $$ declare plan text; z record; begin
  plan := '';
  for z in execute $q$ explain (costs off)
    select j.unternehmen, count(j.id) as anzahl, c.groesse_rang, c.logo_url
    from public.jobs j
    inner join lateral (select c1.groesse_rang, c1.logo_url from public.companies c1 where c1.aktiv = true and c1.name = j.unternehmen limit 1) c on true
    where (j.staedte && '{Berlin}'::text[] or j.gruppe_staedte && '{Berlin}'::text[] or j.remote = true or j.gruppe_remote = true)
      and j.status = 'offen' and j.sichtbar = true and j.dublette_von is null
    group by j.unternehmen, c.groesse_rang, c.logo_url order by j.unternehmen limit 1000 $q$
  loop plan := plan || z."QUERY PLAN" || E'\n'; end loop;
  if plan not ilike '%Index Only Scan using jobs_offen_zaehl_idx on jobs%' or plan ilike '%Seq Scan on jobs%' then
    raise exception 'Planer zieht den Zählindex nicht von selbst vor: %', plan;
  end if;
end $$;
reset role;
rollback;
