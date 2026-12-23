-- Migration 055 (Plan „Datenbank verkleinern“, Task 11): Text nur einmal speichern.
-- Zweck: wo gegliederte Abschnitte da sind, ist jobs.text doppelt (volltext() baut den Text aus den Abschnitten, 052);
--   leerer Text ('') wird zu null. Stellen ohne Abschnitte behalten ihren Text.
-- Reihenfolge: nach 052. Erst nach Merge UND Vercel-/Actions-Deploy von Web und Python (alter Code filtert `text=neq.`/`text.ilike`);
--   läuft live lang, in Portionen (siehe unten); vorher Plattenprüfung.
-- Portionen (je 5.000 Zeilen, Final-Review I2): so oft ausführen, bis die Statuszeile 0 zeigt; ≥ 10 Min Pause zwischen Portionen
--   (Checkpoints geben WAL frei); vorher Plattenprüfung. Mehrfach ausführbar (zeigt die Statuszeile 0, ändert ein weiterer Lauf 0 Zeilen).
-- ACHTUNG: löscht Text – vorher Sicherung prüfen.
begin;

update public.jobs set text = null
where id in (select id from public.jobs
             where text = '' or (text is not null and jsonb_typeof(abschnitte) = 'array' and jsonb_array_length(abschnitte) > 0)
             limit 5000);

commit;

-- Statuszeile: verbleibende Zeilen; 0 = fertig, sonst nach der Pause erneut ausführen
select count(*) as text_doppelt from public.jobs
where text = '' or (text is not null and jsonb_typeof(abschnitte) = 'array' and jsonb_array_length(abschnitte) > 0);
