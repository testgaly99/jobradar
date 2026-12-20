-- Nur künstliches lokales Wegwerf-Postgres nach 001-047 und 048 (zweimal); keine echte Datenbank.
-- Kennzeichnungsprobe: facetten() und ranking_katalog() aus dem Vorrat (048) müssen exakt dasselbe liefern wie die Fassungen aus 047
-- und 010 (hier als facetten_alt() und ranking_katalog_alt()). Dazu Leck-, Rechte- und Plan-Probe.
\set ON_ERROR_STOP on
begin;
do $$ begin
  if current_database()<>'jobradar_ranking_test'
     or current_setting('jobradar.testdatenbank',true) is distinct from 'nur-kuenstliche-daten'
     or current_setting('jobradar.offline_test',true) is distinct from 'vorrat' then
    raise exception 'Isolierte persistente Testkennung fehlt';
  end if;
end $$;

-- Fassung aus 047 unverändert, nur umbenannt
create or replace function public.facetten_alt() returns jsonb
language plpgsql stable security invoker set search_path = '' as $$
declare erg jsonb;
begin
  if auth.uid() is null or current_user = 'anon' then  -- doppelt: die Rolle allein reicht, Gäste nie in den neuen Zweig
    with j as (
      select c.groesse_klasse, c.kategorie, j.erfahrungslevel, j.arbeitsmodell, j.vertragsart,
             j.abteilung, j.unternehmen, coalesce(j.gruppe_staedte, j.staedte) staedte,
             j.remote or coalesce(j.gruppe_remote, false) remote, j.land
      from public.jobs j join public.companies c on c.name = j.unternehmen
      where j.status = 'offen' and j.sichtbar and c.aktiv and j.dublette_von is null  -- 047: Gäste ohne Dubletten
    ),
    r as (
      select case when grouping(groesse_klasse) = 0 then 'groesse' when grouping(erfahrungslevel) = 0 then 'level'
                  when grouping(arbeitsmodell) = 0 then 'modell' when grouping(vertragsart) = 0 then 'vertrag'
                  when grouping(abteilung) = 0 then 'bereich' when grouping(unternehmen) = 0 then 'firma'
                  else 'land' end g,
             coalesce(groesse_klasse, erfahrungslevel, arbeitsmodell, vertragsart, abteilung, unternehmen, land) w,
             count(*) n
      from j
      group by grouping sets ((groesse_klasse), (erfahrungslevel), (arbeitsmodell), (vertragsart), (abteilung), (unternehmen), (land))
      union all select 'kategorie', w, count(*) from j, unnest(j.kategorie) w group by w
      union all select 'stadt', w, count(*) from j, unnest(j.staedte) w group by w
      union all select 'stadt', 'Remote', count(*) from j where remote having count(*) > 0
    )
    select coalesce(jsonb_object_agg(g, o), '{}'::jsonb) into erg
    from (select g, jsonb_object_agg(w, n) o from r
          where w is not null and w <> '' and lower(w) <> 'unbekannt' group by g) s;
    return erg;
  end if;
  with j as (
    select c.groesse_klasse, c.kategorie, j.erfahrungslevel, j.arbeitsmodell, j.vertragsart,
           j.abteilung, j.unternehmen, coalesce(j.gruppe_staedte, j.staedte) staedte,
           j.remote or coalesce(j.gruppe_remote, false) remote, j.land,
           j.f_vertrieb, case j.f_fuehrung when true then 'mit' when false then 'ohne' end f_fuehrung,
           j.f_abschluss::text f_abschluss, c.eigentuemer, c.geschaeftsmodell, j.f_kundenbranche,
           j.f_remote_gebiet
    from public.jobs j join public.companies c on c.name = j.unternehmen
    where j.status = 'offen' and j.sichtbar and c.aktiv and j.dublette_von is null
      and not exists (select 1 from public.sperrliste s where s.owner_id = auth.uid() and s.unternehmen = j.unternehmen)
  ),
  r as (
    select case when grouping(groesse_klasse) = 0 then 'groesse' when grouping(erfahrungslevel) = 0 then 'level'
                when grouping(arbeitsmodell) = 0 then 'modell' when grouping(vertragsart) = 0 then 'vertrag'
                when grouping(abteilung) = 0 then 'bereich' when grouping(unternehmen) = 0 then 'firma'
                when grouping(land) = 0 then 'land' when grouping(f_vertrieb) = 0 then 'vertrieb'
                when grouping(f_fuehrung) = 0 then 'fuehrung' when grouping(f_abschluss) = 0 then 'abschluss'
                when grouping(geschaeftsmodell) = 0 then 'geschaeftsmodell' else 'remote_gebiet' end g,
           coalesce(groesse_klasse, erfahrungslevel, arbeitsmodell, vertragsart, abteilung, unternehmen, land, f_vertrieb,
                    f_fuehrung, f_abschluss, geschaeftsmodell, f_remote_gebiet) w,
           count(*) n
    from j
    group by grouping sets ((groesse_klasse), (erfahrungslevel), (arbeitsmodell), (vertragsart), (abteilung), (unternehmen),
                            (land), (f_vertrieb), (f_fuehrung), (f_abschluss), (geschaeftsmodell), (f_remote_gebiet))
    union all select 'kategorie', w, count(*) from j, unnest(j.kategorie) w group by w
    union all select 'stadt', w, count(*) from j, unnest(j.staedte) w group by w
    union all select 'stadt', 'Remote', count(*) from j where remote having count(*) > 0
    union all select 'eigentuemer', w, count(*) from j, unnest(j.eigentuemer) w group by w
    union all select 'kundenbranche', w, count(*) from j, unnest(j.f_kundenbranche) w group by w
  )
  select coalesce(jsonb_object_agg(g, o), '{}'::jsonb) into erg
  from (select g, jsonb_object_agg(w, n) o from r
        where w is not null and w <> '' and lower(w) <> 'unbekannt' group by g) s;
  return erg;
end $$;
grant execute on function public.facetten_alt() to anon, authenticated;

-- Fassung aus 010 unverändert, nur umbenannt
create or replace function public.ranking_katalog_alt()
returns table(id text, name text, anzahl bigint)
language sql stable security invoker set search_path = '' as $$
  select l.id, l.name, count(distinct j.id)
  from public.ranking_listen l
  join public.ranking_ausgaben a on a.liste_id = l.id
  left join public.ranking_firmen f on f.ausgabe_id = a.id
  left join public.companies c on c.name = f.unternehmen and c.aktiv
  left join public.jobs j on j.unternehmen = c.name and j.status = 'offen' and j.sichtbar
  where public.ranking_ausgabe_aktuell(a.id)
  group by l.id, l.name
  order by l.name, l.id;
$$;
grant execute on function public.ranking_katalog_alt() to authenticated;

insert into auth.users(id) values ('00000000-0000-4000-8000-000000004801'),('00000000-0000-4000-8000-000000004802'),('00000000-0000-4000-8000-0000000048ad');
insert into public.admins(user_id) values ('00000000-0000-4000-8000-0000000048ad');
insert into public.companies(name,aktiv,fuer_alle,groesse_klasse,kategorie,eigentuemer,geschaeftsmodell) values
  ('Offline-V-A',true,true,'klein',array['IT','Handel'],array['familie','oeffentlich'],'beratung'),
  ('Offline-V-B',true,true,'gross',array['IT'],array['oeffentlich'],'hersteller'),
  ('Offline-V-C',true,true,'',array['unbekannt','Industrie'],array['boersennotiert'],'software'),
  ('Offline-V-D',true,true,null,null,null,null),
  ('Offline-V-E',true,true,'mittel',array['Finanzen'],array['konzerntochter'],'beratung'),   -- Sperrliste von Konto A
  ('Offline-V-Leer',true,true,'klein',array['IT'],null,null),                              -- keine offene Stelle
  ('Offline-V-Aus',false,true,'klein',array['Exot'],array['familie'],'handel'),            -- inaktiv: nirgends zählen
  ('Offline-V-Privat',true,false,'mittel',array['Privat'],array['konzerntochter'],'beratung');  -- nur für Konto A sichtbar
insert into public.firmen_sichtbar(unternehmen,owner_id) values ('Offline-V-Privat','00000000-0000-4000-8000-000000004801');
insert into public.sperrliste(owner_id,unternehmen) values ('00000000-0000-4000-8000-000000004801','Offline-V-E');

insert into public.jobs(id,unternehmen,titel,status,sichtbar,staedte,remote,arbeitsmodell,vertragsart,abteilung,erfahrungslevel,land,
                        f_vertrieb,f_fuehrung,f_abschluss,f_kundenbranche,f_remote_gebiet,erstmals_gesehen) values
  ('Offline-V-A:1','Offline-V-A','T','offen',true,array['München','Berlin'],true,'Vollzeit','unbefristet','IT','Einstieg','Deutschland','kein',true,1,array['Bank','Auto'],'de','2026-11-01'),
  ('Offline-V-A:2','Offline-V-A','T','offen',true,array['München'],false,'Teilzeit','befristet','HR','Senior','Deutschland','etwas',false,2,array['Bank'],'eu','2026-11-01'),
  ('Offline-V-A:3','Offline-V-A','T','geschlossen',true,array['Köln'],true,'Vollzeit','unbefristet','IT','Einstieg','Österreich','kein',true,3,array['Exot'],'de','2026-11-01'),
  ('Offline-V-A:4','Offline-V-A','T','offen',false,array['Köln'],true,'Vollzeit','unbefristet','IT','Einstieg','Österreich','kein',true,3,array['Exot'],'de','2026-11-01'),
  ('Offline-V-B:1','Offline-V-B','T','offen',true,array['Berlin','Hamburg','München'],false,'Hybrid','unbefristet','Finanzen','Berufserfahren','Deutschland','kein',null,4,array['Auto',''],null,'2026-11-01'),
  ('Offline-V-B:2','Offline-V-B','T','offen',true,array['Hamburg'],false,'','','','','',null,false,null,array['unbekannt'],null,'2026-11-01'),
  ('Offline-V-C:1','Offline-V-C','T','offen',true,array['Unbekannt',''],false,'Unbekannt','UNBEKANNT','Unbekannt','unbekannt','Unbekannt','ueberwiegend',true,1,null,null,'2026-11-01'),
  ('Offline-V-D:1','Offline-V-D','T','offen',true,null,true,null,null,null,null,null,null,null,null,null,null,'2026-11-01'),
  ('Offline-V-D:2','Offline-V-D','T','offen',true,null,false,null,null,null,null,null,null,null,null,null,null,'2026-11-01'),
  ('Offline-V-E:1','Offline-V-E','T','offen',true,array['Stuttgart'],false,'Vollzeit','befristet','IT','Senior','Schweiz','etwas',true,2,array['Pharma'],'eu','2026-11-01'),
  ('Offline-V-Aus:1','Offline-V-Aus','T','offen',true,array['Exot'],true,'Exot','Exot','Exot','Exot','Exot','kein',true,4,array['Exot'],null,'2026-11-01'),
  ('Offline-V-Privat:1','Offline-V-Privat','T','offen',true,array['Dresden'],false,'Vollzeit','unbefristet','IT','Senior','Deutschland','kein',true,4,array['Privat'],'de','2026-11-01'),
  ('Offline-V-Privat:2','Offline-V-Privat','T','geschlossen',true,array['Dresden'],false,'Vollzeit','unbefristet','IT','Senior','Deutschland','kein',true,4,array['Privat'],'de','2026-11-01');
-- Dublette (nur der Katalog zählt sie) und Gruppen-Städte/-Remote
insert into public.jobs(id,unternehmen,titel,status,sichtbar,staedte,remote,arbeitsmodell,land,dublette_von,erstmals_gesehen) values
  ('Offline-V-A:5','Offline-V-A','T','offen',true,array['Leipzig'],true,'Remote','Deutschland','Offline-V-A:1','2026-11-01');
update public.jobs set gruppe_staedte=array['München','Berlin','Leipzig'], gruppe_remote=true where id='Offline-V-A:1';
update public.jobs set gruppe_staedte=array['Hamburg'], gruppe_remote=false where id='Offline-V-B:2';

-- Ranglisten: l1 aktuelle Ausgabe (A, B, Privat, Aus, Leer) + alte Ausgabe (A, E); l2 (A, B); l3 ohne Firmen; l4 abgeschaltet
insert into public.ranking_listen(id,name,herausgeber,aktiv) values
  ('v-l1','V Liste 1','Test',true),('v-l2','V Liste 2','Test',true),('v-l3','V Liste 3 leer','Test',true),('v-l4','V Liste 4 aus','Test',false);
insert into public.ranking_ausgaben(id,liste_id,jahr,veroeffentlicht_am,geprueft_am,quelle_url,lizenz,gueltig_bis,freigegeben) values
  ('v-l1-alt','v-l1',2026,current_date-60,current_date,'https://example.com/a','Nur künstliche Testdaten',current_date+180,true),
  ('v-l1-neu','v-l1',2026,current_date-30,current_date,'https://example.com/a','Nur künstliche Testdaten',current_date+180,true),
  ('v-l2-neu','v-l2',2026,current_date-30,current_date,'https://example.com/b','Nur künstliche Testdaten',current_date+180,true),
  ('v-l3-neu','v-l3',2026,current_date-30,current_date,'https://example.com/c','Nur künstliche Testdaten',current_date+180,true),
  ('v-l4-neu','v-l4',2026,current_date-30,current_date,'https://example.com/d','Nur künstliche Testdaten',current_date+180,true);
insert into public.ranking_firmen(ausgabe_id,unternehmen,rang) values
  ('v-l1-alt','Offline-V-A',1),('v-l1-alt','Offline-V-E',2),
  ('v-l1-neu','Offline-V-A',1),('v-l1-neu','Offline-V-B',2),('v-l1-neu','Offline-V-Privat',3),('v-l1-neu','Offline-V-Aus',4),('v-l1-neu','Offline-V-Leer',5),
  ('v-l2-neu','Offline-V-A',1),('v-l2-neu','Offline-V-B',2),
  ('v-l4-neu','Offline-V-A',1);
-- Admin-Ausgaben und nie sichtbare Ausgaben: l5 nur Admin, l6 gemischt (alt: angemeldet, neu: admin), l7 unfreigegeben/künftig/abgelaufen
insert into public.ranking_listen(id,name,herausgeber,aktiv) values
  ('v-l5','V Liste 5 nur Admin','Test',true),('v-l6','V Liste 6 gemischt','Test',true),('v-l7','V Liste 7 nie sichtbar','Test',true);
insert into public.ranking_ausgaben(id,liste_id,jahr,veroeffentlicht_am,geprueft_am,quelle_url,lizenz,gueltig_bis,freigegeben,sichtbarkeit) values
  ('v-l5-adm','v-l5',2026,current_date-30,current_date,'https://example.com/e','Nur künstliche Testdaten',current_date+180,true,'admin'),
  ('v-l6-alt','v-l6',2026,current_date-60,current_date,'https://example.com/f','Nur künstliche Testdaten',current_date+180,true,'angemeldet'),
  ('v-l6-adm','v-l6',2026,current_date-30,current_date,'https://example.com/f','Nur künstliche Testdaten',current_date+180,true,'admin'),
  ('v-l7-unfrei','v-l7',2026,current_date-30,current_date,'https://example.com/g','Nur künstliche Testdaten',current_date+180,false,'angemeldet'),
  ('v-l7-kuenftig','v-l7',2026,current_date+5,current_date+5,'https://example.com/g','Nur künstliche Testdaten',current_date+180,true,'angemeldet'),
  ('v-l7-abgelaufen','v-l7',2025,current_date-400,current_date-390,'https://example.com/g','Nur künstliche Testdaten',current_date-10,true,'angemeldet');
insert into public.ranking_firmen(ausgabe_id,unternehmen,rang) values
  ('v-l5-adm','Offline-V-A',1),('v-l6-alt','Offline-V-A',1),('v-l6-adm','Offline-V-B',1),
  ('v-l7-unfrei','Offline-V-A',1),('v-l7-kuenftig','Offline-V-A',1),('v-l7-abgelaufen','Offline-V-A',1);

select public.facetten_vorrat_auffrischen();  -- als Besitzer, wie der Zeitplan (service_role)

-- 1. Gleichheit mit den alten Fassungen für Gast, Konto A (Sperrliste, private Firma) und Konto B
do $$ declare a jsonb; b jsonb; k text; rolle text; sub text; ka jsonb; kb jsonb; begin
  foreach rolle in array array['anon','authenticated','authenticated2','admin'] loop
    sub := case rolle when 'anon' then '' when 'authenticated' then '00000000-0000-4000-8000-000000004801' when 'admin' then '00000000-0000-4000-8000-0000000048ad' else '00000000-0000-4000-8000-000000004802' end;
    perform set_config('request.jwt.claim.sub', sub, true);
    execute 'set local role ' || case when rolle='anon' then 'anon' else 'authenticated' end;
    a := public.facetten(); b := public.facetten_alt();
    if rolle <> 'anon' then
      select coalesce(jsonb_agg(to_jsonb(x) order by x.id), '[]') into ka from public.ranking_katalog() x;
      select coalesce(jsonb_agg(to_jsonb(x) order by x.id), '[]') into kb from public.ranking_katalog_alt() x;
    end if;
    execute 'reset role';
    if a is distinct from b then
      for k in select distinct key from (select jsonb_object_keys(a) key union select jsonb_object_keys(b)) x order by 1 loop
        if a->k is distinct from b->k then
          raise exception 'facetten() weicht ab (%), Schlüssel %: neu % alt %', rolle, k, a->k, b->k;
        end if;
      end loop;
      raise exception 'facetten() weicht ab (%): neu % alt %', rolle, a, b;
    end if;
    if rolle <> 'anon' and not a ? 'vertrieb' then raise exception 'Angemeldeter Lauf (%) nahm nicht den angemeldeten Zweig', rolle; end if;
    if jsonb_array_length(jsonb_path_query_array(a, '$.keyvalue().key')) < 5 then raise exception 'Probe zu dünn (%): %', rolle, a; end if;
    if rolle <> 'anon' then
      if ka is distinct from kb then raise exception 'ranking_katalog() weicht ab (%): neu % alt %', rolle, ka, kb; end if;
      if jsonb_array_length(ka) < 3 then raise exception 'Katalog-Probe zu dünn (%): %', rolle, ka; end if;
      raise notice '% katalog: %', rolle, ka;
      -- feste Erwartung (nicht nur "neu = alt"): A hat 3 offene sichtbare Stellen (mit Dublette), B 2
      if rolle = 'authenticated2' and (exists (select 1 from jsonb_array_elements(ka) e where e->>'id' in ('v-l5','v-l7'))
         or not exists (select 1 from jsonb_array_elements(ka) e where e->>'id' = 'v-l6' and (e->>'anzahl')::int = 3)) then
        raise exception 'Katalog B: Nur-Admin-/unsichtbare Liste sichtbar oder v-l6 falsch: %', ka;
      end if;
      if rolle = 'admin' and (exists (select 1 from jsonb_array_elements(ka) e where e->>'id' = 'v-l7')
         or not exists (select 1 from jsonb_array_elements(ka) e where e->>'id' = 'v-l5' and (e->>'anzahl')::int = 3)
         or not exists (select 1 from jsonb_array_elements(ka) e where e->>'id' = 'v-l6' and (e->>'anzahl')::int = 2)) then
        raise exception 'Katalog Admin: v-l5/v-l6/v-l7 falsch: %', ka;
      end if;
    end if;
    raise notice '% ok: %', rolle, a;
  end loop;
end $$;

-- 2. Leck-Probe: Konto B sieht die private Firma von A weder in facetten() noch im Vorrat noch im Katalog; Gast auch nicht
do $$ declare f jsonb; n bigint; begin
  perform set_config('request.jwt.claim.sub', '00000000-0000-4000-8000-000000004802', true);
  set local role authenticated;
  f := public.facetten();
  select count(*) into n from public.facetten_vorrat where unternehmen = 'Offline-V-Privat';
  if f->'firma' ? 'Offline-V-Privat' or f->'stadt' ? 'Dresden' or f->'kategorie' ? 'Privat' then raise exception 'Leck: B sieht die private Firma in facetten(): %', f; end if;
  if n <> 0 then raise exception 'Leck: B liest % Vorratszeilen der privaten Firma von A', n; end if;
  if exists (select 1 from public.ranking_katalog() where id='v-l1' and anzahl <> (select anzahl from public.ranking_katalog_alt() where id='v-l1')) then
    raise exception 'Leck: Katalogzahl von B weicht ab';
  end if;
  perform set_config('request.jwt.claim.sub', '', true);
  set local role anon;
  select count(*) into n from public.facetten_vorrat where unternehmen in ('Offline-V-Privat', 'Offline-V-Aus');
  if n <> 0 then raise exception 'Leck: Gast liest % Vorratszeilen privater/inaktiver Firmen', n; end if;
  if (select count(*) from public.facetten_vorrat where variante = 'konto') = 0 then raise exception 'Gast sieht den Gast-Vorrat gar nicht'; end if;
  select count(*) into n from public.facetten_vorrat
   where variante <> 'konto' or gruppe not in ('groesse','level','modell','vertrag','bereich','land','firma','kategorie','stadt');
  if n <> 0 then raise exception 'Leck: Gast liest % Vorratszeilen außerhalb der 9 Gast-Gruppen von konto', n; end if;
  reset role;
  -- Gegenseite: A sieht seine private Firma (sonst wäre die Probe zahnlos)
  perform set_config('request.jwt.claim.sub', '00000000-0000-4000-8000-000000004801', true);
  set local role authenticated;
  select count(*) into n from public.facetten_vorrat where unternehmen = 'Offline-V-Privat';
  if n = 0 then raise exception 'A sieht die eigene private Firma nicht'; end if;
  reset role;
end $$;

-- 3. Rechte-Probe: kein Schreiben, kein Auffrischen für anon/authenticated (SQLSTATE 42501)
do $$ declare rolle text; stmt text; ok boolean; begin
  foreach rolle in array array['anon','authenticated'] loop
    execute 'set local role ' || rolle;
    foreach stmt in array array[
      $s$insert into public.facetten_vorrat(variante,unternehmen,gruppe,wert,anzahl) values ('gast','Offline-V-A','firma','Fake',1)$s$,
      $s$update public.facetten_vorrat set anzahl = 999$s$,
      $s$delete from public.facetten_vorrat$s$,
      $s$truncate public.facetten_vorrat$s$,
      $s$select public.facetten_vorrat_auffrischen()$s$] loop
      ok := false;
      begin execute stmt;
      exception when insufficient_privilege then ok := true; end;
      if not ok then raise exception 'Rechte: % darf: %', rolle, stmt; end if;
    end loop;
    execute 'reset role';
  end loop;
  set local role anon;  -- ranking_katalog() ist security definer: der Gast darf sie nicht aufrufen können
  begin perform * from public.ranking_katalog(); reset role; raise exception 'Rechte: anon darf ranking_katalog()';
  exception when insufficient_privilege then null; end;
  reset role;
  if exists (select 1 from public.facetten_vorrat where anzahl = 999 or wert = 'Fake') then raise exception 'Vorrat wurde verändert'; end if;
  begin set local role service_role; perform public.facetten_vorrat_auffrischen(); reset role;
  exception when insufficient_privilege then raise exception 'service_role darf nicht auffrischen'; end;
end $$;

-- 4. Sitzung ohne sub und service_role: facetten() wie alt (Gast-Zweig); ranking_katalog() ist ohne Nutzerkennung leer (K5, anders als 010)
do $$ declare rolle text; a jsonb; n int; begin
  perform set_config('request.jwt.claim.sub', '', true);
  foreach rolle in array array['authenticated','service_role'] loop
    execute 'set local role ' || rolle;
    a := public.facetten();
    select count(*) into n from public.ranking_katalog();
    if a is distinct from public.facetten_alt() then raise exception 'facetten() ohne sub weicht ab (%)', rolle; end if;
    if n <> 0 then raise exception 'ranking_katalog() ohne sub (%) nicht leer: % Zeilen', rolle, n; end if;
    execute 'reset role';
  end loop;
end $$;

-- 5. Firmenänderung ohne erneutes Auffrischen: inaktiv und privat wirken sofort (Vorrat unverändert)
do $$ declare rolle text; f jsonb; begin
  update public.companies set aktiv = false where name = 'Offline-V-B';
  update public.companies set fuer_alle = false where name = 'Offline-V-C';
  foreach rolle in array array['anon','authenticated'] loop
    perform set_config('request.jwt.claim.sub', case rolle when 'anon' then '' else '00000000-0000-4000-8000-000000004802' end, true);
    execute 'set local role ' || rolle;
    f := public.facetten();
    execute 'reset role';
    if f->'firma' ? 'Offline-V-B' or f->'firma' ? 'Offline-V-C' then raise exception 'Firmenänderung (%) wirkt nicht sofort: %', rolle, f->'firma'; end if;
    if not f->'firma' ? 'Offline-V-A' then raise exception 'Firma A fehlt nach Firmenänderung (%)', rolle; end if;
  end loop;
end $$;
-- 6. Plan-Probe (zuletzt: entzieht anon/authenticated alle Rechte auf jobs): facetten() und ranking_katalog() lesen jobs nicht mehr (Quelltext + Lauf ohne jedes Leserecht auf jobs)
do $$ declare q text; r text; begin
  foreach q in array array['public.facetten()', 'public.ranking_katalog()'] loop
    if pg_get_functiondef(q::regprocedure) ~* '(public\.)?jobs\y' then raise exception 'Plan: % nennt jobs im Quelltext', q; end if;
  end loop;
  foreach r in array array['anon','authenticated'] loop
    execute 'revoke all on public.jobs from ' || r;
  end loop;
  perform set_config('request.jwt.claim.sub', '', true);
  set local role anon;
  perform public.facetten();
  reset role;
  perform set_config('request.jwt.claim.sub', '00000000-0000-4000-8000-000000004801', true);
  set local role authenticated;
  perform public.facetten();
  perform * from public.ranking_katalog();
  reset role;
end $$;

rollback;
