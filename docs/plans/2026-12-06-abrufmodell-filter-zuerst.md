# Abrufmodell „erst filtern, dann laden“ – Implementierungsplan (Entwurf zur Freigabe)

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:subagent-driven-development oder superpowers:executing-plans. Schritte mit `- [ ]`.

**Stand:** 2026-12-06 ~03:30 Berlin, Claude, Zweig `entwurf-ui`. **Status: Entwurf, nicht freigegeben.**

**Goal:** Der Nachtlauf lädt nur noch Stellen, die für uns in Frage kommen (Deutschland/Remote), und lässt jede Arbeit weg, die nicht für alle Stellen laufen muss.

**Architecture:** Länderfilter so früh wie möglich: (1) im Abruf selbst über die Suchschnittstelle, die das Portal für seine eigene Länderauswahl nutzt (Phenom), (2) sonst aus dem Ort in der Adresse (Radancy, Workday), (3) erst zuletzt wie heute nach dem Laden. Dazu dieselbe Liste nur einmal je Lauf laden und bekannte Fehlgriffe überall merken.

**Tech Stack:** Python 3.12, `requests` über `scraper/http.py` (1 Anfrage/s je Domain, robots.txt), pytest mit gespeicherten Beispielantworten, GitHub Actions.

**Spec:** Nutzerauftrag 06.12. (Wortlaut in `docs/fragen-und-antworten.md` ab Q559 und in HANDOFF) + Befund `docs/STATUS.md` P72 „Vorab-Ergebnis“ + CLAUDE.md 3.5/3.8/9.

## Global Constraints

- Höchstens 1 Anfrage/s je Domain, robots.txt respektieren, eindeutiger User-Agent (CLAUDE.md 3.5) – unverändert über `scraper/http.py`.
- Keine Abrufe/Proben vom PC des Nutzers; Proben nur als GitHub-Actions-Lauf per Knopf, nach Klick-OK (CLAUDE.md 3.8). **Risiko für dich:** keins für deine IP/Konten; die Probe läuft auf GitHub. Sie stellt weniger Anfragen als ein normaler Nachtlauf.
- Kein neues Paket, keine Kosten. Kein Login, keine CAPTCHAs, keine nicht-öffentlichen Schnittstellen (Phenoms OAuth-„Jobs API“ ist tabu; erlaubt ist nur, was die öffentliche Suchseite ohne Anmeldung selbst abruft, und nur wenn robots.txt den Pfad nicht sperrt).
- Neuer Adapter: an ≥ 2 echten Firmen testen (auf GitHub Actions), Anzahl Stellen + 3 Beispieltitel zeigen (CLAUDE.md 9).
- Öffentliches Protokoll: nur Firmen aus `data/companies.csv` ausgeben, nie private DB-Firmen (Muster `scraper/ort_probe.py`).

## Teil A – Validierung jeder Stufe: „Was würde ein Mensch tun?“

| # | Stufe heute (Datei) | Mensch würde … | Urteil | Folge |
|---|---|---|---|---|
| 1 | Sitemap lesen, jede neue Stellenseite laden, danach Land prüfen (`ats/sitemap.py`, `run.py:132`) | auf der Karriereseite „Land: Deutschland“ wählen | **falsch herum**: 96 % der geladenen Seiten Ausland (P72) | Task 2 (Phenom), Task 1 (Ort aus Adresse) |
| 2 | Ort in Adresse nur erkannt, wenn das Segment ein Länderwort/deutsche Stadt ist (`ort_aus_url`, `sitemap.py:96`) | „Germany Jobs“-Seite des Portals öffnen | Palo Alto 30 von 1.193 vorgefiltert; Ort-Raten aus der Adresse scheitert an der 53-Städte-Liste (siehe Task 1) | Task 1 |
| 3 | Dieselbe Sitemap für jede Firmenzeile neu laden (db.jobs 6×, DHL 4×, VW/BASF 3×) | die Liste einmal holen | unnötig doppelt | Task 3 |
| 4 | Listen-Adapter lädt aussortierte Seiten jede Nacht neu (`run.py:99` nur `sitemap`; 12 Firmen, z. B. Siemens) | Aussortiertes merken | Lücke | Task 3 |
| 5 | Zufälliger Startpunkt (`run.py:386`) | wer am längsten wartet, kommt zuerst | nur nötig, wenn nicht alle Firmen in die Nacht passen | Task 5 (bedingt) |
| 6 | 300 Seiten je Firma (`MAX_NEU`), 30 Tage Merkdauer | – | Symptom-Stellschrauben; nach Task 1–3 voraussichtlich überflüssig | Task 5 (bedingt, Q557/Q558) |
| 7 | Groq: ganze Anzeige (bis 12.000 Zeichen) je Stelle, Tageslimit nach ~74 Stellen (`ki.py:189`) | nur die Abschnitte schicken, die für „Studium ja/nein“ zählen | vermutlich größter KI-Hebel; **nicht geprüft**, ob Token- (TPD) oder Anfragen-Limit (RPD) greift | Task 4 |
| 8 | Greenhouse/Ashby/Personio: eine Anfrage, Filter danach | genauso | richtig (eine Anfrage liefert alles inkl. Ort) | keine |
| 9 | Titel-Vorprüfung in 50er-Bündeln vor der vollen Auswertung | genauso | richtig | keine |
| 10 | Logos: 1 Abruf je Firma ohne Logo | genauso | richtig, gering | keine |

## Review Focus

1. Deutsche Kleinstadt im Adress-Ort, die `deutsche_staedte()` nicht kennt → darf **nicht** als Ausland verworfen werden (Task 1: im Zweifel laden).
2. Phenom-Facette heißt je Portal anders („Germany“, „Deutschland“, „DE“) oder fehlt → Adapter fällt auf heutigen Sitemap-Weg zurück, nie 0 Stellen mit „alles geschlossen“ (Task 2).
3. Suchschnittstelle liefert weniger Treffer als ihr eigenes `totalHits` (Seitengrenze, Abbruch) → Liste gilt als unvollständig, nichts wird geschlossen (Task 2).
4. Stelle mit mehreren Standorten (z. B. „Boston; München“) → bleibt drin (Task 1/2).
5. Zwei Firmenzeilen teilen eine Sitemap, haben aber verschiedene Fragment-Filter (`#…`) → Zwischenspeicher nach Sitemap-Adresse, Filter weiter je Zeile (Task 3).

---

### Task 0: Portal-Probe auf GitHub Actions (nur lesen, 🛑 Klick-OK vor dem Lauf)

**Files:** Create `scraper/portal_probe.py`, `.github/workflows/portal-probe.yml` (Muster `ort-probe.yml`: nur `workflow_dispatch`, `permissions: contents: read`, `timeout-minutes: 20`), Test `tests/test_portal_probe.py`.

**Interfaces:** Produces `plattform(html: str) -> str` („phenom“ | „radancy“ | „workday“ | „unbekannt“) und `deutschland_wert(facetten: dict) -> str | None`.

- [ ] Test: `plattform()` erkennt gespeicherte Beispiel-HTML-Ausschnitte (`phApp.ddo` → phenom, `TalentBrew` → radancy, `myworkdayjobs` → workday, sonst unbekannt); `deutschland_wert({"country": [{"name":"Deutschland","count":12},{"name":"France","count":3}]}) == "Deutschland"`, auch für „Germany“/„DE“; `None` ohne Treffer. Rot laufen lassen.
- [ ] Implementieren; grün.
- [ ] Skript: für jede aktive Sitemap-Firma aus `data/companies.csv` (nicht DB): 1× Startseite (`careers_url`), 1× robots.txt (über `http.hole`/`_darf`); bei phenom und erlaubtem `/widgets`: 1× `refineSearch` mit `size=10` ohne Filter (Facetten lesen), 1× mit `selected_fields={"country":[wert]}`; bei radancy und erlaubtem `/location/`: 1× Deutschland-Ortsseite (Link aus der Startseite/`/en/sitemap`, sonst überspringen). Ausgabe je Firma eine Zeile: Name | Plattform | robots erlaubt? | Gesamt | Deutschland | 3 Beispieltitel. Höchstens 4 Anfragen je Firma.
- [ ] `py -B -m pytest -q` grün; Commit „Portal-Probe (nur lesen)“.
- [ ] 🛑 Klickfrage Veröffentlichung + Probelauf; Ergebnis in STATUS P72 + Plan-Nachtrag (genaue Facettenwerte, Seitengröße) → **Task 2 erst danach**.

### Task 1: Radancy über die Deutschland-Ortsseite des Portals (erst nach Task 0 + Plan-Nachtrag)

**Verworfener Weg (Selbstprüfung 06.12.):** Ort aus dem Adress-Segment lesen und „unbekannt = Ausland“ werten. `deutsche_staedte()` kennt nur 53 Städte (`scraper/filter.py:31`), `land()` nur DE/AT/CH → entweder fliegen deutsche Kleinstädte raus (Review Focus 1) oder es bringt nichts. Der menschliche Weg ist auch hier der Länderfilter des Portals: Radancy hat Ortsseiten `/<sprache>/location/germany-jobs/<tenant>/<geoId>/…`.

**Files:** Create `scraper/ats/radancy.py`, Modify `scraper/ats/__init__.py`, `scraper/einrichtung.py` (Erkennung), Test `tests/test_radancy.py` mit gespeicherten Seiten aus der Probe; Task 0 ergänzt dafür je Radancy-Firma robots.txt-Prüfung für `/location/` und 1 Abruf der Deutschland-Ortsseite.

**Interfaces:** `hole_stellen(ats_id: str, bekannte: frozenset[str] = frozenset()) -> list[dict]`, `ats_id` = Adresse der Deutschland-Ortsseite.

- [ ] Tests: Ortsseite mit Blätterlinks → alle Stellenlinks; nur neue Stellen laden Detailseite; Ortsseite gesperrt/leer → `LookupError` (Fehlerzeile, nichts geschlossen); unvollständiges Blättern → nichts geschlossen. Rot → grün → Commit. Ist `/location/` per robots.txt gesperrt: Task entfällt, Firma bleibt beim Sitemap-Weg (Nachtrag).

### Task 3: Liste einmal je Lauf, Aussortiertes überall merken

**Files:** Modify `scraper/ats/sitemap.py` (`_urls`: Zwischenspeicher je Prozess nach Sitemap-Adresse), `scraper/run.py:99` (Bedingung `in ("sitemap", "liste")`), `scraper/ats/liste.py:89` (`hole_stellen(..., verworfen=frozenset())`, Seiten mit `ext_id in verworfen` nicht laden, Marker wie in sitemap), Tests `tests/test_sitemap.py`, `tests/test_liste.py`, `tests/test_run.py`.

- [ ] Tests: zwei Aufrufe von `hole_stellen` mit gleicher Sitemap und verschiedenen Fragmenten → genau **eine** Netzanfrage für die Sitemap (Attrappe zählt), Ergebnisse je Fragment richtig gefiltert (Review Focus 5); liste mit `verworfen={"x"}` lädt Seite x nicht und liefert Marker `{"verworfen": True, "ext_id": "x"}`; `run._firma` übergibt `verworfen` auch bei `liste`. Rot.
- [ ] Implementieren (Zwischenspeicher als Modul-Dict, nur innerhalb eines Laufs); grün; Commit.

### Nachtrag 06.12. ~11:00 – Ergebnis Portal-Probe (Lauf 47638087358, 3 min, Q569)

- **Phenom bestätigt bei 27 Gruppen, robots.txt erlaubt `/widgets` überall.** Facette heißt immer `country`; Wert je Portal „Germany“ oder „Deutschland“ (zur Laufzeit per `portal_probe.deutschland_wert` aus der ungefilterten Antwort lesen, nicht speichern). `size=10` funktioniert.
- Beispiele gesamt → Deutschland: Thales 3.588 → 106, Thermo Fisher 3.188 → 93, Abbott 2.176 → 91, ABB 2.073 → 111, Allianz 1.715 → 240, Danaher 1.508 → 44, Cisco 1.387 → 20, Roche 1.208 → 85, HPE 1.702 → 21, Siemens Healthineers 879 → 121, PwC 370 → 370.
- **Keine Deutschland-Facette:** MSD Sharp & Dohme, Leonardo → bleiben beim Sitemap-Weg (bzw. prüfen, ob sie überhaupt deutsche Stellen haben).
- **Workday statt Phenom:** Hitachi, Stryker → eigener späterer Schritt (Workday-Suche mit Länder-Facette), nicht Teil von Task 2.
- **Auffällig, nicht geprüft:** DHL 7.436 → nur 6 Deutschland – deutsche DHL-Stellen liegen vermutlich auf anderem Portal → als Firmenkorrektur prüfen.
- **Festlegung für Task 2:** Anfragekörper wie `scraper/portal_probe.py` (bewährt); im Nachtlauf läuft der Abruf unter `http.zielschutz(gepinnt=True)` → `http.sende` muss die gepinnte Verbindung (IP-Bindung) können wie `_get_gepinnt`; Seitengröße 100 (Grenze aus Antwort prüfen, sonst 10), blättern bis `totalHits`.
- Q574 (06.12.): Titel-Vorprüfung auf gpt-oss-20b, erst Vergleich 20b vs. 120b auf GitHub; Q571 Bericht „wartend davon Region“.

### Task 2: Phenom-Adapter mit Länderfilter (erst nach Task 0 + Plan-Nachtrag)

**Files:** Create `scraper/ats/phenom.py`, Modify `scraper/ats/__init__.py` (`ADAPTER["phenom"]`), `scraper/einrichtung.py` (Erkennung → `ats_typ=phenom`), Test `tests/test_phenom.py` mit gespeicherten Antworten aus der Probe.

**Interfaces:** `hole_stellen(ats_id: str, bekannte: frozenset[str] = frozenset()) -> list[dict]`, `ats_id` = Basisadresse inkl. Region/Sprache (z. B. `https://careers.abb/dach/de`). Rückgabe wie sitemap (`ext_id`, `titel`, `url`, `ort`, `text`, `abschnitte`, …).

- [ ] Tests: gefilterte Liste mit 2 Seiten → alle Treffer bis `totalHits`; nur **neue** deutsche Stellen holen Detailtext (bekannte nicht); fehlende Deutschland-Facette → `LookupError` (Lauf fällt für diese Firma auf Fehlerzeile, schließt nichts; Review Focus 2); weniger Treffer als `totalHits` → `{"uebersprungen": "unvollstaendig"}`, nichts geschlossen (Review Focus 3); Mehrfachstandort mit DE bleibt (Review Focus 4). Rot.
- [ ] Implementieren mit den Werten aus dem Plan-Nachtrag; grün.
- [ ] Umstellung der Phenom-Firmen in `data/companies.csv` (Liste aus Probe), alte Sitemap-Werte in `notiz` sichern.
- [ ] 🛑 Klick-OK: Test an ≥ 2 echten Firmen per Probe-Workflow, Anzahl + 3 Titel zeigen; dann Commit/PR.

### Task 4: KI-Engpass messen und Eingabe kürzen

**Files:** Modify `scraper/ki.py:189` (Grund des Tageslimits ausgeben: „TPD“ oder „RPD“), danach je Ergebnis Plan-Nachtrag.

- [ ] Test: 429 mit Text „tokens per day (TPD)“ → Hinweis enthält „TPD“; mit „RPD“ → „RPD“. Rot → grün → Commit.
- [ ] Nach einem Nachtlauf: greift TPD, wird Nachtrag „nur Abschnitte Profil/Anforderungen statt ganzer Anzeige“ vorgelegt (🛑 Freigabe, weil die Auswertung sich ändern kann); greift RPD, bringt Kürzen nichts → Nachtrag „Bündeln“ prüfen.

### Task 5: Stellschrauben nur, wenn nach Task 1–3 nötig (Q556–Q558)

- [ ] Zwei Nachtläufe nach Veröffentlichung von Task 1–3 auswerten (Bericht: Firmen je Nacht, „verschoben“).
- [ ] Passen alle aktiven Firmen in eine Nacht: (a)–(c) entfallen, Q556–Q558 als „durch Plan ersetzt“ vermerken. Sonst (a) „am längsten nicht abgerufen zuerst“ bauen (Test: Firma mit ältestem `zuletzt_abgerufen` steht vorn), (b)/(c) nur für Firmen ohne Vorfilter.

## Reihenfolge und Halte-Punkte

Sofort parallel (keine gemeinsamen Dateien): Task 0 (`portal_probe.py`), Task 3 (`sitemap.py`/`liste.py`/`run.py`), Task 4-Messung (`ki.py`) → 🛑 Veröffentlichung + Probe-Lauf → Plan-Nachtrag mit Probe-Werten (🛑 Freigabe) → Task 2 (Phenom) und Task 1 (Radancy) parallel → 🛑 Test an echten Firmen + Veröffentlichung → Task 5 nach zwei Nächten. Definition von fertig: Nachtlauf schafft alle aktiven Firmen oder jede Firma mindestens alle 7 Tage; Anteil geladener Auslandsseiten < 20 %; Tests grün; STATUS/HANDOFF aktuell.
