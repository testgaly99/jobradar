-- Migration 055 (Plan „Datenbank verkleinern“, Task 11): Text nur einmal speichern.
-- Zweck: wo gegliederte Abschnitte da sind, ist jobs.text doppelt (volltext() baut den Text aus den Abschnitten, 052);
--   leerer Text ('') wird zu null. Stellen ohne Abschnitte behalten ihren Text.
-- Reihenfolge: nach 052. Mehrfach ausführbar (zweiter Lauf ändert 0 Zeilen).
-- ACHTUNG: löscht Text – vorher Sicherung prüfen.
begin;

update public.jobs set text = null
where text = '' or (text is not null and jsonb_typeof(abschnitte) = 'array' and jsonb_array_length(abschnitte) > 0);

commit;

-- Statuszeile: muss 0 sein
select count(*) as text_doppelt from public.jobs
where text = '' or (text is not null and jsonb_typeof(abschnitte) = 'array' and jsonb_array_length(abschnitte) > 0);
