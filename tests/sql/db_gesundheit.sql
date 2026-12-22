-- Nur künstliches lokales Wegwerf-Postgres nach 001-048 und 057 (zweimal); keine echte Datenbank.
-- Prüft public.db_gesundheit() (057): Schlüssel und Plausibilität, Rechte (nur service_role), Vorrat-Alter, Fehlertoleranz der DB-Summe.
\set ON_ERROR_STOP on
begin;
do $$ begin
  if current_database()<>'jobradar_ranking_test'
     or current_setting('jobradar.testdatenbank',true) is distinct from 'nur-kuenstliche-daten'
     or current_setting('jobradar.offline_test',true) is distinct from 'gesundheit' then
    raise exception 'Isolierte persistente Testkennung fehlt';
  end if;
end $$;

-- 1. Schlüssel vorhanden und plausibel (Vorrat hier leer: Alter null)
do $$ declare g jsonb; begin
  delete from public.facetten_vorrat;
  g := public.db_gesundheit();
  if g is null or not (g ?& array['probe_ms','db_summe_bytes','vorrat_alter_s']) then raise exception 'Schlüssel fehlen: %', g; end if;
  if jsonb_typeof(g->'probe_ms') is distinct from 'number' or (g->>'probe_ms')::numeric < 0 or (g->>'probe_ms')::numeric > 5000 then
    raise exception 'probe_ms unplausibel: %', g->'probe_ms'; end if;
  if jsonb_typeof(g->'db_summe_bytes') is distinct from 'number' or (g->>'db_summe_bytes')::bigint < pg_database_size(current_database()) then
    raise exception 'db_summe_bytes unplausibel: % (eigene DB %)', g->'db_summe_bytes', pg_database_size(current_database()); end if;
  if jsonb_typeof(g->'vorrat_alter_s') is distinct from 'null' then raise exception 'leerer Vorrat muss null liefern: %', g->'vorrat_alter_s'; end if;
end $$;

-- 1b. Die Probe liest public.jobs wirklich per Vollscan (probe := 0 oder perform 1 bliebe sonst grün)
do $$ declare n0 bigint; begin
  select seq_scan into n0 from pg_stat_xact_user_tables where relid = 'public.jobs'::regclass;
  perform public.db_gesundheit();
  if (select seq_scan from pg_stat_xact_user_tables where relid = 'public.jobs'::regclass) <= coalesce(n0, 0) then
    raise exception 'Probe liest public.jobs nicht per Vollscan'; end if;
end $$;

-- 2. Rechte: anon/authenticated dürfen nicht (42501), service_role darf
do $$ declare rolle text; ok boolean; begin
  foreach rolle in array array['anon','authenticated'] loop
    execute 'set local role ' || rolle;
    ok := false;
    begin perform public.db_gesundheit();
    exception when insufficient_privilege then ok := true; end;
    reset role;
    if not ok then raise exception 'Rechte: % darf db_gesundheit()', rolle; end if;
  end loop;
  begin set local role service_role; perform public.db_gesundheit(); reset role;
  exception when insufficient_privilege then raise exception 'service_role darf db_gesundheit() nicht'; end;
end $$;

-- 3. Vorrat-Alter reagiert: frisch ≈ 0, künstlich 5 h gealtert ≈ 18000 s
do $$ declare a numeric; begin
  insert into public.facetten_vorrat(variante, unternehmen, gruppe, wert, anzahl, aufgefrischt_am)
    values ('konto', 'Offline-G-A', 'firma', 'Offline-G-A', 1, now());
  a := (public.db_gesundheit()->>'vorrat_alter_s')::numeric;
  if a is null or a < 0 or a > 60 then raise exception 'frischer Vorrat: Alter % statt ~0', a; end if;
  update public.facetten_vorrat set aufgefrischt_am = now() - interval '5 hours';
  a := (public.db_gesundheit()->>'vorrat_alter_s')::numeric;
  if a is null or a < 17990 or a > 18100 then raise exception 'gealterter Vorrat: Alter % statt ~18000', a; end if;
end $$;

-- 4. Fehlendes CONNECT-Recht auf eine Datenbank bricht die Funktion nicht ab: db_summe_bytes wird null, der Rest bleibt
do $$ declare g jsonb; begin
  create role gesund_besitzer nologin bypassrls;  -- wie postgres bei Supabase: RLS auf dem Vorrat gilt für ihn nicht
  grant usage on schema public to gesund_besitzer;
  grant select on public.jobs, public.facetten_vorrat to gesund_besitzer;
  revoke connect on database template1 from public;
  alter function public.db_gesundheit() owner to gesund_besitzer;
  g := public.db_gesundheit();
  if jsonb_typeof(g->'db_summe_bytes') is distinct from 'null' then raise exception 'ohne CONNECT muss db_summe_bytes null sein: %', g; end if;
  if jsonb_typeof(g->'probe_ms') is distinct from 'number' or jsonb_typeof(g->'vorrat_alter_s') is distinct from 'number' then
    raise exception 'Probe und Vorrat-Alter müssen trotzdem kommen: %', g; end if;
end $$;

rollback;
