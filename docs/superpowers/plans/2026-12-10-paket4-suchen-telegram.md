# Paket 4: Gespeicherte Suchen im Telegram-Digest – Implementierungsplan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Der tägliche Telegram-Digest nennt je gespeicherter Suche die neuen passenden Stellen, mit demselben Filtercode wie die Website.

**Architecture:** Ein neuer Job `zusammenfassung` in `taeglich.yml` (nach `lauf`) führt zuerst ein Node-24-Skript aus. Es liest alle gespeicherten Suchen, baut daraus mit `web/lib/stellen.ts` die Abfrage wie die Website und schreibt je Konto und Suche nur Stellen-IDs in eine Datei im Runner-Temp-Ordner. Danach liest `scraper/digest.py` (Absender und Fensterführer wie bisher) die Datei und fügt Abschnitte je Suche vor den Wunschfirmen ein. Fehlt die Datei, sendet der Digest wie heute.

**Tech Stack:** Node 24 (Typ-Stripping, `node --test`), `@supabase/supabase-js` (schon installiert), Python 3.12, GitHub Actions.

**Spec:** `docs/plans/2026-12-09-gesamtplan-offene-punkte.md` Abschnitt 2 E2/E3/E16 und Abschnitt 3 Nr. 4 (freigegeben 09.12., F3 „Alle Suchen melden“).

## Global Constraints

- **E16 ist schon erledigt:** PR #69 (2396e3c, Q658): Gespeichertes Deutsch-Niveau zählt nicht als aktiver Filter, die gespeicherte Adresse enthält `deutsch` nur, wenn es in der Adresse stand. Nichts mehr bauen.
- Keine Migration. Keine neue Abhängigkeit. Kein neues Secret.
- Der Digest bleibt alleiniger Absender: `digest_fenster`, `sichtbare_firmen`, `digest_erfolg`, Versand per `telegram.sende` unverändert.
- Je Suche höchstens **10** Stellen, über alle Suchen höchstens **50**, dazu der Link zur Suche (`<SEITE_URL><adresse>`).
- **E3:** Gemeldet werden alle gespeicherten Suchen; eine Suche, deren Name auf `(still)` endet (Groß/klein egal, Leerzeichen am Ende erlaubt), wird übersprungen.
- Wunschfirmen/Stichwörter und „Fällig heute“ bleiben als eigene Abschnitte.
- **E2-Gegenmittel:** Als geliefert gelten nur gezeigte Stellen und schon bewertete Stellen (`jobs.ki_version` nicht leer); unbewertete, nicht gezeigte Stellen bleiben bis zu **3 Tage** im Fenster.
- Öffentliches Log: nur Zahlen. Nie Suchnamen, Adressen, Firmennamen, Fehlertexte von PostgREST (nur `error.code`).
- Prüfung: `python -B <wt>/pruefe_offline.py` (nie nacktes pytest), `node --test` im Ordner `web`, `node <wt>/web/node_modules/typescript/bin/tsc --noEmit -p <wt>/web` (nie `npx tsc`), `scan_pr.py` 0/0.
- Veröffentlichung nach F1: Lauf-Logik und Website-Code, also Freigabe per Telegram-Link-Knopf oder Klickfrage im Chat.

## Review Focus

1. **Fehlertext mit Suchinhalt im öffentlichen Log:** PostgREST-Fehlermeldungen enthalten Filterwerte (z. B. Firmennamen). Erwartet: Das Skript gibt nur Zahlen und `error.code` aus. Test in Task 1.
2. **Gespeicherte Adresse heute ungültig** (Rangliste nicht mehr verfügbar → 22023, Adresse besteht `adresseGueltig` nicht mehr): Erwartet wird, dass diese Suche übersprungen und in `fehler` gezählt wird und die übrigen Suchen weiterlaufen. Test in Task 1.
3. **Node-Teil scheitert ganz** (npm ci, Datenbank, Datei fehlt oder ist kaputt): Erwartet: Der Digest sendet wie heute, und der Lauf wird nicht rot. Tests in Task 2 (Datei) und Task 3 (`continue-on-error`).
4. **Stelle einer für dieses Konto unsichtbaren Firma unter den Node-IDs** (Generalschlüssel umgeht die Zeilenrechte): Erwartet: Sie erscheint nie in der Nachricht, weil nur IDs aus `eigene` gezeigt werden. Test in Task 2.
5. **Dieselbe Stelle in zwei Suchen und als Wunschfirma:** Erwartet: Sie wird einmal gezeigt (in der ersten Suche) und am nächsten Tag nicht erneut. Test in Task 2.

---

### Task 0: Offline-Probe – Nachtlauf baut dieselbe Abfrage wie die Website

**Files:**
- Modify: `web/lib/stellen.ts` (`ladeAbfrageOpt`)
- Create: `web/lib/suchen-treffer.ts`
- Test: `web/tests/suchen-treffer.test.ts`

**Interfaces:**
- Produces:
  - `ladeAbfrageOpt(sb: SupabaseClient, angemeldet: boolean, owner?: string): Promise<AbfrageOpt | undefined>`: Mit `owner` hängt sie an `sperrliste`, `synonymgruppen` und `such_einstellung` jeweils `.eq("owner_id", owner)` an, ohne `owner` bleibt sie unverändert (Website, Zeilenrechte).
  - `type Konto = { niveau: string | null; pendelStart: boolean }`
  - `sucheFilter(adresse: string, k: Konto): Filter | null`: `null`, wenn `adresseGueltig(adresse)` falsch ist. Sonst dieselbe Folge wie `web/app/stellen/page.tsx:59–92`: Parameter wie in `adresseGueltig` lesen → `leseFilter` → `rankingFilter(f, true)` → ohne `k.pendelStart`: `pendel_max = null`, `pendel_bekannt = false` → `deutsch = deutschWirksam(f.deutsch, k.niveau, true)`. Dazu immer `sort = "neu"` und `seite = 1`, weil die ID-Menge nicht von der Sortierung abhängt und `stellen_passung` mit dem Generalschlüssel keine Passung kennt.

- [ ] **Step 1: Write the failing test** `"Nachtlauf und Website erzeugen dieselben Filter"` in `web/tests/suchen-treffer.test.ts`. Gleiche Fake-fetch-Technik wie `web/tests/stellen.test.ts:10–17` (echtes `createClient`, URLs mitschreiben, Antworten je Tabelle: `sperrliste` → `[{unternehmen:"Gesperrt AG"}]`, `synonymgruppen` → `[{begriffe:["Data","Daten"]}]`, `such_einstellung` → `{abschluss:2}`, `jobs` (Probe) → `[]`). Für jede Adresse dieser Liste:
  `"/stellen?q=Data"`, `"/stellen?deutsch=B2"`, `"/stellen?deutsch=alle"`, `"/stellen?liste=<eine id>"`, `"/stellen?abschluss=alle&nur_angabe=1&gehalt_min=60000"`, `"/stellen?sort=passung&stadt=M%C3%BCnchen"`, `"/stellen?pendel_max=30"`
  mit `k = { niveau: "C1", pendelStart: false }`:
  - Website-Seite: `opt = await ladeAbfrageOpt(sb, true)`, `f = rankingFilter(leseFilter(params), true)`, Pendel wie oben, `deutsch = deutschWirksam(...)`, `stellenFilter(sb, { ...f, deutsch, sort: "neu" }, undefined, opt)`.
  - Nachtlauf-Seite: `optN = await ladeAbfrageOpt(sb, true, "u1")`, `stellenFilter(sb, sucheFilter(adresse, k)!, undefined, optN)`.
  - `assert.deepEqual` auf `pathname` und alle `searchParams` außer `select`, `order`, `limit`, `offset`.
  - Zusätzlich: Die drei Nachtlauf-Ladeabfragen tragen `owner_id=eq.u1`, die drei der Website nicht.
  - `sucheFilter("/fremd", k) === null`, ebenso `sucheFilter("/stellen?x=1", k)` (scheitert an `adresseGueltig`).
- [ ] **Step 2: Run** `node --test tests/suchen-treffer.test.ts` (Ordner `web`). Expected: FAIL, `suchen-treffer.ts` fehlt.
- [ ] **Step 3: Implement** den `owner`-Parameter in `ladeAbfrageOpt` und `sucheFilter` in `web/lib/suchen-treffer.ts`. Parameter lesen wie `adresseGueltig` (`web/lib/nutzerfilter.ts:75–82`), nicht kopieren, sondern dort eine Hilfe `adresseParameter(adresse): Record<string,string[]> | null` herausziehen, die beide nutzen.
- [ ] **Step 4: Run** `node --test tests/suchen-treffer.test.ts tests/stellen.test.ts tests/nutzerfilter.test.ts`. Expected: PASS.
- [ ] **Step 5: Commit** `Suchen-Abgleich: Filter der gespeicherten Suche wie auf der Website (Paket 4 Task 0)`.

### Task 1: Treffer je Konto und Suche (Node-Skript)

**Files:**
- Modify: `web/lib/suchen-treffer.ts`
- Create: `web/scripts/suchen-treffer.ts`
- Test: `web/tests/suchen-treffer.test.ts`

**Interfaces:**
- Consumes: `sucheFilter`, `Konto`, `ladeAbfrageOpt(..., owner)` aus Task 0; `stellenFilter(sb, f, spalten, opt)` aus `web/lib/stellen.ts`.
- Produces:
  - `type SuchTreffer = { name: string; adresse: string; ids: string[] }`
  - `pendelPasst(z: { minuten: number | null } | undefined, remote: boolean, max: number | null, nurBekannt: boolean): boolean`: wie SQL `pendel_passt` (`supabase/migrations/036_pendelzeit.sql:208`) für ein Konto mit Start-Haltestelle: `remote` → true; keine Zeile → `!nurBekannt`; `minuten` null → `!nurBekannt`; sonst `max === null || minuten <= max`.
  - `suchenTreffer(sb: SupabaseClient, heute: string): Promise<{ konten: Record<string, SuchTreffer[]>; suchen: number; fehler: number; gekappt: number }>`
  - Datei (Vertrag zu Task 2): JSON `{ "<owner_id>": [ { "name": "...", "adresse": "/stellen?...", "ids": ["<job id>", ...] } ] }`, neueste Stelle zuerst.
  - CLI: `node scripts/suchen-treffer.ts <ausgabedatei>` (Ordner `web`), Umgebung `SUPABASE_URL`, `SUPABASE_SERVICE_KEY`. Das Skript exportiert `hauptprogramm(datei: string, env: Record<string, string | undefined>, log: (zeile: string) => void, fetch?: typeof globalThis.fetch): Promise<number>` und startet nur mit `if (import.meta.main)` (Node ≥ 24.2) selbst, damit Tests es ohne `process.exit` aufrufen können. Gibt genau eine Zeile aus: `Suchen-Abgleich: <K> Konten, <S> Suchen, <T> Treffer, <F> übersprungen, <G> gekappt`. Bei Gesamtfehler (auch fehlende Umgebung): `Suchen-Abgleich fehlgeschlagen (<code oder "Umgebung">)`, keine Datei, Rückgabe 1.

Ablauf von `suchenTreffer` (Reihenfolge festgelegt, Rest frei):
1. `suchen` lesen (`owner_id,name,adresse`, nach `owner_id,name`), Namen mit `/\(still\)\s*$/i` weglassen.
2. Je Konto: `ladeAbfrageOpt(sb, true, owner)` (undefined → ganzes Konto überspringen, je Suche `fehler += 1`); `sprach_einstellung.niveau`, ob `pendel_start` existiert, `digest_stand.ab` (jeweils `.eq("owner_id", owner)`; fehlt `ab`: `heute` minus 3 Tage).
3. Je Suche: `f = sucheFilter(...)` (null → `fehler += 1`); Abfrage `stellenFilter(sb, f, { tabelle: "id,remote,companies!inner(aktiv)", rpc: "id,remote" }, { ...opt, pendel: false })` plus `.gt("erstmals_gesehen", ab).order("erstmals_gesehen", { ascending: false }).order("id").limit(1000)`. Fehler → `fehler += 1`, nur `error.code` merken. 1000 Zeilen → `gekappt += 1`.
4. Pendelfilter aktiv (`pendelStart` und `pendel_max !== null || pendel_bekannt`): `pendelzeiten` (`job_id,minuten`, `.eq("owner_id", owner).in("job_id", stück)`) in Stücken zu 100 IDs laden und mit `pendelPasst` filtern.

- [ ] **Step 1: Write the failing tests** in `web/tests/suchen-treffer.test.ts`:
  - `"pendelPasst wie pendel_passt"`: `pendelPasst(undefined, true, 15, true) === true`; `pendelPasst(undefined, false, 30, true) === false`; `pendelPasst(undefined, false, 30, false) === true`; `pendelPasst({minuten:null}, false, 30, true) === false`; `pendelPasst({minuten:40}, false, 30, false) === false`; `pendelPasst({minuten:25}, false, 30, false) === true`; `pendelPasst({minuten:120}, false, null, true) === true`.
  - `"Treffer je Konto, still, ungültige Suche, nur Zahlen"`: Fake-fetch mit zwei Konten. u1: Suchen „Data“ (`/stellen?q=Data`, Antwort `jobs` → `[{id:"A:2",remote:false},{id:"A:1",remote:false}]`), „Alt (still)“, „Kaputt“ (`/stellen?x=1`). u2: Suche mit `liste=weg`, deren rpc mit Status 400 und `{code:"22023",message:"Geheim AG …"}` antwortet. Erwartet: `konten.u1 = [{name:"Data", adresse:"/stellen?q=Data", ids:["A:2","A:1"]}]`, `konten.u2 = []`, `suchen === 3` (ohne still), `fehler === 2`. Die `jobs`-Abfrage enthält `erstmals_gesehen=gt.<ab aus digest_stand>`.
  - `"Pendel im Speicher"`: u1 mit `pendel_start`-Zeile, Suche `/stellen?pendel_max=30`, `jobs` → `[{id:"A:1",remote:false},{id:"A:2",remote:true},{id:"A:3",remote:false}]`, `pendelzeiten` → `[{job_id:"A:1",minuten:20},{job_id:"A:3",minuten:50}]`. Erwartet `ids = ["A:1","A:2"]`, keine Anfrage an `rpc/pendel_stellen`.
  - `"CLI gibt nie Fehlertext aus"`: `hauptprogramm(tmpDatei, {SUPABASE_URL:"https://datenbank.example.invalid", SUPABASE_SERVICE_KEY:"test"}, log, fakeFetch)` mit `fakeFetch`, das überall mit 500 und `{code:"XX000",message:"Geheim AG"}` antwortet. Erwartet: Rückgabe 1, die eine Logzeile enthält `"fehlgeschlagen"`, nicht `"Geheim"`; `tmpDatei` existiert nicht. Dazu `hauptprogramm(tmpDatei, {}, log)` → 1 und `"(Umgebung)"`.
- [ ] **Step 2: Run** `node --test tests/suchen-treffer.test.ts`. Expected: FAIL (Funktionen fehlen).
- [ ] **Step 3: Implement** `pendelPasst`, `suchenTreffer` und das CLI `web/scripts/suchen-treffer.ts` (Client wie in `web/lib/supabase/admin.ts`, ohne Next-Importe; Datei mit `writeFileSync`).
- [ ] **Step 4: Run** `node --test tests/*.test.ts` und `tsc --noEmit`. Expected: PASS, 0 Fehler.
- [ ] **Step 5: Commit** `Suchen-Abgleich: Treffer-IDs je Konto und Suche, Pendel im Speicher (Paket 4 Task 1)`.

### Task 2: Digest mit Abschnitten je Suche

**Files:**
- Modify: `scraper/digest.py`, `scraper/db.py` (`neue_stellen_seit`: `ki_version` mitlesen)
- Test: `tests/test_digest.py`, `tests/test_db.py` (Erwartung der `select`-Spalten)

**Interfaces:**
- Consumes: Datei aus Task 1, Pfad in Umgebung `SUCHEN_TREFFER`.
- Produces:
  - `lade_suchen(pfad: str | None) -> dict[str, list[dict]]`: fehlt, unlesbar oder falsche Form (kein Objekt; Eintrag ohne `name`/`adresse` als str oder `ids` als Liste von str) → `{}` plus `print('Hinweis: Suchen-Abgleich fehlt; Digest ohne Suchen.')`. Einzelne kaputte Einträge werden verworfen, der Rest gilt.
  - `suchen_text(suchen: list[dict], eigene: dict[str, dict], basis: str) -> tuple[str, list[str]]`: Text und gezeigte IDs. Nur IDs, die in `eigene` stehen (Review Focus 4), in Reihenfolge der Datei; eine ID nur bei der ersten Suche; je Suche ≤ 10, gesamt ≤ 50; Suchen ohne neue Stelle fallen weg.
  - `ABSCHLUSS_TAGE = 3`

Textformat (Wortlaut fest):
```
Suche „<name>“: <n> neu
<Firma> – <Titel>
<basis>/stellen/<id kodiert wie text()>
…
Zur Suche: <basis><adresse>
```
Abschnitte durch Leerzeile getrennt. Gibt es mindestens einen Suchabschnitt und Wunsch-/Stichwort-Treffer, steht vor diesen die Zeile `Wunschfirmen und Stichwörter`. Ohne Suchabschnitt bleibt die Nachricht wie heute (bestehende Tests unverändert grün).

Änderungen in `main`:
- `abgeschlossen = heute − ABSCHLUSS_TAGE` (statt −1), für beide `digest_erfolg`-Aufrufe.
- `treffer` (Wunsch/Stichwort) ohne die schon in Suchen gezeigten IDs; `rest = len(eigene) − gezeigt − len(treffer)`.
- Geliefert (an `digest_erfolg`): gezeigte Such-IDs, die ersten 20 `treffer` und alle `eigene` mit `ki_version is not None`. Kommentar: `# shortcut: unbewertete, nicht gezeigte Stellen zählen bis zu 3 Tage in "weitere" mit; ändern, falls das stört.`
- Ohne `SUCHEN_TREFFER` oder bei `{}`: Verhalten wie heute bis auf das 3-Tage-Fenster und die Geliefert-Regel.

- [ ] **Step 1: Write the failing tests** in `tests/test_digest.py`:
  - `test_lade_suchen_fehlt_kaputt_teilweise(tmp_path)`: `None` → `{}`; Datei mit `"{"` → `{}`; `[]` → `{}`; `{"a":[{"name":"X","adresse":"/stellen","ids":["A:1"]},{"name":3}]}` → nur der erste Eintrag.
  - `test_suchen_abschnitt_grenzen_und_doppelte`: zwei Suchen mit je 12 IDs, 4 davon in beiden; `eigene` enthält alle. Erwartet: erste Suche 10 Zeilen, zweite höchstens 10 und keine ID doppelt, Text enthält `Suche „Erste“: 10 neu` und `Zur Suche: https://example.invalid/stellen?q=Data`.
  - `test_fremde_id_nie_gezeigt`: ID `"Geheim:1"` in der Datei, nicht in `eigene` → nicht im Text, nicht in gezeigten IDs.
  - `test_main_suchen_vor_wunsch_und_geliefert(monkeypatch, tmp_path)`: ein Admin, `eigene` = A:1 (bewertet, in Suche), A:2 (unbewertet, Wunschfirma), A:3 (unbewertet, nirgends), A:4 (bewertet, nirgends). Erwartet: Reihenfolge im Text: Suchabschnitt, dann `Wunschfirmen und Stichwörter`, dann A:2; A:1 nur einmal; `digest_erfolg` bekommt `{A:1, A:2, A:4}` und `ab = heute − 3 Tage`.
  - `test_main_ohne_datei_wie_bisher`: bestehender Zwei-Admin-Test läuft ohne `SUCHEN_TREFFER` unverändert grün (Text-Erwartungen nicht anfassen).
- [ ] **Step 2: Run** `python -B <wt>/pruefe_offline.py`. Expected: die neuen Digest-Tests FAIL, sonst grün.
- [ ] **Step 3: Implement** in `scraper/digest.py` und `scraper/db.py` (`'select':'id,unternehmen,titel,ki_version'`).
- [ ] **Step 4: Run** `python -B <wt>/pruefe_offline.py`. Expected: alles grün.
- [ ] **Step 5: Commit** `Digest: Abschnitte je gespeicherter Suche, 3-Tage-Fenster für unbewertete Stellen (Paket 4 Task 2)`.

### Task 3: Workflow, Hinweis auf der Konto-Seite, Doku

**Files:**
- Modify: `.github/workflows/taeglich.yml`, `web/app/konto/page.tsx` (bei der Liste gespeicherter Suchen, ~Zeile 163)
- Test: `tests/test_workflows_4f.py`, `tests/test_taktgeber_workflows.py` (nur falls nötig)
- Doku: `docs/STATUS.md`, `HANDOFF.md`, `docs/ENTSCHEIDUNGEN.md`, Gesamtplan (E16-Vermerk „schon gebaut #69“)

**Interfaces:**
- Consumes: CLI aus Task 1, `SUCHEN_TREFFER` aus Task 2.

`taeglich.yml`:
- Job `lauf`: `outputs: { scraper: ${{ steps.scraper.outcome }} }`; Schritt „Tägliche Zusammenfassungen“ entfernen.
- Neuer Job `zusammenfassung`: `needs: lauf`, `if: ${{ !cancelled() && needs.lauf.outputs.scraper != '' && needs.lauf.outputs.scraper != 'skipped' }}`, `runs-on: ubuntu-latest`, `timeout-minutes: 15`, `permissions: { contents: read }`. Schritte: checkout (`persist-credentials: false`, gleiche SHA wie oben), `actions/setup-node@8fccf151e3ba8038c300f83b40c8fd1e94f9c5ce # v7` mit `node-version: 24`, `npm ci --ignore-scripts` in `web` (`continue-on-error: true`), `node scripts/suchen-treffer.ts "$RUNNER_TEMP/suchen.json"` in `web` mit `SUPABASE_URL`/`SUPABASE_SERVICE_KEY` (`continue-on-error: true`), setup-python 3.12 + `pip install -r requirements.txt`, dann Schritt „Tägliche Zusammenfassungen“ wie bisher plus `SUCHEN_TREFFER: ${{ runner.temp }}/suchen.json`.

Konto-Seite, nur für Admins (`n?.admin`), unter der Liste: `<p className="gedaempft">Neue Treffer deiner Suchen kommen mit der täglichen Telegram-Zusammenfassung. Endet der Name auf „(still)“, bleibt die Suche stumm.</p>`

- [ ] **Step 1: Write the failing test** in `tests/test_workflows_4f.py`, `test_tageslauf_benachrichtigt_nur_nach_tatsaechlichem_scraperstart` anpassen: Gesundheit behält `always() && !cancelled() && steps.scraper.outcome != 'skipped'`; Job `zusammenfassung` hat `needs: lauf`, die `if`-Bedingung oben, `permissions.contents == 'read'`, keinen Schritt mit `GROQ_API_KEY`; Node-Schritte haben `continue-on-error: true`; `npm ci --ignore-scripts`; Digest-Schritt mit `SUCHEN_TREFFER`; Job `lauf` enthält `scraper.digest` nicht mehr.
- [ ] **Step 2: Run** `python -B <wt>/pruefe_offline.py`. Expected: FAIL.
- [ ] **Step 3: Implement** Workflow und Konto-Hinweis.
- [ ] **Step 4: Run** `python -B <wt>/pruefe_offline.py`, `node --test tests/*.test.ts`, `tsc --noEmit`, `tests/test_lauf_steckbrief.py` (Teil der Suite). Expected: alles grün.
- [ ] **Step 5: Doku** (`docs/anforderungen.md` Phase 5: „Suchen speichern (ohne Benachrichtigung)“ → „Suchen speichern (neue Treffer im täglichen Telegram-Digest, E2/Q766)“ (Q802); STATUS: P83 (2) erledigt durch #69, Paket 4 Stand; ENTSCHEIDUNGEN: Claude-Entscheidungen „eigener Job mit Datei im Runner-Temp statt Job-Ausgaben“, „3-Tage-Fenster über `ab`“, „doppelte Stelle nur in der ersten Suche“; Gesamtplan E16-Vermerk), dann `scan_pr.py` 0/0.
- [ ] **Step 6: Commit** `Täglicher Lauf: Job zusammenfassung mit Suchen-Abgleich, Konto-Hinweis (Paket 4 Task 3)`.

### Task 4: Review und Veröffentlichung

- [ ] Ganzer Zweig: Review (opus, weil Generalschlüssel und öffentliches Log), danach `/ponytail-review`.
- [ ] Klickfrage bzw. Telegram-Link-Knopf (F1) mit „Steckbrief geprüft: taeglich umgebaut: false, Ausfälle: Node-Teil → Digest wie bisher, Grenzen: 15 min Job“.
- [ ] Nach Merge: Vercel-Status, nächster geplanter Täglicher Lauf → Log `Suchen-Abgleich: …` und `Digests gesendet: N`; du prüfst, ob die Nachricht zu deiner Suche auf `/stellen` passt.

## Nicht-Ziele

- Schalter je Suche (E3 verworfen, Migration nötig).
- Digest für Nicht-Admins (Digest gibt es nur für Admin-Konten mit Telegram-Chat, `db.admin_ids()`).
- Sofort-Alarm bei Top-Treffer (Backlog Phase 6).
- Umbau des Täglichen Laufs nach dem Regelwerk (Paket 6).
