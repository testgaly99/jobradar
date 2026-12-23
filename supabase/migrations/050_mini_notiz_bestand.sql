-- Migration 050 – Mini-Notiz für geschlossene Stellen ohne Bewerbung (Plan „Datenbank verkleinern“, Task 3)
-- Zweck: leert die Inhalte (Text, Abschnitte, Steckbrief, Anforderungen, Kurzbeschreibung, Arbeitsorte) geschlossener Stellen,
--   zu denen es keine Bewerbung gibt (auch keine nur „gemerkte“). Behalten werden Stammdaten, Schlüssel (text_hash, dublette_von)
--   und die KI-Spalten (ki, ki_hash, ki_modell, ki_version, studium, taetigkeit): erscheint die Anzeige mit gleichem Text wieder, wird nicht neu ausgewertet.
-- Reihenfolge: nach 049. Läuft lang, WAL bis Tabellengröße, vorher Plattenprüfung.
-- Portionen (je 5.000 Zeilen, Final-Review I2): so oft ausführen, bis die Statuszeile 0 zeigt; ≥ 10 Min Pause zwischen Portionen
--   (Checkpoints geben WAL frei). Mehrfach ausführbar (zeigt die Statuszeile 0, ändert ein weiterer Lauf 0 Zeilen).
-- Nebeneffekt: Der Trigger jobs_anforderungen_geaendert (018) feuert je Zeile, deren anforderungs_hash sich ändert (Wert → null),
--   und löscht dabei die cv_ergebnisse dieser Stelle (ein zusätzliches DELETE je Zeile). Gewollt: ohne Anforderungen sind sie veraltet.
-- ACHTUNG: löscht Inhalte – vorher Sicherung prüfen. Berührt nur status = 'geschlossen' (die Nachtläufe lesen nur 'offen').
begin;

update public.jobs j set text = null, abschnitte = null, steckbrief = null, anforderungsliste = null,
       anforderungs_hash = null, beschreibung_kurz = null, arbeitsorte = '[]'::jsonb
where j.id in (select j.id from public.jobs j where j.status = 'geschlossen'
  and not exists (select 1 from public.applications a where a.job_id = j.id)
  and (j.text is not null or j.abschnitte is not null or j.steckbrief is not null or j.anforderungsliste is not null
       or j.beschreibung_kurz is not null or j.arbeitsorte <> '[]'::jsonb)
  limit 5000);

commit;

-- Statuszeile: verbleibende Zeilen; 0 = fertig, sonst nach der Pause erneut ausführen
select count(*) as noch_mit_inhalt from public.jobs j
where j.status = 'geschlossen'
  and not exists (select 1 from public.applications a where a.job_id = j.id)
  and (j.text is not null or j.abschnitte is not null or j.steckbrief is not null or j.anforderungsliste is not null
       or j.beschreibung_kurz is not null or j.arbeitsorte <> '[]'::jsonb);
