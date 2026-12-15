# Paket 6, Lauf 3: Einrichtung nach dem Läufe-Regelwerk – Teilplan

Stand 15.12.2026, Claude. Status: **freigegeben (Q826, 14.12.: Frage 1 A, Frage 2 A, Frage 3 A; Q830, 15.12.: Listen-Priorität in Task 5)**; Hochladen und Merge je eigene Klickfrage.

**Zählung:** Spec 6.7 und HANDOFF zählen Backup = Lauf 1 (Paket 3), Täglicher Lauf = Lauf 2 (PR #114), **Einrichtung = Lauf 3**. Der Auftrag nannte „Lauf 2“; gemeint ist der zweite Lauf in Paket 6.

**Quellen:** Spec `docs/superpowers/specs/2026-12-09-laeufe-regelwerk-design.md` 6.1–6.7 (Q751–Q756); Gesamtplan `docs/plans/2026-12-09-gesamtplan-offene-punkte.md` 1–3 (F1, E1, Paket 6); Vorlage `docs/superpowers/plans/2026-12-11-paket6-taeglicher-lauf.md` und ihr Umbau c79af85 (PR #114: `scraper/lauf.py`, `scraper/run.py main()`, `tests/test_lauf_ausgang.py`, `tests/test_lauf_bericht.py`); Entscheidungen Q730, Q753, Q760, Q811, Q812; Code `scraper/einrichtung.py`, `.github/workflows/einrichtung.yml`, `docs/laeufe.yml`, `scraper/quellen/websites.py`, `supabase/migrations/016_zusatzfirmen.sql`; GitHub (nur gelesen, 14.12.): Lauf 49254921729 mit Schrittzeiten und Logzeilen, `gh run list` der letzten 12 Einrichtungsläufe, PRs „Firmeneinrichtung“.

## Ziel

Die Einrichtung (`einrichtung.yml`, `python -m scraper.einrichtung`, danach „Vorschlag aktualisieren“ und „Geprüfte Daten automatisch übernehmen“) endet immer in genau einem Ausgang der Ergebnisregel: grün (vollständig), grün + Notiz (Teilergebnis bei fremdem Ausfall), rot (Handlungsbedarf). Ein Ausfall von Wikidata oder Supabase wird sichtbar, statt still verschluckt zu werden. Eigene Fehler bleiben rot. Eine Nacht, die trotz fälliger Firmen nichts versucht, wird rot. Die Zeitgrenze hat eine einzige Quelle. Jede Phase schreibt ihre Dauer ins Log, ohne private Namen oder Anzahlen.

## Belegter Ist-Zustand (14.12.)

- **Zeit (P88 erfüllt):** Lauf 49254921729 (Sonntag, geplant 21:13 UTC am 13.12., gestartet erst 14.12. 09:30 UTC, also vor dem Wecker) war grün. Der Schritt „Firmen einrichten“ dauerte 09:31–14:16 = **285 min** (Budget `BUDGET_S` 285 min, Schrittgrenze 330, Jobgrenze 350). Die Läufe Montag bis Samstag dauern seit 11.12. nur 2–13 min.
- **Warum kein PR:** Log „Keine neuen Ergebnisse (alle Firmen versucht oder nichts fällig)“ und „Kein offener Vorschlag“. Die öffentliche Liste hat nichts geändert; der letzte Vorschlag (#101) wurde am 10.12. automatisch übernommen. Die Arbeit des Sonntags lag im privaten Teil (DB). Ob dort Firmen aktiv wurden, lässt sich nur aus der Sicherung prüfen (bleibt „nicht geprüft“, HANDOFF: Sicherung 15.12.).
- **Logzeilen des Laufs:** „Einrichtung privat: Websites-Schritt fertig nach 0 min“ und „private Firmen beendet nach 0 min“ um 09:31 stammen vom nächtlichen Teil `nur_neue` (keine neuen privaten Firmen). „Websites-Schritt fertig nach **90 min**“ (11:01) und „private Firmen beendet nach 285 min“ (14:16) stammen vom Sonntagsteil (alle offenen DB-Firmen). Die 90 min zählen ab Programmstart. Wie viel davon Wikidata war und wie viel der öffentliche Teil, ist nicht trennbar, denn die übrigen Ausgaben sind gepuffert: Der Workflow setzt kein `PYTHONUNBUFFERED`, sodass die kpluss-Hinweiszeile erst um 11:01 zusammen mit der nächsten `flush`-Zeile erschien. Zum Vergleich (P94): am 09.12. 149 min Websites-Schritt, danach kam die Viertel-Rotation `_wikidata_dran`.
- **Ergebnisregel fehlt ganz:** Rot nur bei einer unbehandelten Ausnahme. Still grün bleiben: Wikidata-Ausfall (`websites_ergaenzen` druckt im privaten Teil in einen umgeleiteten Puffer, `_bezeichnungen` zählt verworfene Pakete nur in einer `statistik`, die die Einrichtung nicht übergibt), Selbstheilung privat (`_db_selbstheilung`: `except Exception: pass`, schluckt auch eigene Fehler), Selbstheilung öffentlich (nur Hinweiszeile).
- **Datenbank-Ausfall mitten im Lauf** (z. B. `db.firmen_diagnosen()` am Ende, `_diagnose_speichern`, `setze_einrichtung` mit 5xx) bricht den ganzen Lauf mit einem Traceback ab. `karriereseite_nicht_gefunden.md` und der Zahlenbericht für den PR-Kommentar fehlen dann.
- **Datenschutz-Lücke:** Eine Ausnahme aus dem privaten Teil wird von Python mit vollem Ausnahmetext ins öffentliche Log geschrieben. Ein `KeyError('<Firmenname>')` stünde dort lesbar.
- **Fortsetzung privat sonntags:** `firmen_fuer_nachtlauf` liefert die Firmen sortiert nach Namen (`016_zusatzfirmen.sql:165`, `order by c.name`). Am 14.12. endete der Teil am Budget. Firmen weiter hinten im Alphabet kommen bei gleichbleibender Lage also nie dran.
- **Nachstart:** Der Wächter startet über `dispatches` ohne Eingaben (`waechter.py` `nachstart`). Bei der Einrichtung hieße das `zeitplan` = leer, also Handstart, also `EINRICHTUNG_PRIVAT=true`: ein voller privater Lauf an einem Wochentag. Deshalb steht der Steckbrief schon auf `nachstart: melden`.
- **Übernahme:** Wenn Offline-Tests oder `scraper.uebernahme` scheitern oder der Merge nicht klappt, schreibt der Schritt einen PR-Kommentar und endet grün (`exit 0`). Wächter und Claude sehen das nicht.
- Q753: Für die Einrichtung gilt die Handstart-Pause bis zu diesem Umbau. Geplante Läufe laufen weiter.

## Nicht-Ziele

- Inhaltliche Suche (`_suche`, `richte_ein`, Portalerkennung, SUCHVERSION) und mehr Firmen je Nacht. Der kpluss-`AttributeError` ist ein Fehler einer einzelnen Firma und bleibt eigener Punkt im HANDOFF. Firmenfehler gehören laut Spec 6.1 „Ebene“ nicht auf die Laufebene.
- Eigene Zeitgrenze für den Wikidata-Schritt, außer der Nutzer wählt sie (Frage 2).
- Änderungen an `scraper/run.py`, `scraper/waechter.py`, `scraper/doppellauf.py` und am Wecker (`web/vercel.json`). Der Nachstart bleibt `melden`, siehe Verhalten 8.
- Neuer Aufnahme-Workflow: Die vorhandenen Attrappen (`tests/test_websites.py` mit echtem `requests.Response` 429/Timeout, `tests/test_lauf_ausgang.py::_db_fehler` mit echtem `db._req` und PostgREST-Fehlerform) decken die Antwortformen ab.
- Schutz gegen „Netz des Runners ganz weg, alle Firmen werden als ‚Website nicht erreichbar‘ gestempelt“: bisher nie beobachtet (12 von ~350 öffentlichen Firmen haben diesen Grund). Tritt es auf, greift die Lernschleife (Spec 6.6).

## Global Constraints

- Worktree von `origin/main` unter `.pruefung/wt-einrichtung-regelwerk` (Spec 6.7 Nr. 5). Nie per `cd` hinein, nur absolute Pfade und `git -C`. `entwurf-ui` bleibt Doku-Zweig.
- Prüfung nur mit `python -B <wt>/pruefe_offline.py`, nie nacktes pytest. Alle Tests offline mit Attrappen, keine Netzabrufe, nichts vom Nutzer-PC.
- Bausteine wiederverwenden: `lauf.abschliessen`, `lauf.ist_fremd`, `lauf.ist_zugang`, `lauf._anhaengen`, `lauf.TEILERGEBNIS_SCHRITT`, `fehler.kurzfehler`, `lauf_steckbrief`. Keine neue Abhängigkeit, kein neues Modul, keine Migration.
- **Öffentliches Log:** keine Firmen- oder Listennamen, keine Anzahlen aus dem privaten Teil (Regel im Kommentar von `_zeit`). Für Ausnahmen nur `kurzfehler`, also Typ, Status und Code.
- Telegram nur bei 401/403 (E1b), über den vorhandenen Parameter `senden` wie in `run.main`.
- Kleine Tasks, je Task Tests zuerst (RED → GREEN), ein Commit je Task. Commit-Texte enden mit `Co-Authored-By`.

## Verhalten (Spec dieses Pakets)

1. **Eine Zeitzahl:** `BUDGET_MIN = 285` in `scraper/einrichtung.py`. Daraus `BUDGET_S = BUDGET_MIN * 60` (Name bleibt für Aufrufer und Tests). Der Steckbrief nennt `grenzen.budget_min: 285`, ein Test vergleicht beide Zahlen. Der Workflow bleibt bei Schritt 330 und Job 350: 285 + 15 ≤ 350 prüft `test_lauf_steckbrief`; 350 − 330 = 20 min bleiben für Vorschlag und Übernahme.
2. **Logzeilen je Phase** (nur Minuten ab Start, nie Namen oder Anzahlen): `Einrichtung privat: Websites-Schritt fertig nach N min` und `Einrichtung privat: private Firmen beendet nach N min` bleiben wortgleich. Neu dazu kommen `Einrichtung öffentlich: Websites-Schritt fertig nach N min` und `Einrichtung öffentlich: Firmen beendet nach N min`. Der Schritt bekommt `PYTHONUNBUFFERED: "1"`, damit die Zeitstempel stimmen.
3. **Laufstand:** Ein Modul-Dict `LAUFSTAND` wird bei jedem `lauf()` zurückgesetzt (Muster `run.LAUFSTAND`). Es enthält: `oeffentlich` (versuchte öffentliche Firmen), `privat` (versuchte private Firmen, wird nie ausgegeben), `arbeit_oeffentlich` / `arbeit_privat` (gab es fällige Firmen), `fremd` (Texte „Phase: kurzfehler“) und `eigene` (Ausnahmen). Er bleibt auch nach einer Ausnahme lesbar.
4. **Fangstellen** über eine lokale Hilfe `_fange(phase, e)`: Ist `lauf.ist_fremd(e)` wahr, kommt der Fall nach `fremd`, sonst nach `eigene`. Der Lauf geht weiter. Das gilt für: Websites öffentlich und privat (`websites_ergaenzen`; `http.FristAbgelaufen` bleibt nur Zeitbudget und ist nicht fremd), Selbstheilung öffentlich und privat, Diagnosen am Ende (`db.firmen_diagnosen`; danach ohne Diagnosen weiter, `karriereseite_nicht_gefunden.md` wird trotzdem geschrieben). **Wikidata-Pakete verworfen** (`statistik['fehler'] > 0`, gibt es nur beim echten `websites_zu_namen`) zählt als fremd: „Websites öffentlich/privat: Wikidata-Pakete verworfen“, ohne Zahl. Ruling R4: `websites_zu_namen` sammelt Ausnahmen je Paket in `statistik['ausnahmen']` (Änderung in `scraper/quellen/websites.py`); `websites_ergaenzen` gibt die erste **nicht fremde** Ausnahme an `_fange` (eigener Paketfehler → `eigene` → rot), fremde Pakete bleiben die Notiz „Wikidata-Pakete verworfen“. Alle anderen Ausnahmen (Supabase am Start oder mitten im Lauf, CSV) gehen wie heute nach oben und werden in `main()` eingestuft.
5. **Ergebnisregel** (`main()`, Exit-Code über `lauf.abschliessen("einrichtung", …)`):
   - **verfehlt** = (`arbeit_oeffentlich` oder `arbeit_privat` oder Ausnahme aus `lauf()`) und `oeffentlich == 0` und `privat == 0` — rot nur, wenn Arbeit da war (oder der Start ausfiel) und gar nichts versucht wurde; Budget-Ende nach mindestens einem Versuch ist nie rot (Ruling R7, 15.12.). Dann gilt `ergebnis = 0, mindest = 1`. Sonst gilt `ergebnis = oeffentlich, mindest = 0`. Die Zahl in `ERGEBNIS einrichtung <ausgang> <zahl>` zählt also nur öffentliche Firmen.
   - **Rot (Handlungsbedarf):** eigener Fehler (auch einer, der in einer Fangstelle gefangen wurde), 401/403, Mindestergebnis verfehlt. Ein vollständiger Supabase-Ausfall am Start ist rot, nicht teilweise: Es wurde nichts versucht. Das entspricht der Regel des Täglichen Laufs.
   - **Grün + Notiz „teilweise“:** fremder Ausfall (Fangstelle oder fremde Ausnahme aus `lauf()`), wenn trotzdem nicht verfehlt.
   - **Grün:** sonst. Laufzeit ≥ 80 % des Budgets ergibt nur eine Notiz („Zeitbudget zu ≥ 80 % genutzt, Rest nächster Lauf“). Das ist kein Teilergebnis (Q811 analog), denn sonntags ist es der Normalfall.
   - Telegram nur bei 401/403 (`senden` nur dann, wie `run.main`).
6. **Ausnahmen ohne Text:** `main()` fängt die Ausnahme aus `lauf()` und druckt `traceback.print_tb` (Code-Zeilen ohne Werte) und `kurzfehler(e)`, nie `str(e)`. Der Zahlenbericht (`EINRICHTUNG_BERICHT`) wird wie heute nur nach einem erfolgreichen `lauf()` geschrieben; sonst nennt der PR-Kommentar wie bisher „Stand unbekannt“.
7. **Workflow:** Der Schritt „Firmen einrichten“ bekommt `id: einrichtung`, `TELEGRAM_BOT_TOKEN`/`TELEGRAM_CHAT_ID` und `PYTHONUNBUFFERED`. Danach kommt der neue Schritt `Teilergebnis (fremder Ausfall)` mit `if: ${{ !cancelled() && steps.einrichtung.outputs.ausgang == 'teilweise' }}`; der Wächter zählt ihn, 3× in Folge wird ein Befund. „Vorschlag aktualisieren“ lädt mit bis zu 3 Versuchen hoch (10 s Pause) und endet danach rot. „Geprüfte Daten automatisch übernehmen“ verhält sich nach Frage 1.
8. **Nachstart: `melden`** (wie bisher, Grund im Steckbrief): Ein Nachstart ohne `zeitplan` wäre ein voller privater Lauf an einem Wochentag. Die nächste Nacht holt die ausgebliebene nach, denn der Fortsetzungspunkt liegt in Dateien und DB. Q754 sieht diese Ausnahme vor: `melden` heißt laut Steckbrief-Format „geplanter Lauf ≠ Handstart mit Standard-Eingaben“.
9. **Fortsetzung privat sonntags** nach Frage 3.

## Review Focus

- **Datenschutz:** Kein Pfad bringt private Namen oder Anzahlen ins öffentliche Log, in die Job-Zusammenfassung, nach Telegram oder in die `ERGEBNIS`-Zeile. Zu prüfen sind besonders: Traceback aus `_db_firmen` (umgeleitetes stdout), `_fange`-Texte und die Notiz zur Wikidata-Statistik privat.
- **Anti-Ziel „Rot durch Grün ersetzt“:** Jede Fangstelle, die heute `pass`, `print` oder `return 0` macht, muss eigene Fehler nach `eigene` geben, nicht nach `fremd`.
- **Fortschritt bleibt gesichert:** Dateien je Firma, „Vorschlag aktualisieren“ mit `always()`, der Diagnosen-Fang hält `karriereseite_nicht_gefunden.md` am Leben. Die Übernahme darf nie ungeprüften Code mergen; ihre Pfadprüfung (Q543) bleibt unverändert.
- **Verfehlt-Regel:** keine falschen Roten, wenn nichts fällig ist (normale Wochentagsnacht) oder wenn nur das Budget greift.
- Review durch Helfer **opus**, weil Lauf-Logik mit Datenschutz- und Datenverlust-Risiko geprüft wird.

## Tasks

### Task 1: Eine Zeitzahl, Logzeilen je Phase, ungepuffertes Log (P88/P94)

**Dateien:** `scraper/einrichtung.py`, `.github/workflows/einrichtung.yml`, `docs/laeufe.yml` (nur `grenzen: {budget_min: 285}` ergänzen, `umgebaut` bleibt `false`), neu `tests/test_einrichtung_ausgang.py`.

**Tests zuerst (RED):**
- `test_budget_ist_die_eine_zahl_aus_dem_steckbrief`: `einrichtung.BUDGET_MIN == laeufe.yml[einrichtung][grenzen][budget_min]` und `BUDGET_S == BUDGET_MIN * 60`.
- `test_logzeilen_je_phase_ohne_namen` (capsys, `lauf(tmp_path, mit_db=False, finden=lambda n: {})` mit einer Firma „Geheim Beispiel AG“): Die Ausgabe enthält „Einrichtung öffentlich: Websites-Schritt fertig nach 0 min“ und „Einrichtung öffentlich: Firmen beendet nach 0 min“, aber nicht „Geheim“.
- `test_schritt_ungepuffert`: Der Schritt „Firmen einrichten“ hat `env.PYTHONUNBUFFERED == "1"`.

**Schritte (GREEN):** `BUDGET_MIN = 285` mit Kommentar „einzige Zeitzahl; Schritt 330, Job 350“; `BUDGET_S = BUDGET_MIN * 60`. `_zeit(start, was)` druckt `Einrichtung {was} nach N min`; die bestehenden Aufrufe übergeben `privat: …` (Wortlaut bleibt gleich), dazu kommen zwei Aufrufe im öffentlichen Teil. Workflow-Env ergänzen. `tests/test_lauf_steckbrief.py` bleibt grün.

**Commit:** `Einrichtung: eine Zeitzahl, Logzeilen je Phase, ungepuffertes Log (Paket 6, Task 1)`

### Task 2: Laufstand und Fangstellen (fremd ↔ eigener Fehler)

**Dateien:** `scraper/einrichtung.py`, `scraper/quellen/websites.py`, `tests/test_einrichtung_ausgang.py`.

**Tests zuerst (RED)**, mit Attrappen in echter Antwortform:
- `# ausfall("wikidata", "5xx")` `test_wikidata_503_ist_fremd`: `monkeypatch` von `e._websites.websites_zu_namen` auf `functools.partial(echt, holen=<wirft HTTPError mit requests.Response status 503>, schlafen=lambda _: None)`. `websites_ergaenzen` gibt 0 zurück, `LAUFSTAND["fremd"]` enthält „Websites öffentlich: Wikidata-Pakete verworfen“, `eigene` ist leer.
- `# ausfall("wikidata", "zeitueberschreitung")` `test_wikidata_timeout_ist_fremd`: dasselbe mit `requests.ReadTimeout`.
- `test_frist_im_websites_schritt_ist_kein_ausfall`: `finden` wirft `http.FristAbgelaufen` → `fremd` und `eigene` bleiben leer (der bestehende Test Zeile 343 bleibt grün).
- `test_selbstheilung_privat_eigener_fehler_wird_nicht_verschluckt`: `db.lade_firmen_gesundheit` wirft `KeyError("Geheim AG")`. Danach steht genau ein Eintrag in `eigene`, stdout enthält nicht „Geheim“, und der Lauf geht weiter.
- `test_diagnosen_am_ende_fremd_bericht_trotzdem`: `db.firmen_diagnosen` wirft den echten `DatenbankFehler` 503 (Helfer `_db_fehler` aus `tests/test_lauf_ausgang.py`). `karriereseite_nicht_gefunden.md` existiert, `fremd` enthält „Diagnosen: DatenbankFehler: …503…“.
- `test_laufstand_zaehlt_und_wird_zurueckgesetzt`: Zwei `lauf()` hintereinander; `oeffentlich`, `privat` und `arbeit_*` gelten nur für den zweiten Lauf. Ohne fällige Firmen sind `arbeit_* = False`.

**Schritte (GREEN):** `LAUFSTAND` und `_neuer_stand()` wie in `run.py`, Rücksetzen am Anfang von `lauf()`. Dazu eine lokale `_fange(phase, e)` mit drei Zeilen über `lauf.ist_fremd`. Bewusst kein Umzug von `run._fange` nach `lauf.py`, damit der gerade abgenommene Tägliche Lauf unberührt bleibt. `websites_ergaenzen(firmen, finden=None, phase="Websites öffentlich")`: Ohne `finden` übergibt sie `statistik=` an `_websites.websites_zu_namen` und meldet `fehler > 0` als fremd. Ruling R4: `websites_zu_namen` sammelt Ausnahmen je Paket in `statistik['ausnahmen']` (Änderung in `scraper/quellen/websites.py`); `websites_ergaenzen` gibt die erste **nicht fremde** Ausnahme an `_fange` (eigener Paketfehler → `eigene` → rot), fremde Pakete bleiben die Notiz „Wikidata-Pakete verworfen“. Ihr `except` trennt `http.FristAbgelaufen` (nur Hinweis) von `_fange`. `_selbstheilung` und `_db_selbstheilung` (Umleitung bleibt) sowie der Diagnosen-Abruf gehen über `_fange`. Zähler und `arbeit_*` werden an den Schleifen in `lauf()` und `_db_firmen` gesetzt. Bestehende Tests mit `finden=lambda namen: …` bleiben unverändert grün.

**Commit:** `Einrichtung: Laufstand und Fangstellen, Wikidata-Ausfall sichtbar (Paket 6, Task 2)`

### Task 3: Ergebnisregel `main()` und Teilergebnis-Schritt

**Dateien:** `scraper/einrichtung.py`, `.github/workflows/einrichtung.yml`, `tests/test_einrichtung_ausgang.py`, bei Bedarf `tests/test_ranglisten_workflows.py` (der 200-Zeichen-Ausschnitt vor `python -m scraper.einrichtung` muss `timeout-minutes: 330` weiter enthalten).

**Tests zuerst (RED)**, Fixture wie `test_lauf_ausgang._umgebung` (`GITHUB_OUTPUT`, `GITHUB_STEP_SUMMARY` in `tmp_path`); `main(senden=gesendet.append)` mit einem `lauf`, der in `tmp_path` schreibt:
- `test_nichts_faellig_ist_vollstaendig`: Exit 0, `ausgang=vollstaendig`, `ERGEBNIS einrichtung vollstaendig 0`.
- `# ausfall("supabase", "5xx")` `test_db_5xx_mitten_im_lauf_ist_teilweise`: Eine öffentliche Firma ist schon versucht, dann wirft `_diagnose_speichern` den echten `DatenbankFehler` 503. Erwartet: Exit 0, `ausgang=teilweise`, Notiz mit „DatenbankFehler“ ohne Namen.
- `# ausfall("supabase", "verbindung")` `test_db_weg_am_start_ist_rot`: `db.oeffentliche_firmennamen` wirft `DatenbankFehler` mit `ursache="ConnectionError"`, und es gibt fällige Firmen. Erwartet: Exit 1, „Mindestergebnis verfehlt“, Telegram still.
- `# ausfall("supabase", "zugang")` `test_db_401_ist_rot_mit_telegram`: Exit 1, genau eine Nachricht.
- `test_eigener_fehler_privat_ohne_text_im_log`: `_db_firmen` wirft `KeyError("Geheim AG")`. Erwartet: Exit 1, und weder stdout/stderr noch die Notiz enthalten „Geheim“.
- `test_privat_faellig_aber_nichts_versucht_ist_rot`: Budget ist vor der ersten privaten Firma verbraucht, `arbeit_privat=True`. Erwartet: Exit 1. Die Zahl in `ERGEBNIS` ist 0, und es wird keine private Anzahl ausgegeben.
- `test_budget_80_prozent_nur_notiz`: Uhr-Attrappe auf ≥ 228 min. Erwartet: `vollstaendig` und die Notiz „Zeitbudget“.
- `test_teilergebnis_schritt_im_workflow`: Der Schritt mit Namen `lauf.TEILERGEBNIS_SCHRITT` folgt direkt auf „Firmen einrichten“ und hat das `if` mit `steps.einrichtung.outputs.ausgang == 'teilweise'`. „Firmen einrichten“ hat `id: einrichtung` und die Telegram-Variablen.

**Schritte (GREEN):** `main(senden=telegram.sende)` nach dem Muster `run.main`, Rangfolge laut Verhalten 5 und 6. `__main__` wird zu `sys.exit(main())`, der Bericht bleibt wie heute. Workflow gemäß Verhalten 7 (ohne Übernahme).

**Commit:** `Einrichtung: Ergebnisregel (lauf.abschliessen), Teilergebnis-Schritt, Ausnahmen ohne Text (Paket 6, Task 3)`

### Task 4: Speichern und Übernahme

**Dateien:** `.github/workflows/einrichtung.yml`, `tests/test_ranglisten_workflows.py` oder `tests/test_einrichtung_ausgang.py`.

**Tests zuerst (RED):**
- `# ausfall("github", "push")` `test_vorschlag_laedt_mit_drei_versuchen_hoch`: Im Skript von „Vorschlag aktualisieren“ steht `for versuch in 1 2 3`, der Aufruf `hochladen` und nach der Schleife `exit 1`. `if` enthält weiter `always() && steps.zweig.outcome == 'success'`.
- Antwort A auf Frage 1 (Q826): `test_nicht_uebernommen_ist_rot`. In „Geprüfte Daten automatisch übernehmen“ endet jeder Zweig „Nicht automatisch übernommen …“ und „Automatische Übernahme fehlgeschlagen“ nach dem PR-Kommentar mit `exit 1`. „Kein offener Vorschlag.“ bleibt `exit 0`. Den bestehenden Test `automatisch.count('exit 0') >= 3` dazu anpassen.

**Schritte (GREEN):** Beide `hochladen`-Aufrufe (mit und ohne neue Ergebnisse) über eine Schleife mit 3 Versuchen. Kein `pull --rebase`, denn den Zweig schreibt nur dieser Lauf (Concurrency `firmen-dateien`). Übernahme nach Antwort A (rot).

**Commit:** `Einrichtung: Vorschlag mit Wiederholung hochladen, Übernahme nach Ergebnisregel (Paket 6, Task 4)`

### Task 5: Sonntags Firmen deutscher/bayerischer Listen zuerst, darin reihum (Frage 3 A, Q830)

**Dateien:** `scraper/einrichtung.py`, `scraper/db.py` (eine kleine Lesefunktion), `tests/test_einrichtung_ausgang.py`.

**Vorgeschichte (Q830, 15.12.):** Sonntags sollen zuerst die privaten Firmen drankommen, die auf Listen mit Deutschland-/Bayern-Bezug stehen, danach die übrigen. Einen Zeitstempel „zuletzt versucht“ gibt es je Firma nicht (`companies` hat keinen; eine neue Spalte wäre eine Migration und ist ausgeschlossen). Innerhalb jeder Gruppe wird je 4-Wochen-Block einmal gemischt und wöchentlich um ein Viertel rotiert (Ruling R9); Wochenzähler fortlaufend ab 0001-01-01, wechselt montags (Ruling R10).

**Tests zuerst (RED):**
- `test_sonntag_reihenfolge_wechselt_je_woche`: Bei `nur_neue=False` und 8 Firmen ohne Listen-Zuordnung in DB-Reihenfolge (alphabetisch) ist die erste Firma in zwei aufeinanderfolgenden Wochen verschieden. Über 4 Wochen steht jede Firma einmal im ersten Viertel. `nur_neue=True` behält die Reihenfolge und fragt keine Listen ab.
- `test_sonntag_listen_prioritaet_zuerst`: `db.listen_je_firma` (Attrappe) ordnet 2 von 6 Firmen einer Kennung aus `PRIORITAET_LISTEN` zu (z. B. `hand-link-6`), die übrigen `hand-link-17`; in zwei verschiedenen Wochen stehen die beiden zuerst und die übrigen danach, und innerhalb beider Gruppen wechselt die Reihenfolge je Woche.
- `# ausfall("supabase", "5xx")` `test_listen_abfrage_fehler_ist_fremd`: `db.listen_je_firma` wirft den echten `DatenbankFehler` 503 (Helfer `_db_fehler`) → `LAUFSTAND["fremd"]` enthält „Listen: DatenbankFehler: …503…“, der Lauf geht ohne Priorität (nur Rotation) weiter, `eigene` bleibt leer.

**Schritte (GREEN):** `PRIORITAET_LISTEN = frozenset({'hand-link-3', 'hand-link-4', 'hand-link-6', 'hand-link-7', 'hand-link-8', 'hand-link-9', 'hand-link-16', 'hand-link-18', 'top200-arbeitgeber', 'dax', 'mdax', 'sdax', 'tecdax', 'bayern-arbeitgeber'})` in `scraper/einrichtung.py` mit Kommentar „Listen mit Deutschland-/Bayern-Bezug zuerst (Q830); nur Kennungen, nie Namen“. Neue `db.listen_je_firma()` liefert `{unternehmen: set(liste_id)}` aus einem Lesezugriff auf `ranking_firmen` mit eingebetteter `ranking_ausgaben(liste_id)` (Muster `_alle_zeilen('ranking_firmen', {...})` in `db.py` um Zeile 654). In `_db_firmen` bei `nur_neue=False`: Listen über `_fange('Listen', e)` abfragen (bei Fehler leeres Dict), dann Priorität zuerst, je Gruppe einmal je 4-Wochen-Block per sha256(woche // 4, Name) gemischt, darin um (woche % 4)·⌈n/4⌉ Positionen rotiert (Ruling R9). Der Name dient nur der Sortierung und steht nie im Log; die Kennungen stehen im öffentlichen Code, enthalten aber keine Listennamen.

**Commit:** `Einrichtung: private Firmen sonntags nach Listen-Priorität und reihum (Paket 6, Task 5)`

### Task 6: Steckbrief „umgebaut“

**Dateien:** `docs/laeufe.yml`, `tests/test_lauf_steckbrief.py` (nur falls ein Test die Einträge zählt).

**Test (RED → GREEN):** `test_jeder_oeffentliche_workflow_hat_steckbrief_und_umgekehrt` wird zuerst rot: Sobald `umgebaut: true` gesetzt ist, verlangt er alle Felder und Marker. Er wird grün, sobald der Eintrag vollständig ist:

```yaml
einrichtung:
  repo: oeffentlich
  umgebaut: true
  nachstart: melden  # Nachstart ohne Eingabe zeitplan = Handstart = voller privater Lauf; die nächste Nacht holt nach
  dienste:
    supabase: {verbindung: teilweise, 5xx: teilweise, zugang: handlungsbedarf}
    wikidata: {5xx: teilweise, zeitueberschreitung: teilweise}
    github: {push: wiederholen}
  grenzen: {budget_min: 285}
  mindestergebnis: "Waren öffentliche oder private Firmen fällig (oder fiel Supabase vor dem ersten Versuch aus), wurde mindestens eine Firma versucht; nichts fällig = vollständig mit 0; Budget-Ende nach mindestens einem Versuch ist nie rot, nur Notiz „Zeitbudget“. Eigene Fehler, auch in Fangstellen gefangene (z. B. in Wikidata-Paketen), sind rot. ERGEBNIS zählt nur öffentliche Firmen"
  fortsetzung: "öffentlich: data/einrichtung_stand.json je Firma auf Zweig einrichtung-laufend (Schritt Vorschlag aktualisieren, always(), bis zu 3 Upload-Versuche); privat: Ergebnis je Firma sofort in der DB (setze_einrichtung), nachts nur neue (leerer Grund), sonntags alle offenen, Firmen deutscher/bayerischer Listen zuerst (PRIORITAET_LISTEN), darin je 4-Wochen-Block gemischt und wöchentlich um ein Viertel rotiert; Zeitbudget-Rest kommt im nächsten Lauf dran"
  speichern_schritte: ["Vorschlag aktualisieren"]
```

**Commit:** `Einrichtung: Steckbrief umgebaut (Paket 6, Task 6)`

## Prüfung und Veröffentlichung

- Worktree `.pruefung/wt-einrichtung-regelwerk` von `origin/main`. Prüfung mit `python -B <wt>/pruefe_offline.py` (ganze Suite), `test_lauf_steckbrief` grün, `tsc` entfällt (kein Web-Code). Sperrprüfung `scan_pr.py` 0/0 nach dem Stagen.
- Bau mit Helfern je Task (subagent-driven-development, **sonnet**: Umsetzen nach klarem Plan). Gesamt-Review **opus** (Review Focus oben).
- PR per Klickfrage nach F1 (Lauf-Logik: Telegram-Link-Knopf **und** Chat, was zuerst kommt). Der Text der Frage enthält: „Steckbrief geprüft: Dienste supabase/wikidata/github, Ausfälle verbindung/5xx/zugang, 5xx/zeitueberschreitung, push; Grenzen budget_min 285 (Schritt 330, Job 350); `test_lauf_steckbrief` grün“ (Q760).
- **Abnahme ohne Handstart:** nächster geplanter Lauf (Wecker 21:13 UTC, Mo–Sa). Zu prüfen: die Zeile `ERGEBNIS einrichtung …`, die Job-Zusammenfassung, die neuen Logzeilen mit plausiblen Zeitstempeln und der Wächter am Folgetag. Für P94 dazu der **nächste Sonntagslauf (20.12.)**: Dauer des Websites-Schritts privat, jetzt trennbar vom öffentlichen Teil. Einen Handstart gibt es nur per eigener Klickfrage. Mit dem Merge endet für die Einrichtung die Handstart-Pause (Q753).

## Definition von fertig

- Task 1–6 gebaut, jeweils mit Tests. Suite grün, opus-Review ohne Muss-Befund, PR gemergt.
- Erster geplanter Lauf nach dem Merge gelesen (Ausgang, Notiz, Logzeilen) und der Sonntagslauf 20.12. gemessen. Was nicht geprüft wurde, ist benannt.
- STATUS: P88 geschlossen (erfüllt, Lauf 49254921729 285 min < 330), P94 mit dem Messwert vom 20.12. nachgeführt. HANDOFF und `docs/ENTSCHEIDUNGEN.md` (Antworten auf die Fragen unten, Claude-Entscheidungen) sind nachgeführt.

## Claude-Entscheidungen (zur Prüfung, keine Fragen)

- `nachstart: melden` bleibt (Verhalten 8).
- Lokale Hilfe `_fange` statt Umzug nach `lauf.py`, damit der Tägliche Lauf unberührt bleibt.
- `ERGEBNIS` zählt nur öffentliche Firmen. Private Anzahlen erscheinen nie im Log, deshalb das Hilfspaar „verfehlt → 0/1“.
- Kein Schutz gegen „Netz des Runners weg“ (siehe Nicht-Ziele, Lernschleife).
- Telegram nicht als Dienst im Steckbrief: `telegram.sende` wirft nie und wird nur bei 401/403 genutzt.

## Nicht geprüft / beim Bau klären

1. Wie viel der 90 min am 14.12. Wikidata war und wie viel der öffentliche Teil. Das zeigt erst der Sonntag 20.12. mit Task 1.
2. Ob am 14.12. private Firmen aktiv wurden (Sicherung 15.12., nur offline).
3. Ob `scraper.uebernahme` oder die Offline-Tests in der Übernahme je abgelehnt haben (PR-Kommentare #13–#101 lesen, bevor Frage 1 gestellt wird).
4. Ob der 200-Zeichen-Ausschnitt in `test_einrichtung_sichert_fortschritt_vor_dem_jobabbruch` nach dem Einfügen von `id:` und `env` noch passt (Task 3).

## Offene Fragen an den Nutzer

**Beantwortet (Q826, 14.12.): 1 A, 2 A, 3 A.** Jede Frage wird einzeln als Klickfrage gestellt, mit Vorgeschichte („wie entstanden, warum jetzt; Vorsorge, kein Vorfall“).

1. **Vorschlag nicht automatisch übernommen: rot oder grün?** Vorgeschichte: Heute endet der Lauf grün und schreibt nur einen PR-Kommentar, wenn die Offline-Tests die neuen Firmendaten ablehnen, die Übernahmeprüfung etwas Ungewöhnliches findet oder der Merge scheitert. Weder der Wächter noch Claude sehen das. Das Regelwerk nennt so etwas „Handlungsbedarf“.
   - **A „Rot (Empfohlen)“:** Der Lauf wird rot, GitHub schickt dir eine Mail, und Claude sieht es zu Sitzungsbeginn im Wächter. Nachteil: Bis jemand den Vorschlag prüft, kann das jede Nacht wieder rot werden.
   - B „Grün mit Notiz“: Es bleibt wie heute, nur mit Notiz in der Job-Zusammenfassung. Der Wächter zählt es nicht, und ein liegengebliebener Vorschlag fällt weiter niemandem auf.
2. **Wikidata-Schritt mit eigener Zeitgrenze?** Vorgeschichte: Q730 (09.12.) lautete „Erst beobachten“. Messung 14.12.: Der private Websites-Schritt war nach 90 min fertig (09.12.: 149 min). Danach blieben 195 min für private Firmen, und das Budget war am Ende aufgebraucht.
   - **A „Ohne eigene Grenze, genauer messen (Empfohlen)“:** Die Viertel-Rotation wirkt schon, und Task 1 trennt ab 20.12. die Zeiten sauber. Eine harte Grenze würde Firmen ohne Website liegen lassen.
   - B „Eigene Grenze 60 min“: Private Firmen bekommen mindestens 225 min. Die Namen ohne Website warten dafür länger (rund 1 kleine Zusatzzeile Code und 1 Test).
3. **Private Firmen sonntags: reihum statt alphabetisch?** Vorgeschichte: Beim Lesen des Codes für diesen Plan aufgefallen (Vorsorge, kein gemeldeter Fehler). Sonntags werden alle offenen privaten Firmen in Namensreihenfolge erneut versucht, und am 14.12. war das Zeitbudget vorher erschöpft. Firmen weiter hinten im Alphabet kämen so nie wieder dran.
   - **A „Reihum je Woche (Empfohlen)“:** Jede Woche gilt eine andere Reihenfolge, sodass jede Firma regelmäßig früh drankommt (Task 5, eine Zeile Code, keine Migration).
   - B „Alphabetisch lassen“: keine Änderung. Firmen am Ende des Alphabets werden sonntags weiter nicht erneut versucht.
