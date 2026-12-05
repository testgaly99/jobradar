# Verbindliche Projektübergabe

Zuletzt aktualisiert: **2026-12-05 ~09:15 (Europe/Berlin)**, letzter Agent: **Claude** (neue Sitzung nach Abbruch am 5-Stunden-Limit 05.12. 00:54). Zweig Hauptordner: `entwurf-ui` (= origin/entwurf-ui, veröffentlicht). `main` auf GitHub = 79a80af (a460dd4 Merge #35 + 2 Einrichtungs-Commits). Ältere Fassungen wortgleich in `docs/handoff-archiv.md` (nur bei Bedarf lesen). Weiche Obergrenze dieser Datei: 20.000 Zeichen (Regel CLAUDE.md/AGENTS.md, Q525).

## ▶ STAND 05.12. ~09:15 Berlin (Claude) – ZUERST LESEN

**Veröffentlicht (Q539/Q540, STATUS P68):** `entwurf-ui` hochgeladen, PR #35, CI-Fix 1644afc, **Merge a460dd4** (04.12. 23:48 UTC), Vercel live. Danach brach die Sitzung am 5-Stunden-Limit ab; Doku 05.12. ~09:10 aus dem Sitzungsprotokoll nachgetragen (Nutzer fragte danach). Sicherung 05.12. 05:52 UTC grün = frisch vor 031.

1. **Nutzer-To-do jetzt fällig:** Migrationen 031/032/033/036 laut Checkliste Aufgabe 56 / STATUS To-do 65 (Anleitung dort). Danach Claude: Live-Prüfungen (11b/11c, Phase 5 mit Wegwerf-Konto, Pendel Task 6 nach Haltestelle), privaten `pendelzeiten.yml` committen (eigene Klickfrage), Groq-Probe v3 (P67, Klick-OK).
2. **Neu (P68):** Codeprüfung startet bei Bot-PRs keine Jobs (#36 „failure“, #37 „action_required“). Ursache klären; #37 Ranglisten-PR prüfen (Codeprüfung per `workflow_dispatch` auf dem Zweig, Diff `data/`), Merge nur nach Klick-OK.
3. Täglicher Lauf 47481209010 (Start 05.12. 04:56 UTC) lief 08:00 UTC noch → danach P56/P57 prüfen (Befehle Abschnitt 2). Einrichtung 47431805748 ✅ grün (4h45m), PR #36 automatisch übernommen. Ranglisten-Lauf 47443358939 ✅ grün → PR #37.
4. Lokal: `git fetch` in `jobradar-entwurf` scheitert („Permission denied“ auf `jobradar/.git/objects`) → GitHub-Stand per `gh api` lesen; globale Git-Einstellung nicht ändern.

## ▶ ÄLTERER STAND (vor Veröffentlichung) / NACH /clear ZUERST (05.12. ~00:15 Berlin, Claude)

**Erledigt seit dem Clear (Details Agentenprotokoll 04.12. ~23:50, STATUS P62/P65):** Pendel-Tests selbst nachgefahren; Q529 CLAUDE.md aufgeteilt (8ed7527); Fragen Q531–Q534 gestellt und beantwortet (alle „Recommended“); **Q531** Pendel-Zweig lokal in `entwurf-ui` übernommen (Merge **967f600**, Code identisch mit 36a96f9; danach im Hauptordner Python 1701/5, Web 712/712, tsc grün); **Q534** PR #8 geschlossen, Ranglisten-Lauf **47443358939** neu gestartet (stand 00:05 auf „pending“); **Q532** Kontext-Wächter eingerichtet: `~/.claude/hooks/kontext-waechter.py` + Hooks `UserPromptSubmit`/`PostToolUse` in `~/.claude/settings.json` (meldet einmal je Sitzung ab 90 % von 400k; Probe mit künstlichen Protokollen grün; **greift erst nach Neustart/`/hooks`**, Feuerprobe in dieser Sitzung negativ wie erwartet). Alter Neustart-Block wortgleich in `docs/handoff-archiv.md`.

1. ✅ **Q533/Q535 fertig:** Helfer f79a745 (Studium „oder Ausbildung“, Führungs-Standardtext/Graduate, KI_VERSION 3; Befund 3 leer war korrekt, Nr. 13 „Ausbildung UND Studium“ = „ja“ korrekt) – von Claude geprüft (Diff, Python 1704/5); Nutzer Q535 „Sichtbar lassen“ → 0987f5b: solche Fälle „unklar“ statt „nein“. **Offen:** neue echte Groq-Probe erst nach Veröffentlichung (Probe-Workflow braucht Code auf `main`), Klick-OK; `scraper/ki_prompt_qwen.md` hat noch alte Regel (Modell nicht im Einsatz, bewusst nicht geändert).
3. Ranglisten-Lauf 47443358939 prüfen → neuer PR „Offene Ranglisten aktualisieren“ prüfen (Diff `data/companies.csv`, `data/ranglisten/*`), Merge nur nach Klick-OK. **05.12. 00:30 Berlin: „pending“ ohne Jobs, weil gleiche concurrency-Gruppe `firmen-dateien` wie die noch laufende Einrichtung** → startet von selbst danach (Einrichtung Schritt-Timeout 300 Min. → spätestens ~02:50 UTC).
4. Nachtläufe: Einrichtung 47431805748 (Start 04.12. 21:46 UTC, 23:26 UTC noch „in_progress“), Täglicher Lauf 05.12. 04:00 UTC → P56/P57 (Befehle Abschnitt 2).
5. ✅ P65(a) nachgewiesen 05.12. 00:30 (nach /clear Datei in `.pruefung/wt-pendel-anbindung/` gelesen: weder CLAUDE.md noch AGENTS.md von dort geladen). P65(b) offen bis zum nächsten Design/Plan. SQL-Probe 036 war schon fertig (89f2d38, grün; Abschnitt 2 „LÄUFT“ veraltet).
5b. ✅ **ERLEDIGT 04.12. 23:48 UTC (Q539/Q540, Merge a460dd4)** – **Veröffentlichung vorbereiten (Q536 „Ja“):** ✅ P54 bereinigt (Q538; Details STATUS P54; **Commits ab 03.12. ~23:00 haben neue Kennungen, alte über lokalen Zweig `sicherung/vor-p54`, nie pushen**); ✅ To-do 65 + Checkliste Aufgabe 56 (Anleitung 031/032/033/036); ✅ keine persönlichen E-Mails im Bereich; ✅ Klicktest grün (15 Fallgruppen je 1280/390 px, Agentenprotokoll 05.12. ~01:10). Danach Klickfrage „Hochladen + PR entwurf-ui → main“; Merge eigene Klickfrage; vor 031 Sicherung der Nacht prüfen (`gh run list -R testgaly99/jobradar-privat --workflow backup.yml`). Q537: `fewer-permission-prompts` nein.
6. **Empfehlung: jetzt /clear** (Kontext ≈ 85 %). Offene Klickfragen fürs nächste Rundenende: Veröffentlichung von `entwurf-ui` vorbereiten (031/032/033/036 gemeinsam mit Anleitung); Skill `fewer-permission-prompts` (Nutzen klein); privaten Workflow `pendelzeiten.yml` erst nach Veröffentlichung + 036 live.

Uncommittet: privat `jobradar-privat/.github/workflows/pendelzeiten.yml` (untracked, korrigiert, erst committen wenn Code öffentlich + 036 live).

## 1. The Goal

Jobradar: private Jobsuche (offizielle Karriereseiten, Filter, CV-Passung, Bewerbungs-Tracker); Anforderungen in `CLAUDE.md`. **Aktueller Auftrag:** Nutzer 04.12. ~22:50 „Codex wird heute nicht mehr daran arbeiten. Kannst du seine Arbeit einfach fortführen?“ → Claude führt die Pendelzeit-Anbindung (Q523, Plan `docs/superpowers/plans/2026-11-19-pendelzeit.md` Tasks 4–6, Warteschlange Nr. 12a) lokal zu Ende; Nutzer 05.12.: „Arbeite weiter am nächsten Arbeitspaket“, „parallel abarbeiten ohne die Qualität zu beeinträchtigen“.

**Grenzen (gelten weiter):** kein Push/Merge ohne Klick-OK (Q449: danach merged Claude selbst mit `gh`); Migration 036 NICHT live; kein echter Lauf/Abruf vom Nutzer-PC; private Standortdaten und Listennamen/-inhalte nur im privaten Repo `jobradar-privat` (nie in öffentlichem Repo, HANDOFF, STATUS, Commit-Texten); Fragen immer als Klickfrage, einzeln; keine `.env`-Dateien öffnen. **Fertig heißt:** Code + Tests + Doku, Prüfungen belegt, Ungeprüftes offen benannt.

## 2. Where We Are Right Now

**Pendelzeit-Anbindung** (Worktree `.pruefung/wt-pendel-anbindung`, Zweig `pendel-anbindung-codex`, HEAD aad109c):
- ✅ Grundlagen d6554b5/da05375/248fd37, Task 4 ff92698, Task 5 e9b255f, Task 6 577f881, Merge entwurf-ui 7843778, aria-label 828c6a2, Klicktest-Fix aad109c (Pendel-Attrappe `web/scripts/offline/pendeln.cjs` antwortete für alle Modi auf die 033-Tabellen und verdeckte die Phase-5-Attrappe).
- ✅ Browserlauf 3 (05.12.): alle Fälle 1280 und 390 px OK, exit 0 (Log `.pruefung/wt-pendel-anbindung/.pruefung/claude-browser-3.log`). Python/Web/tsc vor dem Fix grün (Zahlen Agentenprotokoll).
- ✅ Abschlussprüfung (Opus, nur lesend, 5ab5f3c..828c6a2): **„Mit Korrekturen“**, 0 Critical. Sicherheit/Datenschutz 036 solide. Important (von Claude im Code bestätigt): **I1** `pendel_stellen` filtert Status nicht → liest alle Stellen; **I2** RAPTOR je Büro statt je Start (Laufzeit); **I3** Haltestellen-Katalog nimmt Elternstationen/unbediente Steige → still alles „unbekannt“. Minor: M4 Remote-Stellen fallen bei „nur bekannte Pendelzeit“ raus (**Nutzerfrage offen**); M5 Datenschutztext ohne Impressum-Abruf; M6 Haltestellensuche ohne Index/Dubletten (STATUS-Notiz); M7 Worktree-HANDOFF ist Codex-Fassung → beim Übernehmen `entwurf-ui`-HANDOFF behalten; M8 `arbeitsorte` nur bei neuen/geänderten Stellen (STATUS-Notiz); M9 Stellenseite zeigt Bürobereich trotz Ladefehler.
- **LÄUFT (Ergebnis NICHT gelesen):** Sonnet-Helfer setzt I1, I2, I3, M5, M9 im Worktree um (getrennte Commits nach aad109c, Python-Suite, `npm test`, tsc, SQL-Probe falls offline möglich). Fertig = neue Commits + Bericht. Fehlt er nach Abbruch: Commits nach aad109c prüfen, Rest mit gleichem Auftrag neu starten (Befundtexte oben).
- Q526 „Remote bleibt sichtbar“ (M4) dem Sonnet-Helfer als Zusatzauftrag geschickt (eigener Commit).
- ✅ Privater Workflow `pendelzeiten.yml` geprüft (Opus, kein Datenleck) und von Claude korrigiert (uncommittet, Details STATUS P64). **Erst committen, wenn Pendel-Code auf öffentlichem `main` und 036 live.**
- ✅ Q527/Q528: Regel „Selbstständig arbeiten“ in CLAUDE.md Abschnitt 7 (nächstes Paket mit freigegebenem Plan lokal bauen; Fragen gesammelt am Rundenende).

**Andere Spuren:**
- **Linksammlung Nr. 15:** Codex Task 2–4 gebaut (3be1eb7, fa1cc16 im Worktree `.pruefung/wt-linksammlung`, Zweig `linksammlung`; privat 8c3827a, nicht gepusht), Claude-Codeprüfung ohne Befund (STATUS P62). 🛑 **Halt B:** Push/Merge im privaten Repo + Migration 035 live nur durch Nutzer, dann Claude-Prüfung. Teil C nicht begonnen (🛑 Halt C nach Task 9). Ledger: `.pruefung/wt-linksammlung/.superpowers/sdd/2026-12-04-linksammlung-pruefung/progress.md`.
- **Phase 5 (Nr. 12):** lokal fertig (5ab5f3c), 🛑 Migration 033 erst nach Veröffentlichung von `entwurf-ui`, dann Live-Prüfung mit Wegwerf-Konto. **11b/11c:** fertig, 🛑 Migration 031 erst nach Veröffentlichung, 032 jederzeit (Nutzer), danach Live-Prüfung.
- **Nachtläufe:** Einrichtung 47431805748 (Start 04.12. 21:46 UTC) lief um 00:30 noch → prüfen (P57: kein 409 mehr nach PR #31, Hand-Listen-Firmen eingerichtet?). Täglicher Lauf 05.12. 04:00 UTC (P56: grün, Laufzeit, kein Hinweis „Migration 034 offen“ / „Verworfene Sitemap-Seiten: Prüfung/Bereinigung fehlgeschlagen“, „Zeitbudget: N verschoben“ < 197, KI-Schritt lief?). Befehle: `gh run list -R testgaly99/jobradar --limit 8`, `git show origin/main:data/bericht.md`, Log nach „verworfen“ durchsuchen. Budget erst zurück auf 75 Min. nach Lauf mit „verschoben: 0“ UND nicht vor ≈ 04.01.2027 (Tag 31 nach 034, P60/M2).
- **Doku 05.12.:** Recherche Task 0 in `docs/phasen-vorarbeit.md` (70be1e5), Ungeprüftes STATUS P63 (u. a. Wikidata Query Service v1 nur bis Juni 2027). Q524/Q525: HANDOFF verschlankt, Archiv + Grenzregel.

**Korrekturen aad109c..e736b03** (fbf49c1, 2763173, 6269a8a, 0023a1e, e736b03; Helfer meldete Python 1701/5 übersprungen, Web 712/712, tsc grün – **von Claude selbst noch nicht nachgefahren**): ✅ Nachprüfung (Sonnet) „Ready: Ja“, alle 6 Punkte behoben. Minor (nur STATUS-Notiz): `passtPendelFilter` (`web/lib/pendeln.ts:23`) nur von Tests benutzt (SQL ist maßgeblich); `companies.aktiv` wird erst nach `pendel_stellen` gefiltert; Test `test_mehrere_ziele_gleich_einzelrechnung` teils tautologisch.

**Browserlauf 4 rot (erwartet):** `web/scripts/offline/pendeln.py:12` erwartete 8 Treffer, jetzt 9 – Remote-Stelle 64 bleibt nach Q526 sichtbar. Claude hat die Erwartung auf 9 gesetzt + Prüfung „Pendelstelle 64 sichtbar“ ergänzt (jetzt committet). Browserlauf 5 grün, committet 36a96f9. Nutzerfrage 05.12. „Was muss ich bei Supabase einspielen?“ beantwortet: aktuell nichts; 031/032/033 gemeinsam nach Veröffentlichung mit einer Anleitung.

✅ SQL-Probe 036 fertig und grün (89f2d38, 4 Gegenproben rot; STATUS P62).

**Gesammelte Fragen fürs Rundenende (Q528, jede einzeln als Klickfrage):** (1) ✅ beantwortet Q529, (2) ✅ beantwortet+eingerichtet Q530. (3) ✅ Q532 eingerichtet – **Kontext-Wächter (Nutzerwunsch: bei 10 % Rest Übergabe vorbereiten):** Modell sieht Füllstand nicht, statusLine im VS-Code-Panel unsichtbar – ABER von Claude 05.12. ~02:00 nachgewiesen: Hooks bekommen `transcript_path`; letzter Assistant-Eintrag hat `message.usage` (`input_tokens` + `cache_read_input_tokens` + `cache_creation_input_tokens` = Kontext, gemessen 343.478 ≈ 86 % von 400k). Vorschlag: eigenes kleines Python-Hook-Skript (UserPromptSubmit/PostToolUse), das ab 90 % einmal „HANDOFF jetzt abschließen, /clear empfehlen“ einspeist (Flag-Datei gegen Wiederholung), kein Fremdcode; Ausnahme von „Übergabe ohne Hooks“ → Nutzerfreigabe, Einrichtung mit Skill `update-config`. Fenstergröße 400k vom Nutzer genannt, Auto-Compact-Schwelle nicht geprüft. (4) Skill `fewer-permission-prompts` (Nutzen klein im Auto-Modus)? (5) ✅ Q531 übernommen, (6) Veröffentlichung vorbereiten/Klick-OK. Recherche-Quellen: code.claude.com docs `memory.md`, `hooks.md`, `statusline.md`, `model-config.md`, `prompt-caching.md`; GitHub-Werkzeuge alle ~0 Sterne → nur Ideen, nichts installieren.

**Offen beim Nutzer (erinnern, nicht drängen):**
- ✅ M4 beantwortet (Q526 Remote bleibt sichtbar, umgesetzt e736b03).
- ✅ Pendel-Zweig übernommen (Q531, 967f600). Privaten Workflow committen: erst nach Veröffentlichung + 036 live (eigene Klickfrage dann).
- ✅ Groq-Probe entschieden: Q533 „Anleitung nachbessern“ (Helfer läuft, siehe oben). Ursprüngliche Befunde:  Studium falsch „ja“ bei Nr. 1 Assistenz/Kaufm. Ausbildung, Nr. 13 Lehrer Pflege/Ausbildung, Nr. 8 „Ausbildung oder B.Sc.“; Führung falsch „ja“ bei Nr. 5 Graduate Programme; Bürotage/Remote-Gebiet/Workation in allen 20 leer; Rest plausibel) → „passt“ oder Fehler.
- ✅ PR #8 geschlossen, Ranglisten-Lauf 47443358939 neu gestartet (Q534); neuen PR prüfen. Hintergrund: PR #8 (Monatslauf Ranglisten 01.12., ungeprüft; `data/quellen_stand.json` steht auf 24.11.; Börsenwert-Plätze aus PR #30 wirken erst nach neuem Ranglisten-Lauf) → #8 prüfen/übernehmen oder schließen und `ranglisten.yml` neu starten.
- P41 Stichprobe Website-Suche „Zusteller“; Telegram (To-do 42, Secrets fehlen in beiden Repos); Migrationen 031/032/033 nach Veröffentlichung; P59 Industrie-Link (Q498 „Später“); gemeinsame Durchsicht Modern Web Guidance/Skill-Erkennung (Termin 01.12. verstrichen).
- Leerer Ordner `../wt-probe` (Löschen von Werkzeug-Sicherung blockiert; Nutzer kann ihn löschen).


**Nicht geprüft:** PostgREST-Stufe der neuen Pendel-RPCs (Einbettung companies über `pendel_stellen`); Laufzeit des Pendellaufs auf GitHub; SQL-Probe 036 nicht selbst wiederholt (Codex-Nachweis); ob der gtfs.de-Feed Elternstationen enthält; Punkte P63.

## 3. Files Being Worked On

| Pfad | Zweck / Stand |
|---|---|
| `.pruefung/wt-pendel-anbindung/` (Worktree) | Integration Pendelzeit; Git dort nur `git -C <pfad> -c safe.directory=* …` (Ordner gehört CodexSandboxOffline; globale Git-Einstellung NICHT ändern) |
| `supabase/migrations/036_pendelzeit.sql` | Tabellen, RLS, RPCs `pendel_start_setzen`, `pendel_standort_setzen`, `speichere_pendelzeiten`, `pendel_passt`, `pendel_stellen`, `ranking_pendel_stellen`; I1 in Arbeit |
| `scraper/pendeln.py`, `scraper/raptor.py`, `scraper/standorte.py`, `scraper/db.py`, `scraper/run.py` | Nachtlauf (Spaltenprobe `arbeitsorte` einmal je Lauf `db._arbeitsorte`, Reset in run.py); I2/I3 in Arbeit |
| `web/lib/stellen.ts`, `web/lib/pendeln.ts`, `web/lib/pendel-daten.ts`, `web/app/konto/…`, `web/app/stellen/[id]/page.tsx`, `web/app/datenschutz/page.tsx`, `web/app/quellen/page.tsx` | Website: Start-Haltestelle, Anzeige, Filter, Rückfall ohne 036 (`ladePendelStand`, `ladeAbfrageOpt` unterscheidet „033 fehlt“) |
| `web/scripts/offline/pendeln.cjs`, `antworten.cjs`, `nutzerfilter.py`, `browser.py` | Offline-Klicktest (Attrappen; Pendel-Attrappe nur `pendel-*`-Modi) |
| `jobradar-privat/.github/workflows/pendelzeiten.yml` | privater täglicher Pendel-Lauf, **untracked**, in Prüfung |
| `docs/handoff-archiv.md`, `CLAUDE.md`, `AGENTS.md` | Archiv + Grenzregel (Q525) |

## 4. What Changed (Entscheidungen)

- Aufgeklappte Firmen nutzen Claudes `ladeAbfrageOpt` statt Codex' Inline-Version (jeder Fehler = aus). Auswahllisten mit `aria-label` (Hausmuster `briefkopf.tsx`).
- Pendel-Attrappe auf `pendel-*`-Modi beschränkt (Ursache bestätigt durch Code: `antworten.cjs` fragt `pendeln.bearbeiten` zuerst).
- Q511: Transitous verworfen, eigene DELFI+RAPTOR-Rechnung. Nominatim im regelmäßigen Lauf höchstens 4/min (Nutzungsregeln; Plan-Angabe 1/s überholt).
- Q524/Q525 (05.12.): HANDOFF auf aktuellen Stand verschlankt, alte Fassung wortgleich archiviert; weiche Grenze 20.000 Zeichen, Vollständigkeit geht vor.

## 5. What Was Tried and Failed (nicht wiederholen)

- Codex-Browserlauf: `get_by_label("Start-Haltestelle", exact=True)` fand Select nicht (Optionstexte zählen zum Label) → aria-label. Phase-5-Fall „ohne 033“ rot durch Pendel-Attrappe → behoben.
- `pruefe.cjs` ohne `--browser` baut nur, Klicktests laufen nicht → immer `--browser --python C:/Users/markg/AppData/Local/Programs/Python/Python312/python.exe` (~15 min, PC wach halten; Standby bricht mit `ERR_NETWORK_IO_SUSPENDED` ab).
- `py` fehlt → Python312 direkt. Umlaute nicht über PowerShell-Here-Strings erzeugen. Hauptordner zeigt ~30 Testdateien als „geändert“: nur Zeilenenden, `git diff` leer.
- **Nicht per `cd` in Worktrees wechseln** (lädt deren CLAUDE.md-Kopie zusätzlich, ~30.000 Token) → absolute Pfade / `git -C`.
- Auto-Modus blockiert `gh pr merge` ohne Klick-OK → je PR Klickfrage.
- Weitere frühere Fehlversuche (Graphify, Modern Web Guidance, Erweiterung 11a): `docs/handoff-archiv.md` Abschnitt 5.

## 6. What Comes Next

1. **Sonnet-Helfer-Bericht lesen**, Commits und Testzahlen selbst nachprüfen (Python-Suite, `npm test`, tsc; Browserlauf erneut, da Website-Dateien geändert). Danach EINE Nachprüfung der Korrekturen (Paket ab aad109c), Befunde M6/M8 als STATUS-Notizen.
2. (erledigt: Workflow-Prüfung + Korrektur, M4-Frage beantwortet)
3. Danach laut Regel „Selbstständig arbeiten“ nächstes Paket der Warteschlange mit freigegebenem Plan lokal (Warteschlange prüfen; Linksammlung Teil C erst nach Halt B).
4. Doku: Agentenprotokoll (Testzahlen), STATUS P62 nachführen, Warteschlange Nr. 12a → „🛑 wartet auf Nutzer (036 + Haltestelle)“, ENTSCHEIDUNGEN, Graphify aktualisieren (`docs/graphify.md`).
5. Klickfragen: Pendel-Zweig in `entwurf-ui` übernehmen (Konflikt HANDOFF.md: `entwurf-ui`-Fassung behalten, M7)? Privaten Workflow committen (vor Push dort `git pull --rebase`, siehe unten)?
6. 🛑 Halt Task 6: 036 live + Haltestelle eintragen nur durch Nutzer, danach Claude-Live-Prüfung (Lauf, Büro-Trefferquote, 5 Zeiten gegen MVV-Auskunft ± 10 Min.).
7. Ab 05.12. ~07:00 Vorrang: Nachtläufe prüfen (Abschnitt 2), STATUS P56/P57 nachführen, Ergebnis erklären.

**Dauerhafte Arbeitsregeln/Hinweise (aus älteren Fassungen):**
- **Privates Repo:** viele lokale, nie hochgeladene Doku-Commits (Stand 04.12.: lokal main ≠ GitHub a3a20f9) → vor jedem Push dort `git pull --rebase`. Linksammlung privat 8c3827a ebenfalls lokal.
- **Vor jedem Push von `entwurf-ui`:** P35/P54 beachten (Verlauf/Push-Hook; Personen- und Listennamen-Grep), Klicktest grün.
- **Hand-Listen (falls der Nutzer eine einfügt, Vorrang):** vorher private Sicherung prüfen (ist sie älter als die zuletzt gespeicherten Listen: `gh workflow run backup.yml -R testgaly99/jobradar-privat`, abwarten). Ablauf: (1) Rohtext ins Scratchpad, per Skript zerlegen, höchstens Top 200, nur Name + Rang (alphabetisch ohne Ränge: nur Namen); (2) Firmenbestand aus `git show origin/main:backup/jobradar.sql` (privat, `COPY public.companies`, erste Spalte) plus zuletzt gespeicherte Listen; (3) Namen auf exakte Bestandsnamen setzen, Teile derselben Firma mit gleichem Portal weglassen (Q43); (4) lokal `leseListe` (Groq gesperrt) UND `baueAusgabe` gegen Bestand; (5) Text im Chat übergeben, Rohkopie sofort, Kopie nach Speichern löschen. Stand je Liste nur privat in `docs-privat/linksammlung-plan.md` Teil D; neue Listennamen in `docs-privat/sperrbegriffe.txt`. Keine Listennamen in Befehlstexten (Hook blockiert).
- **Worktrees/Ordner:** `.pruefung/wt-*` nie pauschal rekursiv löschen; Junction `web/node_modules` nur mit `rmdir` lösen. `.superpowers/` nie committen/löschen. Wegwerf-PostgreSQL für SQL-Proben wie `tests/sql/README.md`/Agentenprotokoll 03.12.
- **Prüfbefehle:** in `web/` `node --require ./scripts/offline/netz-sperre.cjs --test tests/*.test.ts`, `node node_modules/typescript/bin/tsc --noEmit`, Browser wie Abschnitt 5; Erweiterung aus Stamm `node --require ./web/scripts/offline/netz-sperre.cjs --test browser-erweiterung/chrome/helfer.test.mjs browser-erweiterung/chrome/vertrag.test.mjs`.
- **Kleinere offene Punkte (Details Archiv/STATUS):** Apple/Alphabet-CSV-Korrekturen in `git stash` „CSV Apple/Alphabet vor Merge main (Q461)“ + `.pruefung/csv-apple-alphabet-2026-12-03.diff`; `dateiUrl` erlaubt jedes `*.supabase.co`; Admin → Ranglisten „Teil ergänzen“-Knopf (nur Vorschlag, nicht ungefragt bauen); Workday (Q420) und SmartRecruiters (`docs/bewerben-formularpruefung-2026-11-30.md`) bleiben gesperrt; 11a offen: PostgREST/echte Supabase-Anmeldung, echte Arbeitgeberformulare nur bis zum Ausfüllen; Nr. 14 echter Probe-Import erst nach Veröffentlichung; Version-1-Schätzung 14.–21.12. (Q472).
