-- Nur künstliches lokales Wegwerf-Postgres nach 033 (zweimal); keine echte Datenbank.
\set ON_ERROR_STOP on
begin;
do $$ begin
  if current_database()<>'jobradar_ranking_test'
     or current_setting('jobradar.testdatenbank',true) is distinct from 'nur-kuenstliche-daten'
     or current_setting('jobradar.offline_test',true) is distinct from 'rankings' then
    raise exception 'Isolierte persistente Testkennung fehlt';
  end if;
end $$;
insert into auth.users(id) values ('00000000-0000-4000-8000-000000003301'),('00000000-0000-4000-8000-000000003302');
insert into public.companies(name,aktiv,eigentuemer,geschaeftsmodell) values
  ('Offline-5-A',true,array['familie'],'beratung'),('Offline-5-B',true,null,null);
insert into public.jobs(id,unternehmen,titel,status,sichtbar,staedte,erstmals_gesehen,f_vertrieb,f_fuehrung,f_abschluss) values
  ('Offline-5-A:1','Offline-5-A','Analyst','offen',true,array['München'],'2026-11-01','kein',true,2),
  ('Offline-5-A:2','Offline-5-A','Analyst','offen',true,array['Berlin'],'2026-11-02','kein',true,2),
  ('Offline-5-B:1','Offline-5-B','Berater','offen',true,array['Hamburg'],'2026-11-01','ueberwiegend',null,null);
update public.jobs set dublette_von='Offline-5-A:1' where id='Offline-5-A:2';
update public.jobs set gruppe_staedte=array['Berlin','München'],gruppe_remote=false where id='Offline-5-A:1';

do $$ begin
  begin
    update public.jobs set f_vertrieb='viel' where id='Offline-5-B:1';
    raise exception 'Unbekannter Vertriebswert angenommen' using errcode='P0002';
  exception when check_violation then null; end;
  begin
    update public.jobs set dublette_von=id where id='Offline-5-B:1';
    raise exception 'Stelle als eigene Dublette angenommen' using errcode='P0002';
  exception when check_violation then null; end;
  begin
    update public.companies set eigentuemer=array['privat'] where name='Offline-5-B';
    raise exception 'Unbekannte Eigentümer-Art angenommen' using errcode='P0002';
  exception when check_violation then null; end;
end $$;

set local role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-4000-8000-000000003301',true);
insert into public.sperrliste(unternehmen) values ('Offline-5-B');
insert into public.such_einstellung(abschluss) values (3);
do $$ declare f jsonb; begin
  f := public.facetten();
  if f->'firma' ? 'Offline-5-B' then raise exception 'Gesperrte Firma in den Facetten'; end if;
  if (f->'firma'->>'Offline-5-A')::int <> 1 then raise exception 'Dublette doppelt gezählt: %', f->'firma'; end if;
  if not f->'stadt' ? 'Berlin' then raise exception 'Stadt der Dublettengruppe fehlt: %', f->'stadt'; end if;
  if f->'fuehrung'->>'mit' <> '1' or f->'abschluss'->>'2' <> '1' or f->'eigentuemer'->>'familie' <> '1'
     or f->'geschaeftsmodell'->>'beratung' <> '1' then
    raise exception 'Neue Facetten falsch: %', f;
  end if;
  perform f_vertrieb, dublette_von, passung_sortwert from public.stellen_passung;
  perform * from public.ranking_stellen('{}', array['Innovation']);  -- führt die ganze Abfrage aus (Spaltennamen)
  begin
    insert into public.sperrliste(unternehmen) values ('Offline-5-gibt-es-nicht');
    raise exception 'Unbekannte Firma gesperrt' using errcode='P0002';
  exception when insufficient_privilege or foreign_key_violation then null; end;
  begin
    insert into public.sperrliste(owner_id,unternehmen) values ('00000000-0000-4000-8000-000000003302','Offline-5-A');
    raise exception 'Fremder Besitzer angenommen' using errcode='P0002';
  exception when insufficient_privilege then null; end;
  begin
    insert into public.suchen(name,adresse) values ('Fremd','https://example.invalid/');
    raise exception 'Fremde Adresse gespeichert' using errcode='P0002';
  exception when check_violation then null; end;
  for i in 1..30 loop insert into public.suchen(name,adresse) values ('S'||i,'/stellen?q='||i); end loop;
  begin
    insert into public.suchen(name,adresse) values ('S31','/stellen');
    raise exception 'Mehr als 30 Suchen angenommen' using errcode='P0002';
  exception when raise_exception then null; end;
end $$;

select set_config('request.jwt.claim.sub','00000000-0000-4000-8000-000000003302',true);
do $$ declare n integer; begin
  if exists(select 1 from public.sperrliste) or exists(select 1 from public.suchen)
     or exists(select 1 from public.such_einstellung) then
    raise exception 'Fremde Nutzerdaten lesbar';
  end if;
  delete from public.suchen;
  get diagnostics n=row_count;
  if n<>0 then raise exception 'Fremde Suchen gelöscht'; end if;
  if not public.facetten()->'firma' ? 'Offline-5-B' then raise exception 'Sperrliste wirkt für andere Konten'; end if;
end $$;
reset role;

select set_config('request.jwt.claim.sub','',true);  -- Gäste haben keine Kennung
set local role anon;
do $$ declare f jsonb; begin
  f := public.facetten();  -- Gast-Zweig darf keine neue Spalte anfassen
  if f ? 'vertrieb' or f ? 'eigentuemer' then raise exception 'Gast sieht neue Facetten'; end if;
  if (f->'firma'->>'Offline-5-A')::int <> 2 then raise exception 'Gast-Facetten verändert: %', f->'firma'; end if;
  begin
    perform f_vertrieb from public.jobs;
    raise exception 'Gast liest neue Spalte' using errcode='P0002';
  exception when insufficient_privilege then null; end;
  begin
    perform * from public.sperrliste;
    raise exception 'Gast liest Sperrliste' using errcode='P0002';
  exception when insufficient_privilege then null; end;
end $$;
reset role;
rollback;
