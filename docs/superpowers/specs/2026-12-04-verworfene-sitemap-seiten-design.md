# Verworfene Sitemap-Seiten merken – Entwurf (kurz)

Stand 2026-12-04, freigegeben vom Nutzer (Q501). Grundlage: Q497/Q499, STATUS P56.

## Warum

Der Tägliche Lauf schafft im Zeitbudget nur einen Teil der Sitemap-Firmen („Zeitbudget: 197 Firmen verschoben“). Der Sitemap-Adapter (`scraper/ats/sitemap.py`) lädt jede Stellenseite einzeln. Als „bekannt“ gelten nur gespeicherte offene Stellen (`db.lade_offene`). Seiten, die nach dem Laden aussortiert werden, lädt er deshalb jede Nacht neu (große internationale Firmen: je bis zu 300 Seiten, 6–10 Min.).

## Ziel

- Nach dem Laden aussortierte Seiten werden 30 Tage lang nicht neu geladen.
- Danach kehrt das Firmen-Budget `FIRMEN_BUDGET_S` (`scraper/run.py`) von 180 auf 75 Min. zurück, aber erst, wenn ein Lauf mit Migration 034 „verschoben: 0“ zeigt (eigener kleiner Schritt).

**Nicht-Ziele:** andere Adapter (sie holen eine Liste in einem Abruf), mehrere Läufe pro Tag, das Neuladen bekannter offener Stellen.
**Wäre ein Fehlschlag:** echte deutsche Stellen bleiben dauerhaft unsichtbar, oder private Firmen tauchen in öffentlichen Dateien oder Berichten auf.

## Vorgehen (Ansätze)

1. **Tabelle per Migration (gewählt, Q499/Q501).** Privat per RLS (Zugriffsregeln in der Datenbank), Verfall über ein Datum, keine Spuren im Repo.
2. Datei im öffentlichen Repo (verworfen): Sie würde private Firmen offenlegen und das Repo täglich ändern.
3. Seiten als `geschlossen` in `jobs` (verworfen): Wieder auftauchende echte Stellen würden dann nie neu geladen, und die Stellentabelle würde mit Auslandsstellen gefüllt.

## Entwurf

- **Migration 034** `verworfene_stellen`: `firma text`, `ext_id text`, `verworfen_am date`, Primärschlüssel `(firma, ext_id)`. RLS an, keine Policy: nur der Service-Schlüssel des Nachtlaufs liest und schreibt. Zweimal einspielbar.
- **Was als verworfen gilt:**
  1. Filter `ist_relevant` lehnt ab (Ausland, ausgeschlossener Titel).
  2. `_stelle` liefert `None` (abgelaufen).
  3. Seite ohne verwertbares JobPosting.
- **Was nicht als verworfen gilt:** Netz- und Serverfehler, 429 und Zeitüberschreitungen. Diese Seiten werden am nächsten Tag neu versucht.
- **Lauf:** Vor dem Abruf werden die Einträge der Firma geladen, die jünger als 30 Tage sind. Der Sitemap-Adapter überspringt sie ohne Laden, zählt sie im Hinweis als „verworfen bekannt“ und gibt sie weder als Stelle noch als „unverändert“ zurück. Nach dem Abruf schreibt der Lauf die neu verworfenen Seiten (Upsert, also Eintrag anlegen oder Datum erneuern) und löscht Einträge, die älter als 30 Tage sind.
- **Ohne 034:** Verhalten wie heute plus ein einmaliger Hinweis im Bericht (Muster wie bei 033). Der Bericht nennt nur Anzahlen, nie Firmennamen privater Firmen.

## Dem Builder überlassen

- die genaue Schnittstelle zwischen Adapter und `run.py` (zusätzlicher Parameter oder Rückmeldung je Seite)
- die Paging-Größe beim Laden
- die Testaufteilung
