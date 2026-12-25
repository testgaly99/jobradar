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
insert into public.jobs(id, unternehmen, ort, staedte) values
  ('pendel-offen:1', 'Pendel Beispiel Offen','Beispielstadt',array['Beispielstadt']),
  ('pendel-offen:2', 'Pendel Beispiel Offen','Beispielstadt',array['Beispielstadt']),
  ('pendel-offen:3', 'Pendel Beispiel Offen','Beispielstadt',array['Beispielstadt']),
  ('pendel-privat:1', 'Pendel Beispiel Privat','Beispielstadt',array['Beispielstadt']);
insert into public.ranking_listen(id,name,herausgeber,aktiv,kategorie)
  values('pendel-test','Künstliche offene Liste','Beispiel',true,'Top-Arbeitgeber');
insert into public.ranking_ausgaben(id,liste_id,jahr,veroeffentlicht_am,geprueft_am,quelle_url,lizenz,gueltig_bis,freigegeben,sichtbarkeit)
  values('pendel-test-1','pendel-test',extract(year from current_date)::integer,current_date,current_date,
    'https://example.invalid/offen','CC0',current_date+30,true,'angemeldet');
insert into public.ranking_firmen(ausgabe_id,unternehmen,rang) values('pendel-test-1','Pendel Beispiel Offen',7);
-- Start zunächst über den einzigen erlaubten Browser-Schreibpfad anlegen.
insert into public.pendel_haltestellen(id,name,ort,lat,lon) values ('test-stop','Beispiel Bahnhof','Beispielstadt',48,11);
set local role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-4000-8000-000000003601',true);
select public.pendel_start_setzen('test-stop',5);
reset role;

set local role service_role;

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
select public.pendel_start_setzen('test-stop',5); -- identischer Start erhält vorhandene Zeiten
do $$ begin
  if (select count(*) from public.firmen_standorte) <> 2
     or (select count(*) from public.firmen_standort_suche) <> 2
     or (select count(*) from public.pendelzeiten) <> 2 then
    raise exception 'Eigene/private freigegebene Daten fehlen';
  end if;
  if (select count(*) from public.pendel_stellen(30,false)) <> 3
     or (select count(*) from public.pendel_stellen(30,true)) <> 0
     or (select count(*) from public.pendel_stellen(45,true)) <> 1 then
    raise exception 'Globaler Pendelfilter oder Unbekannt-Regel fehlerhaft';
  end if;
  if (select count(*) from public.ranking_pendel_stellen(array['pendel-test'],'{}',30,false)) <> 2
     or (select count(*) from public.ranking_pendel_stellen(array['pendel-test'],'{}',45,true)) <> 1
     or (select rang from public.ranking_pendel_stellen(array['pendel-test'],'{}',45,true)) <> 7
     or (select count(*) from public.ranking_pendel_stellen('{}',array['Top-Arbeitgeber'],45,true)) <> 1 then
    raise exception 'Ranglistenfilter verändert Zählung, Metadaten oder Kategoriepfad';
  end if;
  begin
    perform public.pendel_stellen(31,false);
    raise exception 'Ungültiger Filter akzeptiert' using errcode='P0002';
  exception when invalid_parameter_value then null; end;
  begin
    perform public.pendel_start_setzen('kein-stop',5);
    raise exception 'Falsche Haltestelle akzeptiert' using errcode='P0002';
  exception when invalid_parameter_value then null; end;
  begin
    perform public.pendel_start_setzen('test-stop',61);
    raise exception 'Fussweg ausserhalb 0..60 akzeptiert' using errcode='P0002';
  exception when invalid_parameter_value then null; end;
  if (select count(*) from public.pendelzeiten) <> 2 then raise exception 'Abgelehnte Änderung löscht Zeiten'; end if;
  begin
    update public.pendel_start set fussweg_min=0;
    raise exception 'Direkter Startwrite akzeptiert' using errcode='P0002';
  exception when insufficient_privilege then null; end;
  begin
    perform public.pendel_standort_setzen('pendel-offen:1','Beispielstadt','Beispielweg 5');
    raise exception 'Nichtadmin-RPC akzeptiert' using errcode='P0002';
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
  -- Ohne eigenen Start ignoriert der RPC auch einen direkt übergebenen Filter.
  if (select count(*) from public.pendel_stellen(15,true)) <> 3 then raise exception 'Filter ohne Start aktiv'; end if;
  perform public.pendel_start_setzen('test-stop',0);
  -- Eigener Start verwirft den zuvor gesetzten B-Cache; neue Daten folgen für den Besitzervergleich.
  begin
    delete from public.pendel_start;
    raise exception 'Direktes Startdelete erlaubt' using errcode='P0002';
  exception when insufficient_privilege then null; end;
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
  begin
    update public.firmen_standorte set adresse='Beispielweg 3';
    raise exception 'Direkter Adminwrite erlaubt' using errcode='P0002';
  exception when insufficient_privilege then null; end;
  begin
    perform public.pendel_standort_setzen('pendel-privat:1','Beispielstadt','Verboten 1');
    raise exception 'Admin-RPC für fremde Privatfirma erlaubt' using errcode='P0002';
  exception when insufficient_privilege then null; end;
  begin
    perform public.pendel_standort_setzen('pendel-offen:1','Andere Stadt','Verboten 2');
    raise exception 'Fremde Bürostadt erlaubt' using errcode='P0002';
  exception when invalid_parameter_value then null; end;
  perform public.pendel_standort_setzen('pendel-offen:1','Beispielstadt','Beispielweg 3');
  if not exists(select 1 from public.firmen_standorte where adresse='Beispielweg 3' and quelle='hand' and lat is null and lon is null) then
    raise exception 'Handadresse nicht vorgemerkt';
  end if;
end $$;
reset role;

do $$ declare t text; op text; begin
  foreach t in array array['firmen_standorte','firmen_standort_suche','pendel_haltestellen','pendel_start','pendelzeiten'] loop
    foreach op in array array['SELECT','INSERT','UPDATE','DELETE'] loop
      if has_table_privilege('anon','public.'||t,op) then raise exception 'Gastrecht offen: % %',t,op; end if;
    end loop;
    if not (select relrowsecurity from pg_class where oid=('public.'||t)::regclass) then raise exception 'RLS fehlt'; end if;
  end loop;
  if has_function_privilege('authenticated','public.speichere_pendelzeiten(uuid,jsonb,jsonb,jsonb)','EXECUTE')
     or has_function_privilege('anon','public.pendel_start_setzen(text,integer)','EXECUTE')
     or has_function_privilege('anon','public.pendel_standort_setzen(text,text,text)','EXECUTE')
     or has_function_privilege('anon','public.pendel_stellen(integer,boolean)','EXECUTE')
     or has_function_privilege('anon','public.ranking_pendel_stellen(text[],text[],integer,boolean,boolean)','EXECUTE') then
    raise exception 'Pendel-RPC unberechtigt ausführbar';
  end if;
end $$;
set local role anon;
do $$ begin
  begin
    perform 1 from public.pendel_start;
    raise exception 'Gast kann Start lesen' using errcode='P0002';
  exception when insufficient_privilege then null; end;
end $$;
reset role;

-- Handkorrektur verwirft alle Zeiten der Firma, auch aus anderen Konten.
do $$ begin
  if exists(select 1 from public.pendelzeiten where job_id='pendel-offen:1') then raise exception 'Handadresse lässt alte Zeiten stehen'; end if;
  if not exists(select 1 from public.pendelzeiten where job_id='pendel-privat:1') then raise exception 'Handadresse löscht fremde Firma'; end if;
end $$;
set local role service_role;
insert into public.pendelzeiten(owner_id,job_id,minuten) values('00000000-0000-4000-8000-000000003602','pendel-offen:1',45);
do $$ declare start jsonb; standorte jsonb; zeilen jsonb; ok boolean; begin
  select to_jsonb(s) into start from public.pendel_start s where owner_id='00000000-0000-4000-8000-000000003601';
  select jsonb_agg(to_jsonb(s) order by s.id) into standorte from public.firmen_standorte s where firma='Pendel Beispiel Offen';
  zeilen := '[{"job_id":"pendel-offen:1","minuten":25,"umstiege":0,"standort_id":null,"ungefaehr":true,"berechnet_am":"2026-12-01","stadt":"Beispielstadt","eingaben_hash":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"}]';
  ok:=public.speichere_pendelzeiten('00000000-0000-4000-8000-000000003601',start,standorte,zeilen);
  if not ok or not exists(select 1 from public.pendelzeiten where minuten=25) then raise exception 'Snapshotwrite fehlt'; end if;
  zeilen:=jsonb_set(zeilen,'{0,minuten}','99');
  update public.pendel_start set fussweg_min=6 where owner_id='00000000-0000-4000-8000-000000003601';
  if public.speichere_pendelzeiten('00000000-0000-4000-8000-000000003601',start,standorte,zeilen) then
    raise exception 'Alter Startsnapshot angenommen';
  end if;
  if not exists(select 1 from public.pendelzeiten where owner_id='00000000-0000-4000-8000-000000003601' and minuten=25) then
    raise exception 'Abgelehnter Startsnapshot hat dennoch geschrieben';
  end if;
  select to_jsonb(s) into start from public.pendel_start s where owner_id='00000000-0000-4000-8000-000000003601';
  update public.firmen_standorte set adresse='Beispielweg 4' where quelle='hand' and firma='Pendel Beispiel Offen';
  if public.speichere_pendelzeiten('00000000-0000-4000-8000-000000003601',start,standorte,zeilen) then
    raise exception 'Alter Bürosnapshot angenommen';
  end if;
  if not exists(select 1 from public.pendelzeiten where owner_id='00000000-0000-4000-8000-000000003601' and minuten=25) then
    raise exception 'Abgelehnter Bürosnapshot hat dennoch geschrieben';
  end if;
end $$;
reset role;
set local role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-4000-8000-000000003602',true);
do $$ begin
  if (select count(*) from public.pendel_stellen(30,true))<>0 or (select count(*) from public.pendel_stellen(45,true))<>1 then
    raise exception 'Filter nimmt Zeiten des anderen Besitzers';
  end if;
end $$;
select set_config('request.jwt.claim.sub','00000000-0000-4000-8000-000000003601',true);
do $$ begin
  if (select count(*) from public.pendel_stellen(30,true))<>1 then raise exception 'Eigener Zeitvergleich fehlt'; end if;
end $$;
select public.pendel_start_setzen('test-stop',7);
do $$ begin
  if exists(select 1 from public.pendelzeiten) then raise exception 'Startänderung lässt alte Zeiten stehen'; end if;
  if (select lat from public.pendel_start)<>48 or (select haltestelle_name from public.pendel_start)<>'Beispiel Bahnhof' then
    raise exception 'Vertrauenswürdige Katalogdaten fehlen';
  end if;
end $$;
select public.pendel_start_setzen(null,0);
do $$ begin
  if exists(select 1 from public.pendel_start) then raise exception 'Deaktivierung fehlt'; end if;
end $$;
reset role;
do $$ begin
  if not exists(select 1 from public.pendelzeiten where owner_id='00000000-0000-4000-8000-000000003602' and minuten=45) then
    raise exception 'Startänderung löscht fremden Cache';
  end if;
end $$;
-- Sichtbarkeitsentzug versteckt auch noch vorhandene abgeleitete private Job-IDs.
insert into public.pendelzeiten(owner_id,job_id,minuten) values('00000000-0000-4000-8000-000000003601','pendel-privat:1',20);
delete from public.firmen_sichtbar where unternehmen='Pendel Beispiel Privat';
set local role authenticated;
do $$ begin
  if exists(select 1 from public.pendelzeiten) then raise exception 'Privater Cache nach Sichtbarkeitsentzug lesbar'; end if;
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
-- Neue Regeln: geschlossene/unsichtbare Stellen fehlen, Remote-Stellen bleiben immer drin, RLS gilt beim Remote-Nachschlag.
insert into auth.users(id) values
  ('00000000-0000-4000-8000-000000003604'), ('00000000-0000-4000-8000-000000003605'), ('00000000-0000-4000-8000-000000003606');
insert into public.companies(name, fuer_alle) values ('Pendel Remote Offen', true), ('Pendel Remote Privat', false);
insert into public.firmen_sichtbar(unternehmen, owner_id) values ('Pendel Remote Privat', '00000000-0000-4000-8000-000000003606');
insert into public.jobs(id, unternehmen, ort, staedte, remote, status, sichtbar) values
  ('pendel-r:1', 'Pendel Remote Offen', 'Beispielstadt', array['Beispielstadt'], true,  'offen',       true),  -- remote, unbekannt
  ('pendel-r:2', 'Pendel Remote Offen', 'Beispielstadt', array['Beispielstadt'], false, 'offen',       true),  -- vor Ort, unbekannt
  ('pendel-r:3', 'Pendel Remote Offen', 'Beispielstadt', array['Beispielstadt'], true,  'geschlossen', true),  -- geschlossen
  ('pendel-r:4', 'Pendel Remote Offen', 'Beispielstadt', array['Beispielstadt'], true,  'offen',       false), -- unsichtbar (nur per Bewerbung lesbar)
  ('pendel-r:5', 'Pendel Remote Offen', 'Beispielstadt', array['Beispielstadt'], false, 'geschlossen', true),  -- geschlossen, 10 Min
  ('pendel-r:6', 'Pendel Remote Offen', 'Beispielstadt', array['Beispielstadt'], false, 'offen',       false), -- unsichtbar, 10 Min
  ('pendel-r:7', 'Pendel Remote Offen', 'Beispielstadt', array['Beispielstadt'], false, 'offen',       true),  -- bekannt, 20 Min
  ('pendel-rp:1','Pendel Remote Privat','Beispielstadt', array['Beispielstadt'], true,  'offen',       true);  -- fremde Privatfirma
insert into public.applications(owner_id, job_id, firma)
  select '00000000-0000-4000-8000-000000003604', id, 'Pendel Remote Offen' from public.jobs where id in ('pendel-r:3','pendel-r:4','pendel-r:5','pendel-r:6');
insert into public.ranking_firmen(ausgabe_id,unternehmen,rang) values('pendel-test-1','Pendel Remote Offen',8);
-- Start über den RPC setzen (verwirft Zeiten), danach berechnete Zeiten als Dienst anlegen.
set local role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-4000-8000-000000003604',true);
select public.pendel_start_setzen('test-stop',5);
reset role;
insert into public.pendelzeiten(owner_id,job_id,minuten) values
  ('00000000-0000-4000-8000-000000003604','pendel-r:5',10), ('00000000-0000-4000-8000-000000003604','pendel-r:6',10),
  ('00000000-0000-4000-8000-000000003604','pendel-r:7',20);
set local role authenticated;
select set_config('request.jwt.claim.sub','00000000-0000-4000-8000-000000003604',true);
do $$ declare ids text[]; begin
  -- Vorbedingung: die Zeilen sind per RLS lesbar, sonst wäre der Filter nicht der Grund für ihr Fehlen.
  if (select count(*) from public.jobs where id in ('pendel-r:3','pendel-r:4','pendel-r:5','pendel-r:6')) <> 4 then
    raise exception 'Vorbedingung: geschlossene/unsichtbare Stellen per Bewerbung nicht lesbar';
  end if;
  select array_agg(id order by id) into ids from public.pendel_stellen(30,true) where id like 'pendel-r:%';
  if ids is distinct from array['pendel-r:1','pendel-r:7'] then raise exception 'pendel_stellen(30,true): %', ids; end if;
  select array_agg(id order by id) into ids from public.pendel_stellen(30,false) where id like 'pendel-r:%';
  if ids is distinct from array['pendel-r:1','pendel-r:2','pendel-r:7'] then raise exception 'pendel_stellen(30,false): %', ids; end if;
  select array_agg(id order by id) into ids from public.pendel_stellen(15,true) where id like 'pendel-r:%';
  if ids is distinct from array['pendel-r:1'] then raise exception 'Remote fehlt bei kleinem Maximum: %', ids; end if;
  if exists(select 1 from public.pendel_stellen(null,false) where id in ('pendel-r:3','pendel-r:4','pendel-r:5','pendel-r:6')) then
    raise exception 'Geschlossene oder unsichtbare Stelle in pendel_stellen';
  end if;
  -- Ranglistenpfad: Remote bleibt, vor Ort ohne Zeit fällt bei nur_bekannt weg.
  select array_agg(id order by id) into ids from public.ranking_pendel_stellen(array['pendel-test'],'{}',30,true) where id like 'pendel-r:%';
  if not 'pendel-r:1' = any(ids) or 'pendel-r:2' = any(ids) or not 'pendel-r:7' = any(ids) then
    raise exception 'ranking_pendel_stellen(30,true): %', ids;
  end if;
  select array_agg(id order by id) into ids from public.ranking_pendel_stellen(array['pendel-test'],'{}',15,true) where id like 'pendel-r:%';
  if not 'pendel-r:1' = any(ids) or 'pendel-r:2' = any(ids) or 'pendel-r:7' = any(ids) then
    raise exception 'ranking_pendel_stellen(15,true): %', ids;
  end if;
  -- RLS: private Fremdfirma ist nicht lesbar; der Remote-Nachschlag verrät sie nicht (gleich wie unbekannte Kennung).
  if exists(select 1 from public.jobs where id='pendel-rp:1') then raise exception 'Vorbedingung: Privatstelle sichtbar'; end if;
  if public.pendel_passt('pendel-rp:1',30,true) or public.pendel_passt('gibt-es-nicht',30,true)
     or exists(select 1 from public.pendel_stellen(30,false) where id='pendel-rp:1')
     or exists(select 1 from public.ranking_pendel_stellen(array['pendel-test'],'{}',30,false) where id='pendel-rp:1') then
    raise exception 'Remote-Nachschlag zeigt Stelle einer fremden Privatfirma';
  end if;
end $$;
-- Gegenkontrolle: wer die Privatfirma sehen darf, bekommt die Remote-Stelle.
select set_config('request.jwt.claim.sub','00000000-0000-4000-8000-000000003606',true);
select public.pendel_start_setzen('test-stop',5);
do $$ begin
  if not public.pendel_passt('pendel-rp:1',30,true)
     or not exists(select 1 from public.pendel_stellen(30,true) where id='pendel-rp:1') then
    raise exception 'Berechtigte sieht private Remote-Stelle nicht';
  end if;
end $$;
reset role;
rollback;
