# Top 100 Arbeitgeber Bayern und Kategorie „Bayern“ – Umsetzungsplan (Q827/Q827b/Q828)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Eine neue offene Rangliste `bayern-arbeitgeber` („Top 100 Arbeitgeber Bayern“, Wikidata, CC0) monatlich wie „Top 200 Arbeitgeber“ abrufen und sie einer neuen achten Ranglisten-Kategorie „Bayern“ zuordnen.

**Architecture:** Kein neuer Abfrageweg. Eine zweite SPARQL-Vorlage `bayern.rq` läuft über denselben QLever-Endpunkt (`wikidata.url`) und denselben Auswerter `wikidata.top_arbeitgeber` (gleiche Ausschlussliste, Sortierung nach Mitarbeitenden), der dafür die Listen-Kennung als Parameter bekommt. Die Kategorie „Bayern“ wird an allen sechs Stellen ergänzt, die die sieben Kategorien heute fest aufzählen (Python-Prüfung, zwei Web-Listen, Migration 041 für zwei Check-Constraints und `ranking_stellen`); ein Konsistenztest hält diese Stellen künftig gleich.

**Tech Stack:** Python 3.12 (vorhandene Module `scraper.ranglisten_holen`, `scraper.quellen.wikidata`, `scraper.kandidaten`, `scraper.rankings`), PostgreSQL/Supabase-Migration, Next.js/TypeScript (`web/lib`), `node --test`, pytest über `pruefe_offline.py`.

**Spec:** Entscheidungen Q827, Q827b („Mach daraus 100 aus Bayern statt Oberbayern“), Q828 („Neue Kategorie ‚Bayern‘“) in `docs/fragen-und-antworten.md`; Regeln der bestehenden Liste in `docs/anforderungen.md` Abschnitt 4.8 („Top 200 Arbeitgeber“, Q80/Q91/Q94, Sichtbarkeit Q73).

## Global Constraints

- Listen-Kennung `bayern-arbeitgeber`, Name `Top 100 Arbeitgeber Bayern`, Herausgeber `Wikidata`, Kategorie `Bayern`, Quell-Link `https://www.wikidata.org/`, Lizenz `CC0`, Sichtbarkeit `angemeldet` (im Code: `ausgabe.sichtbarkeit`, gesetzt in `kandidaten.ausgaben`; alles außer `epa-patente` ist dort `angemeldet`).
- Abfrage: Vorlage `arbeitgeber.rq`, zusätzlich Pflicht-Sitz `?firma wdt:P159 ?sitz . ?sitz wdt:P131* wd:Q980 .`, Untergrenze `FILTER(?ma >= 250)`; Auswahl: Ausschluss `data/arbeitgeber_ausschluss.csv`, absteigend nach Mitarbeitenden, die ersten 100, Rang 1 = meiste Mitarbeitende.
- Abruf nur über `wikidata.url` → `https://qlever.dev/api/wikidata` (nie `query.wikidata.org`, robots.txt-Sperre, ENTSCHEIDUNGEN 2026-11-20) und `http.hole` (robots, 1 Anfrage/s).
- Kein neues Modul, keine neue Abhängigkeit, keine neue Fixture mit echten Abrufdaten (lokal nie echte Seiten abrufen).
- Kategorien in genau dieser Reihenfolge überall: `Top-Arbeitgeber`, `Beliebt bei Studierenden`, `Große Unternehmen`, `Börsennotiert`, `Innovation`, `Wachstum & Startups`, `Top-Gehalt Tech`, `Bayern`.
- Öffentliches Repo: keine Namen privater Hand-Listen, keine Zahlen aus der Datenbank. `docs/laeufe.yml` enthält laut Kopf keine Listennamen.
- Bau im Worktree `<WT>` = `jobradar-entwurf/.pruefung/wt-bayern` (Zweig `bayern-liste` ab `origin/main`), nur absolute Pfade bzw. `git -C`, nie `cd` in den Worktree.
- Claude spielt Migrationen nie live ein, startet keinen Lauf und merged nichts ohne Klick-OK des Nutzers.

## Rechtslage

- **Daten:** Wikidata-Inhalte stehen unter CC0 (wie bei DAX/MDAX/SDAX/TecDAX und „Top 200 Arbeitgeber“, `kandidaten.LISTEN`). Die Rangfolge erstellt Jobradar selbst aus diesen Daten (Sortierung nach Mitarbeitenden); es wird keine fremde Rangliste übernommen. Deshalb Sichtbarkeit `angemeldet` wie die übrigen offenen Listen (Gäste sehen nie Ränge, Q73).
- **Abfrageweg:** identisch mit „Top 200 Arbeitgeber“: QLever der Uni Freiburg, `http.hole` mit robots.txt-Prüfung. Laut Entscheidung 2026-11-20 keine robots.txt-Sperre, Nutzungshinweis nur „Vielnutzer sollen selbst hosten“; die neue Liste fügt eine Abfrage je Monat hinzu.
- **Nicht geprüft (in diesem Plan):** aktuelle Nutzungsbedingungen bzw. Nutzungshinweis und robots.txt von `qlever.dev` (letzte Prüfung 2026-11-20; vor dem ersten Handstart wird sie nicht wiederholt, weil lokal keine Netzabrufe erlaubt sind; `http.hole` prüft robots.txt beim Lauf selbst). Ob der Listenname „Top 100 Arbeitgeber Bayern“ mit Herausgeber „Wikidata“ mit einer fremden Auszeichnung verwechselt werden kann (gleiches Muster wie „Top 200 Arbeitgeber“, dort bisher kein Einwand).

## Review Focus

1. Firma steht in „Top 200 Arbeitgeber“ und in der Bayern-Liste → genau eine Zeile in `companies.csv` mit beiden Quellen, keine Dublette (Test in Task 3).
2. Bayern-Ausgabe wird importiert, bevor Migration 041 live ist → `ranking_kategorie_check` lehnt ab, der Tägliche Lauf meldet „Ranglisten-Import bayern-arbeitgeber.json: …“. Abwehr: Reihenfolge in Task 5 (041 vor Merge).
3. Web zeigt „Bayern“ im Filter, bevor 041 live ist → `ranking_stellen` meldet „Unbekannte Ranglisten-Kategorie.“. Abwehr: dieselbe Reihenfolge; die SQL-Probe in Task 1 prüft, dass 041 „Bayern“ annimmt.
4. Alle acht Kategorien gleichzeitig gewählt → muss gehen (Grenze heute `cardinality(p_kategorien)>7`), neun Einträge weiter Fehler (SQL-Probe Task 1).
5. Organisationen, die die Ausschlussliste nicht trifft (z. B. kirchliche Träger, Bezirke), landen in der Liste. Kein Code-Test möglich; Prüfung im Ergebnis-PR des ersten Laufs (Task 5), Nachtrag in `data/arbeitgeber_ausschluss.csv` nur nach Klickfrage.

---

### Task 1: Migration 041 – achte Kategorie in der Datenbank

**Files:**
- Create: `supabase/migrations/041_bayern_kategorie.sql`
- Create: `tests/sql/bayern_kategorie.sql`
- Modify: `tests/sql/README.md` (neuer Abschnitt oben)

**Interfaces:**
- Consumes: `public.ranking_stellen(text[],text[])` in der Fassung aus `supabase/migrations/033_filter.sql:148-207`; Constraints `ranking_kategorie_check` (015) und `stoebern_links_kategorie_check` (029).
- Produces: dieselben Namen und Signaturen, jetzt mit acht Kategorien; Task 2 liest die drei Kategorie-Listen dieser Datei im Konsistenztest.

- [ ] **Step 1: Probe schreiben** `tests/sql/bayern_kategorie.sql` nach Muster von `tests/sql/link_kategorie.sql` (Kopf-Wächter mit `jobradar_ranking_test`, `nur-kuenstliche-daten`, Sitzungskennung `bayern`; alles in `begin; … rollback;`). Prüft:
  - `insert into public.ranking_listen(id,name,herausgeber,aktiv,kategorie) values('probe-bayern','Probe','Probe',false,'Bayern')` gelingt; dasselbe mit `'Unbekannt'` scheitert mit `check_violation`.
  - `update public.stoebern_links set kategorie='Bayern'` auf einer Probezeile gelingt.
  - `perform * from public.ranking_stellen('{}', array['Bayern'])` ohne Fehler; ebenso mit allen acht Kategorien.
  - Neun Einträge (acht plus nochmals `'Bayern'`) und `array['Unbekannt']` scheitern jeweils mit SQLSTATE `22023`.
- [ ] **Step 2: Probe rot sehen.** Lokal wie in `tests/sql/README.md` beschrieben (Wegwerf-PostgreSQL 16.2 nur auf 127.0.0.1, künstliche Daten): Migrationen 001–040 einspielen, Probe ausführen. Erwartet: Fehler beim `'Bayern'`-Insert (`check_violation`). Ist kein lokaler Wegwerf-Server verfügbar: Step 2 und 4 als „nicht geprüft“ in README und `docs/STATUS.md` (P-Punkt) festhalten, nicht überspringen ohne Vermerk.
- [ ] **Step 3: Migration schreiben** `041_bayern_kategorie.sql`, eingerahmt von `begin;`/`commit;`, idempotent (zweimal anwendbar):
  - `alter table public.ranking_listen drop constraint if exists ranking_kategorie_check;` dann neu mit den acht Kategorien.
  - `alter table public.stoebern_links drop constraint if exists stoebern_links_kategorie_check;` dann neu mit den acht Kategorien (nötig, weil `web/lib/listen-speichern.ts` Hand-Links gegen dieselbe Web-Liste prüft).
  - `create or replace function public.ranking_stellen(...)`: Kopf, Rückgabetabelle und Rumpf wortgleich aus `033_filter.sql:148-205`, nur zwei Änderungen: `cardinality(p_kategorien)>7` → `>8` und `'Bayern'` am Ende der Kategorie-Liste. **Kein** `drop function` (033 tat das; hier unnötig, Signatur und Rückgabe bleiben gleich, `ranking_pendel_stellen` aus 036 ruft sie auf). Danach `revoke`/`grant` wie `033_filter.sql:206-207`.
  - Kopfkommentar: Zweck (Q828), „nur Erweiterung, bestehende Daten bleiben gültig“, „vor dem Merge des Bayern-PR einspielen“.
- [ ] **Step 4: Probe grün sehen.** 041 zweimal einspielen, Probe ausführen. Erwartet: ohne Fehler, `rollback` am Ende. Gegenprobe: 041 ohne `'Bayern'` im `ranking_stellen`-Rumpf → Probe scheitert mit „Unbekannte Ranglisten-Kategorie.“.
- [ ] **Step 5: README-Abschnitt** „Migration 041 – Kategorie Bayern (Datum): lokal ausgeführt | nicht ausgeführt“ mit Gerüst, Ergebnis und „Nicht geprüft: echte Supabase/PostgREST“.
- [ ] **Step 6: Commit**

```bash
git -C "<WT>" add supabase/migrations/041_bayern_kategorie.sql tests/sql/bayern_kategorie.sql tests/sql/README.md
git -C "<WT>" commit -m "Migration 041: achte Ranglisten-Kategorie Bayern (Q828)"
```

### Task 2: Kategorie „Bayern“ in Python-Prüfung und Web, mit Konsistenztest

**Files:**
- Modify: `scraper/rankings.py:113` (Menge `kategorien` → Modulkonstante `KATEGORIEN`, Tupel in fester Reihenfolge)
- Modify: `web/lib/filter.ts:5` (`RANKING_KATEGORIEN`), `web/lib/listen-kategorien.ts:1` (`KATEGORIEN`)
- Test: `tests/test_rankings.py`, `web/tests/ranking-kategorien.test.ts`

**Interfaces:**
- Consumes: `supabase/migrations/041_bayern_kategorie.sql` aus Task 1.
- Produces: `scraper.rankings.KATEGORIEN: tuple[str, ...]` (acht Einträge, Reihenfolge wie Global Constraints); `pruefe_ausgabe` nutzt sie statt der lokalen Menge.

- [ ] **Step 1: Tests schreiben**

```python
def test_kategorie_bayern_wird_angenommen():
    d = beispiel(); d["liste"]["kategorie"] = "Bayern"
    assert pruefe_ausgabe(d, FIRMEN)["ranking_listen"][0]["kategorie"] == "Bayern"

def test_kategorien_ueberall_gleich():
    # Sechs Stellen zählen die Kategorien fest auf; weicht eine ab, scheitert Import oder Filter erst live.
    from scraper.rankings import KATEGORIEN
    root = Path(__file__).parents[1]
    soll = list(KATEGORIEN)
    assert soll[-1] == "Bayern" and len(soll) == 8
    ts = (root / "web/lib/filter.ts").read_text(encoding="utf-8")
    assert re.findall(r'"([^"]+)"', re.search(r"RANKING_KATEGORIEN = \[(.*?)\]", ts).group(1)) == soll
    assert re.findall(r"'([^']+)'", (root / "web/lib/listen-kategorien.ts").read_text(encoding="utf-8")) == soll
    sql = (root / "supabase/migrations/041_bayern_kategorie.sql").read_text(encoding="utf-8")
    listen = [re.findall(r"'([^']+)'", t) for t in re.findall(r"\(([^()]*'Top-Arbeitgeber'[^()]*)\)", sql)]
    assert len(listen) == 3 and all(l == soll for l in listen)
    assert "cardinality(p_kategorien)>8" in sql
```

(Dazu `import re` und `from pathlib import Path` oben in `tests/test_rankings.py`; `beispiel()` und `FIRMEN` gibt es dort schon.) Web, in `ranking-kategorien.test.ts` nach dem Test in Zeile 52:

```ts
test("Kategorie Bayern kommt im Kategorieabruf an", async () => {
  const { sb } = db(() => json([{ unternehmen: "A", kategorie: "Bayern" }]));
  assert.deepEqual(await ladeRankingKategorien(sb, true, ["A"]), { kategorien: [{ unternehmen: "A", kategorie: "Bayern" }], fehler: null });
});
```

- [ ] **Step 2: Rot sehen.** `py -B "<WT>/pruefe_offline.py" -k "kategorie"` → FAIL (`ImportError: KATEGORIEN` bzw. „Unbekannte Ranglisten-Kategorie“); `npm --prefix "<WT>/web" test` → der neue Test FAIL (`kategorien: []`).
- [ ] **Step 3: Umsetzen.** `KATEGORIEN` als Modulkonstante in `scraper/rankings.py`, Prüfung `liste['kategorie'] not in KATEGORIEN`; `"Bayern"` am Ende beider Web-Listen anhängen. Sonst nichts im Web: Filterkästchen (`web/app/stellen/page.tsx:218`), Sortierung (`web/lib/rankings.ts:29`, `web/lib/listen-ansicht.ts:44`) und Admin-Übersicht (`web/app/admin/ranglisten/page.tsx:28`) lesen diese Listen bereits.
- [ ] **Step 4: Grün sehen.** Dieselben Befehle → PASS; zusätzlich `npx --prefix "<WT>/web" tsc --noEmit -p "<WT>/web"` ohne Fehler.
- [ ] **Step 5: Commit**

```bash
git -C "<WT>" add scraper/rankings.py web/lib/filter.ts web/lib/listen-kategorien.ts tests/test_rankings.py web/tests/ranking-kategorien.test.ts
git -C "<WT>" commit -m "Kategorie Bayern in Prüfung und Web, Konsistenztest aller Kategorie-Listen (Q828)"
```

### Task 3: Liste `bayern-arbeitgeber` abrufen

**Files:**
- Create: `scraper/quellen/sparql/bayern.rq`
- Modify: `scraper/quellen/wikidata.py` (`top_arbeitgeber`), `scraper/ranglisten_holen.py` (`_arbeitgeber`, `QUELLEN`), `scraper/kandidaten.py` (`LISTEN`)
- Test: `tests/test_quellen.py`, `tests/test_ranglisten_holen.py`

**Interfaces:**
- Consumes: `KATEGORIEN` aus Task 2 (über `pruefe_ausgabe` in `ranglisten_holen.lauf`).
- Produces:
  - `wikidata.top_arbeitgeber(antwort, ausschluss, anzahl=200, liste_id='top200-arbeitgeber') -> list[dict]` (bisheriges Verhalten unverändert; Deckel `min(anzahl, 200)` bleibt).
  - `ranglisten_holen._arbeitgeber(daten, liste='top200-arbeitgeber', anzahl=200)`.
  - `QUELLEN['bayern-arbeitgeber'] = (_url(wikidata.vorlage('bayern')), lambda b: _arbeitgeber(b, 'bayern-arbeitgeber', 100))`.
  - `LISTEN['bayern-arbeitgeber'] = ('Top 100 Arbeitgeber Bayern', 'Wikidata', 'Bayern', 'https://www.wikidata.org/', 'CC0')`.

- [ ] **Step 1: Tests schreiben.** In `tests/test_quellen.py`:

```python
def test_bayern_vorlage_wie_arbeitgeber_mit_sitz_in_bayern():
    q = wikidata.vorlage('bayern')
    assert 'wdt:P131* wd:Q980' in q and 'FILTER(?ma >= 250)' in q
    assert 'wdt:P17 wd:Q183' in q and 'wdt:P576' in q and 'GROUP BY ?firma ?name' in q

def test_bayern_top_100_mit_eigener_kennung():
    with open(FIX.parents[2] / 'data/arbeitgeber_ausschluss.csv', encoding='utf-8') as f:
        ausschluss = list(csv.DictReader(f))
    kd = wikidata.top_arbeitgeber(daten('wikidata_arbeitgeber.json'), ausschluss, 100, 'bayern-arbeitgeber')
    assert kd and {k['liste_id'] for k in kd} == {'bayern-arbeitgeber'}
    assert 'Bundeswehr' not in {k['name'] for k in kd}  # gleicher Ausschluss wie Top 200
    zeilen = [{'firma': {'value': f'http://www.wikidata.org/entity/Q{i}'}, 'name': {'value': f'Firma {i}'},
               'mitarbeitende': {'value': str(250 + i)}} for i in range(150)]
    top = wikidata.top_arbeitgeber({'results': {'bindings': zeilen}}, [], 100, 'bayern-arbeitgeber')
    assert len(top) == 100 and top[0]['name'] == 'Firma 149' and top[-1]['name'] == 'Firma 50'
    assert [k['rang'] for k in top] == list(range(1, 101))
```

Außerdem im bestehenden `test_wikidata_ueber_qlever_mit_praefixen_nie_wikidata_selbst` das Tupel um `'bayern'` erweitern. In `tests/test_ranglisten_holen.py`:

```python
def test_bayern_ausgabe_angemeldet_kategorie_bayern(tmp_path, monkeypatch):
    k = kandidat('Beispiel Bayern', 'bayern-arbeitgeber'); k.update(wikidata_id='Q1', website='https://bayern.example', rang=1)
    monkeypatch.setattr(rh, 'QUELLEN', {'bayern-arbeitgeber': ('https://example.invalid/b', lambda _: [k])})
    assert rh.lauf('2026-12-15', tmp_path, lambda _: SimpleNamespace(content=b''))['geholt'] == ['bayern-arbeitgeber']
    a = json.loads((tmp_path / 'ranglisten/bayern-arbeitgeber.json').read_text(encoding='utf-8'))
    assert a['liste'] == {'id': 'bayern-arbeitgeber', 'name': 'Top 100 Arbeitgeber Bayern', 'herausgeber': 'Wikidata',
                          'aktiv': True, 'kategorie': 'Bayern'}
    assert (a['ausgabe']['sichtbarkeit'], a['ausgabe']['lizenz']) == ('angemeldet', 'CC0')
    assert a['firmen'] == [{'unternehmen': 'Beispiel Bayern', 'rang': 1}]

def test_firma_in_top200_und_bayern_bleibt_eine_zeile(tmp_path, monkeypatch):
    def k(liste):
        x = kandidat('Beispiel', liste); x.update(wikidata_id='Q1', website='https://beispiel.example', rang=1); return x
    monkeypatch.setattr(rh, 'QUELLEN', {l: ('https://example.invalid/' + l, lambda _, l=l: [k(l)])
                                        for l in ('top200-arbeitgeber', 'bayern-arbeitgeber')})
    rh.lauf('2026-12-15', tmp_path, lambda _: SimpleNamespace(content=b''))
    firmen = lade_unternehmen(tmp_path / 'companies.csv')
    assert len(firmen) == 1 and set(firmen[0]['quellen']) == {'top200-arbeitgeber', 'bayern-arbeitgeber'}

def test_bayern_quelle_fragt_qlever_mit_bayern_vorlage():
    from urllib.parse import parse_qs, urlsplit
    url = rh.QUELLEN['bayern-arbeitgeber'][0]
    assert urlsplit(url).hostname == 'qlever.dev' and 'wd:Q980' in parse_qs(urlsplit(url).query)['query'][0]
```

(`from scraper.companies import lade_unternehmen`, wie die vorhandenen Tests der Datei es nutzen.)
- [ ] **Step 2: Rot sehen.** `py -B "<WT>/pruefe_offline.py" -k "bayern or qlever"` → FAIL (`FileNotFoundError: bayern.rq`, `TypeError` bei viertem Argument, `KeyError: 'bayern-arbeitgeber'`).
- [ ] **Step 3: Umsetzen.**
  - `bayern.rq`: Kopie von `arbeitgeber.rq`; Kopfkommentar „Größte Arbeitgeber mit Hauptsitz (P159) in Bayern (P131*, Q980) für ‚Top 100 Arbeitgeber Bayern‘ (Q827b); Auswahl wie arbeitgeber.rq, Programm nimmt die ersten 100“. Änderungen: `FILTER(?ma >= 1000)` → `FILTER(?ma >= 250)`; neue Pflichtzeile `?firma wdt:P159 ?sitz . ?sitz wdt:P131* wd:Q980 .`; die bisherige `OPTIONAL { ?firma wdt:P159 ?sitz . ?sitz rdfs:label … }` wird zu `OPTIONAL { ?sitz rdfs:label ?sitzname FILTER(lang(?sitzname) = "de") }`, damit der Hauptsitz-Name zum bayerischen Sitz gehört.
  - `top_arbeitgeber`: `lies(antwort, liste_id)` statt fest `'top200-arbeitgeber'`; sonst unverändert.
  - `_arbeitgeber` reicht `anzahl` und `liste` durch; `QUELLEN` und `LISTEN` wie im Interfaces-Block. Kein weiterer Code: `lauf` setzt Monatssperre, Ausgabe, `quelle_url` (`LISTEN[liste][3]`) und `pruefe_ausgabe` bereits generisch.
  - `data/arbeitgeber_ausschluss.csv` bleibt unverändert (Krankenhaus `Q16917` und Diakonie `Q1208280` stehen schon drin; siehe Claude-Entscheidungen).
- [ ] **Step 4: Grün sehen.** `py -B "<WT>/pruefe_offline.py" -k "bayern or qlever or arbeitgeber or ranglisten"` → PASS; danach die ganze Offline-Suite `py -B "<WT>/pruefe_offline.py"` → PASS.
- [ ] **Step 5: Commit**

```bash
git -C "<WT>" add scraper/quellen/sparql/bayern.rq scraper/quellen/wikidata.py scraper/ranglisten_holen.py scraper/kandidaten.py tests/test_quellen.py tests/test_ranglisten_holen.py
git -C "<WT>" commit -m "Rangliste Top 100 Arbeitgeber Bayern aus Wikidata (Q827b)"
```

### Task 4: Doku und PR

**Files:**
- Modify: `docs/anforderungen.md` Abschnitt 4.8, `docs/ENTSCHEIDUNGEN.md`, `docs/STATUS.md`

- [ ] **Step 1: `docs/anforderungen.md` 4.8** – (a) unter „Firmenauswahl“ nach dem Punkt „Top 200 Arbeitgeber“ neuer Punkt: „‚Top 100 Arbeitgeber Bayern‘ (Q827b, Q828): die 100 größten Arbeitgeber mit Hauptsitz in Bayern laut Wikidata (mind. 250 Mitarbeitende, nicht aufgelöst), gleiche Ausschlussliste wie Top 200; Kategorie ‚Bayern‘.“ (b) „Anzeige (Q96)“: „sieben Kategorien“ → „acht Kategorien“, „Bayern“ ans Ende der Aufzählung, Verweis „(Bayern: Q828)“.
- [ ] **Step 2: `docs/ENTSCHEIDUNGEN.md`** – eine Zeile 2026-12-15: Liste und Kategorie nach Q827/Q827b/Q828, Abfrageweg wie Top 200, Migration 041.
- [ ] **Step 3: `docs/STATUS.md`** – P-Punkte aus „Nicht geprüft“ unten, soweit nach dem Bau noch offen.
- [ ] **Step 4: Nicht ändern** (geprüft, kein Anpassungsbedarf): `data/kategorien.md` (beschreibt die Branchen-Kategorien der Spalte `kategorie` in `companies.csv`, nicht die Ranglisten-Kategorien); `docs/laeufe.yml` (gleicher Workflow `ranglisten.yml`, Steckbrief `ranglisten` existiert mit `umgebaut: false`, Datei darf keine Listennamen enthalten; `tests/test_lauf_steckbrief.py` bleibt unberührt); `.github/workflows/ranglisten.yml` (holt alle Einträge aus `QUELLEN`).
- [ ] **Step 5: Sperrprüfung und PR.** Änderungen stagen, dann `python -I jobradar-privat/docs-privat/scan_pr.py "<WT>" jobradar-privat/docs-privat/sperrbegriffe.txt` (aus dem Projektordner) → keine Treffer. Commit „Doku: Top 100 Arbeitgeber Bayern, Kategorie Bayern“, Push und PR gegen `main` erst nach Klick-OK; im PR-Text Hinweis „Migration 041 vor dem Merge einspielen“.

### Task 5: Inbetriebnahme (nur nach Klickfragen, kein Code)

- [ ] **Step 1:** CI des PR grün → Klickfrage „Migration 041 einspielen“ (siehe Offene Fragen F2). Der Nutzer spielt `041_bayern_kategorie.sql` selbst im Supabase-SQL-Editor ein; danach liefert Claude eine Nur-Lese-Prüfabfrage (Constraint-Texte von `ranking_kategorie_check`/`stoebern_links_kategorie_check` enthalten `Bayern`; `select count(*) from public.ranking_stellen('{}', array['Bayern'])` als angemeldeter Admin ohne Fehler), lokal gegengeprüft.
- [ ] **Step 2:** Merge nach Klick-OK (erst nach Step 1, sonst Review Focus 2/3).
- [ ] **Step 3:** Handstart `ranglisten.yml` nach Klick-OK (F3). Weil alle bisherigen Listen für Dezember schon abgerufen sind (`data/quellen_stand.json`), holt dieser Lauf nur `bayern-arbeitgeber`. Achtung: auch ein Fehlversuch setzt die Monatssperre; dann erst wieder im Januar, außer der Eintrag in `quellen_stand.json` wird per PR entfernt.
- [ ] **Step 4:** Ergebnis-PR „Offene Ranglisten aktualisieren“ prüfen: Anzahl Einträge (Soll 100), kleinste Mitarbeitendenzahl, Kandidatenbericht, Organisationen, die nicht in eine Arbeitgeberliste gehören (Review Focus 5). Befunde als Klickfragen; Merge nach Klick-OK. Neue Firmen starten mit `aktiv: nein` und gehen in die normale Einrichtung.

---

## Offene Fragen an den Nutzer (je als Klickfrage)

- **F1 – Plan freigeben?** Vorgeschichte: Q827b/Q828 vom 15.12. sagen „bauen nach Teilplan“; dies ist der Teilplan. Optionen: „Ja, so bauen (Empfohlen)“ / „Erst ändern“. Empfehlung, weil der Plan nur den bestehenden Abfrageweg wiederverwendet und alle sechs Kategorie-Stellen abdeckt.
- **F2 – Migration 041 einspielen?** (gestellt, wenn der PR fertig ist) Optionen: „Ich spiele 041 jetzt im Supabase-SQL-Editor ein, dann Merge (Empfohlen)“ / „Später; PR bleibt so lange ungemergt“. Empfehlung, weil 041 nur erweitert und ohne sie Import und Filter mit „Bayern“ scheitern.
- **F3 – Erster Lauf?** Optionen: „Handstart Ranglisten noch im Dezember (Empfohlen)“ / „Auf den geplanten Lauf am 1. Januar warten“. Empfehlung, weil der Handstart im Dezember nur die neue Liste abruft (eine Abfrage) und die neuen Firmen früher in die Einrichtung kommen.

Nicht als Frage: der Deckel ist mit Q827b entschieden („100 aus Bayern“).

## Claude-Entscheidungen

- `top_arbeitgeber` bekommt `liste_id` als Parameter statt einer zweiten Funktion (Alternative Kopie verworfen: doppelte Ausschlusslogik).
- Vorlage behält `wdt:P17 wd:Q183` (Alternative weglassen, weil der Sitz Deutschland schon impliziert; verworfen, um so nah wie möglich an `arbeitgeber.rq` zu bleiben).
- Ausschlussliste unverändert: Krankenhaus und Diakonie sind schon Typen darin; die Bundesagentur für Arbeit steht heute nicht in der Top-200-Ausgabe; welcher Grund sie heraushält (Typ im Ausschluss oder fehlende Wikidata-Angabe), ist nicht geprüft, greift aber mit denselben Daten und Regeln auch für Bayern. Weitere Funde erst im Ergebnis-PR (Task 5 Step 4).
- Keine neue Beispielantwort-Datei: die gespeicherte `tests/fixtures/quellen/wikidata_arbeitgeber.json` hat dasselbe Antwortformat; der 100er-Schnitt wird mit erfundenen Zeilen geprüft (eine echte Bayern-Antwort bräuchte einen Netzabruf).
- „Bayern“ steht als letzte Kategorie (Alternative: nach „Große Unternehmen“; verworfen, weil sich sonst die gewohnte Reihenfolge im Filter verschiebt).
- 041 erweitert auch `stoebern_links_kategorie_check`, weil die Web-Liste `KATEGORIEN` auch Hand-Links prüft; sonst könnte das Web eine Kategorie anbieten, die die Datenbank ablehnt.
- `ranking_stellen` per `create or replace` statt `drop` + `create` (gleiche Signatur; kein Zeitfenster ohne Funktion).
- Neuer Konsistenztest statt die doppelten Kategorie-Listen zusammenzulegen (Zusammenlegen hätte `listen-kategorien.ts` an `filter.ts` gebunden; außerhalb des Auftrags).

## Nicht geprüft

- Nutzungshinweis und robots.txt von `qlever.dev` seit 2026-11-20 (siehe Rechtslage).
- Laufzeit der Abfrage mit `wdt:P131*` auf QLever und ob die Probe vom 14.12. dieselbe Abfrage (mit `P17`) nutzte; die Probezahlen (351 / 248 / 56 neue / kleinste 1.500) sind nicht nachgerechnet und können leicht abweichen.
- Welche Organisationen trotz Ausschlussliste in der Bayern-Liste landen (z. B. kirchliche Träger, Bezirke, kommunale Unternehmen).
- Migration 041 gegen echte Supabase/PostgREST; die lokale Probe (Task 1) ersetzt das nicht.
- Anzeige von „Bayern“ im Browser (Filter, Firmenkarten, Admin-Ranglisten).
- Ob der Merge nach `main` sofort ein Web-Deployment auslöst (dann gilt die Reihenfolge 041 → Merge erst recht).
