# Wecker Vercel Cron → GitHub-Läufe – Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Die geplanten GitHub-Läufe starten innerhalb ihrer geplanten Stunde, weil ein Vercel-Cron sie per `workflow_dispatch` anstößt, ohne dass ein Lauf doppelt läuft oder weniger Firmen abruft.

**Architecture:** Eine Next.js-Route `GET /api/wecker/<lauf>` prüft `Authorization: Bearer <CRON_SECRET>` (Vercel setzt den Header selbst), liest den auslösenden Cron-Ausdruck aus dem Header `x-vercel-cron-schedule` und stößt über die GitHub-API den zugehörigen Workflow mit der Eingabe `zeitplan=<Cron-Ausdruck>` an (Muster `web/lib/github-anstoss.ts`). Die GitHub-`schedule`-Einträge bleiben als Rückfall und als Erwartung für den Wächter; die Doppellauf-Sperre (`scraper/doppellauf.py`) bekommt die Regel „gleicher Soll-Zeitpunkt = gleicher Slot → nur der erste Lauf läuft“, damit Wecker-Lauf und Zeitplan-Lauf sich nie beide ausführen. Jeder Lauf bekommt eigene Cron-Einträge in `web/vercel.json` (10 Einträge, Hobby-Grenze 100, je Eintrag höchstens 1×/Tag).

**Tech Stack:** Next.js App Router (Route Handler), Vercel Cron Jobs (Hobby, UTC, Jitter ≤ 59 min), GitHub REST `POST /repos/{repo}/actions/workflows/{datei}/dispatches`, Python 3.12 (`scraper/doppellauf.py`), node:test / pytest.

**Spec:** Q810 (`docs/fragen-und-antworten.md`, Antwort 14.12.: „Wir nehmen Vercel Cron solange der Umfang der abgerufenen Firmen und Websites nicht darunter leidet“) + Taktgeber-Entwurf `docs/superpowers/specs/2026-12-10-taktgeber-design.md` Zeile „B | Vercel-Cron als Wecker“ + STATUS P100. Belege aus der Vercel-Doku (Helfer 14.12.): Hobby „100 cron jobs“, „Cron jobs can only run once per day“, „`0 1 * * *` … will trigger anywhere between 1:00 am and 1:59 am“, „Vercel will not retry an invocation if a cron job fails“, „Cron jobs run only on production deployments“, Header `x-vercel-cron-schedule` „contains the cron expression that triggered the invocation“ (mehrere Einträge mit gleichem `path` ausdrücklich erlaubt), `CRON_SECRET` „automatically sent as an `Authorization` header“ als `Bearer ${CRON_SECRET}`, Zeitzone „UTC only“. Cron Jobs gelten bei Vercel als „legacy“, Nachfolger „Schedules“ ist Beta („migrate … without changing your route code“) → bewusst erst später.

## Global Constraints

- Kostenlos, kein neuer Dienst, kein neues Konto: bestehendes Vercel-Hobby-Projekt, bestehendes Token-Muster (CLAUDE.md 3.1, Q810).
- **Abrufumfang darf nicht sinken** (Q810): Zeitbudgets und Firmen-Reihenfolge bleiben unverändert; Abnahme vergleicht `bericht.md` (abgerufene/vertagte Firmen) vor/nach dem Umbau.
- Keine Doppelläufe: CV-Abgleich und Karriere-Suche verbrauchen das Claude-Abo-Kontingent, Backup und Täglicher Lauf Actions-Minuten (P95).
- Keine Geheimnisse im Repo; `CRON_SECRET` und `GITHUB_DISPATCH_TOKEN` nur in Vercel (Nutzer trägt ein, siehe Voraussetzungen).
- Keine Firmen-, Listennamen oder Adressen in Workflow-Protokollen, Route-Antworten oder Tests.
- Hochladen/Merge/echte Läufe nur per Klickfrage; Steckbrief-Satz (Q760) vor jedem Lauf-Start nennen.
- Läufe, die nicht geweckt werden (bleiben reiner GitHub-Zeitplan): `waechter.yml` beide Repos (ist selbst der Rückfall; Doppel-Wächter wäre ohne Sperre möglich), `ranglisten.yml`, `sicherheit-erinnerung.yml` (monatlich, Verspätung egal).
- Verworfen: Kette „Täglicher Lauf stößt die übrigen an“ (HANDOFF-Idee): bräuchte Code in `run.py` + Token im Actions-Secret beider Repos und würde die Nachtzeiten der privaten Karriere-Suche (00:41–03:41, vor dem Tageskontingent) auf nach 09:00 verschieben. Eigene Cron-Einträge je Lauf sind weniger Code und halten die Uhrzeiten.

## Voraussetzungen (Nutzer, vor dem Merge; Klickschritte in der Freigabe-Antwort)

1. Vercel → Projekt `jobradar` → Settings → Environment Variables: `CRON_SECRET` = zufällige Zeichenkette ≥ 16 Zeichen (Claude erzeugt sie **nicht**; Nutzer nimmt z. B. den Passwort-Generator des Browsers), nur Production.
2. GitHub → Settings → Developer settings → Fine-grained tokens: Token `GITHUB_DISPATCH_TOKEN` prüfen/erneuern mit **beiden** Repos (`jobradar`, `jobradar-privat`) und Berechtigung **Actions: Read and write** (Workflows anstoßen). In Vercel als `GITHUB_DISPATCH_TOKEN` (Production) eintragen; Ablaufdatum notieren (STATUS Nutzer-To-dos).
3. Nach dem Merge: Vercel → Deployments → neuestes Production-Deployment → Reiter „Cron Jobs“ zeigt 10 Einträge (Screenshot an Claude).

## Review Focus

1. **Vercel feuert nach dem pünktlichen GitHub-Zeitplan** (z. B. GitHub 04:24, Vercel 04:50): der Wecker-Lauf muss sich überspringen → Test `test_wecker_nach_puenktlichem_zeitplan_ueberspringt` (Task 1).
2. **GitHub-Zeitplan kommt 15 h nach dem Wecker-Lauf**: muss sich überspringen, auch wenn der Wecker-Lauf noch läuft → `test_zeitplan_nach_wecker_ueberspringt` (Task 1).
3. **Handstart des Nutzers ohne `zeitplan`** darf nie gesperrt werden (wie heute „kein Zeitplan“) → `test_ohne_zeitplan_kein_abruf` bleibt (Task 1).
4. **Falscher oder fehlender `CRON_SECRET`** (Aufruf von außen): 401, kein GitHub-Aufruf; ohne gesetztes Secret 503, kein Aufruf → Task 3.
5. **Unbekannter `lauf` oder fehlender `x-vercel-cron-schedule`-Header**: 404/400, kein GitHub-Aufruf; `zeitplan` wird nur aus dem Header übernommen, nie aus Query oder Body → Task 3.
6. **Einrichtung sonntags** (privater Teil): `EINRICHTUNG_PRIVAT` muss beim Wecker-Lauf nur bei `zeitplan == "13 21 * * 0"` wahr sein, nicht bei jedem `workflow_dispatch` → Task 2.

---

### Task 1: Doppellauf-Sperre – Slot-Regel

**Files:**
- Modify: `scraper/doppellauf.py` (`entscheide`, `main`)
- Test: `tests/test_doppellauf.py`

**Interfaces:**
- Consumes: `waechter.cron_zeitpunkte(cron, von, bis)`, `waechter.TOLERANZ`, `_Api.laeufe(repo, workflow, seit)`.
- Produces: `entscheide(cron, erstellt, laeufe, eigene_id) -> (bool, str)` mit neuer Regel; CLI unverändert (`--cron` kommt künftig auch aus `inputs.zeitplan`, Task 2/4).

Regel: `slot(x) = _soll(cron, zeit(x))[-1]` (letzter Soll-Zeitpunkt ≤ Startzeit). Der eigene Lauf wird übersprungen, wenn ein anderer Lauf `x` existiert mit `slot(x) == slot(eigener)`, `x.id != eigene_id`, Titel nicht „Teillauf…“, `conclusion == "success"` oder `status in _AKTIV` – **unabhängig vom Ereignis** (`schedule` oder `workflow_dispatch`) und ohne Pünktlichkeits-Abkürzung. `block()` bleibt nur für den Abfragebeginn in `main`.

- [ ] **Step 1: Tests anpassen/ergänzen** in `tests/test_doppellauf.py` (bestehende Helfer für Läufe nutzen):

```python
def test_wecker_nach_puenktlichem_zeitplan_ueberspringt():
    # Zeitplan 04:24 erfolgreich, Wecker-Lauf 04:50 mit --cron "23 4 * * *"
    assert entscheide("23 4 * * *", T("04:50"), [lauf("schedule", T("04:24"), conclusion="success", id=1)], 2)[0] is False

def test_zeitplan_nach_wecker_ueberspringt():
    # Wecker-Lauf 04:50 läuft noch, verspäteter Zeitplan 19:16 desselben Tages
    assert entscheide("23 4 * * *", T("19:16"), [lauf("workflow_dispatch", T("04:50"), status="in_progress", id=1)], 2)[0] is False

def test_anderer_slot_laeuft():
    # Karriere-Suche: Lauf im Slot 00:41 sperrt den Slot 01:41 nicht
    assert entscheide("41 0-3 * * 0,2-6", T("01:45"), [lauf("workflow_dispatch", T("00:50"), conclusion="success", id=1)], 2)[0] is True
```

Bestehende Tests: `test_handstart_seit_soll_ueberspringt`, `test_teillauf_zaehlt_nicht`, `test_zaehlt_nur_erfolg_oder_laufend_ohne_sich`, `test_ohne_zeitplan_kein_abruf` bleiben grün; `test_handstart_vor_soll_zaehlt_nicht` (Handstart vor dem Soll gehört zum vorigen Slot → weiter) bleibt; `test_geplante_geschwister_zaehlen_nicht` und `test_karriere_nachstart_blockiert_vier_nicht` auf die Slot-Regel umschreiben (Geschwister anderer Slots sperren nicht; ein Nachstart sperrt nur seinen eigenen Slot) und im Test-Kommentar den Grund nennen.

- [ ] **Step 2: Tests laufen lassen, neue schlagen fehl.** Run: `python -B pruefe_offline.py tests/test_doppellauf.py` (aus dem Worktree; absoluter Pfad). Expected: 3 FAIL.
- [ ] **Step 3: `entscheide` umbauen** (Signatur unverändert; Text bei Sperre: `"übersprungen: Slot {slot:%d.%m. %H:%M} UTC schon gelaufen (Lauf {x_id})"`, sonst `"weiter: Slot {slot:%d.%m. %H:%M} UTC frei"`). Docstring in einer Zeile: Wecker (Vercel) und GitHub-Zeitplan feuern beide, nur der erste je Slot läuft.
- [ ] **Step 4: Tests grün.** Run wie Step 2. Expected: alle PASS.
- [ ] **Step 5: Commit** `Doppellauf-Sperre: ein Lauf je Soll-Zeitpunkt, Wecker und Zeitplan gleichberechtigt`.

### Task 2: Öffentliche Workflows nehmen `zeitplan` an

**Files:**
- Modify: `.github/workflows/taeglich.yml` (`workflow_dispatch.inputs`, Sperre-Schritt `--cron`)
- Modify: `.github/workflows/einrichtung.yml` (`inputs`, `EINRICHTUNG_PRIVAT`, ggf. Sperre wie taeglich falls vorhanden – prüfen)
- Test: `tests/test_taktgeber_workflows.py`

**Interfaces:**
- Produces: Eingabe `zeitplan` (type string, default `""`, description „Cron-Ausdruck des Wecker-Laufs (nur Vercel); leer = Handstart“) in beiden Workflows; Sperre-Aufruf `--cron "${{ github.event.schedule || inputs.zeitplan }}"`.
- einrichtung: `EINRICHTUNG_PRIVAT: ${{ (github.event_name == 'workflow_dispatch' && inputs.zeitplan == '') || github.event.schedule == '13 21 * * 0' || inputs.zeitplan == '13 21 * * 0' }}`.

- [ ] **Step 1: Test** in `tests/test_taktgeber_workflows.py` (vorhandene YAML-Ladefunktion nutzen):

```python
@pytest.mark.parametrize("datei", ["taeglich.yml", "einrichtung.yml"])
def test_wecker_eingabe_zeitplan(datei):
    wf = lade(datei)
    assert wf["on"]["workflow_dispatch"]["inputs"]["zeitplan"]["default"] == ""
    assert '--cron "${{ github.event.schedule || inputs.zeitplan }}"' in text(datei)

def test_einrichtung_privat_nur_sonntags_oder_handstart():
    t = text("einrichtung.yml")
    assert "inputs.zeitplan == '13 21 * * 0'" in t and "inputs.zeitplan == ''" in t
```

- [ ] **Step 2: Run** `python -B pruefe_offline.py tests/test_taktgeber_workflows.py` → FAIL.
- [ ] **Step 3: Workflows ändern** (beide haben schon einen Sperre-Schritt mit `scraper.doppellauf`; nur Eingabe, `--cron` und in einrichtung `EINRICHTUNG_PRIVAT`).
- [ ] **Step 4: Run** → PASS; zusätzlich `tests/test_lauf_steckbrief.py` grün (Workflows werden dort gelesen).
- [ ] **Step 5: Commit** `Workflows: Eingabe zeitplan für den Vercel-Wecker; Einrichtung privat nur sonntags`.

### Task 3: Vercel-Route und Cron-Einträge

**Files:**
- Create: `web/lib/wecker.ts`
- Create: `web/app/api/wecker/[lauf]/route.ts`
- Create: `web/vercel.json`
- Test: `web/tests/wecker.test.ts`

**Interfaces:**
- `web/lib/wecker.ts`:
  - `export const LAEUFE: Record<string, { repo: string; datei: string }>` = `taeglich → testgaly99/jobradar/taeglich.yml`, `einrichtung → …/einrichtung.yml`, `backup → testgaly99/jobradar-privat/backup.yml`, `cv-abgleich → privat/cv-abgleich.yml`, `karriere-suche → privat/karriere-suche.yml`.
  - `export async function wecken(lauf: string, kopf: Headers, dep: { env?: Record<string, string | undefined>; holen?: typeof fetch } = {}): Promise<number>` → 503 ohne `CRON_SECRET`/`GITHUB_DISPATCH_TOKEN`, 401 bei falschem `authorization`, 404 bei unbekanntem `lauf`, 400 ohne `x-vercel-cron-schedule`, 204 nach erfolgreichem Dispatch (Body `{ ref: "main", inputs: { zeitplan } }`, Header wie `github-anstoss.ts`, Timeout 5 s), 502 bei GitHub-Fehler/Netz (Log ohne Secrets: nur Status und `lauf`).
- Route: `export async function GET(req: Request, { params }: { params: Promise<{ lauf: string }> })` → `new Response(null, { status: await wecken(lauf, req.headers) })`; `export const dynamic = "force-dynamic"`.
- `web/vercel.json`: `{ "crons": [ {path:"/api/wecker/taeglich", schedule:"23 4 * * *"}, {einrichtung "13 21 * * 1-6"}, {einrichtung "13 21 * * 0"}, {backup "11 5 * * *"}, {cv-abgleich "37 6 * * *"}, {cv-abgleich "37 7 * * *"}, {karriere-suche "41 0 * * 0,2-6"}, {karriere-suche "41 1 * * 0,2-6"}, {karriere-suche "41 2 * * 0,2-6"}, {karriere-suche "41 3 * * 0,2-6"} ] }` (Minuten = GitHub-Crons, damit Wecker- und Zeitplan-Lauf denselben Slot haben).

- [ ] **Step 1: Test** `web/tests/wecker.test.ts` (Muster `github-anstoss.test.ts`): Fälle 503/401/404/400/204/502; beim 204 prüfen: URL `…/repos/testgaly99/jobradar-privat/actions/workflows/cv-abgleich.yml/dispatches`, Body `{ ref: "main", inputs: { zeitplan: "37 7 * * *" } }`, Authorization `Bearer <token>`; bei 401/404/400/503 `aufrufe.length === 0`. Plus: `vercel.json` hat 10 Einträge, jeder `path` beginnt mit `/api/wecker/` und endet auf einen Schlüssel aus `LAEUFE`, jeder `schedule` feuert ≤ 1×/Tag (Minute und Stunde sind einzelne Zahlen).
- [ ] **Step 2: Run** `npm test -- tests/wecker.test.ts` (PowerShell, in `web`) → FAIL.
- [ ] **Step 3: Implementieren** (`wecker.ts`, Route, `vercel.json`).
- [ ] **Step 4: Run** → PASS; `node web/node_modules/typescript/bin/tsc --noEmit -p web` → 0 Fehler; `npm test` gesamt grün.
- [ ] **Step 5: Commit** `Wecker: Vercel-Cron stößt GitHub-Läufe per workflow_dispatch an`.

### Task 4: Private Workflows (Repo `jobradar-privat`, eigener Zweig `wecker`)

**Files:**
- Modify: `.github/workflows/backup.yml` (Eingabe `zeitplan`; neuer Schritt „Sperre (Doppellauf-Prüfung)“ nach dem öffentlichen Checkout + `setup-python`, Muster `cv-abgleich.yml`; alle folgenden Backup-Schritte zusätzlich `steps.sperre.outputs.weiter != 'false'`)
- Modify: `.github/workflows/cv-abgleich.yml` (Eingabe; `PLAN: ${{ github.event.schedule || inputs.zeitplan }}`; `--cron` wie Task 2)
- Modify: `.github/workflows/karriere-suche.yml` (Eingabe; `--cron` wie Task 2)
- Test: dort, wo diese Dateien heute geprüft werden (prüfen: `tests/test_taktgeber_workflows.py` im öffentlichen Repo liest private Kopien? sonst privater Test neben dem Steckbrief-Test); gleiche Zusicherungen wie Task 2.

- [ ] **Step 1: Test schreiben/erweitern** (Parametrisierung um die drei Dateien).
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Workflows ändern.**
- [ ] **Step 4: Run** → PASS; `scan_pr.py` 0/0.
- [ ] **Step 5: Commit** `Workflows: Eingabe zeitplan für den Vercel-Wecker; Backup mit Doppellauf-Sperre`.

### Task 5: Doku und Abnahme

**Files:**
- Modify: `docs/laeufe.yml` (Kopfkommentar: „Wecker: Vercel Cron (`web/vercel.json`) stößt taeglich, einrichtung, privat/backup, privat/cv-abgleich, privat/karriere-suche per `workflow_dispatch` mit `zeitplan` an; GitHub-`schedule` bleibt Rückfall; Sperre = ein Lauf je Soll-Zeitpunkt“)
- Modify: `docs/anforderungen.md` Abschnitt 5 (ein Satz zum Wecker), `docs/STATUS.md` (P100 → „Wecker gebaut, Abnahme offen“ + Nutzer-To-do Token-Ablauf), `HANDOFF.md`.

- [ ] **Step 1: Doku ändern**, `tests/test_doku_budget.py` grün.
- [ ] **Step 2: Commit** `Doku: Wecker Vercel Cron`.
- [ ] **Abnahme (nach Merge + Production-Deployment, per Klickfrage kein Handstart):** (a) Vercel „Cron Jobs“ zeigt 10 Einträge; (b) nächste Nacht: jeder geweckte Lauf startet ≤ 60 min nach Soll (`gh run list` Event `workflow_dispatch`, Titel/Protokoll „Slot … frei“), verspätete Zeitplan-Läufe protokollieren „übersprungen: Slot …“; (c) `bericht.md` des Täglichen Laufs: abgerufene und vertagte Firmen ≥ Stand vor dem Umbau (Q810-Bedingung); (d) Wächter beider Repos ohne neue Befunde; (e) Vercel Usage unverändert klein (10 Aufrufe/Tag).

## Nicht geprüft / Risiken

- Änderung nach Gesamtreview 14.12.: Vercel Hobby feuert irgendwo in der Stunde („could trigger an invocation anytime between `08:00:00` and `08:59:59`“) → Slot-Regel ersetzt: Slot = Cron-Vorkommen in der Startstunde, sonst das letzte davor; nur frühere Läufe (kleinere ID) sperren; Zeitplan sperrt nie Zeitplan.
- Änderung nach Re-Review 14.12. (N1, Q815 „Jetzt bauen“) und Review des N1-Fixes (C1/C2/I1): Wecker und Handstart in einer Soll-Stunde bedienen genau deren Slot; Zeitplan-Läufe (feuern nie vor der Minute, oft Stunden später) und Nachstarts bedienen den jüngsten noch freien Soll-Zeitpunkt der letzten 20 h; welche bedient sind, spielt `entscheide` aus den früheren Läufen (kleinere ID) mit derselben Regel nach. Damit ersetzt „alle Soll-Zeitpunkte der letzten 20 h bedient“ die Ausnahme „Zeitplan sperrt nie Zeitplan“ (sie würde verspätete Zeitplan-Läufe sonst alle auf denselben freien Slot setzen). API-Fenster ab Stundenbeginn von Start − 20 h (ein Wecker feuert vor der Minute). CV-Abgleich (privat): der Lauf trägt seinen Fahrplan im Titel (`run-name: CV-Abgleich <cron>`), und die Sperre ignoriert Läufe, deren Titel einen anderen Fahrplan nennt, damit der grün endende Jahreszeit-Zwilling nie einen Slot belegt (Re-Review: unter einem gemeinsamen Cron `37 6-7` nahm der Zwillings-Wecker dem echten Lauf den Slot weg). Hingenommen: übersprungene Läufe sind „success“ und zählen im Nachspielen; über 20 h verspätete Läufe gehören zur nächsten Nacht (bis dahin hat der Wächter nachgestartet).
- Änderung nach Gesamtreview 14.12.: Vercel kann denselben Lauf doppelt zustellen („may invoke the same scheduled run more than once“); die Sperre lässt dann nur den Lauf mit der kleineren ID laufen.

- Vercel-Cron-Ausdruck mit Wochentagsliste `0,2-6`: in der Doku nicht ausdrücklich belegt; schlägt das Deployment fehl, Rückfall `41 0 * * *` usw. täglich plus Montag-Ausschluss in der Route (dann Task 3 nachziehen).
- Vercel bezeichnet Cron Jobs als „legacy“; Umstieg auf „Schedules“ (Beta, 15-min-Jitter, Zeitzonen) später ohne Routen-Änderung.
- Token-Erweiterung auf das private Repo: erst nach Nutzer-Schritt 2 funktionieren die 7 privaten Einträge; vorher antwortet die Route 502 (nur Log), GitHub-Zeitplan läuft wie heute.
- Wecker-Läufe sind `workflow_dispatch`: Wächter zählt sie als pünktlich, wenn sie bis 1 h nach dem Soll starten (`waechter._ausgeblieben`, Fix I4); Einrichtung heißt bei Handstart ohne `zeitplan` weiter „Einrichtung“ (run-name unverändert).
