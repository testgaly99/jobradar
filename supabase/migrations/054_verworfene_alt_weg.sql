-- Migration 054 (Plan „Datenbank verkleinern“, Task 11): alte Tabelle verworfene_stellen löschen.
-- Reihenfolge: nach 053 (die hat den Inhalt als Fingerabdruck nach verworfene_seiten kopiert). Mehrfach ausführbar.
-- ACHTUNG: löscht die Tabelle endgültig – erst nach Sicherungsprüfung und nachdem der Code nur noch verworfene_seiten nutzt.
begin;
drop table if exists public.verworfene_stellen;
commit;
