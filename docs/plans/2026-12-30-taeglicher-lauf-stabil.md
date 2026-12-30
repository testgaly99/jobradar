# Täglicher Lauf dauerhaft stabil – Umsetzungsplan (Paket „Erst stabil“, Teil A)

> **Für Agenten:** Umsetzung mit superpowers:executing-plans (Aufgaben 1–5 teilen `scraper/db.py` und `scraper/run.py`, also nacheinander). Schritte mit `- [ ]` abhaken.

**Ziel:** Der Tägliche Lauf bleibt an jedem Tag unter 300 min, auch wenn viel Arbeit anfällt, und meldet selbst, wenn er sich der Grenze nähert.

**Weg:** Eine Verbindung statt einer je Datenbank-Anfrage, gleiche Änderungen gebündelt schreiben, den quadratischen Vergleich ersetzen, Zeit für die Phasen nach der KI fest reservieren, die Ablaufwelle im März 2027 verteilen, Messwerte an den Wächter geben. Keine Migration, kein neues Paket, keine neuen Kosten.

**Auftrag:** Q1128 (30.12.2026), STATUS P201. **Nicht in diesem Plan:** Teil B „Auslandsprüfung in beide Richtungen“ (feste Beispiele, Probe vor jeder Filteränderung, Zähler) bekommt einen eigenen Plan, sobald der Tageslauf 52745444795 gelesen ist.

## Befund (30.12.2026, nachgemessen)

| Lauf | Ausgang | Belegte Ursache |
|---|---|---|
| 26.12. und 27.12. | rot, 5 h | `titel_ausblenden` las die Bewerbungen **je Treffer** neu. PR #198 (26.12. 01:29) ließ die Treffer von 0 auf 2.849 steigen = rund 205.000 Anfragen. Beleg: Aufrufliste vom 27.12.; `pg_stat_statements` zählt diese Abfrage 102.308-mal (× rund 0,27 s ≈ 7,6 h = beide Hänger). **Behoben seit PR #219** (27.12. 17:38), danach kein Hänger mehr. |
| 28.12. | grün, 287 min | wie 29.12., nur knapp geschafft |
| 29.12. | rot, 302 min | Firmen 200 min + KI-Phase 70 min + Filterwerte über 31 min (abgebrochen) |

Warum Firmen und Filterwerte so lange dauern:

1. **Firmenabruf 61 → 184 min (28.12.):** Die Ort-Korrektur (#223/#226) hat einmalig rund 16.000 Merker „diese Seite schon aussortiert“ bei 46 Karriereseiten gelöscht. 9.687 von 10.894 zusätzlich geladenen Seiten stammen von dort. Nicht #197/#206, wie bisher notiert: Am 27.12. waren beide schon live und der Abruf dauerte 61 min. Die Welle läuft von selbst aus (größte betroffene Seite: noch 728 Seiten = 3 Besuche, geschätzt rund 5 Tage).
2. **Filterwerte 45–61 min:** (a) 10.374 bzw. 13.664 Änderungen, jede einzeln und jede mit neuer Verbindung; die Datenbank selbst braucht je Änderung 3–5 ms. (b) `ghost_gruende` vergleicht jede offene mit jeder geschlossenen Stelle: 41.061 × 25.055, davon 25,5 Mio. Titelvergleiche ≈ 5 min Rechenzeit (auf dem PC nachgemessen; die zuerst genannten 12 min übersahen den Zwischenspeicher von `norm_titel_streng`), wachsend.
3. **Nächste Welle steht fest:** 9.–14.03.2027 laufen rund 80.000 Merker fast gleichzeitig ab (90 Tage, Q850); ein Lauf schafft etwa 7.000–12.000 Seiten.

**Gemeinsames Muster:** Arbeit, die mit dem Bestand wächst, ohne Zeitgrenze in der Schleife und ohne Messwert, der vorher warnt.

## Feste Vorgaben

- Zahlen: `LAUF_BUDGET_MIN` 300, `RESERVE_MIN` 10, `NOTBREMSE_MIN` 302, `FIRMEN_BUDGET_S` 180 min bleiben.
- Öffentliches Protokoll und `bericht.md`: nur Zahlen, nie private Firmennamen.
- Steckbrief `docs/laeufe.yml` und seine Tests zuerst (Q760). Tests nur offline: `python -B pruefe_offline.py` im Worktree.
- Worktree `.pruefung/wt-laufzeit`, Zweig `laufzeit-stabil` ab `origin/main`. Push, PR und Merge nur per Klick.

## Worauf die Prüfung besonders achtet

- Eine Verbindung, die der Server zwischendurch geschlossen hat: Die nächste Anfrage muss trotzdem durchgehen (Aufgabe 1).
- Vier Firmen gleichzeitig über dieselbe Sitzung: keine vertauschten Antworten (Aufgabe 1).
- Eine abgelehnte Zeile in einem Bündel darf die übrigen nicht mitreißen (Aufgabe 2).
- Frist läuft mitten im Schreiben ab: Geschriebenes zählt, Rest kommt morgen, Lauf bleibt grün (Aufgabe 2).
- `laeufe` leer oder ohne die neuen Felder: Wächter meldet nichts Falsches und stürzt nicht ab (Aufgabe 5).

---

### Aufgabe 1: Eine Datenbank-Verbindung wiederverwenden

**Dateien:** `scraper/db.py` (`_req`, `lade_datei`), `tests/test_db.py`; anpassen: 9 Stellen, die heute `requests.request` ersetzen (7 in `tests/test_fehler.py`, `tests/test_lauf_ausgang.py:59`, `tests/test_zeitgrenze.py:70`).

**Liefert:** `db._SITZUNG: requests.Session` und `db.ANFRAGEN: int` (Zähler, je Aufruf von `_req` + 1, `run.lauf` setzt ihn auf 0).

- [ ] Test mit echtem lokalen `http.server` (HTTP/1.1, 127.0.0.1), der angenommene Verbindungen zählt: `test_req_nutzt_eine_verbindung` → nach 5 × `_req("GET", …)` genau 1 Verbindung; `test_req_nach_serverseitig_geschlossener_verbindung` → Server schließt nach der ersten Antwort, zweite Anfrage liefert trotzdem 200; `test_req_parallel_vertauscht_nichts` → 4 Threads × 20 Anfragen, jede Antwort enthält den eigenen Pfad.
- [ ] Rot sehen (erster Test: 5 statt 1).
- [ ] `_req` ruft `_SITZUNG.request` statt `requests.request`; Zeitgrenzen und Fehlerbehandlung unverändert.
- [ ] Die 9 Teststellen auf `db._SITZUNG` umstellen, alle Tests grün, Commit.

### Aufgabe 2: Filterwerte gebündelt und mit Frist schreiben

**Dateien:** `scraper/db.py:schreibe_werte`, `scraper/run.py:_filterwerte`, `tests/test_run.py:552`, `tests/test_lauf_frist.py`.

**Liefert:** `schreibe_werte(tabelle, schluessel, patches, stopp=lambda: False) -> int`.

- [ ] Tests: gleiche Änderung bei 90 Stellen → 3 Anfragen (`CHUNK` 40) statt 90; ein Bündel mit 4xx wird Zeile für Zeile wiederholt, nur die kaputte Zeile fehlt; 5xx bricht weiter ab; `stopp` nach dem ersten Bündel → Rückgabe = geschriebene Zeilen, keine weitere Anfrage, `gestoppt == ["filterwerte"]`.
- [ ] Rot sehen, umsetzen: nach Tabelleninhalt gruppieren (`json.dumps(patch, sort_keys=True)`), Schlüssel über `_in(...)`; Firmennamen mit Komma oder Klammer müssen durch `_in` korrekt maskiert bleiben (Testfall „A, GmbH (Test)“).
- [ ] `_filterwerte` gibt `stopp` an beide Aufrufe weiter. Grün, Commit.

### Aufgabe 3: „Wieder neu“ ohne Milliarden Vergleiche

**Dateien:** `scraper/filterwerte.py` (`ghost_gruende`, `filterwerte`, `aenderungen`), `tests/test_filterwerte.py`.

**Liefert:** `geschlossen_index(geschlossene) -> dict[(unternehmen, norm_titel), list[str]]`; `ghost_gruende` und `filterwerte` bekommen diesen Index statt der Liste.

- [ ] Test `test_aenderungen_normiert_jeden_titel_hoechstens_dreimal`: 300 offene und 300 geschlossene Stellen derselben Firma, `norm_titel_streng` gezählt → höchstens 3 × 600 Aufrufe (heute über 90.000). Die fünf vorhandenen `wieder_neu`-Fälle bleiben inhaltlich gleich.
- [ ] Rot sehen, umsetzen, grün, Commit.

### Aufgabe 4: Feste Zeit für die Phasen nach der KI, Ablauf der Merker verteilen

**Dateien:** `scraper/run.py`, `scraper/db.py` (`lade_verworfene`), `docs/laeufe.yml`, `.github/workflows/taeglich.yml` (Kommentar), `tests/test_lauf_frist.py`, `tests/test_run.py:580,744`, `tests/test_db.py:484–503`, `tests/test_lauf_steckbrief.py`.

**Liefert:** `run.NACH_KI_MIN = 30`; `db.lade_verworfene(firma, heute)`; `db.VERWORFEN_MIN, db.VERWORFEN_MAX = 60, 120`.

- [ ] Steckbrief: `grenzen` um `nach_ki_min: 30` ergänzen, Test vergleicht mit `run.NACH_KI_MIN`.
- [ ] Test `test_ki_laesst_den_folgephasen_zeit`: Uhr bei Minute 261 → KI-Schritte halten an, `_filterwerte` läuft noch. Test `test_zeitanteile_passen`: 180 + 20 (Überhang der letzten Firma) + 60 (KI) ≤ 300 − 10 − 30.
- [ ] Umsetzen: zweite Frist für `_ki`, die `NACH_KI_MIN` früher endet; beide `gestoppt`-Listen landen im Bericht.
- [ ] Test Verteilung: Eine Seite gilt als bekannt, solange ihr Alter in Tagen < 60 + (`schluessel` % 61) ist. 6.000 Merker vom selben Tag → an keinem Tag laufen mehr als 200 ab, im Mittel nach 90 Tagen (Q850 bleibt im Durchschnitt erhalten). `bereinige_verworfene` löscht erst ab 120 Tagen.
- [ ] Rot sehen, umsetzen, grün, Commit.

### Aufgabe 5: Der Lauf warnt, bevor es kracht

**Dateien:** `scraper/run.py`, `scraper/waechter.py`, `docs/laeufe.yml`, `tests/test_run.py`, `tests/test_waechter.py`.

**Liefert:** im Bericht `phasen_min` (`firmen`, `vorbereitung`, `ki`, `filterwerte`, `rest`) und `db_anfragen`; `waechter._laufwerte(get) -> list[Befund]`.

- [ ] Test Bericht: beide Felder vorhanden, `bericht.md` zeigt eine Zeile „Phasen: … min, Datenbank-Anfragen: N“, auch bei Abbruch durch die Notbremse.
- [ ] Test Wächter: liest die neueste Zeile aus `laeufe`; Befund bei `laufzeit_min` ≥ 240, bei `db_anfragen` > 30.000 (der Fehler vom 27.12. lag bei rund 50.000), bei nicht leerem `frist`; kein Befund bei fehlenden Feldern; Lesefehler = Befund, kein Absturz. Alle mit `eilt: False`: nur Wächter-Protokoll, das Claude zu Sitzungsbeginn liest, **kein Telegram**.
- [ ] Grenzen im Steckbrief `waechter.grenzen` ergänzen (Test vergleicht). Rot sehen, umsetzen, grün, Commit.

### Abschluss

- [ ] Ganze Suite, Lint, `/ponytail-review`, danach ein unabhängiger Prüfer (opus, weil der Lauf alle Stellen schreibt) über den ganzen Zweig.
- [ ] 🛑 **Klick:** Push + PR + Merge. Ziel: vor dem Lauf am 31.12. um 12:00.
- [ ] **Fertig erst nach 3 belegten Läufen:** je grün, unter 290 min solange die Welle vom 28.12. läuft (danach unter 240 min), Filterwerte unter 15 min, `db_anfragen` unter 30.000, keine Phase in `frist`. Vorher bleibt P201 offen.

## Erwartung (gerechnet, noch nicht gemessen)

29.12. nachgerechnet: Firmen 200 + KI-Phase rund 65 + Filterwerte rund 5–10 + Rest rund 5 = **etwa 275–280 min statt Abbruch bei 302**. Sobald die Welle vom 28.12. ausgelaufen ist, etwa 150 min. Wie viel eine Anfrage über die bestehende Verbindung wirklich spart, zeigt erst der erste echte Lauf.

**Risiko:** gering bis mittel. Aufgabe 1 betrifft jede Datenbank-Anfrage des Scrapers, auch in allen anderen Läufen, die `scraper/db.py` nutzen (u. a. Einrichtung, Digest, CV-Abgleich, Karriere-Suche). Rückweg: PR zurücknehmen, keine Daten- oder Schemaänderung.
