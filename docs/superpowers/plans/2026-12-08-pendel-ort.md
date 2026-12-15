# Pendel-Ort (Gemeinde und Landkreis je Haltestelle) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Jede Haltestelle ohne Ort bekommt beim Import „Gemeinde, Lkr. Landkreis“ aus den amtlichen Gemeindegrenzen, damit gleichnamige Haltestellen in der Auswahl unterscheidbar sind.

**Architecture:** Neues Modul `scraper/gemeinden.py` (UTM32-Umrechnung, GeoPackage-Geometrie lesen, Punkt-in-Fläche mit Band-Index, Ortstext). `scraper/pendeln.py` lädt die VG250-ZIP mit dem vorhandenen `lade_fahrplan` in den schon gecachten Ordner `.pruefung/pendeln/`, ergänzt `ort` nur beim Haltestellen-Import und erzwingt den Neuimport über eine Versionskennung im Merker. Die Website zeigt nur den Quellenvermerk; sie lädt nichts zusätzlich.

**Tech Stack:** Python 3.12 Standardbibliothek (`sqlite3`, `struct`, `zipfile`, `tempfile`, `math`), pytest; Next.js/React (eine Textzeile).

**Spec:** `docs/superpowers/specs/2026-12-08-pendel-ort-design.md` (freigegeben Q716)

## Global Constraints

- Kein neues Paket (Spec: „GeoPackage = SQLite (`sqlite3`), Geometrie per `struct` lesen, Punkt-in-Polygon mit Löchern/Multipolygon selbst“).
- Grenzdaten nur auf GitHub Actions beim Import; Browser und Website laden nichts Zusätzliches (Q714: „Exakt solange nicht jeder Nutzer dafür etwas runterladen muss“). Kein Live-Abruf vom Nutzer-PC, auch nicht zum Testen.
- Download: `https://daten.gdz.bkg.bund.de/produkte/vg/vg250_ebenen_0101/aktuell/vg250_01-01.utm32s.gpkg.ebenen.zip` (nur UTM32s).
- UTM32: GRS80 `a = 6378137`, `f = 1/298.257222101`, `k0 = 0.9996`, Mittelmeridian 9° Ost, `E0 = 500000`, `N0 = 0` (ETRS89 ≈ WGS84).
- Keine Migration; Spalte `pendel_haltestellen.ort` existiert. Vorhandene Komma-Orte bleiben. Punkte außerhalb Deutschlands: `ort` bleibt leer.
- Ortstext: „Gemeinde, Lkr. Landkreis“; kreisfreie Stadt/Stadtkreis: nur der Gemeindename; „Kreis“ (NRW/SH) als „Kreis X“; andere Kreisarten (z. B. Region, Städteregion, Regionalverband) als „<Kreisart> <Name>“.
- Quellenvermerk sichtbar unter der Haltestellenauswahl: „BKG“ → https://www.bkg.bund.de, „dl-de/by-2-0“ → https://www.govdata.de/dl-de/by-2-0, Jahr, Veränderungshinweis.
- Tests ohne Netz, nur mit künstlichem Mini-GeoPackage. Lokale Python-Tests mit `PYTHONTZPATH=C:/Users/markg/AppData/Roaming/Python/Python38/site-packages/tzdata/zoneinfo` und `--ignore tests/test_google_token.py` (HANDOFF Abschnitt 5).
- Arbeitszweig: neuer Worktree `.pruefung/wt-pendel-ort` ab `origin/main` (nur `git -C`/absolute Pfade, kein `cd`).

## Review Focus

1. **Grenzdaten fehlen oder sind kaputt** (Download scheitert, ZIP ohne `.gpkg`, andere Tabellen-/Spaltennamen in echter VG250): Pendellauf muss trotzdem rechnen und Haltestellen ohne neuen Ort schreiben; der nächste Lauf mit Grenzen importiert erneut. → Test in Task 3.
2. **Punkt in einem Loch** (Enklave, z. B. gemeindefreies Gebiet in einer Gemeinde) bzw. **Gemeinde aus mehreren Teilen** (Exklave): richtiger Treffer, Loch zählt nicht. → Tests in Task 2.
3. **Haltestelle außerhalb Deutschlands** (grenznahe Fahrpläne, Salzburg, Basel): `ort` bleibt leer statt Nachbargemeinde. → Test in Task 2.
4. **Bestehende Haltestellen mit Komma-Ort** („München, Hauptbahnhof“): unverändert „München“. → Test in Task 3.
5. **Laufzeit ~500.000 Haltepunkte** auf Actions (Spec „nicht geprüft“): Zahl und Sekunden im Log (`orte_gesetzt`, `ort_s`), damit der Handlauf es belegt. → Zahlen in Task 3, Prüfung im Handlauf (Task 5).

---

### Task 1: UTM32-Umrechnung

**Files:**
- Create: `scraper/gemeinden.py`
- Test: `tests/test_gemeinden.py`

**Interfaces:**
- Produces: `utm32(lat: float, lon: float) -> tuple[float, float]` (Rechtswert E, Hochwert N in Metern, Zone 32 fest, auch außerhalb 6–12° Ost rechnen).

- [ ] **Step 1: Write the failing tests**

```python
def test_utm32_aequator_mittelmeridian():
    assert gemeinden.utm32(0.0, 9.0) == pytest.approx((500000.0, 0.0), abs=1e-6)

def test_utm32_hochwert_auf_mittelmeridian_ist_meridianbogen():
    # unabhängige Prüfung: N = k0 * Meridianbogen, Bogen per Simpson-Integration von a(1-e²)/(1-e² sin²φ)^1.5
    for lat in (47.3, 48.137, 54.9):
        e, n = gemeinden.utm32(lat, 9.0)
        assert e == pytest.approx(500000.0, abs=1e-6)
        assert n == pytest.approx(0.9996 * _meridianbogen(lat), abs=0.01)

def test_utm32_symmetrisch_um_mittelmeridian():
    e1, n1 = gemeinden.utm32(48.0, 7.5); e2, n2 = gemeinden.utm32(48.0, 10.5)
    assert e1 + e2 == pytest.approx(1_000_000.0, abs=1e-6) and n1 == pytest.approx(n2, abs=1e-6)

def test_utm32_muenchen_plausibel():
    e, n = gemeinden.utm32(48.13743, 11.57549)  # Marienplatz
    assert 690_000 < e < 693_000 and 5_333_000 < n < 5_336_500
```

`_meridianbogen(lat)` im Test: Simpson mit 2000 Schritten über `[0, φ]`, GRS80-Werte aus Global Constraints.

- [ ] **Step 2: Run to verify it fails** — `python -m pytest tests/test_gemeinden.py -q` → FAIL (`ModuleNotFoundError` bzw. `AttributeError`).

- [ ] **Step 3: Implement `utm32`** — Krüger-Reihe in `n` bis α3 (Formeln wie im Wikipedia-Artikel „Universal Transverse Mercator coordinate system“, Abschnitt „From latitude, longitude to UTM“), Konstanten aus Global Constraints, `λ0 = 9°`.

- [ ] **Step 4: Run to verify it passes** — gleicher Befehl → 4 passed.

- [ ] **Step 5: Commit** — `git -C <wt> add scraper/gemeinden.py tests/test_gemeinden.py` + Commit „Pendel-Ort: UTM32-Umrechnung ohne neues Paket“.

### Task 2: Grenzen lesen, Punkt-in-Fläche, Ortstext

**Files:**
- Modify: `scraper/gemeinden.py`
- Test: `tests/test_gemeinden.py` (Helfer `_mini_gpkg(pfad, gemeinden, kreise)` baut ein GeoPackage mit `sqlite3`)

**Interfaces:**
- Consumes: `utm32` (Task 1).
- Produces:
  - `lies_geometrie(blob: bytes) -> list[list[list[tuple[float, float]]]]`: GeoPackage-Blob (Kopf „GP“, Flags-Byte: Bit 0 Byteordnung, Bits 1–3 Hüllrechteck 0/32/48/48/64 Byte) → Flächen → Ringe → Punkte; WKB Polygon (Typ 3) und MultiPolygon (Typ 6), auch Z/M-Varianten (`typ % 1000`, Schrittweite 2/3/3/4), jede Teilgeometrie mit eigener Byteordnung.
  - `ort_text(gemeinde: str, kreis_art: str | None, kreis_name: str | None) -> str` (Regeln Global Constraints; `kreis_art` = VG250-Feld `BEZ` des Kreises).
  - `class Grenzen` mit `ort(lat: float, lon: float) -> str | None`.
  - `lade_grenzen(gpkg: Path) -> Grenzen`: Tabellen `vg250_gem` und `vg250_krs`; Geometriespalte aus `gpkg_geometry_columns`; nur `GF = 4` (Landflächen mit Struktur); Kreis über `AGS[:5]`; Felder `GEN`, `BEZ`, `AGS`, `GF`.
- Index: Gitter 10 km über Begrenzungsrechtecke (Zelle → Gemeinden), je Gemeinde Kanten nach waagrechten Bändern von 1 km; Strahltest (gerade/ungerade über alle Ringe aller Teile) prüft nur Kanten des Bands. Punkt auf der Grenze: irgendeine der beiden Gemeinden, aber immer dieselbe.

- [ ] **Step 1: Write the failing tests**

```python
def test_ort_text_regeln():
    assert gemeinden.ort_text("Buchenau", "Landkreis", "Fürstenfeldbruck") == "Buchenau, Lkr. Fürstenfeldbruck"
    assert gemeinden.ort_text("München", "Kreisfreie Stadt", "München") == "München"
    assert gemeinden.ort_text("Karlsruhe", "Stadtkreis", "Karlsruhe") == "Karlsruhe"
    assert gemeinden.ort_text("Elmshorn", "Kreis", "Pinneberg") == "Elmshorn, Kreis Pinneberg"
    assert gemeinden.ort_text("Garbsen", "Region", "Hannover") == "Garbsen, Region Hannover"
    assert gemeinden.ort_text("Irgendwo", None, None) == "Irgendwo"

def test_grenzen_loch_multipolygon_aussen(tmp_path):
    # Flächen in Grad definieren, Ecken mit utm32 umrechnen (Helfer _q(lat0, lon0, lat1, lon1) -> UTM-Ring):
    # A = _q(48.00, 9.00, 48.10, 9.10) mit Loch _q(48.04, 9.04, 48.06, 9.06); B = _q(48.04, 9.04, 48.06, 9.06) (Enklave)
    # C = MultiPolygon aus _q(48.20, 9.20, 48.22, 9.22) und _q(48.30, 9.30, 48.32, 9.32)
    # A, B: AGS 09179xxx, Kreis 09179 BEZ „Landkreis“ GEN „Testkreis“; C: AGS 09162000, Kreis 09162 BEZ „Kreisfreie Stadt“ GEN „C“
    g = gemeinden.lade_grenzen(_mini_gpkg(tmp_path / "t.gpkg", gemeinden=[...A, B, C...], kreise=[...]))
    assert g.ort(48.02, 9.02) == "A, Lkr. Testkreis"
    assert g.ort(48.05, 9.05) == "B, Lkr. Testkreis"   # im Loch von A
    assert g.ort(48.31, 9.31) == "C"                    # zweiter Teil
    assert g.ort(48.50, 9.50) is None                   # außerhalb
    assert g.ort(48.05, 9.10) == g.ort(48.05, 9.10)     # Punkt auf der Kante: kein Fehler, deterministisch

def test_grenzen_nur_landflaechen(tmp_path):
    # D = _q(48.00, 9.00, 48.10, 9.10) mit GF = 2 („Wasser“) und A wie oben mit GF = 4
    assert gemeinden.lade_grenzen(...).ort(48.02, 9.02) == "A, Lkr. Testkreis"

def test_lies_geometrie_z_und_grosse_byteordnung():
    # dasselbe Polygon als 2D-Little-Endian ohne Hüllrechteck und als Z (Typ 1003), Big-Endian, Hüllrechteck-Typ 1
    assert gemeinden.lies_geometrie(blob_2d) == gemeinden.lies_geometrie(blob_z_be)
```

`_mini_gpkg` legt `gpkg_geometry_columns(table_name, column_name)` und die Tabellen `vg250_gem(fid, geom, GEN, BEZ, AGS, GF)` / `vg250_krs(fid, geom, GEN, BEZ, AGS, GF)` an; Geometrie-Blobs baut ein Testhelfer mit `struct` (Kopf `b"GP"`, Version 0, Flags, `srs_id` 25832, WKB).

- [ ] **Step 2: Run to verify it fails** — `python -m pytest tests/test_gemeinden.py -q` → neue Tests FAIL.

- [ ] **Step 3: Implement** `lies_geometrie`, `ort_text`, `Grenzen`, `lade_grenzen` wie in Interfaces.

- [ ] **Step 4: Run to verify it passes** — alle Tests in `tests/test_gemeinden.py` grün.

- [ ] **Step 5: Commit** — „Pendel-Ort: Gemeindegrenzen lesen und Haltestellen zuordnen“.

### Task 3: Einbau in den Haltestellen-Import

**Files:**
- Modify: `scraper/pendeln.py:20-25` (Konstanten), `:46-65` (`_stopps` unverändert, `aktualisiere_haltestellen`), `:217-260` (`rechne_alle`/`_rechne_alle`, Merker), `:337-355` (`main`)
- Test: `tests/test_pendeln.py`

**Interfaces:**
- Consumes: `lade_grenzen`, `Grenzen.ort` (Task 2); `g.lade_fahrplan(ziel, url, jetzt)` (vorhanden, prüft ZIP, 30-Tage-Alter, 7-Tage-Sperre nach Fehlversuch).
- Produces:
  - `GRENZEN_URL` (Download-Adresse aus Global Constraints), `ORT_VERSION = 'vg250-1'`.
  - `_grenzen_aus_zip(zip_pfad: Path | None) -> Grenzen | None`: entpackt die erste `*.gpkg` in ein `tempfile.TemporaryDirectory` (nicht in `.pruefung/pendeln/`, sonst doppelt im Cache), lädt sie; jede Ausnahme → `print('Pendelzeit: Gemeindegrenzen nicht lesbar; Haltestellen ohne neuen Ort.')`, `None`.
  - `_mit_ort(stops: list[dict], grenzen: Grenzen | None) -> int`: setzt `ort` nur, wo er `None` ist; Rückgabe = Zahl gesetzter Orte.
  - `aktualisiere_haltestellen(db, fahrplan_zip, grenzen_zip=None) -> int`.
  - `rechne_alle(db, fahrplan_zip, heute, *, grenzen_zip=None, ...)`; Merker-Inhalt `f'{feed}|{ORT_VERSION}|{kennung}'` mit `kennung` = Hash der ZIP-Einträge der Grenzen wie bei `feed`, sonst `'ohne'`; Grenzen nur laden, wenn importiert wird. Zahlen: `orte_gesetzt`, `ort_s` (gerundete Sekunden).
  - `main(..., grenzen=Path('.pruefung/pendeln/vg250.zip'))`: `laden(grenzen, GRENZEN_URL, heute)`; `None` → ohne Grenzen weiter.

- [ ] **Step 1: Write the failing tests** (Mini-GeoPackage-Helfer aus Task 2 wiederverwenden, als ZIP verpackt)

```python
def test_import_setzt_ort_und_behaelt_komma_ort(tmp_path):
    # Feed mit Stopp „Buchenau“ bei 48.02/9.02 und „München, Hbf“ bei 48.05/9.05; Grenzen-ZIP mit A/B aus Task 2
    # → geschriebene Zeilen: Buchenau.ort == "A, Lkr. Testkreis", „München, Hbf“.ort == "München"; zahlen["orte_gesetzt"] == 1
def test_neuimport_bei_neuer_ortversion_oder_neuen_grenzen(tmp_path):
    # Merker enthält nur den alten Feed-Hash → schreibe_haltestellen wird aufgerufen; zweiter Lauf mit gleichem Feed/Grenzen → nicht
def test_import_ohne_grenzen_rechnet_weiter(tmp_path, capsys):
    # grenzen_zip=None und ZIP ohne .gpkg: Haltestellen geschrieben, Buchenau.ort is None, Lauf liefert Zahlen statt Ausnahme,
    # bei kaputtem ZIP steht „Gemeindegrenzen nicht lesbar“ im Log; folgender Lauf mit gültigen Grenzen importiert erneut
def test_main_laedt_grenzen_mit_lade_fahrplan(tmp_path):
    # laden-Attrappe zeichnet Aufrufe auf; einer davon ist (tmp_path/…/vg250.zip, GRENZEN_URL, heute)
```

- [ ] **Step 2: Run to verify it fails** — `python -m pytest tests/test_pendeln.py -q` → neue Tests FAIL.

- [ ] **Step 3: Implement** wie in Interfaces; `_stopps` bleibt rein (Routing liest keine Orte).

- [ ] **Step 4: Run** — `tests/test_pendeln.py` und `tests/test_gemeinden.py` grün, danach ganze Python-Suite.

- [ ] **Step 5: Commit** — „Pendel-Ort: Gemeinde/Landkreis beim Haltestellen-Import, Neuimport per Ortversion“.

### Task 4: Quellenvermerk in der Auswahl

**Files:**
- Modify: `web/app/konto/pendeln.tsx:45-50`
- Test: `web/tests/pendel-anbindung.test.ts` (Quelltext-Prüfung wie bei den übrigen Konto-Tests)

**Interfaces:** keine.

- [ ] **Step 1: Write the failing test** — der Quelltext von `pendeln.tsx` enthält `href="https://www.bkg.bund.de"`, `href="https://www.govdata.de/dl-de/by-2-0"`, `dl-de/by-2-0` und den Hinweis „Daten geändert“.
- [ ] **Step 2: Run** — `node --test tests/pendel-anbindung.test.ts` (im `web`-Ordner des Worktrees) → FAIL.
- [ ] **Step 3: Implement** — eine Zeile `<p className="gedaempft klein">` unter dem Formular: „Orte der Haltestellen: Gemeindegrenzen © BKG (Jahr) dl-de/by-2-0, Daten geändert (Zuordnung zu Haltestellen)“; Jahr `new Date().getFullYear()`; normale Links (kein `target`). Vorher `node werkzeuge/modern_web_guidance.mjs` nur, wenn mehr als Text und Links nötig wird.
- [ ] **Step 4: Run** — Websuite und `npx tsc --noEmit -p .` grün.
- [ ] **Step 5: Commit** — „Pendel-Ort: Quellenvermerk BKG unter der Haltestellenauswahl“.

### Task 5: Codex-Bündelung übernehmen, Gesamtprüfung, Halte-Punkt

**Files:**
- Übernehmen aus ec17b63 nur Code: `web/lib/pendel-daten.ts`, `web/scripts/offline/pendeln.cjs`, `web/scripts/offline/pendeln.py`, `web/tests/pendel-anbindung.test.ts` (Doku-Dateien des Commits nicht; die laufen über den Doku-Stand in `entwurf-ui`).

- [ ] **Step 1:** `git -C <wt> checkout ec17b63 -- <die vier Pfade>`; Konflikt mit Task 4 in `pendel-anbindung.test.ts` von Hand vereinigen; Commit mit Hinweis „Übernommen aus ec17b63 (Agent: Codex), von Claude geprüft“.
- [ ] **Step 2:** Python-Suite, Websuite, `tsc` → alle grün; Zahlen ins Agentenprotokoll.
- [ ] **Step 3:** `/ponytail-review` über den Zweig; Funde beheben.
- [ ] **Step 4:** Sperrprüfung `scan_pr.py` (CLAUDE.md-Wegweiser).
- [ ] **Step 5: 🛑 Halte-Punkt** — Klickfrage Upload/PR/Merge. Danach (eigene Klickfrage) privater Haltestellen-Handlauf `pendelzeiten.yml`: Log zeigt `orte_gesetzt` > 0 und `ort_s`; Nutzer sucht „Buchenau“ und sieht unterschiedliche Orte, Bahnsteige gebündelt.

**Definition von fertig:** Tests grün, Handlauf zeigt gesetzte Orte und Laufzeit, Nutzer bestätigt die Auswahl; STATUS/HANDOFF aktualisiert; nicht geprüft bleibt benannt.
