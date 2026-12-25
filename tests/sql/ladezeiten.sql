-- Migration 059 (Ladezeiten): nur isolierte lokale Testdatenbank (Helfer .pruefung/platz_pg_review.py spielt 001-048 einmal, >= 049 zweimal ein).
-- Nach 060 (Integration mit db-verkleinern): ranking_stellen/ranking_pendel_stellen haben die Signaturen mit p_volltext (3 bzw. 5 Parameter), bleiben aber inlinefähig; ohne 060 prüft diese Datei die 2-/4-Parameter-Fassungen aus 059.
-- Niemals mit der Live-Datenbank verbinden. Alles wird zurückgerollt. Probedaten legt der Test selbst an.
\set ON_ERROR_STOP on
begin;
do $$ begin
  if pg_catalog.current_database() <> 'jobradar_ranking_test'
     or pg_catalog.current_setting('jobradar.testdatenbank', true) is distinct from 'nur-kuenstliche-daten'
     or pg_catalog.current_setting('jobradar.offline_test', true) is distinct from 'ladezeiten' then
    raise exception 'Nur für ausdrücklich eingerichtete isolierte Testdatenbank';
  end if;
end $$;

create function pg_temp.pruefe(ok boolean, hinweis text) returns void
language plpgsql as $$ begin
  if ok is distinct from true then raise exception 'Fehlgeschlagen: %', hinweis; end if;
end $$;

-- ---------- 1. Objekte und Rechte ----------
select pg_temp.pruefe(exists(select 1 from pg_indexes where schemaname = 'public' and indexname = 'jobs_dublette_von_idx'
  and indexdef like '%WHERE (dublette_von IS NOT NULL)%'), 'Index jobs_dublette_von_idx fehlt oder ist nicht partiell');
select pg_temp.pruefe(exists(select 1 from pg_indexes where schemaname = 'public' and indexname = 'jobs_offen_firma_idx'
  and indexdef like '%(unternehmen)%' and indexdef like '%dublette_von IS NULL%'), 'Index jobs_offen_firma_idx fehlt');
select pg_temp.pruefe(exists(select 1 from pg_indexes where schemaname = 'public' and indexname = 'cv_ergebnisse_passung_idx'
  and indexdef like '%(owner_id, passung_sortwert, job_id)%'), 'Index cv_ergebnisse_passung_idx fehlt');
select pg_temp.pruefe(pg_get_viewdef('public.stellen_passung'::regclass) ilike '%left join%cv_ergebnisse%', 'stellen_passung ist kein Left Join');
select pg_temp.pruefe((select array_to_string(reloptions, ',') from pg_class where oid = 'public.stellen_passung'::regclass) like '%security_invoker=true%',
  'stellen_passung ohne security_invoker');
select pg_temp.pruefe((select l.lanname = 'sql' and p.proconfig is null and not p.prosecdef and not p.proisstrict and p.provolatile = 's'
  from pg_proc p join pg_language l on l.oid = p.prolang where p.oid = 'public.ranking_stellen(text[],text[],boolean)'::regprocedure),
  'ranking_stellen nicht inlinefähig (SQL, ohne SET, invoker, stable)');
select pg_temp.pruefe((select l.lanname = 'sql' and p.proconfig is null and not p.prosecdef
  from pg_proc p join pg_language l on l.oid = p.prolang where p.oid = 'public.ranking_pendel_stellen(text[],text[],integer,boolean,boolean)'::regprocedure),
  'ranking_pendel_stellen nicht inlinefähig');
select pg_temp.pruefe((select qual not ilike '%exists%' and qual ilike '%fuer_alle%' from pg_policies
  where schemaname = 'public' and tablename = 'jobs' and policyname = 'jobs_select_anon'), 'Gast-Policy weiter mit korreliertem exists');
select pg_temp.pruefe((select qual ilike '%ranking_ausgaben_aktuell()%' from pg_policies
  where schemaname = 'public' and tablename = 'ranking_firmen' and policyname = 'ranking_firmen_lesen'), 'Policy ranking_firmen_lesen nicht auf die Menge umgestellt');
select pg_temp.pruefe(not has_function_privilege('anon', 'public.ranking_ausgaben_aktuell()', 'EXECUTE')
  and has_function_privilege('authenticated', 'public.ranking_ausgaben_aktuell()', 'EXECUTE'), 'Rechte ranking_ausgaben_aktuell');
select pg_temp.pruefe(not has_function_privilege('anon', 'public.ranking_filter_gueltig(text[],text[])', 'EXECUTE'), 'Gast darf ranking_filter_gueltig');
select pg_temp.pruefe(not has_function_privilege('anon', 'public.ranking_stellen(text[],text[],boolean)', 'EXECUTE')
  and has_function_privilege('authenticated', 'public.ranking_stellen(text[],text[],boolean)', 'EXECUTE'), 'Rechte ranking_stellen');

-- ---------- 2. Probedaten ----------
insert into auth.users(id) values ('00000000-0000-0000-0000-00000000a001'), ('00000000-0000-0000-0000-00000000a002');
insert into public.companies(name, aktiv, fuer_alle) values ('LZ-Offen', true, true), ('LZ-Intern', true, false);
insert into public.jobs(id, unternehmen, titel, status, sichtbar, erstmals_gesehen) values
  ('LZ-Offen:1', 'LZ-Offen', 'Haupt', 'offen', true, current_date - 1),
  ('LZ-Offen:2', 'LZ-Offen', 'Zweite', 'offen', true, current_date - 2),
  ('LZ-Offen:3', 'LZ-Offen', 'Dritte', 'offen', true, current_date - 3),
  ('LZ-Offen:4', 'LZ-Offen', 'Vierte', 'offen', true, current_date - 4),
  ('LZ-Intern:1', 'LZ-Intern', 'Intern', 'offen', true, current_date - 1);
update public.jobs set dublette_von = 'LZ-Offen:1' where id = 'LZ-Offen:2';
-- Konto 1: zwei Ergebnisse (Dritte besser als Haupt), Konto 2: eines. Fremde Werte dürfen nie durchscheinen.
insert into public.cv_ergebnisse(owner_id, job_id, weg, empfohlen, geprueft, anforderungen, anforderungs_hash, cv_hashes, passung_sortwert) values
  ('00000000-0000-0000-0000-00000000a001', 'LZ-Offen:1', 'claude', '{}', '{}', '[]', 'h', '{}', 5),
  ('00000000-0000-0000-0000-00000000a001', 'LZ-Offen:3', 'claude', '{}', '{}', '[]', 'h', '{}', 2),
  ('00000000-0000-0000-0000-00000000a002', 'LZ-Offen:1', 'claude', '{}', '{}', '[]', 'h', '{}', 9);
insert into public.ranking_listen(id, name, herausgeber, aktiv, kategorie) values ('lz-liste', 'LZ-Liste', 'LZ', true, 'Innovation');
insert into public.ranking_ausgaben(id, liste_id, jahr, veroeffentlicht_am, geprueft_am, quelle_url, lizenz, gueltig_bis, freigegeben) values
  ('lz-liste-2025', 'lz-liste', 2025, current_date - 300, current_date - 300, 'https://example.com/lz', 'Nur künstliche Testdaten', current_date + 60, true),
  ('lz-liste-2026', 'lz-liste', 2026, current_date - 10, current_date, 'https://example.com/lz', 'Nur künstliche Testdaten', current_date + 100, true);
insert into public.ranking_firmen(ausgabe_id, unternehmen, rang) values ('lz-liste-2025', 'LZ-Offen', 1), ('lz-liste-2026', 'LZ-Offen', 3), ('lz-liste-2026', 'LZ-Intern', 4);

-- ---------- 3. Passung je Konto: Left Join liefert dieselben Werte wie die Unterabfrage, ohne Leck und ohne Verdopplung ----------
set local role authenticated;
select set_config('request.jwt.claim.sub', '00000000-0000-0000-0000-00000000a001', true);
select pg_temp.pruefe((select passung_sortwert from public.stellen_passung where id = 'LZ-Offen:1') = 5, 'Konto 1 sieht eigenen Sortwert nicht');
select pg_temp.pruefe((select passung_sortwert from public.stellen_passung where id = 'LZ-Offen:4') is null, 'Stelle ohne Ergebnis hat einen Sortwert');
select pg_temp.pruefe((select count(*) from public.stellen_passung where unternehmen = 'LZ-Offen') = 4, 'Left Join verdoppelt oder verliert Zeilen');
-- Bewertete zuerst (kleinster Sortwert vorn), unbewertete dahinter nach „neu“: so stellt die Website beide Teile.
select pg_temp.pruefe((select array_agg(id order by passung_sortwert nulls last, erstmals_gesehen desc, id) from public.stellen_passung
  where status = 'offen' and sichtbar and dublette_von is null and unternehmen = 'LZ-Offen') = array['LZ-Offen:3', 'LZ-Offen:1', 'LZ-Offen:4'],
  'Reihenfolge nach Passung');
select pg_temp.pruefe((select array_agg(id order by passung_sortwert, erstmals_gesehen desc, id) from public.stellen_passung
  where status = 'offen' and sichtbar and dublette_von is null and passung_sortwert is not null) = array['LZ-Offen:3', 'LZ-Offen:1'], 'Bewertete allein');
select pg_temp.pruefe((select array_agg(id order by erstmals_gesehen desc, id) from public.stellen_passung
  where status = 'offen' and sichtbar and dublette_von is null and unternehmen = 'LZ-Offen' and passung_sortwert is null) = array['LZ-Offen:4'], 'Unbewertete allein');
select set_config('request.jwt.claim.sub', '00000000-0000-0000-0000-00000000a002', true);
select pg_temp.pruefe((select passung_sortwert from public.stellen_passung where id = 'LZ-Offen:1') = 9, 'Konto 2 sieht eigenen Sortwert nicht');
select pg_temp.pruefe((select passung_sortwert from public.stellen_passung where id = 'LZ-Offen:3') is null, 'Konto 2 sieht fremden Sortwert (Leck)');
select pg_temp.pruefe((select count(*) from public.stellen_passung where passung_sortwert is not null) = 1, 'Konto 2 zählt fremde Ergebnisse mit');
-- Ohne Konto-Kennung (z. B. Dienstrolle mit authenticated): kein Ergebnis, aber alle Zeilen.
select set_config('request.jwt.claim.sub', '', true);
select pg_temp.pruefe((select count(*) filter (where passung_sortwert is not null) from public.stellen_passung) = 0, 'Ohne Konto erscheinen Sortwerte');
reset role;

-- ---------- 4. Gast-Policy: nur Firmen für alle, gleiche Ergebnisse wie die exists-Fassung ----------
set local role anon;
select set_config('request.jwt.claim.sub', '', true);
select pg_temp.pruefe((select count(*) from public.jobs where unternehmen in ('LZ-Offen', 'LZ-Intern')) = 4, 'Gast sieht falsche Stellen');
select pg_temp.pruefe(not exists(select 1 from public.jobs where unternehmen = 'LZ-Intern'), 'Gast sieht Firma ohne fuer_alle');
reset role;

-- ---------- 5. Ranglisten: Menge der aktuellen Ausgaben, gleiche Ergebnisse, Inline-Plan ----------
set local role authenticated;
select set_config('request.jwt.claim.sub', '00000000-0000-0000-0000-00000000a001', true);
select pg_temp.pruefe((select array_agg(id) from public.ranking_ausgaben_aktuell() where liste_id = 'lz-liste') = array['lz-liste-2026'], 'Menge der aktuellen Ausgaben (nur die neueste)');
select pg_temp.pruefe(public.ranking_ausgabe_aktuell('lz-liste-2026') and not public.ranking_ausgabe_aktuell('lz-liste-2025')
  and not public.ranking_ausgabe_aktuell('gibt-es-nicht'), 'Einzelprüfung über die Menge');
select pg_temp.pruefe((select count(*) from public.ranking_ausgaben where liste_id = 'lz-liste') = 1, 'Policy ranking_ausgaben_lesen');
select pg_temp.pruefe((select count(*) from public.ranking_firmen where ausgabe_id like 'lz-liste-%') = 1, 'Policy ranking_firmen_lesen (nur aktuelle Ausgabe, nur sichtbare Firma)');
select pg_temp.pruefe(exists(select 1 from public.ranking_listen where id = 'lz-liste'), 'Policy ranking_listen_lesen');
select pg_temp.pruefe((select count(*) from public.ranking_stellen(array['lz-liste'])) = 4, 'ranking_stellen: Stellen der Liste (LZ-Intern unsichtbar)');
select pg_temp.pruefe((select rang from public.ranking_stellen(array['lz-liste']) where id = 'LZ-Offen:1') = 3, 'ranking_stellen: Rang der aktuellen Ausgabe');
select pg_temp.pruefe((select passung_sortwert from public.ranking_stellen(array['lz-liste']) where id = 'LZ-Offen:3') = 2, 'ranking_stellen: eigener Sortwert');
select pg_temp.pruefe((select count(*) from public.ranking_stellen('{}', array['Innovation'])) = 4
  and not exists(select 1 from public.ranking_stellen('{}', array['Innovation']) where rang is not null), 'ranking_stellen: Kategoriefilter ohne Rang');
select pg_temp.pruefe((select count(*) from public.ranking_stellen(array['lz-liste'], array['Innovation'])) = 4, 'ranking_stellen: Liste und Kategorie');
select pg_temp.pruefe((select count(*) from public.ranking_pendel_stellen(array['lz-liste'], '{}', null, false)) = 4, 'ranking_pendel_stellen ohne Pendelstart');
select pg_temp.pruefe((select array_agg(liste_id) from public.ranking_zuordnungen(array['LZ-Offen'])) = array['lz-liste']
  and (select rang from public.ranking_zuordnungen(array['LZ-Offen'])) = 3, 'ranking_zuordnungen');
select pg_temp.pruefe((select count(*) from public.ranking_zuordnungen(array['LZ-Intern'])) = 0, 'ranking_zuordnungen zeigt unsichtbare Firma');
select pg_temp.pruefe((select array_agg(kategorie) from public.ranking_kategorien(array['LZ-Offen', 'LZ-Intern'])) = array['Innovation']
  and (select array_agg(unternehmen) from public.ranking_kategorien(array['LZ-Offen', 'LZ-Intern'])) = array['LZ-Offen'], 'ranking_kategorien');
select pg_temp.pruefe((select anzahl from public.ranking_katalog() where id = 'lz-liste') = 0, 'ranking_katalog (Vorrat leer: 0)');
-- Eingabeprüfung greift, sobald Kandidatenzeilen vorliegen (Wortlaut wie 041).
do $$ begin
  begin
    perform * from public.ranking_stellen(array['lz-liste', 'gibt-es-nicht']);
    raise exception 'Unbekannte Liste akzeptiert' using errcode = 'P0002';
  exception when invalid_parameter_value then
    if sqlerrm <> 'Eine ausgewählte Liste ist unbekannt oder nicht mehr verfügbar.' then raise; end if;
  end;
  begin
    perform * from public.ranking_stellen('{}', array['Unbekannt']);
    raise exception 'Unbekannte Kategorie akzeptiert' using errcode = 'P0002';
  exception when invalid_parameter_value then
    if sqlerrm <> 'Unbekannte Ranglisten-Kategorie.' then raise; end if;
  end;
  begin
    perform * from public.ranking_stellen('{}', '{}');
    raise exception 'Leere Auswahl akzeptiert' using errcode = 'P0002';
  exception when invalid_parameter_value then
    if sqlerrm <> 'Bitte gültige Listen oder Kategorien auswählen.' then raise; end if;
  end;
end $$;
-- Inline-Plan: PostgREST ruft die Funktion mit Spalten aus json_to_record auf; es darf kein „Function Scan on ranking_stellen“ mehr geben.
do $$ declare plan text; z record; begin
  plan := '';
  for z in execute $q$
    explain (costs off)
    with pgrst_source as (
      select pgrst_call.id, pgrst_call.unternehmen
      from (select '{"p_listen":["lz-liste"],"p_kategorien":[]}'::json as json_data) pgrst_payload,
      lateral (select p_listen, p_kategorien from json_to_record(pgrst_payload.json_data) as _(p_listen text[], p_kategorien text[]) limit 1) pgrst_body,
      lateral public.ranking_stellen(p_listen := pgrst_body.p_listen, p_kategorien := pgrst_body.p_kategorien) pgrst_call
      where pgrst_call.dublette_von is null order by pgrst_call.id limit 50)
    select * from pgrst_source
  $q$ loop plan := plan || z."QUERY PLAN" || E'\n'; end loop;
  if plan ilike '%Function Scan on ranking_stellen%' then
    raise exception 'ranking_stellen wird nicht inline geplant: %', plan;
  end if;
  if plan not ilike '%jobs%' then
    raise exception 'Plan ohne jobs-Zugriff: %', plan;
  end if;
  plan := '';
  for z in execute $q$
    explain (costs off)
    select id from public.ranking_pendel_stellen(array['lz-liste'], '{}', null, false) where dublette_von is null order by id limit 50
  $q$ loop plan := plan || z."QUERY PLAN" || E'\n'; end loop;
  -- ranking_ausgaben_aktuell()/ranking_kategorien() bleiben absichtlich Function Scans (security definer), nur die zwei Stellen-Funktionen zählen.
  if plan ilike '%Function Scan on ranking_pendel_stellen%' or plan ilike '%Function Scan on ranking_stellen%' then
    raise exception 'ranking_pendel_stellen wird nicht inline geplant: %', plan;
  end if;
end $$;
-- Unbekannte Liste wirft 22023 auch ohne Treffer (One-Time Filter statt Prüfung je Zeile).
select set_config('request.jwt.claim.sub', '00000000-0000-0000-0000-00000000a002', true);
do $$ begin
  begin
    perform * from public.ranking_stellen(array['gibt-es-nicht']);
    raise exception 'Unbekannte Liste ohne 22023' using errcode = 'P0002';
  exception when invalid_parameter_value then null;
  end;
end $$;
reset role;

-- Gast: keine Ranglisten-Funktionen.
set local role anon;
select set_config('request.jwt.claim.sub', '', true);
do $$ begin
  begin
    perform * from public.ranking_ausgaben_aktuell();
    raise exception 'Gast liest aktuelle Ausgaben' using errcode = 'P0002';
  exception when insufficient_privilege then null;
  end;
  begin
    perform * from public.ranking_stellen(array['lz-liste']);
    raise exception 'Gast ruft ranking_stellen' using errcode = 'P0002';
  exception when insufficient_privilege then null;
  end;
end $$;
reset role;
rollback;
