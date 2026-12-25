-- Migration 061: Zählindex für gefilterte Listen + Städte-Schreibweise (24.12.2026). Im Supabase SQL Editor ausführen (mehrfach ausführbar).
-- Erst nach 059. Nicht zur Minute 20 (stündliches VACUUM, unten). Außerhalb des Täglichen Laufs ausführen: create index sperrt Schreiber auf jobs, bis der Index steht (liest den Heap einmal,
-- 86 MB; Schätzung 10-30 s auf Nano). Leser sind nicht betroffen. Platz: ≈ 4,7 MB (aus den echten Spaltenbreiten gerechnet, 25.343 Zeilen).
-- Befund 24.12. 13:07Z (Browserprobe nach Hotfix #185, Postgres-Log 57014): Listenansicht „Nach Rangliste“ MIT Stadt-/Remote-Filter =
--   Aggregat je Firma über jobs; kein Index deckt die Filterspalten, also Index Scan jobs_sichtbar_status_idx plus 10.800 Heap-Seiten
--   (42.800 Zeilen besucht, 39.600 wieder verworfen; EXPLAIN ANALYZE live: warm 0,65 s, kalt > 8 s → Abbruch). Dasselbe gilt für jede
--   Zählung mit Filter: Trefferzahl der Liste, Gast-Zählung (3 s), Passung-Zählung über stellen_passung, ranking_stellen (inline).
-- Lösung: ein Teilindex nur über offene sichtbare Haupteinträge, der alle Spalten trägt, die die Filter (web/lib/stellen.ts stellenFilter/
--   neueFilter) und die Policies lesen (jobs_select: id, sichtbar, unternehmen; jobs_select_anon: sichtbar, status, unternehmen). Postgres
--   beantwortet Zählung und Aggregat dann als Index-Only-Scan (≈ 600 Seiten statt 10.800), kalt unter 1 s, warm Millisekunden.
--   Nicht enthalten: text (Anzeigentext, TOAST; Volltextsuche bleibt ein Scan) und Firmenspalten (companies, eigener kleiner Join).
--   32 Spalten = Höchstzahl je Index. jobs_offen_firma_idx (059) bleibt: gleicher Schlüssel ohne Zusatzspalten, 192 kB (Dedup).
--   Index-Only-Scans brauchen eine aktuelle Sichtbarkeitskarte; die pflegt Autovacuum (24.12. 11.036/11.036 Seiten). Während des
--   Täglichen Laufs fällt sie seitenweise zurück, dann liest der Scan die geänderten Seiten nach (langsamer, nie langsamer als heute).
create index if not exists jobs_offen_zaehl_idx on public.jobs (unternehmen)
  include (id, status, sichtbar, dublette_von, titel, staedte, gruppe_staedte, remote, gruppe_remote, land, erfahrungslevel,
           arbeitsmodell, vertragsart, abteilung, deutsch_stufe, erstmals_gesehen, f_abschluss, f_erfahrung, f_fuehrung, f_vertrieb,
           f_gehalt_max, f_schaetz_max, f_befristet, f_urlaubstage, f_variabel, f_buerotage, f_remote_gebiet, f_workation,
           f_vermittler, f_ghost, f_kundenbranche)
  where status = 'offen' and sichtbar and dublette_von is null;

-- Städte in Großschreibung („BERLIN“ neben „Berlin“ im Stadt-Filter, Nutzer 24.12.). Live 24.12. 15:4x (lesend): staedte BERLIN 7,
-- HAMBURG 4, FRANKFURT 2, gruppe_staedte BERLIN 3; alle offen und einwortig, initcap ergibt also genau die Schreibweise der Städteliste.
-- Ursache: scraper/filter.py deutsche_staedte() baute den Namen aus dem Treffer-Text statt aus der Städteliste, seit diesem Stand kanonisch.
-- Bestand: unveränderte Stellen filtert der Lauf nicht neu (run.py „unveraendert“), deshalb einmal hier, gruppe_staedte gleich mit (sonst erst
-- nach dem nächsten Lauf, filterwerte.dubletten); der Vorrat (facetten_vorrat, stündlich) zeigt danach nur noch „Berlin“.
-- Je Spalte eine Anweisung, die nur Zeilen mit Großschreibung in genau dieser Spalte anfasst (leere Arrays und NULL bleiben unverändert).
-- Reihenfolge bleibt; enthält eine Stelle beide Schreibweisen, steht der Name danach doppelt (deutsche_staedte liefert ihn beim nächsten
-- Textwechsel einmal). Kein Trigger betroffen (einziger Trigger auf jobs: after update of anforderungs_hash).
update public.jobs
set staedte = (select array_agg(case when s = upper(s) and s <> initcap(s) then initcap(s) else s end order by o)
               from unnest(staedte) with ordinality u(s, o))
where exists (select 1 from unnest(staedte) s where s = upper(s) and s <> initcap(s));
update public.jobs
set gruppe_staedte = (select array_agg(case when s = upper(s) and s <> initcap(s) then initcap(s) else s end order by o)
                      from unnest(gruppe_staedte) with ordinality u(s, o))
where exists (select 1 from unnest(gruppe_staedte) s where s = upper(s) and s <> initcap(s));

-- Sichtbarkeitskarte aktuell halten (Nachmessung M8, 24.12.): Ein Index-Only-Scan liest jede Tabellenseite nach, die nicht als „alles sichtbar“
-- markiert ist. Nach dem Täglichen Lauf waren live nur 39,8 % markiert (relallvisible 4.391/11.036, 17:03Z); Autovacuum springt erst ab
-- ≈ 10.700 toten Zeilen an (Standard 50 + 20 %), lief zuletzt 13:04Z mitten im Lauf. Ohne frische Karte wirkt der Zählindex oben kaum.
-- Deshalb stündlich ein normales VACUUM (Minute 20, nach dem Vorrat um 7): überspringt markierte Seiten (Sekunden), nach dem Lauf einmal
-- ≈ 86 MB lesen. Sperre SHARE UPDATE EXCLUSIVE blockiert weder Lesen noch Schreiben, nur DDL (create index, vacuum full warten bis zum Ende).
-- 0 MB. Bewusst nicht autovacuum_vacuum_scale_factor senken: im 3-h-Lauf gäbe es dann bis zu ein Vacuum je Minute samt Index-Durchlauf.
-- Muster wie 048: pg_cron nur, wenn verfügbar (lokale Tests ohne pg_cron laufen trotzdem); ein Job gleichen Namens wird ersetzt.
do $$ begin
  if exists (select 1 from pg_catalog.pg_available_extensions where name = 'pg_cron') then
    begin
      create extension if not exists pg_cron;
      perform cron.unschedule(jobid) from cron.job where jobname = 'jobs-sichtbarkeit';
      perform cron.schedule('jobs-sichtbarkeit', '20 * * * *', 'vacuum public.jobs');
      perform set_config('jobradar.sichtbarkeit_zeitplan', 'stündlich eingerichtet', false);
    exception when others then
      raise warning 'pg_cron konnte nicht eingerichtet werden (%): vacuum public.jobs nach jedem Täglichen Lauf anders anstoßen', sqlerrm;
      perform set_config('jobradar.sichtbarkeit_zeitplan', 'FEHLT: ' || sqlerrm, false);
    end;
  else
    raise notice 'pg_cron nicht verfügbar: vacuum public.jobs nach jedem Täglichen Lauf von Hand';
    perform set_config('jobradar.sichtbarkeit_zeitplan', 'FEHLT: pg_cron nicht verfügbar', false);
  end if;
end $$;
