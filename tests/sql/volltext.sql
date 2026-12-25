-- Migration 052 (Task 7): public.volltext(jobs) / volltext(stellen_passung) = coalesce(nullif(text,''), Abschnittstext, '') und ranking_stellen().text (R8/R9:
-- der Abschnittstext ist nur für die Suche, jeder Titel und Punkt steht wörtlich darin; das Format R1 gilt nur für Python/TS).
-- Nur künstliches lokales Wegwerf-Postgres nach 001-051 und 052 (zweimal); keine echte Datenbank.
-- Prüft Werte, Suchmuster aus web/lib/filter.ts, Gleichheit jobs/stellen_passung, Leck-Probe für Gäste.
\set ON_ERROR_STOP on
begin;
do $$ begin
  if current_database()<>'jobradar_ranking_test'
     or current_setting('jobradar.testdatenbank',true) is distinct from 'nur-kuenstliche-daten'
     or current_setting('jobradar.offline_test',true) is distinct from 'volltext' then
    raise exception 'Isolierte persistente Testkennung fehlt';
  end if;
end $$;

insert into public.companies(name,aktiv,fuer_alle) values ('Offline-V-A',true,true);
insert into public.jobs(id,unternehmen,titel,status,sichtbar,staedte,erstmals_gesehen,text,abschnitte) values
  ('Offline-V-A:1','Offline-V-A','Nur Punkte','offen',true,array['München'],'2026-11-01',null,
     '[{"titel":"","punkte":["Erfahrung mit \"SAP\" und Bürokommunikation"]}]'),
  ('Offline-V-A:2','Offline-V-A','Nur Text','offen',true,array['München'],'2026-11-01','Alter Anzeigentext',null),
  ('Offline-V-A:3','Offline-V-A','Leer','offen',true,array['München'],'2026-11-01',null,'{}'),
  ('Offline-V-A:4','Offline-V-A','Null','offen',true,array['München'],'2026-11-01',null,null),
  ('Offline-V-A:5','Offline-V-A','Mehrere','offen',true,array['München'],'2026-11-01','',
     '[{"titel":"Aufgaben","punkte":["A","B"]},{"titel":"","punkte":["C"]},{"titel":"Leer","punkte":[]},{"titel":null,"punkte":[]},"kaputt",{"titel":"Ohne Liste"}]'),
  ('Offline-V-A:6','Offline-V-A','Beides','offen',true,array['München'],'2026-11-01','Text gewinnt','[{"titel":"X","punkte":["Y"]}]'),
  ('Offline-V-A:7','Offline-V-A','Kein Array','offen',true,array['München'],'2026-11-01',null,'{"titel":"X"}'),
  ('Offline-V-A:8','Offline-V-A','Ganzwort','offen',true,array['München'],'2026-11-01',null,
     '[{"titel":"SAP","punkte":["SAPPHIRE nein","Kenntnisse in SAP"]}]');

do $$ declare v text; begin
  select public.volltext(j) into v from public.jobs j where id='Offline-V-A:1';
  if v is null or v not like '%Erfahrung mit "SAP" und Bürokommunikation%' then raise exception 'Punkt: volltext = %', v; end if;
  if not (v ilike '%bürokommunikation%' and v ilike '%"sap"%') then raise exception 'Punkt: ilike trifft nicht'; end if;
  if not (v ~* '(^|[^[:alnum:]_])SAP($|[^[:alnum:]_])') then raise exception 'Punkt: Ganzwort-Muster am Anfang trifft nicht'; end if;

  select public.volltext(j) into v from public.jobs j where id='Offline-V-A:2';
  if v is distinct from 'Alter Anzeigentext' then raise exception 'Nur text: volltext = %', v; end if;

  select public.volltext(j) into v from public.jobs j where id='Offline-V-A:3';
  if v is distinct from '' then raise exception 'abschnitte {}: volltext = %', v; end if;
  select public.volltext(j) into v from public.jobs j where id='Offline-V-A:4';
  if v is distinct from '' then raise exception 'text und abschnitte null: volltext = %', v; end if;
  select public.volltext(j) into v from public.jobs j where id='Offline-V-A:7';
  if v is distinct from '' then raise exception 'abschnitte kein Array: volltext = %', v; end if;

  select public.volltext(j) into v from public.jobs j where id='Offline-V-A:5';
  if v is null or v !~ 'Aufgaben.*"A".*"B".*"C".*Leer' then raise exception 'Mehrere Abschnitte: volltext = %', v; end if;
  if v ~ 'kaputt' then raise exception 'Nicht-Objekt im Array gelangt in den Text: %', v; end if;

  select public.volltext(j) into v from public.jobs j where id='Offline-V-A:6';
  if v is distinct from 'Text gewinnt' then raise exception 'text vor Abschnitten: volltext = %', v; end if;

  select public.volltext(j) into v from public.jobs j where id='Offline-V-A:8';
  if v is null or v not like '%SAPPHIRE nein%' or v not like '%Kenntnisse in SAP%' then raise exception 'Ganzwort-Stelle: volltext = %', v; end if;
  if not (v ~* '(^|[^[:alnum:]_])SAP($|[^[:alnum:]_])') then raise exception 'Ganzwort trifft nicht'; end if;
  if 'SAPPHIRE nein' ~* '(^|[^[:alnum:]_])SAP($|[^[:alnum:]_])' then raise exception 'Ganzwort trifft SAPPHIRE'; end if;
end $$;

-- gleiche Werte über die View (stellen_passung)
do $$ declare n int; z int; begin
  select count(*) into z from public.jobs where id like 'Offline-V-A:%';
  select count(*) into n from public.jobs j join public.stellen_passung s on s.id = j.id
   where j.id like 'Offline-V-A:%' and public.volltext(s) is not distinct from public.volltext(j) and public.volltext(s) is not null;
  if z <> 8 or n <> 8 then raise exception 'volltext(stellen_passung) weicht ab: % von % gleich', n, z; end if;
end $$;

-- R9: ranking_stellen liefert in text auch den Abschnittstext (Suche im Ranglisten-Pfad)
insert into public.ranking_listen(id, name, herausgeber, aktiv) values ('offline-v-liste', 'Offline-V-Liste', 'Offline', true);
insert into public.ranking_ausgaben(id, liste_id, jahr, veroeffentlicht_am, geprueft_am, quelle_url, lizenz, gueltig_bis, freigegeben)
  values ('offline-v-ausgabe', 'offline-v-liste', 2026, current_date - 30, current_date, 'https://example.com/v', 'Nur künstliche Testdaten', current_date + 180, true);
insert into public.ranking_firmen(ausgabe_id, unternehmen, rang) values ('offline-v-ausgabe', 'Offline-V-A', 1);
set local role authenticated;
do $$ declare v text; w text; n int; begin
  select r.text into v from public.ranking_stellen(array['offline-v-liste'], '{}', true) r where r.id = 'Offline-V-A:1';
  if v is null or v not like '%Bürokommunikation%' then raise exception 'ranking_stellen: text bei Abschnitten = %', v; end if;
  select r.text into w from public.ranking_stellen(array['offline-v-liste'], '{}', true) r where r.id = 'Offline-V-A:2';
  if w is distinct from 'Alter Anzeigentext' then raise exception 'ranking_stellen: text bei Text = %', w; end if;
  -- R9b: ohne Schalter (Standard, false, null) keine Abschnittsberechnung: text bleibt NULL
  if (select r.text from public.ranking_stellen(array['offline-v-liste']) r where r.id = 'Offline-V-A:1') is not null
     or (select r.text from public.ranking_stellen(array['offline-v-liste'], '{}', false) r where r.id = 'Offline-V-A:1') is not null
     or (select r.text from public.ranking_stellen(array['offline-v-liste'], '{}', null) r where r.id = 'Offline-V-A:1') is not null then
    raise exception 'ranking_stellen: ohne p_volltext darf text nicht aus Abschnitten kommen';
  end if;
  if (select r.text from public.ranking_stellen(array['offline-v-liste']) r where r.id = 'Offline-V-A:2') is distinct from 'Alter Anzeigentext' then
    raise exception 'ranking_stellen: text ohne Schalter muss der gespeicherte Text bleiben';
  end if;
  -- ranking_pendel_stellen reicht den Schalter durch (Pendeldaten fehlen hier; Wortlaut der Funktion prüfen, Verhalten: tests/sql/pendelzeit.sql)
  if pg_get_functiondef('public.ranking_pendel_stellen(text[],text[],integer,boolean,boolean)'::regprocedure) !~ 'ranking_stellen\(p_listen, p_kategorien, p_volltext\)' then
    raise exception 'ranking_pendel_stellen reicht p_volltext nicht durch';
  end if;
  select count(*) into n from public.ranking_stellen(array['offline-v-liste']);
  if n <> 8 then raise exception 'ranking_stellen: % statt 8 Stellen', n; end if;
end $$;
reset role;

-- Rechte: Gäste lesen keinen Anzeigentext (Migration 007) -> auch nicht über volltext
set local role anon;
do $$ begin
  -- ohne Tabellenzugriff, nur das Ausführungsrecht der Funktionen (die Zeilenprobe unten scheitert schon an der Spalte text)
  begin
    perform public.volltext(null::public.jobs);
    raise exception 'anon darf volltext(jobs) ausführen' using errcode='P0002';
  exception when insufficient_privilege then null;
  end;
  begin
    perform public.volltext(null::public.stellen_passung);
    raise exception 'anon darf volltext(stellen_passung) ausführen' using errcode='P0002';
  exception when insufficient_privilege then null;
  end;
  begin
    perform public.volltext(j) from public.jobs j limit 1;
    raise exception 'anon liest volltext' using errcode='P0002';
  exception when insufficient_privilege then null;
  end;
  begin
    perform public.volltext(s) from public.stellen_passung s limit 1;
    raise exception 'anon liest volltext(stellen_passung)' using errcode='P0002';
  exception when insufficient_privilege then null;
  end;
end $$;
reset role;
set local role authenticated;
do $$ begin perform public.volltext(j) from public.jobs j limit 1; end $$;
reset role;
set local role service_role;
do $$ declare n int; begin
  select count(*) into n from public.jobs j where public.volltext(j) ilike '%bürokommunikation%';
  if n <> 1 then raise exception 'service_role: Suche findet % statt 1', n; end if;
end $$;
reset role;
rollback;
