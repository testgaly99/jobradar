-- Migration 062: VACUUM-Takt für die Sichtbarkeitskarte (26.12.2026, Q1040). Im Supabase SQL Editor ausführen (mehrfach ausführbar).
-- Erst nach 061. Einspielen vormittags vor dem Täglichen Lauf, nicht zu den Minuten 5, 7, 20, 35 und 50 (Cron-Jobs).
-- ACHTUNG: Wer 061 danach erneut einspielt, stellt den Job auf stündlich zurück; dann 062 noch einmal ausführen.
-- Befund 25.12.: Während des Laufs veraltet die Sichtbarkeitskarte von jobs, Zählungen dauern 6-8 s (23.891 Heap Fetches).
-- Deshalb alle 15 min statt stündlich. Minuten 5/20/35/50: nicht zusammen mit dem Vorrat um :07. 0 MB.
-- Zurück auf stündlich: cron.schedule mit gleichem Namen und '20 * * * *'.
do $$ begin
  if exists (select 1 from pg_catalog.pg_available_extensions where name = 'pg_cron') then
    begin
      create extension if not exists pg_cron;
      perform cron.unschedule(jobid) from cron.job where jobname = 'jobs-sichtbarkeit';
      perform cron.schedule('jobs-sichtbarkeit', '5,20,35,50 * * * *', 'vacuum public.jobs');
      perform set_config('jobradar.vacuum_takt', 'alle 15 min eingerichtet', false);
    exception when others then
      raise warning 'pg_cron konnte nicht eingerichtet werden (%): vacuum public.jobs nach jedem Täglichen Lauf anders anstoßen', sqlerrm;
      perform set_config('jobradar.vacuum_takt', 'FEHLT: ' || sqlerrm, false);
    end;
  else
    raise warning 'pg_cron nicht verfügbar: vacuum public.jobs nach jedem Täglichen Lauf von Hand';
    perform set_config('jobradar.vacuum_takt', 'FEHLT: pg_cron nicht verfügbar', false);
  end if;
end $$;
