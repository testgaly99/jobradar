# Paket 3: Backup = Lauf 1 des Regelwerks – Teilplan

Stand 10.12.2026 ~09:00 Berlin, Claude. Quelle: Gesamtplan `docs/plans/2026-12-09-gesamtplan-offene-punkte.md` Abschnitt 3 Nr. 3 (E1a, E1d, E6), Spec `docs/superpowers/specs/2026-12-09-laeufe-regelwerk-design.md` 6.1–6.4/6.7. Freigabe: Teilplan setzt nur Entscheidungen aus Abschnitt 2 um (Rahmen F1).

**Ziel:** Das tägliche Backup (privat `backup.yml`) speichert nie still eine leere oder eingebrochene Sicherung, meldet jeden Fehlschlag sofort (E1a), prüft das Lebenszeichen des privaten Wächters (E1d) und wird monatlich probehalber zurückgespielt (E6).

**Nicht-Ziele:** Aufnahmen echter Dienst-Antworten (pg_dump liefert nur Datei oder Fehler); Vorab-Hochrechnung der Dateigröße (Wächter prüft Repo-Größe und „Datei > 90 MB“ schon); andere Läufe.

## Task 1: Backup prüft sich selbst (öffentlicher Code + private Workflow-Datei)

- `scraper/backup_pruefen.py` (öffentlich, läuft im privaten Repo wie `waechter.py`): liest die neue Sicherung (`backup/jobradar.sql.neu`) und die bisherige (`backup/jobradar.sql.[0-9][0-9]` in Reihenfolge), zählt je `COPY <tabelle>`-Block die Zeilen. Ausgang über `lauf.abschliessen("backup", …)`:
  - Datei fehlt/leer oder `auth.users`/`public.companies` ohne Zeilen → Handlungsbedarf („Dump fehlgeschlagen“).
  - Eine Tabelle mit vorher ≥ 10 Zeilen hat jetzt weniger als die Hälfte → Handlungsbedarf („Einbruch <tabelle> alt → neu“) – Regel wie `gesundheit.pruefe` (> 50 %).
  - sonst vollständig, Ergebnis = Zeilen gesamt.
  - Protokoll: nur Tabellennamen und Zahlen (Tabellennamen stehen im öffentlichen Schema).
- `scraper/lebenszeichen.py` (E1d): `--repo o/r`; liest mit `waechter._Api` die Läufe von `waechter.yml` der letzten `waechter.PARTNER_FENSTER` (26 h); kein Lauf → Telegram „Privater Wächter ohne Lauf seit 26 h“ + Exit 1; Lesefehler → Exit 1 mit Pfad, Telegram nur bei 401/403 (E1b).
- Privat `.github/workflows/backup.yml`: `timeout-minutes: 20`; Code aus öffentlichem `main` nach `oeffentlich/`; Reihenfolge Dump (wie heute, schreibt nur `.neu`) → **Prüfen** (`if: always()`, damit auch ein gescheiterter Dump als Handlungsbedarf endet) → Teilen (`rm`/`split`, nur bei Erfolg) → Committen (nur bei Erfolg: ein halber Dump darf nie ins Repo; Git behält ohnehin die alte Fassung) → Lebenszeichen (`if: always()`).
- `docs/laeufe.yml` `privat/backup`: `umgebaut: true`, `nachstart: ja`; Dienste `supabase` {verbindung}, `docker` {pull}, `github` {push, lesefehler} → je `handlungsbedarf`; `grenzen: {budget_min: 5, datei_mb: 90}`; Mindestergebnis „auth.users und companies > 0, keine Tabelle < 50 % des Vortags“; Fortsetzung „nicht nötig, jeder Lauf sichert alles“; `speichern_schritte: []` (Begründung im Kommentar: Commit absichtlich nur nach Erfolg).
- Tests `tests/test_backup_pruefen.py`, `tests/test_lebenszeichen.py` mit `# ausfall(...)`-Markern; synthetische SQL-Dateien (keine echten Daten).
- Q753: erster Handlauf des umgebauten Backups nur per Klickfrage (F1-Grenze), danach endet für das Backup die Handstart-Pause.

## Task 2: Wiederherstellungsprobe (E6) – erst Recherche, dann eigener Teilplan-Nachtrag

Offene technische Fragen (Recherche ohne Live-Abrufe, nur Doku/Quellcode):
1. Welches Image liefert ein passendes `auth`-Schema zur Spaltenliste von `COPY auth.users/auth.identities` aus der Sicherung (`supabase/postgres` + Migrationen des Anmeldedienstes `supabase/auth` über dessen `migrate`-Befehl)? Welche Versionen?
2. Welche Migrationen sind live (heute alle außer `038_google.sql`)? Quelle der Wahrheit ohne Generalschlüssel-Abfrage.
3. Laufzeit/Minuten privat (Ziel ≤ 10 min/Monat).

**Recherche-Ergebnis (10.12., Helfer sonnet; Quellen: `supabase/postgres` init-scripts, `supabase/auth` README/Migrationen, offizielles Self-Hosting-`docker-compose.yml`, Docker-Hub-Doku):**
- `supabase/postgres` allein legt `auth.users` im Stand 2021 an (ohne `identities`, `is_anonymous`) → ungeeignet. Weg wie Self-Hosting: `supabase/postgres:17.6.1.136` + `supabase/gotrue:v2.199.0 gotrue migrate` (zusammen getestete Tags aus dem offiziellen Compose; Digests beim ersten Lauf ins Protokoll, danach festnageln; nie `latest`/`-rc`). `supabase start` (~10 Container) verworfen: Minuten.
- Generierte Spalten: in der Sicherung fehlt `confirmed_at` in `COPY auth.users` (nur `email_confirmed_at`/`phone_confirmed_at`; Claude 10.12. an den Kopfzeilen geprüft) → `pg_dump` lässt generierte Spalten weg, `COPY` scheitert daran nicht.
- Migrationen: alle 001–040 einspielen, keine „nicht live“-Liste (kann veralten); eine live fehlende Tabelle bleibt leer und stört den Vergleich nur der Tabellen aus der Sicherung nicht; eine live vorhandene, aber nicht migrierte Tabelle scheitert sichtbar (= gewollte Drift-Meldung). Restlücke: live fehlende Spalte bleibt unbemerkt.
- Minuten ~3–5/Probe (Schätzung). Docker-Hub anonym 100 Pulls/6 h je IP (geteilte Runner) → `docker pull` 3 Versuche mit Pause.
- Ungeklärt bis zum ersten Lauf: ob `gotrue migrate` weitere Variablen braucht; ob das Storage-Init-Schema `storage.buckets.file_size_limit` (Migration 004) kennt; Lizenz `supabase/postgres` (privates Probe-Einspielen eigener Daten, Self-Hosting ist vorgesehener Weg).
- **Claude-Entscheidung (strengere Variante):** scheitert das Einspielen von `auth.*` (z. B. Versionsdrift), ist das Handlungsbedarf (rot + Telegram E1a), nicht nur Notiz – Ziel E6 ist gerade „Konten wiederherstellbar ja/nein“; Abhilfe dann Tags anheben.

**Umsetzung Task 2 (10.12., Claude):** `scraper/restore_pruefen.py` (`--sql` gibt die Zählabfrage aus, `--ist` vergleicht; ohne Ist-Datei „Einspielen gescheitert“; druckt „Konten wiederherstellbar: ja/nein“), Tests `tests/test_restore_pruefen.py`, Steckbrief `privat/restore-probe`, `waechter.BACKUP` um die Probe ergänzt. Privat `restore-probe.yml` (3. jedes Monats 07:30 UTC): Superuser `supabase_admin` über 127.0.0.1 (pg_hba „trust“ laut Image-Quelle), Passwort für `supabase_auth_admin` je Lauf zufällig, `gotrue migrate` mit den fünf Pflichtvariablen der Auth-README, Migrationen 001–040, Einspielen mit `session_replication_role = replica` (keine Trigger, keine Fremdschlüssel-Reihenfolge) und `VERBOSITY=terse` (keine Datenzeilen im Protokoll). Digests beim ersten Lauf ablesen, dann festnageln.

Danach: `restore-probe.yml` privat, monatlich, nur Zeilenzahlen je Tabelle gegen die `COPY`-Zahlen + „Konten wiederherstellbar ja/nein“; Telegram nur bei Fehlschlag (E1a); Steckbrief + Ausfalltests.

## Prüfung und Veröffentlichung

Offline-Suite grün, Steckbrief-Test grün, Review (opus: Backup = Datensicherheit), `scan_pr.py` 0. Öffentlicher PR (Code) per Klickfrage, dann privater PR (Workflow), dann Klickfrage erster Handlauf mit Steckbrief-Satz (Q760).
