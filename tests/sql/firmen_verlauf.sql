-- Nur künstliches lokales Wegwerf-Postgres nach 001-048, 057 und 058 (zweimal); keine echte Datenbank.
-- Prüft public.firmen_verlauf(p_firma) (058): nur Einträge der einen Firma, neueste Läufe zuerst, Rechte (anon nein, authenticated ja).
\set ON_ERROR_STOP on
begin;
do $$ begin
  if current_database()<>'jobradar_ranking_test'
     or current_setting('jobradar.testdatenbank',true) is distinct from 'nur-kuenstliche-daten'
     or current_setting('jobradar.offline_test',true) is distinct from 'verlauf' then
    raise exception 'Isolierte persistente Testkennung fehlt';
  end if;
end $$;

delete from public.laeufe;
insert into public.laeufe(datum, bericht) values
  ('2026-12-01', '{"firmen":[{"name":"A","gefunden":1},{"name":"B","gefunden":10},{"name":"C","gefunden":3}]}'),
  ('2026-12-02', '{"firmen":[{"name":"A","gefunden":2},{"name":"B","gefunden":11},{"name":"C","gefunden":4}]}'),
  ('2026-12-03', '{"firmen":[{"name":"A","gefunden":2}]}'),  -- B fehlt in diesem Lauf
  ('2026-12-04', null),                                        -- Lauf ohne Bericht
  ('2026-12-05', '{"stand":"x"}');                             -- Bericht ohne Firmenliste

-- 1. Firma B: genau zwei Einträge, neuester zuerst, nur eigene Daten
do $$ declare n int; erste text; zweite text; fremd int; begin
  select count(*), min(datum::text) filter (where (eintrag->>'gefunden')::int = 11), min(datum::text) filter (where (eintrag->>'gefunden')::int = 10)
    into n, erste, zweite from public.firmen_verlauf('B');
  if n <> 2 then raise exception 'Firma B: % Einträge statt 2', n; end if;
  if erste <> '2026-12-02' or zweite <> '2026-12-01' then raise exception 'Datum/Eintrag falsch: % / %', erste, zweite; end if;
  select count(*) into fremd from public.firmen_verlauf('B') where eintrag->>'name' <> 'B';
  if fremd <> 0 then raise exception 'fremde Firma im Verlauf'; end if;
  if (select datum::text from public.firmen_verlauf('B') limit 1) <> '2026-12-02' then raise exception 'nicht neueste zuerst'; end if;
  if (select count(*) from public.firmen_verlauf('Gibtsnicht')) <> 0 then raise exception 'unbekannte Firma muss leer sein'; end if;
end $$;

-- 2. Höchstens 120 Läufe (wie die alte Abfrage)
do $$ begin
  insert into public.laeufe(datum, bericht) select date '2027-01-01' + g, '{"firmen":[{"name":"Z","gefunden":1}]}' from generate_series(1, 130) g;
  if (select count(*) from public.firmen_verlauf('Z')) <> 120 then raise exception 'mehr/weniger als 120 Läufe'; end if;
end $$;

-- 3. Rechte: anon scheitert (42501), authenticated darf
do $$ declare ok boolean := false; begin
  set local role anon;
  begin perform * from public.firmen_verlauf('B'); exception when insufficient_privilege then ok := true; end;
  reset role;
  if not ok then raise exception 'anon darf firmen_verlauf()'; end if;
  set local role authenticated;
  if (select count(*) from public.firmen_verlauf('Z')) <> 120 then raise exception 'authenticated sieht den Verlauf nicht'; end if;
  reset role;
end $$;

rollback;
