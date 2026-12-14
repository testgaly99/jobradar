# Taktgeber: verspätete GitHub-Zeitpläne (P100) – kurzer Entwurf

Stand 10.12.2026, Claude. Anlass: Nutzer „Kannst du was mit den GitHub timings machen“; Q792 „Erst A, dann ggf. B“.

## Warum

Seit 09.12. starten alle geplanten Läufe 12–15 h zu spät (Täglicher Lauf 04:00 → 17:43 UTC, Backup 05:00 → 18:40, Einrichtung 21:00 → 09:13 am Folgetag; githubstatus ohne Störung). GitHub-Doku: „The `schedule` event can be delayed during periods of high loads … High load times include the start of every hour … some queued jobs may be dropped … schedule your workflow to run at a different time of the hour.“ Per `workflow_dispatch` gestartete Läufe beginnen dagegen sofort. Zweites Problem: Startet der Wächter einen ausgebliebenen Lauf nach (Q754), kommt der verspätete geplante Lauf hinterher; `cancel-in-progress: false` reiht ihn ein → doppelter Lauf (Groq-Kontingent, Actions-Minuten privat P95).

## Ziele / Nicht-Ziele

- Ziel: Läufe starten möglichst nah am Sollzeitpunkt; kein Lauf läuft wegen Nachstart + Verspätung doppelt; Karriere-Suche behält 4 Läufe je Nacht.
- Nicht-Ziel: stündlicher Google-Lauf (eine Stunde Verspätung ist verschmerzbar); Minuten-Genauigkeit.
- Anti-Ziel: ein geplanter Lauf fällt still weg, obwohl heute keiner lief.

## Ansätze (Q792)

| | Ansatz | Abwägung | Entscheidung |
|---|---|---|---|
| A | Zeitpläne weg von :00 + Doppellauf-Sperre | nichts Neues; Wirkung ungewiss (Einrichtung um 21:00 war auch 12 h zu spät) | **jetzt** |
| B | Vercel-Cron als Wecker → `workflow_dispatch` | Gratis (Hobby: 100 Crons, je 1×/Tag, „±59 min“); Muster `web/lib/github-anstoss.ts`; zweiter Token für das private Repo; Vercel nennt Cron Jobs „legacy“ | **nur wenn A nicht reicht** (eigener Entwurf + Freigabe) |
| C | Supabase pg_cron + pg_net | sekundengenau; Gratis-Verfügbarkeit nicht dokumentiert, Migration, GitHub-Token in der DB, pg_net „beta“ | verworfen |

## Entwurf A

1. **Minuten verschieben** (nur die Minute, Stunden bleiben; keine zwei Läufe auf derselben Minute):
   öffentlich `taeglich` 0 4 → 23 4, `einrichtung` 0 21 → 13 21 (beide Zeilen), `ranglisten` 0 3 → 19 3, `sicherheit-erinnerung` 0 7 → 7 7;
   privat `backup` 0 5 → 11 5, `cv-abgleich` 0 6/0 7 → 37 6/37 7, `karriere-suche` 0 0-3 → 41 0-3, `linksammlung` 0 5 → 29 5, `restore-probe` 30 7 → 53 7. Unverändert: `waechter` (:17/:47), `google` (:07), `pendelzeiten` (aus).
2. **Doppellauf-Sperre** `scraper/doppellauf.py` (öffentlich, private Läufe holen den Code aus `main` wie `backup_pruefen`): erster Job `sperre` in jedem Workflow mit Zeitplan außer `google` und `waechter`; nur bei `github.event_name == 'schedule'`, sonst läuft alles wie bisher. Regel:
   - L = letzter Sollzeitpunkt des Zeitplans ≤ Startzeit dieses Laufs (`waechter.cron_zeitpunkte`).
   - Block = alle Sollzeitpunkte in (L − 24 h, L]; n = Anzahl (täglich 1, Karriere-Suche 4, CV-Abgleich 2).
   - k = andere Läufe desselben Workflows (jeder Auslöser), erstellt ab dem ersten Zeitpunkt des Blocks, Ergebnis erfolgreich oder noch laufend/wartend.
   - k ≥ n → dieser Lauf endet sofort grün mit Notiz „übersprungen: schon k Läufe seit HH:MM UTC“; die übrigen Jobs hängen per `needs`/`if` an der Sperre.
   - Lesefehler der GitHub-API → **nicht** überspringen (lieber doppelt als gar nicht, Anti-Ziel).
3. **Steckbriefe** (`docs/laeufe.yml`): kein neuer Lauf; Wächter-Tests decken die neuen Minuten über die Workflow-Dateien automatisch ab.
4. **Messen und B entscheiden:** Der Wächter schreibt schon „geplant HH:MM UTC, kam erst HH:MM UTC“. Nach 5 Tagen mit A wertet Claude diese Zeilen aus; liegt die typische Verspätung noch über 2 h, folgt ein Entwurf B zur Freigabe.

## Präzisierungen beim Planen (mit dem Plan freigegeben, Q794)

- **P1:** Gezählt werden nur `workflow_dispatch`-Läufe (nicht „jeder Auslöser“), weil der CV-Abgleich je Tag einen zweiten, jahreszeitlich übersprungenen geplanten Lauf hat, der sonst als „schon gelaufen“ zählen würde.
- **P2:** Läufe mit Titel ab „Teillauf“ (Einrichtung „nur privat“, CV-Probelauf) zählen nicht, weil sie den regulären Lauf nicht ersetzen.
- **P3:** Sperre nur in `taeglich`, `einrichtung` (öffentlich), `karriere-suche`, `cv-abgleich` (privat); privat als Schritt statt eigener Job (keine zusätzliche aufgerundete Job-Minute, P95). Minuten werden überall verschoben; auskommentierte Zeitpläne (`linksammlung`, `google`, `pendelzeiten`) bleiben, die Minute wird beim Einschalten gesetzt.
- **Beim Bauen (Claude):** Hauptjob/-schritt läuft bei `weiter != 'false'` (nicht `== 'true'`), damit eine selbst gescheiterte Sperre (leere Ausgabe) den Lauf nie still auslässt (Anti-Ziel).

## Dem Bauenden überlassen

Name und genaue Form des Sperr-Jobs je Workflow; Tests mit Attrappen der GitHub-API (keine echten Abrufe); ob die Notiz zusätzlich in die Schritt-Zusammenfassung geht.

## Grenzen (benannt)

Verspätung über 24 h: L ist dann schon der nächste Zeitpunkt, die Sperre zählt richtig weiter, aber der Wächter meldet „kam erst …“. Übersprungene Läufe zählen selbst als erfolgreich; dadurch kann höchstens ein weiterer überzähliger Lauf übersprungen werden, nie ein nötiger.

- Nur verspätete Läufe (Start ≥ Wächter-Toleranz 3 h nach Soll) dürfen überspringen; pünktliche laufen immer (Abschluss-Review: sonst hätten gestrige Handstarts heutige pünktliche Karriere-Läufe ausgelassen).
- Karriere-Suche: ein Wächter-Nachstart ersetzt nur einen von vier Läufen; in einer Verspätungsnacht laufen daher bis zu 5 Läufe (zusätzliche Actions-Minuten P95). Bewusst so, weil das Zählen geplanter Läufe den CV-Abgleich (P1) bräche.
- Ein wartender Handstart zählt als „läuft“; scheitert er danach, bleibt der Tag rot (Wächter meldet, startet aber nicht erneut). Selten, nicht still.
- Wird ein gesperrter Workflow später `umgebaut: true`, unterbricht ein übersprungener Lauf die Teilergebnis-Serie im Wächter (`_serie`); dann Sperre-Ausgang dort berücksichtigen.
