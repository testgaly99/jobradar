# Linksammlung B + Listen-Prüflauf C – Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Neue Ranglisten-Ausgaben werden monatlich erkannt und auf Admin → Ranglisten gelb markiert (B); offene Firmen bekommen Website und Karriereseite über Regeln → Diagnose → Claude-Websuche, mit Admin-Übersicht je Ausgabe (C).

**Architecture:** Generischer Code im öffentlichen Repo (`scraper/`, `web/`, Migration), ausgeführt für private Daten von Workflows im privaten Repo, die den öffentlichen `main` auschecken (Muster `jobradar-privat/.github/workflows/cv-abgleich.yml`). Claude nur über `scraper/claude_cli.frage` (Abo-Token, Haiku, nur Websuche). Datenbankzugriff über `scraper/db._req` (PostgREST, Service-Key).

**Tech Stack:** Python 3.12 (pytest, Attrappen, kein Netz), Next.js 16 / TypeScript (`node --test`), Supabase (Migration 035), GitHub Actions, `@anthropic-ai/claude-code@2.1.100`.

**Spec:** `docs/superpowers/specs/2026-12-04-linksammlung-pruefung-design.md` (freigegeben Q518).

## Umsetzungshinweis Codex – 04.12.2026

Q521: Nutzer „okay“ für Tasks 2–4 bis Halt B. Task 1 bereits geprüft (286c3ed). Ergänzung zu Task 3 aus Spec §5: Migration 035 enthält `aktualisiere_linksammlung(jsonb,jsonb)` (nur service_role); `db.schreibe_linksammlung` bündelt den ganzen geprüften Lauf in einem REST-Aufruf. Die vorgesehenen Einzelhelfer bleiben verfügbar. SQL-Probe prüft atomaren Rollback und RPC-Rechte. Stand/Commits im lokalen Fortschrittsbuch und Agentenprotokoll; keine echten Aufrufe.

## Nachtrag 06.12.2026 (Claude; Q602, Q604, Q622) – vor Teil C lesen

**Freigabe Q622:** Teil C (Tasks 5–9) darf lokal gebaut werden, bevor Halt B erledigt ist. Startbedingung: Im Agentenprotokoll steht Claudes Prüfvermerk zu Tasks 2–4 ohne blockierenden Befund (sonst zuerst die Befunde beheben). Halt B und Halt C bleiben unverändert beim Nutzer; keine Live-Abrufe vom PC, kein Push.

**Arbeitsort Teil C:** neuer Zweig `linksammlung-c` von `linksammlung`, Worktree `.pruefung/wt-linksammlung-c`. Nicht in `wt-linksammlung` weiterbauen: Der Halt-B-PR soll nur Tasks 1–4 enthalten. Erster Schritt: `git merge origin/main` in `linksammlung-c` (holt u. a. `scraper/ats/phenom.py`, Ausschlussliste Q605, Abrufmodell, Migrationen 036–038), Konflikte lösen, volle Suite grün, Commit. Verknüpfung `web/node_modules` wie bei Task 2 (`mklink /J`), nur mit `rmdir` lösen.

**Reihenfolge (Q604 „Websuche zuerst“):** Task 6 → Task 8 → Task 5 → Task 7 → Task 9. Grund: Task 8 nutzt die Diagnose-Codes aus Task 6; die neuen Suchregeln samt `SUCHVERSION = 2` (Task 5) kommen nach der Websuche und wirken erst mit dem Merge nach Halt C.

**Korrektur 07.12.2026 (Claude, Kontrollfrage):** Der Handlauf-Workflow checkt `main` aus, und GitHub startet `workflow_dispatch` nur von dort; Teil C wird deshalb **vor** Halt C gemergt. Damit die neuen Regeln wie vorgesehen erst nach Halt C breit wirken (Q604 „nur bei Bedarf“), bleibt `SUCHVERSION` beim Merge 1: keine Sofort-Neusuche aller offenen Firmen; erneute Versuche im 30-Tage-Takt nutzen die neuen Regeln trotzdem. Erhöhen auf 2 erst nach Auswertung des Handlaufs (Klickfrage mit Zahlen). Nicht umgesetzt (kein Nutzerwunsch, nur Claudes Erläuterung zu Q604): fester Suchbegriff „<Firma> Karriere Jobs Deutschland“, Ergebnis „existiert nicht mehr“, Kontingentmessung beim ersten Bündel; stattdessen ist der Handlauf auf höchstens 4 Aufrufe begrenzt, den Verbrauch liest Claude danach ab.

**Task 6 Zusatz (Q602 Anbieter-Erkennung am Quelltext):** Auf dem HTML, das Task 6 ohnehin für die Diagnose lädt (keine zusätzlichen Abrufe), Bewerbersysteme erkennen.
- Neue reine Funktion `anbieter_im_quelltext(html: str) -> tuple[str, str | None] | None` in `scraper/einrichtung.py`: liefert `(anbieter, kennung)` oder `None`. Anbieter: `phenom`, `radancy`, `workday`, `avature`, `eightfold`, `successfactors` sowie eingebettete `greenhouse`, `personio`, `ashby`, `recruitee` (Kennung = Board-/Firmenkennung aus der eingebetteten Adresse). Vorhandene Muster aus `PORTAL_HOSTS` und `scraper/ats/*` wiederverwenden statt neu schreiben.
- Anbieter mit vorhandenem Adapter (greenhouse, personio, ashby, recruitee; phenom nach dem Merge) **und** erkannter Kennung: wie ein gefundenes Portal behandeln (gleicher Weg wie heute bei einem Link auf das Bewerbersystem, einschließlich „liefert Stellen“ und Firmenzugehörigkeit). Ohne Kennung oder ohne Adapter: Diagnose `anbieter_<name>`. Workday bleibt gesperrt (nie `/wday/cxs/`, Q76) → nur Diagnose.
- Neue Codes `anbieter_phenom|radancy|workday|avature|eightfold|successfactors|greenhouse|personio|ashby|recruitee`: neue Migration **`040_diagnose_anbieter.sql`** (039 ist vergeben; 035 kann bis dahin live sein), erweitert die `check`-Liste von `firmen_diagnose.diagnose` idempotent (Constraint per Name ersetzen), SQL-Probe wie bei 035 (zweimal anwenden, Gegenprobe rot). Task 7 zeigt die Codes im Klartext (z. B. „Bewerbersystem Avature erkannt, noch kein Adapter“).
- Tests nur mit künstlichen, gespeicherten HTML-Ausschnitten: je Anbieter ein Treffer, Text ohne Treffer → `None`, Widget mit Kennung → Portal, ohne Kennung → Diagnose, Workday → nur Diagnose.
- Nicht geprüft: Anteil der ~380 „nicht gefunden“, den die Erkennung erreicht (Schätzung aus Adressmustern).

## Global Constraints

- Admin-Listen-Daten (Namen, Firmen, Adressen) nur in der Datenbank, nie in öffentlichen Dateien, Tests, Logs, Commits; Testdaten frei erfunden („Liste A“, „Beispiel GmbH“).
- Nie Abrufe vom Nutzer-PC; Tests nur mit Attrappen, Netz gesperrt. Echte Läufe nur auf GitHub Actions.
- Claude: `claude -p --model haiku`, einziges Werkzeug `WebSearch`; kein Groq für Teil B/C; Abo-Limit (`AboLimit`) beendet den Lauf ohne Schreiben des aktuellen Bündels.
- Scraping: robots.txt, 1 Anfrage/s/Domain, eigener User-Agent, 403 = Verbot; nie Jobportale (`ist_portal`).
- Firmen mit Grund „robots.txt verbietet Abruf“, „lehnt Abruf ab (403)“, „Website ist ein Jobportal (nicht abgerufen)“ werden in Stufe 1 nicht neu abgerufen und in Stufe 3 nur für eine Adresse auf einem **anderen** Host gesucht.
- `stoebern_links` nur je `id` ändern (`update … where id=`), nie löschen oder ersetzen.
- Gelb-Text exakt „Neue Ausgabe – eintragen“, bei unsicher zusätzlich „ (Jahr unklar)“; Farbe nur in `web/app/stil/utilitaer.css`, Kontrast WCAG AA.
- Migration Nummer 035 (heute nächste freie; ist sie beim Bau vergeben, nächste freie nehmen und Plan/Spec-Verweise angleichen).
- Commits deutsch, Abschluss `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`; Dateien einzeln stagen; `data/companies.csv`/`data/firmen_korrekturen.csv` nur in Task 9 und nur durch den Workflow.
- Teil B (Tasks 1–4) auf Zweig `linksammlung` aus `origin/main` (Worktree `.pruefung/wt-linksammlung`), weil der private Lauf `main` auscheckt; danach `main` → `entwurf-ui` zusammenführen. Teil C (Tasks 5–9) auf demselben Zweig nach Teil B.

## Review Focus

1. Link-Titel ohne Jahreszahl (z. B. „Liste A“) bei neuer Ausgabe → Titel bleibt unverändert, Markierung trotzdem gesetzt (Task 3 `test_titel_ohne_jahr`).
2. Claude-Antwort mit unbekannter `id`, `http://`-Adresse, Jobportal oder Jahr 1999 → der ganze Lauf schreibt nichts und endet rot (Task 3 `test_ungueltige_antwort_schreibt_nichts`).
3. Live-Datenbank ohne Migration 035 → Admin → Ranglisten lädt wie heute, ohne Markierung, ohne Fehler (Task 2 Test + Klickfall).
4. Namensvetter: Claude/Regel liefert Karriereseite einer anderen Firma gleichen Namens → verworfen (Tasks 5 und 8 `test_fremde_domain_verworfen`).
5. Firma mit 403/robots → kein Abruf ihrer Domain in Stufe 1, Stufe 3 nur andere Hosts (Tasks 5 und 8).

---

### Task 0 (Claude, nicht Implementer): Websuche-Probe auf GitHub Actions

- [ ] Privates Repo (die Probe ruft die CLI direkt; `frage(..., websuche=True)` entsteht erst in Task 3): Workflow `websuche-probe.yml` (nur `workflow_dispatch`), installiert `@anthropic-ai/claude-code@2.1.100`, ruft einmal `claude -p --model haiku --output-format json --no-session-persistence --tools WebSearch --allowedTools WebSearch` mit Prompt „Offizielle Website der Firma Siemens AG? Antworte nur JSON {"url": "..."}“ (öffentliche DAX-Firma, kein Listenbezug).
- [ ] Nach Klick-OK des Nutzers (Push privates Repo) von Hand starten; Ergebnis: `is_error` false, JSON mit `https://`-Adresse, Dauer, ob Websuche lief.
- [ ] 🛑 Scheitert die Probe: Nutzer fragen (Alternative z. B. `claude-code-action` wie `firmendaten.yml`), Tasks 3 und 8 ruhen. Workflow danach löschen. Ergebnis ins Agentenprotokoll.

### Task 1: Migration 035

**Files:**
- Create: `supabase/migrations/035_linksammlung.sql`
- Create: `tests/sql/linksammlung.sql`
- Modify: `tests/sql/README.md` (Zeile für die neue Probe)

**Interfaces:**
- Produces: `stoebern_links.neue_ausgabe_jahr int null check (neue_ausgabe_jahr between 2000 and 2100)`, `stoebern_links.neue_ausgabe_seit date null`; Tabelle `firmen_diagnose(name text primary key references companies(name) on update cascade on delete cascade, diagnose text not null check (diagnose in ('nur_javascript','kein_karriere_link','mehrere_portale','andere_endung_ohne_stellen','nicht_erreichbar','keine_website','claude_nicht_eindeutig')), geaendert_am date not null default current_date)`; `revoke all … from anon, authenticated`, `grant select, insert, update, delete … to service_role`, RLS an.

- [ ] **Step 1:** `tests/sql/linksammlung.sql` schreiben (Muster `tests/sql/verworfene_stellen.sql`): Spalten vorhanden; Check lehnt `neue_ausgabe_jahr = 1999` ab; `set role authenticated; select … from firmen_diagnose` → Rechtefehler; `set role anon` ebenso; `service_role` darf schreiben; unbekannter `diagnose`-Code → Check-Fehler.
- [ ] **Step 2:** In Wegwerf-PostgreSQL (`tests/sql/pruefe.py`, Agentenprotokoll 03.12.) 001–034, dann Probe → FAIL (Spalten fehlen).
- [ ] **Step 3:** Migration schreiben, idempotent (`add column if not exists`, `create table if not exists`, `begin; … commit;`).
- [ ] **Step 4:** 035 zweimal einspielen, Probe → PASS; Gegenprobe (Grant an `authenticated` testweise) → rot.
- [ ] **Step 5:** Commit „035: Linksammlung-Markierung und Firmen-Diagnose“.

### Task 2: Gelbe Markierung auf Admin → Ranglisten

**Files:**
- Create: `web/lib/linksammlung.ts`, `web/tests/linksammlung.test.ts`
- Modify: `web/app/admin/ranglisten/page.tsx`, `web/app/stil/utilitaer.css`, Klickfall in `web/scripts/offline/` (bestehendes Admin-Liste-Szenario + Attrappe)

**Interfaces:**
- Consumes: Task 1 Spalten.
- Produces: `export type Markierung = 'neu' | 'unsicher' | null;` `export function markierung(link: {id: number; neue_ausgabe_seit: string | null; neue_ausgabe_jahr: number | null}, ausgaben: {liste_id: string; veroeffentlicht_am: string}[]): Markierung` – `null`, wenn `neue_ausgabe_seit` null oder eine Ausgabe mit `liste_id === 'hand-link-' + id` und `veroeffentlicht_am >= neue_ausgabe_seit` existiert; sonst `'unsicher'` bei `neue_ausgabe_jahr === null`, sonst `'neu'`.

- [x] **Step 1:** Tests: `markierung` = `'neu'` (Fund 2026-12-01, Ausgabe 2026-11-20); `null` nach Speichern am 2026-12-02; `null` bei Ausgabe gleichen Tages (2026-12-01); `'unsicher'` bei Jahr null; Ausgabe einer anderen Liste (`hand-link-7` bei id 5) zählt nicht.
- [x] **Step 2:** `node --require ./scripts/offline/netz-sperre.cjs --test tests/linksammlung.test.ts` → FAIL.
- [x] **Step 3:** `markierung` implementieren; `page.tsx`: Select um `neue_ausgabe_seit,neue_ausgabe_jahr`, Ausgaben um `liste_id,veroeffentlicht_am`; bei Fehlercode `42703`/`PGRST204` einmal ohne die zwei Spalten neu laden (keine Markierung). Markierte Links: Klasse `neue-ausgabe`, Text „Neue Ausgabe – eintragen“ (+ „ (Jahr unklar)“), `EinfuegenLink` statt „✓ eingetragen“, in der Kategorie zuerst. Vorher `node werkzeuge/modern_web_guidance.mjs` zu Farbkontrast befragen.
- [x] **Step 4:** Tests PASS, `tsc --noEmit` ok; Klickfall: Attrappe liefert einen markierten Link → Text sichtbar und Einfügen-Knopf da; Attrappe ohne Spalten (42703) → Seite lädt. `node scripts/offline/pruefe.cjs --browser --python <Python312>` → „bestanden“.
- [x] **Step 5:** Commit „Linksammlung: gelbe Markierung neuer Ausgaben“.

### Task 3: Monatslauf (öffentlicher Code)

**Files:**
- Create: `scraper/linksammlung.py`, `tests/test_linksammlung.py`
- Modify: `scraper/claude_cli.py` (`websuche`), `scraper/db.py` (zwei Funktionen), `tests/test_claude_cli.py`

**Interfaces:**
- Produces: `claude_cli.frage(prompt, bilder=(), run=subprocess.run, timeout=900, websuche=False)` – bei `websuche=True` `--tools WebSearch --allowedTools WebSearch` statt `--tools ''`.
- Produces: `db.links_fuer_lauf() -> list[dict]` (`id,titel,url,art,neue_ausgabe_seit,letztes_jahr`; `letztes_jahr` = max `jahr` der Ausgaben `hand-link-<id>` oder None); `db.setze_link(id: int, felder: dict) -> None` (erlaubt: `url,titel,geprueft_am,neue_ausgabe_seit,neue_ausgabe_jahr`; `insert` für neue `art='stoebern'` über `db.neuer_stoebern_link(titel, url)`).
- Produces in `scraper/linksammlung.py`: `MAX_EINTRAEGE = 40`; `pruefe_antwort(antwort: object, links: list[dict], katalog: list[str], heute: date) -> list[dict]` (wirft `ValueError` bei jedem Verstoß gegen: Liste, ≤ 40, bekannte `id` oder `titel` aus `katalog`, `url` beginnt `https://`, kein `ist_portal`, `jahr` None oder 2000…heute.year+1, `neu` in `True/False/'unsicher'`); `titel_mit_jahr(titel: str, jahr: int | None) -> str` (ersetzt genau ein `\b20\d{2}\b`, sonst unverändert); `aenderungen(link: dict, eintrag: dict, heute: date) -> dict`; `main(frage=claude_cli.frage, db=db, senden=telegram.sende, katalog_pfad=os.environ.get('LINKSAMMLUNG_KATALOG'), heute=None) -> int` (Exitcode).

- [x] **Step 1:** Tests mit Attrappen (`frage`, `db`, `senden`): neue Ausgabe → `setze_link(5, {url, titel '… 2026', neue_ausgabe_seit heute, neue_ausgabe_jahr 2026, geprueft_am})`; `neue_ausgabe_seit` schon gesetzt → bleibt alt; `neu=False` → `neue_ausgabe_seit` None (zurücksetzen); „unsicher“ → Jahr None, Titel gleich; `test_titel_ohne_jahr`; `test_ungueltige_antwort_schreibt_nichts` (je ein Fall: fremde id, http, Jobportal, Jahr 1999, 41 Einträge) → kein `setze_link`, Exitcode 1; neuer Katalogtitel → `neuer_stoebern_link`; ohne `TELEGRAM_BOT_TOKEN` → `senden` nicht aufgerufen, Exitcode 0, Log „Telegram nicht eingerichtet“; mit Token → eine Nachricht, „neu“ und „unsicher“ getrennt; `AboLimit` → nichts geschrieben, Exitcode 1; Log enthält keine Titel/Adressen (nur Zahlen). `test_claude_cli`: `websuche=True` setzt die zwei Schalter.
- [x] **Step 2:** `python -m pytest tests/test_linksammlung.py tests/test_claude_cli.py -q` → FAIL.
- [x] **Step 3:** Implementieren. Prompt nennt je Link `id`, Titel, Adresse, `letztes_jahr` und verlangt nur das JSON-Array der Spec (keine Ränge, keine Firmennamen). Schreiben erst nach erfolgreicher Prüfung aller Einträge.
- [x] **Step 4:** Tests PASS; volle Suite `python -m pytest -q` grün.
- [x] **Step 5:** Commit „Linksammlung: Monatslauf (Code)“.

### Task 4: Privater Workflow + Halt B

**Files (privates Repo `jobradar-privat`):**
- Create: `.github/workflows/linksammlung.yml`, Katalogdatei (nur Titel)
- Modify: Stand-Notiz Teil B (privat)

- [x] **Step 1:** Workflow nach Muster `cv-abgleich.yml`: `schedule: cron "0 5 1 * *"` + `workflow_dispatch`; Checkout `testgaly99/jobradar` `main` und dieses Repo (Pfad `privat/`); Python 3.12; `npm i -g @anthropic-ai/claude-code@2.1.100`; `python -m scraper.linksammlung` mit `SUPABASE_URL`, `SUPABASE_SERVICE_KEY`, `CLAUDE_CODE_OAUTH_TOKEN`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` (dürfen fehlen), `LINKSAMMLUNG_KATALOG=<Pfad der Katalogdatei>`; `permissions: contents: read`.
- [x] **Step 2:** Prüfen: `git -C jobradar-privat diff --check`, YAML-Syntax (`python -c "import yaml…"`), Datenschutz-Hook greift nicht auf öffentliche Dateien.
- [x] **Step 3:** Commit privat.
- [ ] 🛑 **Halte-Punkt B:** Klick-OK für PR `linksammlung` → `main` (Tasks 1–3), Merge durch Claude nach Klick-OK (Q449); Nutzer spielt 035 ein; Klick-OK Push privates Repo; erster Lauf von Hand; Claude prüft Ergebnis auf Admin → Ranglisten (Nutzer-Screenshot) und im Log (nur Zahlen). Danach `main` in `entwurf-ui` zusammenführen.

### Task 5: Stufe 1 – neue Suchregeln

**Files:**
- Modify: `scraper/einrichtung.py` (`SUCHVERSION = 2`, neue Kandidaten in `_finde_portal` nach erfolgloser `_suche`)
- Test: `tests/test_einrichtung.py`

**Interfaces:**
- Produces: `marken_adressen(website: str) -> list[str]` (ohne Duplikate, Reihenfolge fest: andere Endung `.com/.de/.group`, `<marke>-group.com`, `jobs.<marke>.com`, `careers.<marke>.com`, `karriere.<marke>.de`, `<marke>.jobs`, `<marke>-jobs.com`, `jobs-<marke>.com`; `<marke>` = Domain ohne Endung/`www`); Treffer nur, wenn `_gleiche_firma` bzw. Impressum-Domain passt und die Quelle Stellen liefert. Bewerbersysteme per Kennung aus dem Namen (Greenhouse, Lever, Ashby, SmartRecruiters, Personio) nur, wenn die Board-Antwort ein Merkmal enthält, das eindeutig auf die Website-Domain der Firma zeigt; liefert ein System kein solches Merkmal, wird es in Stufe 1 nicht verwendet.

- [x] **Step 1:** Tests mit `holen`-Attrappe: `marken_adressen('https://www.beispiel.de')` liefert die Liste in obiger Reihenfolge; Firma nur unter `jobs.beispiel.com` mit Stellen → `careers_url` dort; `test_fremde_domain_verworfen` (Seite unter `beispiel.jobs` gehört laut Impressum anderer Firma → nicht übernommen); Firma mit Grund „lehnt Abruf ab (403)“ → `holen` für ihre Domain nie aufgerufen; robots-Verbot auf Kandidat → übersprungen; `SUCHVERSION == 2` macht offene Firmen fällig.
- [x] **Step 2:** Tests FAIL. **Step 3:** implementieren (bestehende `holen`/`_Robots`/`_sitemap_portal` wiederverwenden). **Step 4:** Tests + volle Suite grün. **Step 5:** Commit „Einrichtung: Marken- und Karriere-Hosts (Stufe 1)“.

### Task 6: Stufe 2 – Diagnose

**Files:**
- Modify: `scraper/einrichtung.py` (Ergebnis bekommt `diagnose`), `scraper/db.py` (`diagnose_da()`, `setze_diagnose(name, code)`, `loesche_diagnose(name)`), Bericht `karriereseite_nicht_gefunden.md` (Spalte „Diagnose“)
- Test: `tests/test_einrichtung.py`, `tests/test_db.py`, `tests/fakedb.py`

**Interfaces:**
- Produces: `_finde_portal(...)['diagnose']` ∈ Codes aus Task 1 oder fehlt bei Erfolg/robots/403/Portal; `db.setze_diagnose(name: str, code: str) -> None` (Upsert, nur wenn `diagnose_da()`); bei `status == 'aktiv'` `loesche_diagnose`.

- [x] **Step 1:** Tests: Seite erreichbar ohne Links und ohne Text → `nur_javascript`; ohne Karriere-Link → `kein_karriere_link`; zwei Portale → `mehrere_portale`; andere Endung erreichbar ohne Stellen → `andere_endung_ohne_stellen`; ohne 035 → kein Schreibversuch, Lauf läuft weiter; aktive Firma → Diagnose gelöscht.
- [x] **Step 2–4:** FAIL → implementieren (Lauf schreibt Diagnose für öffentliche und private Firmen) → grün + volle Suite. **Step 5:** Commit „Einrichtung: Diagnose je Firma (Stufe 2)“.

### Task 7: Admin-Übersicht je Ausgabe

**Files:**
- Create: `web/app/admin/ranglisten/firmen-stand.tsx`, `web/lib/firmen-stand.ts`, `web/tests/firmen-stand.test.ts`
- Modify: `web/app/admin/ranglisten/page.tsx`, Klickfall

**Interfaces:**
- Produces: `standText(firma: {status: string | null; status_grund: string | null; aktiv: boolean | null}, diagnose: string | null): string` – „aktiv“ / „Karriereseite gefunden, wird eingerichtet“ / „keine Website bekannt“ / `status_grund` + Diagnose in Klartext (fester Wörterbuch-Eintrag je Code).

- [x] **Step 1:** Tests für jeden Code und jede Status-Art. **Step 2:** FAIL. **Step 3:** Seite lädt je aktueller Ausgabe (`createAdminClient`, nach `n.admin`) `ranking_firmen` + `companies` + `firmen_diagnose`, als `<details>` je Ausgabe, Zähler „N von M aktiv“; ohne 035 ohne Diagnose. **Step 4:** Tests, `tsc`, Klicktest grün. **Step 5:** Commit „Ranglisten: Firmenstand je Ausgabe“.

### Task 8: Stufe 3 – Claude-Websuche (Kern)

**Files:**
- Create: `scraper/karriere_suche.py`, `tests/test_karriere_suche.py`

**Interfaces:**
- Consumes: `claude_cli.frage(..., websuche=True)` (Task 3), Diagnose-Codes (Task 6), `db.setze_einrichtung`.
- Produces: `BUENDEL = 10`, `GRENZE = 40` (Firmen je Lauf); `kandidaten(firmen: list[dict], diagnosen: dict[str, str]) -> list[dict]` (offene Firmen mit Codes ≠ robots/403/Portal-Gründe, Reihenfolge nach bestem Rang); `pruefe_antwort(antwort: object, buendel: list[dict]) -> list[dict]` (je Eintrag `name` aus dem Bündel, `website`/`careers_url` `https://`, kein Jobportal (`http.ist_portal`), `careers_url`-Host gehört zur Website-Domain **oder** ist ein bekannter Bewerbersystem-Host aus `einrichtung.PORTAL_HOSTS`; sonst Eintrag verworfen; `quelle` Pflicht); `main(modus: Literal['privat','oeffentlich'], frage=..., db=..., korrektur_pfad='data/firmen_korrekturen.csv', heute=None) -> int`. Privat: `setze_einrichtung(name, {website, careers_url, status_grund: ''})`, nicht gefundene → `setze_diagnose(name, 'claude_nicht_eindeutig')`. Öffentlich: Zeilen `name,feld,wert,quelle` mit `quelle = 'Claude-Websuche <JJJJ-MM-TT>: <Beleg-Adresse>'` anhängen, nur Firmen aus `data/companies.csv`.

- [x] **Step 1:** Tests: Bündelung 10/40; `test_fremde_domain_verworfen`; Jobportal verworfen; robots/403-Firma bekommt nur Adresse auf anderem Host; privat schreibt `status_grund ''`; öffentlich schreibt nie private Firmen (Firma nur in DB → keine CSV-Zeile); `AboLimit` → Bündel nicht geschrieben, Exitcode 1; ungültiges JSON → Bündel übersprungen, Rest läuft; Log nur Zahlen.
- [x] **Step 2–4:** FAIL → implementieren → grün + volle Suite. **Step 5:** Commit „Karriere-Suche mit Claude (Stufe 3)“.

### Task 9: Workflows Stufe 3, Doku, Halt C

**Files:**
- Create: `.github/workflows/karriere-suche.yml` (öffentlich, nur `workflow_dispatch` bis Halt), `jobradar-privat/.github/workflows/karriere-suche.yml` (privat, nur `workflow_dispatch`)
- Modify: `docs/STATUS.md`, `docs/ENTSCHEIDUNGEN.md`, `docs/agenten-protokoll.md`, `docs/codex-warteschlange.md`

- [x] **Step 1:** Öffentlich: Muster `einrichtung.yml` (Zweig `karriere-suche`, `gh pr create`), aber **ohne** `gh pr merge`; `python -m scraper.karriere_suche oeffentlich`; Rechte `contents: write`, `pull-requests: write`; Claude-CLI 2.1.100. Privat: Muster `cv-abgleich.yml`, `python -m scraper.karriere_suche privat`, `permissions: contents: read`.
- [x] **Step 2:** YAML prüfen, `pytest` voll, Web-Tests + `tsc` + Klicktest grün.
- [x] **Step 3:** Doku: STATUS (Nutzer-To-dos 035, Telegram 42), ENTSCHEIDUNGEN (Q515–Q518 schon da; nur Umsetzung), Agentenprotokoll (Testzahlen), Warteschlange neuer Eintrag. Commit.
- [ ] 🛑 **Halte-Punkt C:** PR → `main` nach Klick-OK; je ein Lauf von Hand (öffentlich, privat); Claude prüft PR-Inhalt (Q298 Zweitprüfung: nur CSV-Zeilen, keine fremden Dateien) und Stichprobe von 5 Firmen; Nutzer gibt Merge per Klick frei. Zeitplan (z. B. wöchentlich) erst danach per eigener Klickfrage.

## Lokale Abgabe 07.12.2026 – Codex

Tasks 5–9 gebaut, Prüfnachweise/Commits im Agentenprotokoll. Nach unabhängigem Review: 040 ergänzt admin-exklusive Suchmetadaten und erlaubt das Leeren der Diagnose bei erhaltenen Metadaten; öffentliche DB-Zugriffe nur nach Herkunft datei; Quellenlink tatsächlicher Nachweis; Sperrhosts auch nach Hostwechsel/Weiterleitung wirksam; unveränderte abgeschlossene Suchversuche werden nicht wieder vor Firma 41 gewählt; geratene Domains nur mit Rückverweis und erfolgreicher Probe. Erst 035, dann 040 aus veröffentlichtem Stand; Websuche startet ohne 040 nicht. Q625 nach dokumentierter Nutzerfreigabe als Prüfgrundlage integriert. Keine echte Abnahme/Veröffentlichung, Halt B/C bleiben unverändert. Selbstständiger finaler Fixdurchgang durch Regressionen/Suiten geprüft, keine zweite unabhängige Reviewrunde.
