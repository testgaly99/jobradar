-- Migration 046 (P107): Nachtlauf findet seine Zeilen über kleine Teilindizes statt über die ganze Tabelle (Zeitüberschreitung 57014).
-- Die where-Bedingungen sind wortgleich zu den Abfragen (scraper/db.py, nein_ausblenden in 011), sonst nutzt der Planer sie nicht.
-- Im Supabase SQL Editor ausführen, nicht während des Täglichen Laufs (sperrt Schreiben auf jobs für Sekunden); mehrfach ausführbar.
begin;

create index if not exists jobs_offen_id_idx on public.jobs (id) where status = 'offen';  -- Keyset-Seiten
create index if not exists jobs_nein_sichtbar_idx on public.jobs (id) where studium = 'nein' and status = 'offen' and sichtbar;  -- nein_ausblenden
create index if not exists jobs_ohne_deutsch_idx on public.jobs (id) where status = 'offen' and (steckbrief -> 'deutsch') is null;  -- stellen_ohne_deutsch
create index if not exists jobs_titel_offen_idx on public.jobs (id) where status = 'offen' and sichtbar and studium is null and ki_modell is null;  -- titel_kandidaten

commit;
