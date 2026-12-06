# Verbindliche Projektübergabe

**Stand 06.12.2026 ~14:30 Europe/Berlin · Claude · Arbeitsordner `jobradar-entwurf`, Zweig `entwurf-ui` (main 3864e5a + lokal ahead: Doku-Commits + a139f22 Phenom-Korrektur, nicht gepusht).** Vollständige Vorfassung (55.133 Zeichen) wortgleich in `docs/handoff-archiv.md` oben; dort stehen alle Details früherer Blöcke.

**Nur in `jobradar-entwurf` arbeiten.** Der Ordner `../jobradar` ist ein alter Zweig (`sitemap-rss-feed`) mit veralteter STATUS/CLAUDE.md; nicht hineinwechseln, nicht daraus lesen (kostet ~40.000 Token). `git fetch` dort klappt (gemeinsames Repo).

## 1. The Goal

Jobradar: private Jobsuche (offizielle Karriereseiten, Filter, CV-Passung, Bewerbungs-Tracker); Anforderungen in `CLAUDE.md` + `docs/anforderungen.md`. Auftrag 06.12.: „Weiter. Was sind die nächsten Arbeitspakete?“; Nutzer hat **alle relevanten Hand-Listen eingefügt, da kommt erstmal nichts Neues**. Regel „Selbstständig arbeiten“ (CLAUDE.md 7) und `simpelste-loesung-zuerst` gelten.
**Grenzen:** Push/Merge/Veröffentlichung, echte Läufe, Migrationen live, Kosten, Unumkehrbares nur per Klick-OK (Q449: danach merged Claude mit `gh`); nie Live-Abrufe vom Nutzer-PC; Listennamen/-inhalte und private Standortdaten nur im privaten Repo; Fragen einzeln als Klickfrage, gesammelt am Rundenende; keine `.env`-Dateien. **Fertig heißt:** Code + Tests + Doku, Prüfungen belegt, Ungeprüftes benannt.

## 2. Where We Are Right Now

**Stand 06.12. ~14:30 (Claude):** Vercel-Produktion nach #48 „success“ (Commit-Status 3864e5a). **Phenom-Probe 47643861108 ausgewertet:** PwC bekannt 370 / wiedererkannt 365 / Liste 365 von 370; Thales Liste 105 von 106, alle 105 wiedererkannt; beide „unvollstaendig“ (schließt nie), 0 neu → keine Beispieltitel. **EnBW: LookupError, 0 von 140 wiedererkannt** (früherer Lauf 47638087358: DE-Auswahl 116 Treffer → Liste nicht leer; Ursache: Adresskennung ≠ `jobId`, P73 (2) widerlegt für EnBW). **Korrektur lokal a139f22** (nicht gepusht): Kennung aus jobId/jobSeqNo/reqId, Feld aus bekannten Stellen, neue Adressen mit demselben Feld; Schutzmeldung mit Beispielkennungen; Hinweis zählt „wiederholt (Vorseite|gleiche Seite)“ (Diagnose unvollständig); Probe hält bei 0 neu 3 wiedererkannte zurück (Detailseiten-Weg + 3 Titel). Python **1846 passed, 5 skipped** (06.12. ~14:15). Ursache EnBW nur per Test-Attrappe belegt, echtes Feld erst mit neuer Probe (Q593). **Titel-Probe 47643864326:** 200 Titel nur Vonovia, 86,5 % gleich, 12× 20b „nein“ / 120b „unklar“ (Handwerk/Meister/Reinigung), 0× 20b „nein“ / 120b „ja“, 4 Gegenfälle; Header beide Modelle RPD 1000, TPM 8000 → Q594. **Website-Suche (Nutzermeldung 14:20):** vermutlich Eingabe in „Name für diese Suche“ statt „Stichwort (im Titel)“ (Q588–Q591), kein Codefehler gefunden; gespeicherte Suche „learning“ ohne Filter beim Nutzer.

**Verifiziert erledigt 06.12.:** PR #46 live (main 7658ab6: Portal-Probe, Sitemap einmal je Lauf, Protokoll „Erschoepft: TPD/RPD“, Ranglisten-Zuordnungsfix, DLR aktiv). Lokal gemergt, nicht gepusht: KI-Titel 20b-Vergleich + `wartend_region` (bd0113f, `TITEL_MODELL` bleibt 120b), Phenom-Adapter **nur Code** (31987e9), Probe-Modus `adapter:` (ea3fcec). Live-Klicktest 11b/11c/Phase 5 40/40 (Q577). Phenom-„Nicht geprüft“ als **STATUS P73** eingetragen. P35-Grep `origin/entwurf-ui..HEAD`: 0 E-Mails/Schlüssel, 0 Sperrbegriffe.
**PR #47 (Ranglisten-Lauf 47638118347) geprüft, sauber:** 589 → 590 Zeilen; neu nur `VALEO (Zuordnung offen) 2` (inaktiv, ohne URL); 3 Doppelzeilen werden inaktiv (BOEING, LENOVO, BAYER): die EPA-Quelle wandert auf die Zwillingszeilen mit gleichem Portal (BOEING COMPANY (THE), LENOVO GROUP LIMITED, Bayer AG). Sicherung 06.12.: die drei Doppelzeilen sind in der DB schon inaktiv mit 0 Stellen → keine Stelle geht verloren. DLR, Daiichi, Becton Dickinson, Continental, ABB LTD bleiben aktiv; aktiv 237 → 234. 74 Zeilen nur Quellen-Reihenfolge. Codeprüfung steht auf „action_required“ (Bot-PR, P68), CodeQL grün.
**Hand-Listen ✅:** Sicherung 2d519d1 (Q582, 11:17 UTC): `ranking_firmen` hand-link-4-2026 = 10, -18- = 37, -19- = 57, je 1 Ausgabe. Rohkopien (`liste-*.txt`, `sicherung.sql`) im Scratchpad der Vorsitzung gelöscht; Skripte `vergleich.py`/`pruefe_handliste.py` liegen in `C:/Users/markg/AppData/Local/Temp/claude/s/915949748664/scratchpad/hand/`. Teil D privat noch als „gespeichert + geprüft“ abhaken. **PR #47 gemergt** 11:22 UTC (Q581, Codeprüfung per dispatch grün).

**Nicht geprüft (offen):** Digest-Testlauf 11c (Generalschlüssel, Telegram fehlt); Status der 34 übernommenen YC-Firmen; P73 (1)–(9); DB-Rechte `verworfene_stellen` für liste-Firmen; `_uebernehme`-Umbenennung (HP Inc.) umgeht neue Ranglisten-Regel; DLR-Korrektur erzwingt aktiv auch bei kaputtem Portal; echte Groq-Limits 20b/120b; PostgREST-Stufe Pendel-RPCs; Laufzeit Pendellauf; gtfs.de-Elternstationen; P63; „Bayer AG“ aktiv, aber 0 Stellen in der Sicherung (vermutlich noch nicht abgerufen, P72).

## 3. Files Being Worked On

- `scraper/ats/phenom.py` (a139f22: `KENNUNGEN`, `job_url(…, feld)`, `_liste` → Wiederholungen), `scraper/portal_probe.py` (`pruefe_adapter`: 3 zurückhalten, Fehlertext 300), Tests `tests/test_phenom.py`/`test_portal_probe.py`; `scraper/http.py` (gepinnter POST), `.github/workflows/portal-probe.yml`, `titel-probe.yml`; CSV-Umstellung nur auf Zweig `phenom-adapter` (1f669bb).
- `docs/STATUS.md` (P72 Prüfliste, P73 neu), `docs/plans/2026-12-06-abrufmodell-filter-zuerst.md` (Q565), `docs/handoff-archiv.md`.
- Privat `jobradar-privat`: lokal ahead 24/behind 17 → vor Push `git pull --rebase`; `.github/workflows/pendelzeiten.yml` untracked (Bedingung „Code öffentlich + 036 live“ jetzt erfüllt → Commit per Klickfrage); Hand-Listen-Stand nur in `docs-privat/linksammlung-plan.md` Teil D.
- Scratchpad dieser Sitzung: `alt.csv`/`neu.csv`/`vergleich47.py`/`stellen_je_zeile2.py` (PR-#47-Prüfung; Wegwerf).

## 4. What Changed

- **Q583–Q585 Lösung Token/Übergabe (eingebaut 06.12.):** Start liest nur HANDOFF (CLAUDE.md/AGENTS.md geändert); Budgets per `tests/test_doku_budget.py` (HANDOFF ≤ 20.000, STATUS ≤ 80.000, Q584); STATUS wortgleich verschlankt 186.054 → ~78.900 (Archiv `docs/status-archiv.md`, 0 Zeilen verloren, selbst per Skript geprüft); Wegweiser `../CLAUDE.md` im Elternordner (außerhalb Repo; Nutzer muss VS Code nicht umstellen); Fragenkatalog bleibt (Q585), Größe monatlich prüfen (P74); Memory `startbudget-uebergabe`.
- 06.12. ~12:15: HANDOFF auf Q525-Grenze verschlankt (Nutzerfrage: „Macht unser aktuelles Vorgehensmodell … wirklich Sinn? … nur noch 39% Context window übrig“). Ursache des Verbrauchs: Sitzungsstart im Elternordner → Claude las zuerst den alten `jobradar`-Stand; HANDOFF 55k und STATUS 186k Zeichen statt Kurzfassungen.
- Entscheidungen heute: Q565–Q579 (Fragenprotokoll), u. a. Plan Abrufmodell freigegeben, DLR bleibt aktiv, YC ohne 34 übernommene Firmen, Link 2 nicht speichern.

## 5. What Was Tried and Failed (nicht wiederholen)

- Kein `cd` in Worktrees `.pruefung/wt-*` (lädt CLAUDE.md-Kopie, ~30k Token) → `git -C`/absolute Pfade. Nicht in `../jobradar` lesen (siehe oben).
- `py` fehlt → Python312 direkt; Node fehlt lokal (P69) → keine Website-Tests lokal. Umlaute nicht über PowerShell-Here-Strings. Heredoc-Python: Backslash-Escapes mit `chr(92)` bauen.
- Auto-Modus blockiert `gh pr merge` ohne Klick-OK; Lesen aller Stellen mit Generalschlüssel nur zum Erkunden wird blockiert (nicht umgehen); Helfer mit Generalschlüssel gegen Live-DB werden blockiert.
- `pruefe.cjs` nur mit `--browser --python <Python312>` (~15 min, PC wach halten).
- Verworfen: Ort aus Radancy-Adresse raten; „nur Anforderungsprofil an Groq“; harter Regionsfilter (Q575). Weitere: Archiv Abschnitt 5.

## 6. What Comes Next

1. Antworten Q590–Q594 abwarten/eintragen (`docs/fragen-und-antworten.md` oben). Q592+Q593 „Ja“: `git push origin entwurf-ui`, dann `gh workflow run portal-probe.yml -R testgaly99/jobradar --ref entwurf-ui -f firmen="adapter:EnBW,Thales Group,PricewaterhouseCoopers (Deutschland)"`; erwartet: EnBW wiedererkannt ≈ 116 mit „Kennung …“, je Firma 3 Titel, Zeilen „wiederholt (…)“ zeigen Grund für unvollständig → danach P73 (3) entscheiden (Vorseite = instabile Sortierung). Q591 „Ja“: Speichern-Form einklappen/unter Filter (UI, Modern-Web-Guidance + Klicktest). Q594 „zweite Probe“: `titel_probe.auswahl` max. 10 je Firma. Vercel-Deploy-Status steht unter Commit-Status (`commits/<sha>/status`), nicht unter `deployments`.
2. (erledigt: #47 gemergt, Hand-Listen geprüft)
3. Privat (unterbrochen 14:20 durch Nutzermeldung; dort liegt eine unerwartete, nicht eingecheckte `HANDOFF.md` → erst ansehen): Teil D abhaken (Hand-Listen 4/18/19 gespeichert + in Sicherung 2d519d1 geprüft), lokal committen; Push privat erst mit `git pull --rebase` und eigener Klickfrage.
4. Nach Merge, je Klick-OK: Portal-Probe `gh workflow run portal-probe.yml -R testgaly99/jobradar -f firmen="adapter:EnBW,Thales Group,PricewaterhouseCoopers (Deutschland)"` (Anzahl + 3 Titel zeigen); Titel-Probe `titel-probe.yml` (120b vs 20b) → Klickfrage „20b live?“. Erst wenn Phenom gut: CSV 1f669bb als eigener PR.
5. Nachtlauf 07.12. (erstmals mit #46): `gh run list -R testgaly99/jobradar --workflow taeglich.yml` → Bericht, Zeile „Erschoepft: TPD|RPD“, Playwright-Seiten (#44), „verworfen bekannt“; P72 weiterführen.
6. #42 (Actions-Updates): Checks rot vom 05.12., vor dem Test-Fix in main → Dependabot-Rebase anstoßen (Kommentar `@dependabot rebase`, Klick-OK), dann Probeläufe/Merge je Klickfrage (Q563).
7. **Wöchentliche Firmen-Stichprobe KW 50** (ab 07.12.): Übernahmen 79a80af (05.12.) und b3b9248 (06.12.) auf Tochter-/Länderportale prüfen (P40).
8. Task 1 Radancy: Probe Palo Alto/Barclays oder streichen; Hitachi/Stryker = Workday → neuer Planpunkt (Freigabe); DHL nur 6 DE → Korrektur prüfen. Task 5 erst nach zwei Nächten mit Phenom.
9. Pendeln: privaten `pendelzeiten.yml` committen + Haltestellen-Lauf (Klickfrage), dann Nutzer Konto → Pendeln → Start-Haltestelle.
10. Warteschlange: Nr. 13 Google (Codex; Q552 `cryptography` frei, Q553 nur Hauptkalender), Nr. 15 Linksammlung 🛑 Halt B (Nutzer), Nr. 14 Abnahme, 11a Workday/SmartRecruiters neu verifizieren, 6b Klicktest (P28), Kontext-Wächter P66 prüfen.

**Dauerhafte Hinweise (Details Archiv):** Hand-Listen-Ablauf im Archiv („Hand-Listen (falls der Nutzer eine einfügt …)“); Worktrees nie rekursiv löschen, Junction `web/node_modules` nur mit `rmdir`; `.superpowers/` nie committen/löschen; Kleinpunkte: Apple/Alphabet-`git stash`, `dateiUrl` erlaubt jedes `*.supabase.co`, „Teil ergänzen“-Knopf nur Vorschlag, Workday/SmartRecruiters gesperrt, leerer Ordner `../wt-probe`. Nutzer-To-dos: STATUS „Offene To-dos für den Nutzer“ (nur auf Nachfrage wiederholen).
