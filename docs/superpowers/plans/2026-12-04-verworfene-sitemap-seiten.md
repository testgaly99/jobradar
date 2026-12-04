# Verworfene Sitemap-Seiten merken – Umsetzungsplan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Der Sitemap-Adapter lädt nach dem Laden aussortierte Stellenseiten 30 Tage lang nicht neu, damit der Tägliche Lauf alle Firmen im Zeitbudget schafft.

**Architecture:** Neue private Tabelle `verworfene_stellen` (Migration 034). Beim Abruf einer Sitemap-Firma lädt `run._firma` die gemerkten IDs und gibt sie an `sitemap.hole_stellen` weiter. Neu verworfene IDs meldet der Adapter selbst (abgelaufen, keine Stellendaten, 404/410). Die vom Filter abgelehnten IDs sammelt `run.py`. Beides schreibt `run.py` nach dem Abgleich per Upsert in die Tabelle.

**Tech Stack:** Python 3.12, `requests`, Supabase PostgREST über `scraper/db._req`, pytest mit `tests/fakedb.py`, SQL-Probe in Wegwerf-PostgreSQL.

**Spec:** `docs/superpowers/specs/2026-12-04-verworfene-sitemap-seiten-design.md`

## Global Constraints

- Arbeitsort: eigener Worktree aus `origin/main` (Zweig `live-verworfene`) im Scratchpad dieser Sitzung. PR nach `main`, Merge nur nach Klick-OK des Nutzers (Q449).
- Gemerkt wird **30 Tage** (`VERWORFEN_TAGE = 30` in `scraper/run.py`). Einträge, deren `verworfen_am` älter als 30 Tage ist, werden ignoriert und einmal pro Lauf gelöscht.
- **Nie** als verworfen gelten: Ausfälle nach `sitemap._ausfall` (Verbindung, Zeitüberschreitung, 5xx, 429) und alle anderen HTTP-Fehler außer 404/410 (z. B. 403).
- Nur Firmen mit `ats_typ == "sitemap"` lesen und schreiben die Tabelle.
- `bericht.md` und die Workflow-Ausgaben sind öffentlich: nur Anzahlen, nie Firmennamen oder Stellenadressen aus der neuen Tabelle.
- Ohne Migration 034 verhält sich alles wie heute. Dazu kommt ein Hinweis: `Migration 034 offen; verworfene Sitemap-Seiten werden nicht gemerkt.`
- Keine neue Abhängigkeit. Migration 034 spielt der Nutzer selbst ein (🛑).
- `FIRMEN_BUDGET_S` bleibt in diesem Plan bei 180 Min. Die Rückkehr auf 75 Min. ist Task 5, erst nach einem echten Lauf mit 034 und „verschoben: 0“.

## Review Focus

1. **Doppelte ID in einem Upsert:** PostgREST lehnt einen Stapel ab, der dieselbe `(firma, ext_id)` zweimal enthält. `merke_verworfene` muss deduplizieren (Test in Task 2).
2. **Vorübergehende Sperre (403/5xx/Timeout) darf keine echte Stelle für 30 Tage verstecken:** Nur 404/410, Parse-Fehler und abgelaufene Seiten werden gemerkt (Tests in Task 3).
3. **Eine bekannte offene Stelle, die zugleich verworfen ist**, bleibt „unverändert“ und wird nicht geschlossen. Die Prüfung auf `bekannte` steht vor der Prüfung auf `verworfen` (Test in Task 3).
4. **Ein Fehler beim Schreiben der Tabelle** (Netz, 5xx) darf das Firmenergebnis nicht als Fehler markieren. Die Stellen sind dann schon gespeichert, nur der Hinweis fehlt (Test in Task 4).
5. **Verworfene Seiten dürfen keine Plätze der Tagesrotation (`reihenfolge`, `MAX_NEU`) belegen.** Sonst verdrängen sie weiter neue Seiten (Test in Task 3).

---

### Task 1: Migration 034 und SQL-Probe

**Files:**
- Create: `supabase/migrations/034_verworfene_stellen.sql`
- Create: `tests/sql/verworfene_stellen.sql`
- Modify: `tests/sql/README.md` (Abschnitt „Migration 034“ oben, Muster wie 029)

**Interfaces:**
- Produces: Tabelle `public.verworfene_stellen(firma text not null, ext_id text not null, verworfen_am date not null default current_date, primary key (firma, ext_id))`, RLS an, keine Policy, `revoke all … from anon, authenticated`. Kein Fremdschlüssel auf `companies`: Umbenennungen und gelöschte Firmen verfallen nach 30 Tagen von selbst.

- [ ] **Step 1: Write the SQL-Probe** `tests/sql/verworfene_stellen.sql` (Kopf und Testkennung wie `tests/sql/link_kategorie.sql`, alles in `begin … rollback`).
  Assertions:
  - (a) `insert` und `select` als Admin klappen.
  - (b) Ein zweiter `insert` mit gleicher `(firma, ext_id)` scheitert, `insert … on conflict (firma, ext_id) do update set verworfen_am = excluded.verworfen_am` klappt.
  - (c) `set role anon` und `set role authenticated`: Sowohl `select` als auch `insert` scheitern mit „permission denied“.
  - (d) `verworfen_am` ohne Wert = `current_date`.
- [ ] **Step 2: Write migration 034** in `begin; … commit;` mit `create table if not exists`, `alter table … enable row level security`, `revoke all on public.verworfene_stellen from anon, authenticated`. Kopfkommentar: „Nur Nachtlauf (Service-Schlüssel); private Firmen erlaubt, weil für Nutzer gesperrt.“
- [ ] **Step 3: Run the probe**: in der Wegwerf-PostgreSQL wie am 03.12. (Agentenprotokoll, Migration 033) 001–034 einspielen, 034 ein zweites Mal, dann `psql … -f tests/sql/verworfene_stellen.sql`.
  Expected: kein Fehler, beide Einspielungen von 034 fehlerfrei.
- [ ] **Step 4: Commit** `git commit -m "Migration 034: verworfene Sitemap-Seiten (Tabelle, RLS, SQL-Probe)"`

### Task 2: Datenbank-Helfer

**Files:**
- Modify: `scraper/db.py` (nach `zusatzfirmen_da`, gleiches Muster)
- Modify: `tests/fakedb.py` (Tabelle `verworfene_stellen` und Schalter `ohne_verworfene`)
- Test: `tests/test_db.py`

**Interfaces:**
- Produces:
  - `db._verworfene = None` (Modulvariable; `run.lauf` setzt sie je Lauf zurück)
  - `db.verworfene_da() -> bool`: `GET verworfene_stellen select=ext_id limit=0`. Bei `': 400 '` oder `': 404 '` im Fehlertext → `False`, andere Fehler weiterreichen. PostgREST meldet eine fehlende Tabelle mit 404 (PGRST205).
  - `db.lade_verworfene(firma: str, seit: str) -> frozenset[str]`: alle `ext_id` mit `firma=eq.{firma}` und `verworfen_am=gte.{seit}`, seitenweise mit `SEITE`, sortiert nach `ext_id`
  - `db.merke_verworfene(firma: str, ext_ids, heute: str) -> int`: dedupliziert und sortiert, dann `_upsert("verworfene_stellen", [...], "firma,ext_id")` mit `verworfen_am=heute`. Gibt die Anzahl zurück. Leere Menge → kein Aufruf, `0`.
  - `db.bereinige_verworfene(vor: str) -> None`: `DELETE verworfene_stellen verworfen_am=lt.{vor}`

- [ ] **Step 1: Write the failing tests** in `tests/test_db.py`:
  - `test_merke_verworfene_dedupliziert`: `merke_verworfene("A", ["x", "x", "y"], "2026-12-05") == 2`. FakeDB enthält genau `{("A","x"), ("A","y")}` mit `verworfen_am == "2026-12-05"`. Ein zweiter Aufruf mit `["x"]` am `"2026-12-06"` erneuert das Datum von x.
  - `test_merke_verworfene_leer_ohne_aufruf`: `merke_verworfene("A", [], "…") == 0`, kein Request.
  - `test_lade_verworfene_nur_firma_und_frisch`: Zeilen `("A","x","2026-11-01")`, `("A","y","2026-12-01")`, `("B","z","2026-12-01")`; `lade_verworfene("A", "2026-11-05") == frozenset({"y"})`.
  - `test_bereinige_verworfene`: Nach `bereinige_verworfene("2026-11-05")` ist nur `("A","x")` weg.
  - `test_verworfene_da_ohne_tabelle`: `FakeDB.ohne_verworfene = True` (antwortet mit `RuntimeError("Supabase GET verworfene_stellen: 404 PGRST205")`) → `False`. Sonst `True`.
- [ ] **Step 2: Run** `python -m pytest tests/test_db.py -q -k verworfen` → FAIL (`AttributeError`)
- [ ] **Step 3: Implement** die vier Funktionen in `scraper/db.py` und die passenden Zweige in `tests/fakedb.py` (`GET`/`POST`/`DELETE` auf `verworfene_stellen`; `on_conflict` überschreibt; doppelte Schlüssel im selben Stapel → `RuntimeError("…: 500 21000")` wie bei PostgREST).
- [ ] **Step 4: Run** `python -m pytest tests/test_db.py -q` → PASS
- [ ] **Step 5: Commit** `git commit -m "db: verworfene Sitemap-Seiten laden, merken, bereinigen"`

### Task 3: Sitemap-Adapter überspringt und meldet Verworfene

**Files:**
- Modify: `scraper/ats/sitemap.py` (`hole_stellen`, shortcut-Kommentar über `MAX_NEU` entfernen/ersetzen, Modul-Docstring ein Satz)
- Test: `tests/test_sitemap.py`

**Interfaces:**
- Consumes: nichts aus Task 2 (der Adapter kennt die Datenbank nicht).
- Produces:
  - `hole_stellen(ats_id: str, bekannte: frozenset[str] = frozenset(), verworfen: frozenset[str] = frozenset()) -> list[dict]`
  - Neue Ausgabeform für neu verworfene Seiten: `{"ext_id": <str>, "verworfen": True}`. Sie ist weder Stelle noch „unverändert“ noch „uebersprungen“. Der Hinweistext zählt `verworfen bekannt: N`.
  - Neu verworfen sind:
    - `_stelle(...)` liefert `None` (abgelaufen)
    - Exception, die kein `requests.RequestException` ist (z. B. `ValueError("kein JobPosting")`, `KeyError`)
    - `requests.HTTPError` mit Status 404 oder 410
  - Alles andere bleibt wie heute: ohne Marker, Zähler „übersprungen (…)“.

- [ ] **Step 1: Write the failing tests** (Helfer `_fake`, `_sitemap`, `_seite`, `_http_fehler` gibt es schon):
  - `test_verworfene_werden_nicht_geladen`: Sitemap mit 3 URLs, `verworfen={id2}`. Der Abruf-Zähler zeigt, dass Seite 2 nie geladen wurde. Das Ergebnis enthält Stellen 1 und 3, für 2 keinen Eintrag.
  - `test_bekannt_vor_verworfen`: Liegt id1 in `bekannte` und in `verworfen`, kommt `{"ext_id": id1, "unveraendert": True}` zurück.
  - `test_verworfene_belegen_keine_rotation`: `MAX_NEU` per monkeypatch auf 2, 4 URLs, davon 2 verworfen. Beide anderen werden geladen, kein `{"uebersprungen": "vertagt"}`.
  - `test_meldet_abgelaufene_und_ohne_jobposting`: Seite 1 hat `validThrough` gestern, Seite 2 kein JSON-LD, Seite 3 antwortet 404 → drei Marker `{"ext_id": …, "verworfen": True}`.
  - `test_kein_marker_bei_sperre_oder_ausfall`: Seiten mit 403, 500 und `requests.Timeout` → kein Eintrag mit `verworfen`.
- [ ] **Step 2: Run** `python -m pytest tests/test_sitemap.py -q -k verworf` → FAIL (`TypeError: unexpected keyword 'verworfen'`)
- [ ] **Step 3: Implement**:
  - `ist_neu` in `reihenfolge` bekommt zusätzlich `x[0] not in verworfen`.
  - In der Schleife folgt nach `_vorgefiltert` und `bekannte` die Prüfung `if ext_id in verworfen: zaehler["verworfen bekannt"] += 1; continue`.
  - Marker anhängen: im `except` (nach der 429-Behandlung) mit der Bedingung oben, bei `s is None` zusätzlich zum Zähler „abgelaufen“.
  - `fehlserie` und `_ausfall` bleiben unverändert.
- [ ] **Step 4: Run** `python -m pytest tests/test_sitemap.py tests/test_sitemap_kollisionen.py -q` → PASS
- [ ] **Step 5: Commit** `git commit -m "sitemap: verworfene Seiten überspringen und neu verworfene melden"`

### Task 4: Tageslauf verbindet beides

**Files:**
- Modify: `scraper/run.py` (`_firma`, `lauf`, Konstante `VERWORFEN_TAGE = 30` neben `FIRMEN_BUDGET_S`)
- Test: `tests/test_run.py`

**Interfaces:**
- Consumes: `db.verworfene_da`, `db.lade_verworfene`, `db.merke_verworfene`, `db.bereinige_verworfene` (Task 2); `hole_stellen(..., verworfen=...)` und der Marker `{"ext_id", "verworfen": True}` (Task 3).
- Produces:
  - Feld `zeile["verworfen"]: int` je Firma (neu gemerkte Anzahl, 0 bei Nicht-Sitemap)
  - Hinweis in `ranglisten_hinweise`, wenn 034 fehlt (Wortlaut siehe Global Constraints)

- [ ] **Step 1: Write the failing tests** (Aufbau wie `test_firma_reicht_bekannte_durch`):
  - `test_firma_sitemap_reicht_verworfene_durch`: FakeDB enthält `("Firma","alt", heute−10)` und `("Firma","uralt", heute−31)`. Der Adapter-Spion bekommt `verworfen == frozenset({"alt"})`.
  - `test_firma_merkt_filter_und_adapter_verworfene`: Der Adapter liefert eine relevante Stelle, eine Stelle in „Austin, TX“ (Filter lehnt ab) und einen Marker `{"ext_id": "weg", "verworfen": True}`. Danach stehen genau die Auslands-ID und `"weg"` in der Tabelle, `zeile["verworfen"] == 2`, `zeile["fehler"] == ""`. Die relevante Stelle ist gespeichert, nichts geschlossen.
  - `test_marker_kippt_schliessen_nicht`: bestehende offene Stelle in der Datenbank, die nicht mehr in der Sitemap steht, plus ein Marker → Die Stelle wird geschlossen (der Marker zählt nicht als „übersprungen“).
  - `test_nicht_sitemap_ohne_verworfene`: Für Firmen mit `ats_typ="greenhouse"` fällt kein Aufruf an `verworfene_stellen`, und `verworfen=` wird nicht übergeben.
  - `test_ohne_migration_034`: `FakeDB.ohne_verworfene = True`. Der Lauf ist grün, der Hinweis steht einmal im Bericht, der Adapter bekommt `verworfen == frozenset()`.
  - `test_merken_fehlschlag_kein_firmenfehler`: `merke_verworfene` wirft `DatenbankFehler` → `zeile["fehler"] == ""`, Stellen gespeichert.
  - `test_lauf_bereinigt_einmal`: Nach `lauf(...)` ist die Zeile mit heute−31 gelöscht, die mit heute−10 nicht.
- [ ] **Step 2: Run** `python -m pytest tests/test_run.py -q -k verworf` → FAIL
- [ ] **Step 3: Implement**:
  - In `_firma` nur bei `f["ats_typ"] == "sitemap" and db.verworfene_da()`: `grenze = (date.fromisoformat(heute) - timedelta(days=VERWORFEN_TAGE)).isoformat()`, `verworfen = db.lade_verworfene(name, grenze)`, Aufruf `adapter(f["ats_id"], bekannte=bekannte, verworfen=verworfen)`.
  - Direkt nach dem Abruf und vor `_pruefe_stellen` die Marker-Dicts herausfiltern: `isinstance(s, dict) and s.get("verworfen") is True and isinstance(s.get("ext_id"), str)`.
  - In der Filter-Schleife abgelehnte `s["ext_id"]` sammeln.
  - Nach `db.schreibe` aufrufen: `zeile["verworfen"] = db.merke_verworfene(name, ids, heute)`, in `try/except Exception` mit `print(f"Hinweis: verworfene nicht gemerkt: {kurzfehler(e)}")`.
  - In `lauf`: `db._verworfene = None` bei den anderen Rücksetzungen. Einmal vor der Firmenschleife: wenn `db.verworfene_da()`, dann `db.bereinige_verworfene(grenze)` in `try/except` mit Hinweis. Sonst der Hinweis zu 034.
  - `_markdown` bleibt unverändert, keine Namen.
- [ ] **Step 4: Run** `python -m pytest -q` (gesamte Suite) → PASS, Anzahl im Agentenprotokoll notieren.
- [ ] **Step 5: Commit** `git commit -m "Tageslauf: verworfene Sitemap-Seiten 30 Tage merken (Q501)"`

### Task 5: Abschluss, PR, Migration, Budget

**Files:**
- Modify: `docs/STATUS.md` (P56), `HANDOFF.md`, `docs/codex-warteschlange.md` (🛑 034), `docs/agenten-protokoll.md` (Testzahlen), Checklisten-Artefakt (neue Nutzeraufgabe „Migration 034 einspielen“)
- Später Modify: `scraper/run.py` (`FIRMEN_BUDGET_S = 75 * 60`, shortcut-Kommentar Q499 entfernen); Workflow-Grenze 330 Min. bleibt (Q499 nennt nur das Budget)

- [ ] **Step 1:** Diff auf Geheimnisse und private Firmennamen prüfen (`git diff origin/main --stat`, Durchsicht). Push nach Nutzer-OK, PR `live-verworfene` → `main`. CI grün abwarten. Merge nur nach Klick-OK.
- [ ] **Step 2:** Nutzer spielt 034 im Supabase SQL Editor ein (Anleitung mit Was, Warum und Woran man den Erfolg erkennt). Claude prüft danach mit dem Service-Schlüssel, ob `GET verworfene_stellen limit=0` antwortet und ob anon nichts liest. Das geht per GitHub-Actions-Lauf oder lokal gegen Supabase, Supabase ist keine Firmenseite.
- [ ] **Step 3:** Nach dem nächsten Täglichen Lauf: „Zeitbudget: N verschoben“ prüfen, außerdem Laufzeit und die Summe der „verworfen bekannt“ im Log. Erst wenn ein Lauf **„verschoben: 0“** (kein Hinweis) zeigt: Budget-PR (75 Min.) mit Klick-OK.
- [ ] **Step 4:** Änderungen von `main` auf `entwurf-ui` übernehmen (mit HANDOFF-Punkt „main in entwurf-ui zusammenführen“).
