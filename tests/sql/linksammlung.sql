-- Nur nach 035 (zweimal angewendet) auf künstlichem lokalem Wegwerf-Postgres.
-- Keine echte Supabase-Verbindung. Alles wird zurückgerollt.
\set ON_ERROR_STOP on
begin;
do $$ begin
  if current_database() <> 'jobradar_ranking_test'
     or current_setting('jobradar.testdatenbank', true) is distinct from 'nur-kuenstliche-daten'
     or current_setting('jobradar.offline_test', true) is distinct from 'linksammlung' then
    raise exception 'Isolierte persistente Testkennung fehlt';
  end if;
end $$;

do $$ begin
  -- (a) Spalten vorhanden, Check lehnt 1999 ab, 2026 ok
  if (select count(*) from information_schema.columns
      where table_schema='public' and table_name='stoebern_links'
        and column_name in ('neue_ausgabe_jahr','neue_ausgabe_seit')) <> 2 then
    raise exception 'Spalten neue_ausgabe_jahr/neue_ausgabe_seit fehlen';
  end if;
  insert into public.stoebern_links(titel, url, neue_ausgabe_jahr, neue_ausgabe_seit)
    values ('T', 'https://beispiel.de/x', 2026, current_date);
  begin
    insert into public.stoebern_links(titel, url, neue_ausgabe_jahr) values ('T2', 'https://beispiel.de/y', 1999);
    raise exception 'Jahr 1999 akzeptiert' using errcode='P0002';
  exception when check_violation then null;
  end;

  -- (b) service_role darf schreiben, unbekannter Code scheitert am Check
  insert into public.companies(name) values ('Beispiel AG');
  set local role service_role;
  insert into public.firmen_diagnose(name, diagnose) values ('Beispiel AG', 'nur_javascript');
  if not exists (select 1 from public.firmen_diagnose
                 where name='Beispiel AG' and geaendert_am = current_date) then
    raise exception 'service_role-Insert oder Vorgabe current_date fehlerhaft';
  end if;
  begin
    update public.firmen_diagnose set diagnose = 'quatsch' where name='Beispiel AG';
    raise exception 'Unbekannter diagnose-Code akzeptiert' using errcode='P0002';
  exception when check_violation then null;
  end;
  reset role;
end $$;

-- (c) anon und authenticated: select und insert auf firmen_diagnose scheitern an Rechten
do $$ declare r text; op text; begin
  foreach r in array array['anon','authenticated'] loop
    foreach op in array array['select','insert'] loop
      execute format('set local role %I', r);
      begin
        if op = 'select' then
          perform 1 from public.firmen_diagnose;
        else
          insert into public.firmen_diagnose(name, diagnose) values ('Beispiel AG', 'keine_website');
        end if;
        reset role;
        raise exception '% darf % (Rechte offen)', r, op using errcode='P0002';
      exception when insufficient_privilege then reset role;
      end;
    end loop;
  end loop;
end $$;
-- (d) API-Rollen haben auch keine indirekten Schreibrechte über den Monatslauf.
do $$ declare r text; op text; begin
  foreach r in array array['anon','authenticated'] loop
    foreach op in array array['SELECT','INSERT','UPDATE','DELETE'] loop
      if has_table_privilege(r, 'public.firmen_diagnose', op) then
        raise exception 'Diagnoserechte offen';
      end if;
    end loop;
    if has_function_privilege(r, 'public.aktualisiere_linksammlung(jsonb,jsonb)', 'EXECUTE') then
      raise exception 'Monatslaufrechte offen';
    end if;
  end loop;
end $$;

-- (e) Nummer/Art bleiben erhalten; ein späterer Fehler rollt das ganze Bündel zurück.
do $$ declare nummer bigint; begin
  insert into public.stoebern_links(titel,url,art) values ('Liste A 2025','https://quelle.example.invalid/alt','einfuegen') returning id into nummer;
  set local role service_role;
  perform public.aktualisiere_linksammlung(jsonb_build_array(jsonb_build_object('id',nummer,'titel','Liste A 2026',
    'url','https://quelle.example.invalid/neu','neue_ausgabe_seit','2026-12-04','neue_ausgabe_jahr',2026)),
    '[{"titel":"Liste B","url":"https://quelle.example.invalid/b"}]');
  if not exists (select 1 from public.stoebern_links where id=nummer and titel='Liste A 2026' and art='einfuegen') then
    raise exception 'Zuordnung verloren';
  end if;
  begin
    perform public.aktualisiere_linksammlung(jsonb_build_array(jsonb_build_object('id',nummer,'titel','Nicht speichern'),
      jsonb_build_object('id',-1,'titel','Unbekannt')), '[]');
    raise exception 'Unbekannte Nummer akzeptiert' using errcode='P0002';
  exception when raise_exception then null;
  end;
  if not exists (select 1 from public.stoebern_links where id=nummer and titel='Liste A 2026') then
    raise exception 'Halbes Buendel gespeichert';
  end if;
  if not exists (select 1 from public.stoebern_links where titel='Liste B' and art='stoebern') then
    raise exception 'Neuer Sammlungslink fehlt';
  end if;
  -- JSON-null setzt die Markierung zurück (neu=false im Monatslauf); fehlender Schlüssel ließe sie stehen.
  perform public.aktualisiere_linksammlung(jsonb_build_array(jsonb_build_object('id',nummer,
    'neue_ausgabe_seit',null,'neue_ausgabe_jahr',null)), '[]');
  if exists (select 1 from public.stoebern_links where id=nummer
             and (neue_ausgabe_seit is not null or neue_ausgabe_jahr is not null)) then
    raise exception 'Zuruecksetzen per null wirkungslos';
  end if;
  reset role;
end $$;
rollback;
