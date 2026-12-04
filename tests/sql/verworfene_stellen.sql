-- Nur nach 034 (zweimal angewendet) auf künstlichem lokalem Wegwerf-Postgres.
-- Keine echte Supabase-Verbindung. Alles wird zurückgerollt.
\set ON_ERROR_STOP on
begin;
do $$ begin
  if current_database() <> 'jobradar_ranking_test'
     or current_setting('jobradar.testdatenbank', true) is distinct from 'nur-kuenstliche-daten'
     or current_setting('jobradar.offline_test', true) is distinct from 'verworfene' then
    raise exception 'Isolierte persistente Testkennung fehlt';
  end if;
end $$;

do $$ begin
  -- (a) insert/select als Admin; (d) verworfen_am-Vorgabe = heute
  insert into public.verworfene_stellen(firma, ext_id) values ('Beispiel AG', 'abc');
  if not exists (select 1 from public.verworfene_stellen
                 where firma='Beispiel AG' and ext_id='abc' and verworfen_am = current_date) then
    raise exception 'Insert/Select oder Vorgabe current_date fehlerhaft';
  end if;

  -- (b) Dublette scheitert, Upsert klappt
  begin
    insert into public.verworfene_stellen(firma, ext_id) values ('Beispiel AG', 'abc');
    raise exception 'Dublette akzeptiert' using errcode='P0002';
  exception when unique_violation then null;
  end;
  insert into public.verworfene_stellen(firma, ext_id, verworfen_am)
    values ('Beispiel AG', 'abc', date '2020-01-01')
    on conflict (firma, ext_id) do update set verworfen_am = excluded.verworfen_am;
  if not exists (select 1 from public.verworfene_stellen
                 where firma='Beispiel AG' and ext_id='abc' and verworfen_am = date '2020-01-01') then
    raise exception 'Upsert hat verworfen_am nicht aktualisiert';
  end if;
end $$;

-- (c) anon und authenticated: select und insert müssen an fehlenden Rechten scheitern
do $$ declare r text; op text; begin
  foreach r in array array['anon','authenticated'] loop
    foreach op in array array['select','insert'] loop
      execute format('set local role %I', r);
      begin
        if op = 'select' then
          perform 1 from public.verworfene_stellen;
        else
          insert into public.verworfene_stellen(firma, ext_id) values ('X', 'y');
        end if;
        reset role;
        raise exception '% darf % (Rechte offen)', r, op using errcode='P0002';
      exception when insufficient_privilege then reset role;
      end;
    end loop;
  end loop;
end $$;
rollback;
