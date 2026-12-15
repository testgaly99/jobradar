-- Nur nach 001–041 (041 zweimal) auf künstlichem lokalem Wegwerf-Postgres.
-- Keine echte Supabase-Verbindung. Alles läuft in einer Transaktion und wird zurückgerollt.
\set ON_ERROR_STOP on
begin;
do $$ begin
  if current_database() <> 'jobradar_ranking_test'
     or current_setting('jobradar.testdatenbank', true) is distinct from 'nur-kuenstliche-daten'
     or current_setting('jobradar.offline_test', true) is distinct from 'bayern' then
    raise exception 'Isolierte persistente Testkennung fehlt';
  end if;
end $$;

do $$ declare link_id bigint; alle text[] := array['Top-Arbeitgeber','Beliebt bei Studierenden',
  'Große Unternehmen','Börsennotiert','Innovation','Wachstum & Startups','Top-Gehalt Tech','Bayern']; begin
  -- Ranglisten-Tabelle: Bayern gültig, Unbekanntes weiter abgelehnt.
  insert into public.ranking_listen(id,name,herausgeber,aktiv,kategorie)
    values ('probe-bayern','Probe','Probe',false,'Bayern');
  begin
    insert into public.ranking_listen(id,name,herausgeber,aktiv,kategorie)
      values ('probe-unbekannt','Probe','Probe',false,'Unbekannt');
    raise exception 'Unbekannte Kategorie akzeptiert' using errcode='P0002';
  exception when check_violation then null;
  end;

  -- Hand-Links.
  insert into public.stoebern_links(titel,url,art)
    values ('Beispiel-Liste','https://example.invalid/liste','einfuegen') returning id into link_id;
  update public.stoebern_links set kategorie='Bayern' where id=link_id;

  -- ranking_stellen: Bayern allein und alle acht gültig.
  perform * from public.ranking_stellen('{}', array['Bayern']);
  perform * from public.ranking_stellen('{}', alle);

  -- Neun Einträge und Unbekanntes scheitern mit 22023.
  begin
    perform * from public.ranking_stellen('{}', array_append(alle,'Bayern'));
    raise exception 'Neun Kategorien akzeptiert' using errcode='P0002';
  exception when sqlstate '22023' then null;
  end;
  begin
    perform * from public.ranking_stellen('{}', array['Unbekannt']);
    raise exception 'Unbekannte Kategorie in ranking_stellen akzeptiert' using errcode='P0002';
  exception when sqlstate '22023' then null;
  end;
end $$;
rollback;
