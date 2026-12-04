-- Nur künstliches lokales Wegwerf-Postgres nach 036 (zweimal); keine echte Datenbank.
\set ON_ERROR_STOP on
begin;
do $$ begin
  if current_database() <> 'jobradar_ranking_test'
     or current_setting('jobradar.testdatenbank', true) is distinct from 'nur-kuenstliche-daten'
     or current_setting('jobradar.offline_test', true) is distinct from 'pendelzeit' then
    raise exception 'Isolierte persistente Testkennung fehlt';
  end if;
end $$;

insert into auth.users(id) values
  ('00000000-0000-4000-8000-000000003601'),
  ('00000000-0000-4000-8000-000000003602'),
  ('00000000-0000-4000-8000-000000003603');
insert into public.admins(user_id) values ('00000000-0000-4000-8000-000000003603');
insert into public.companies(name, fuer_alle) values ('Pendel Beispiel Offen', true), ('Pendel Beispiel Privat', false);
insert into public.firmen_sichtbar(unternehmen, owner_id)
  values ('Pendel Beispiel Privat', '00000000-0000-4000-8000-000000003601');
insert into public.jobs(id, unternehmen) values ('pendel-offen:1', 'Pendel Beispiel Offen'), ('pendel-privat:1', 'Pendel Beispiel Privat');

set local role service_role;
insert into public.pendel_haltestellen(id, name, ort, lat, lon) values ('test-stop', 'Beispiel Bahnhof', 'Beispielstadt', 48, 11);
insert into public.firmen_standorte(firma, stadt, adresse, lat, lon, quelle) values
  ('Pendel Beispiel Offen', 'Beispielstadt', 'Beispielweg 1', 48, 11, 'osm'),
  ('Pendel Beispiel Privat', 'Beispielstadt', 'Beispielweg 2', 48, 11, 'hand');
insert into public.firmen_standort_suche(firma, stadt, ergebnis) values
  ('Pendel Beispiel Offen', 'Beispielstadt', 'gefunden'), ('Pendel Beispiel Privat', 'Beispielstadt', 'gefunden');
insert into public.pendelzeiten(owner_id, job_id, minuten, umstiege, standort_id) values
  ('00000000-0000-4000-8000-000000003601', 'pendel-offen:1', 35, 1,
    (select id from public.firmen_standorte where firma='Pendel Beispiel Offen')),
  ('00000000-0000-4000-8000-000000003601', 'pendel-privat:1', null, null,
    (select id from public.firmen_standorte where firma='Pendel Beispiel Privat')),
  ('00000000-0000-4000-8000-000000003602', 'pendel-offen:1', 45, 2, null);
reset role;

-- Service-Checks gelten auch bei RLS-Umgehung: Werte bleiben innerhalb der fachlichen Grenzen.
do $$ declare wert double precision; begin
  foreach wert in array array['NaN'::double precision, 'Infinity'::double precision, '-Infinity'::double precision, 91] loop
    begin
      update public.pendel_haltestellen set lat=wert where id='test-stop';
      raise exception 'Ungueltige Koordinate akzeptiert' using errcode='P0002';
    exception when check_violation then null; end;
  end loop;
  begin
    update public.firmen_standorte set quelle='unbekannt';
    raise exception 'Ungueltige Quelle akzeptiert' using errcode='P0002';
  exception when check_violation then null; end;
  begin
    update public.firmen_standort_suche set ergebnis='vielleicht';
    raise exception 'Ungueltiges Suchergebnis akzeptiert' using errcode='P0002';
  exception when check_violation then null; end;
  begin
    update public.pendelzeiten set minuten=181;
    raise exception 'Zu lange Pendelzeit akzeptiert' using errcode='P0002';
  exception when check_violation then null; end;
  begin
    update public.pendelzeiten set umstiege=-1;
    raise exception 'Negative Umstiege akzeptiert' using errcode='P0002';
  exception when check_violation then null; end;
end $$;

set local role authenticated;
select set_config('request.jwt.claim.sub', '00000000-0000-4000-8000-000000003601', true);
insert into public.pendel_start(haltestelle_id, haltestelle_name, lat, lon, fussweg_min)
  values ('test-stop', 'Beispiel Bahnhof', 48, 11, 5);
do $$ begin
  if (select count(*) from public.firmen_standorte) <> 2
     or (select count(*) from public.firmen_standort_suche) <> 2
     or (select count(*) from public.pendelzeiten) <> 2 then
    raise exception 'Eigene/private freigegebene Daten fehlen';
  end if;
  update public.pendel_start set fussweg_min=60;
  begin
    update public.pendel_start set fussweg_min=61;
    raise exception 'Fussweg ausserhalb 0..60 akzeptiert' using errcode='P0002';
  exception when check_violation then null; end;
  begin
    update public.pendel_start set owner_id='00000000-0000-4000-8000-000000003602';
    raise exception 'Fremder Besitzer akzeptiert' using errcode='P0002';
  exception when insufficient_privilege then null; end;
  begin
    insert into public.firmen_standorte(firma, stadt, adresse, lat, lon, quelle)
      values ('Pendel Beispiel Offen', 'Beispielstadt', 'Nicht erlaubt 1', 48, 11, 'hand');
    raise exception 'Nicht-Admin darf Standort anlegen' using errcode='P0002';
  exception when insufficient_privilege then null; end;
end $$;

select set_config('request.jwt.claim.sub', '00000000-0000-4000-8000-000000003602', true);
do $$ declare n integer; op text; begin
  if exists(select 1 from public.pendel_start)
     or (select count(*) from public.pendelzeiten) <> 1
     or (select count(*) from public.firmen_standorte) <> 1
     or (select count(*) from public.firmen_standort_suche) <> 1 then
    raise exception 'Fremde Nutzer- oder Firmendaten lesbar';
  end if;
  update public.pendel_start set fussweg_min=0;
  get diagnostics n=row_count;
  if n <> 0 then raise exception 'Fremder Start veraendert'; end if;
  delete from public.pendel_start;
  get diagnostics n=row_count;
  if n <> 0 then raise exception 'Fremder Start geloescht'; end if;
  begin
    insert into public.pendelzeiten(owner_id,job_id,minuten,standort_id)
      values (auth.uid(),'pendel-privat:1',1,1);
    raise exception 'Berechnete Zeile mit fremden Referenzen angelegt' using errcode='P0002';
  exception when insufficient_privilege then null; end;
  foreach op in array array['INSERT','UPDATE','DELETE'] loop
    if has_table_privilege('authenticated','public.pendelzeiten',op) then
      raise exception 'Berechnete Werte fuer Browser schreibbar';
    end if;
  end loop;
  begin
    update public.pendelzeiten set minuten=1;
    raise exception 'Berechnete Zeile veraendert' using errcode='P0002';
  exception when insufficient_privilege then null; end;
  begin
    delete from public.pendelzeiten;
    raise exception 'Berechnete Zeile geloescht' using errcode='P0002';
  exception when insufficient_privilege then null; end;
end $$;

select set_config('request.jwt.claim.sub', '00000000-0000-4000-8000-000000003603', true);
do $$ declare n integer; begin
  if (select count(*) from public.firmen_standorte) <> 1
     or (select count(*) from public.firmen_standort_suche) <> 1 then
    raise exception 'Admin sieht fremde Privatfirma';
  end if;
  update public.firmen_standorte set adresse='Beispielweg 3' where firma='Pendel Beispiel Offen';
  get diagnostics n=row_count;
  if n <> 1 then raise exception 'Admin darf sichtbaren Standort nicht aendern'; end if;
  update public.firmen_standorte set adresse='Verboten' where firma='Pendel Beispiel Privat';
  get diagnostics n=row_count;
  if n <> 0 then raise exception 'Admin darf fremde Privatfirma aendern'; end if;
end $$;
reset role;

do $$ declare t text; op text; begin
  foreach t in array array['firmen_standorte','firmen_standort_suche','pendel_haltestellen','pendel_start','pendelzeiten'] loop
    foreach op in array array['SELECT','INSERT','UPDATE','DELETE'] loop
      if has_table_privilege('anon','public.'||t,op) then raise exception 'Gastrecht offen: % %',t,op; end if;
    end loop;
    if not (select relrowsecurity from pg_class where oid=('public.'||t)::regclass) then raise exception 'RLS fehlt'; end if;
  end loop;
end $$;
set local role anon;
do $$ begin
  begin
    perform 1 from public.pendel_start;
    raise exception 'Gast kann Start lesen' using errcode='P0002';
  exception when insufficient_privilege then null; end;
end $$;
reset role;

-- Bestehende Firmen-/Stellenkennungen koennen wechseln; Nutzerloeschung raeumt ihre Daten auf.
update public.companies set name='Pendel Beispiel Umbenannt' where name='Pendel Beispiel Offen';
do $$ begin
  if not exists(select 1 from public.firmen_standorte where firma='Pendel Beispiel Umbenannt')
     or not exists(select 1 from public.firmen_standort_suche where firma='Pendel Beispiel Umbenannt') then
    raise exception 'Firmenumbenennung nicht weitergereicht';
  end if;
end $$;
delete from auth.users where id='00000000-0000-4000-8000-000000003601';
do $$ begin
  if exists(select 1 from public.pendel_start where owner_id='00000000-0000-4000-8000-000000003601')
     or exists(select 1 from public.pendelzeiten where owner_id='00000000-0000-4000-8000-000000003601') then
    raise exception 'Nutzerloeschung hinterlaesst Pendeldaten';
  end if;
end $$;
delete from public.jobs where id='pendel-offen:1';
do $$ begin
  if exists(select 1 from public.pendelzeiten where job_id='pendel-offen:1') then
    raise exception 'Stellenloeschung hinterlaesst Pendeldaten';
  end if;
end $$;
rollback;
