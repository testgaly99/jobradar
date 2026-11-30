-- Nur nach 001–029 (029 zweimal) auf künstlichem lokalem Wegwerf-Postgres.
-- Keine echte Supabase-Verbindung. Rechte/Policies bleiben durch 029 unverändert.
\set ON_ERROR_STOP on
begin;
do $$ begin
  if current_database() <> 'jobradar_ranking_test'
     or current_setting('jobradar.testdatenbank', true) is distinct from 'nur-kuenstliche-daten'
     or current_setting('jobradar.offline_test', true) is distinct from 'rankings' then
    raise exception 'Isolierte persistente Testkennung fehlt';
  end if;
end $$;

do $$ declare link_id bigint; wert text; begin
  -- Vorhandene Aufrufer ohne neue Felder bleiben gültig.
  insert into public.stoebern_links(titel,url,art)
    values ('Beispiel-Liste','https://example.invalid/liste','einfuegen') returning id into link_id;
  if exists(select 1 from public.stoebern_links where id=link_id
            and (kategorie is not null or herausgeber is not null)) then
    raise exception 'Neue Spalten sind nicht optional';
  end if;
  foreach wert in array array['Top-Arbeitgeber','Beliebt bei Studierenden','Große Unternehmen',
    'Börsennotiert','Innovation','Wachstum & Startups','Top-Gehalt Tech'] loop
    update public.stoebern_links set kategorie=wert where id=link_id;
  end loop;
  foreach wert in array array['','Unbekannt'] loop
    begin
      update public.stoebern_links set kategorie=wert where id=link_id;
      raise exception 'Ungültige Kategorie akzeptiert' using errcode='P0002';
    exception when check_violation then null;
    end;
  end loop;
  foreach wert in array array['A',repeat('A',200),' Beispiel-Herausgeber '] loop
    update public.stoebern_links set herausgeber=wert where id=link_id;
  end loop;
  foreach wert in array array['','   ',repeat('A',201)] loop
    begin
      update public.stoebern_links set herausgeber=wert where id=link_id;
      raise exception 'Ungültiger Herausgeber akzeptiert' using errcode='P0002';
    exception when check_violation then null;
    end;
  end loop;
  update public.stoebern_links set kategorie=null,herausgeber=null where id=link_id;
  if not exists(select 1 from public.stoebern_links where id=link_id
      and titel='Beispiel-Liste' and url='https://example.invalid/liste' and art='einfuegen') then
    raise exception 'Bestehende Linkfelder verändert';
  end if;
end $$;
rollback;
