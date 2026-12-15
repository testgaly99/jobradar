# Gesamt-Review Codebase und Website (14.12.2026, Claude, Senior-Review)

Auftrag (Nutzer 14.12.): ausführliches Review der gesamten Codebase und Website, alle Pläne kritisch hinterfragen, Findings mit Umsetzungs- und Optimierungsplänen. Grundlage: `origin/main` (Produktion, 41077d7) über den Worktree `wt-waechter-ueberholt`, dazu `entwurf-ui` (84 vor / 29 hinter main) mit den uncommitteten Codex-Änderungen vom 12.12.

**Geprüft und belegt:** Login-Schicht (`proxy.ts`, Supabase-Clients), alle 9 API-Routen, 20 Server-Action-Dateien (Stichproben Admin/Konto/Stellen), RLS-Policies aller 51 Tabellen (alle mit RLS, alle FK auf `auth.users` mit `on delete cascade`), Migrationen 001/007/037/039, `stellen.ts`/`filter.ts` (Escaping), Konto-Löschung, Google-OAuth (HMAC-State + PKCE) und Token-Verschlüsselung (RSA-OAEP 3072 + AES-GCM), `run.py`, `db.py` (Schreibpfade), `http.py`, `ki.py`, `digest.py`, `telegram.py`, `waechter.py`, `doppellauf.py`, `lauf.py`, `lebenszeichen.py`, alle 18 Workflows (Permissions, Pins), `pruefe_offline.py`, Dependabot, Secret-Scan über alle getrackten Dateien (0 Treffer), `innerHTML`/`dangerouslySetInnerHTML` (0 Treffer), Erweiterungs-Manifest, Gesamtplan 09.12., Paket-6-Plan, Taktgeber-Entwurf. Tests ausgeführt: Python offline 2.147 grün (mit `PYTHONTZPATH`), Web 782 grün.

**Angenommene Last:** 1 Admin + wenige Freunde auf der Website; ein Scraper-Prozess pro Nacht gegen ~335 aktive von 1.686 Firmen; Ziel laut CLAUDE.md ~1.000 Firmen.

## Gesamturteil

Sicherheit und Datenschutz sind überdurchschnittlich gut gelöst (Zeilenrechte vollständig, API-Routen prüfen Sitzung und Origin selbst, Geheimnisse sauber, Abhängigkeiten gepinnt, Workflows minimal berechtigt). Die Schwächen liegen im **Betrieb** (verspätete Läufe, Fairness der Firmenreihenfolge, Durchsatz) und im **Prozessgewicht** (Doku, Zweige, Selbstüberwachung).

## Findings

### Muss behoben werden

1. **Alle Zeitpläne laufen 12–17 Stunden zu spät** (`.github/workflows/taeglich.yml:8`, Wächter `:6`, Einrichtung `:10`)
   - Was: GitHub startet die `schedule`-Läufe. Täglicher Lauf soll 04:23 UTC, Wächter 10:17 UTC.
   - Problem: `gh run list` 11.–14.12.: Täglicher Lauf startete 21:05, 19:51, 19:16 UTC; Wächter 03:19, 01:59, 01:52 UTC; Einrichtung 11:02, 09:06, 09:30 UTC. Taktgeber Weg A (Minuten verschieben, Doppellauf-Sperre) hat messbar nichts bewirkt. Folgen: Stellen erscheinen abends statt morgens, Läufe laufen über UTC-Mitternacht (→ Finding 4), Wächter prüft die falschen Fenster.
   - Fix: Externer Wecker, der `workflow_dispatch` auslöst (laut Entwurf startet das sofort). Ein einziger Wecker reicht: der Tägliche Lauf stößt danach per `workflow_dispatch` die übrigen Läufe an (Kette). Kandidaten: Vercel Cron (Muster `web/lib/github-anstoss.ts` existiert; Hobby-Grenzen vorher in der offiziellen Doku prüfen) oder Supabase `pg_cron` + `pg_net` mit Token im Vault. Entscheidung Nutzer (Klickfrage).
   - Wenn nicht: Jede Nacht ein halber Tag Verzug, Digest-Ausfälle, der Wächter meldet Verspätungen statt echter Probleme.

2. **Datenbank-Firmen werden fast nie abgerufen** (`scraper/run.py:384–400`)
   - Was: Startfirma rotiert täglich (`random.Random(heute)`), aber nur über die CSV-Firmen (`reihe = aktive[k:] + aktive[:k]`). Die DB-Firmen (`auswahl`) hängen fest dahinter und teilen dasselbe 180-Minuten-Budget.
   - Problem: Lauf 11.12.: 235 CSV aktiv, 208 abgerufen, 121 vertagt. Damit bleiben ~94 DB-Firmen jeden Tag übrig. Eine Firma, die in der DB steht, wird praktisch nie gelesen. Der Paket-6-Plan nimmt im Steckbrief „fortsetzung: nicht nötig“ an; das stimmt nicht.
   - Fix: Eine Liste über alle aktiven Firmen (CSV + DB), sortiert nach „zuletzt erfolgreich abgerufen“ (älteste zuerst; das Datum liefert `firmen_gesundheit`/`laeufe` bereits), erst dann `_parallel`. Rotation per Zufall entfällt. ~15 Zeilen.
   - Wenn nicht: Das Projektziel „jede gelistete Firma wird ausgelesen“ ist für die DB-Firmen unerreichbar.

3. **KI-„nein“-Stellen werden jeden Tag kurz sichtbar** (`scraper/db.py:819` in `schreibe`)
   - Was: Der tägliche Upsert schreibt jede gefundene Stelle mit `"sichtbar": True` (Greenhouse, Ashby usw. liefern immer volle Zeilen, `bekannte` wird ignoriert).
   - Problem: Stellen, die die KI auf „Studium: nein“ gesetzt hat (`sichtbar=false`), stehen ab dem Firmenabruf wieder in der Liste, bis `_ki` Stunden später `nein_ausblenden` ausführt. Bei Läufen ab 19 UTC fällt dieses Fenster genau in den Abend, wenn der Nutzer die Seite nutzt. Gleiches gilt für `titel_ausblenden`.
   - Fix: `_bestand` liest zusätzlich `sichtbar`; in `schreibe`: `"sichtbar": alt[id_]["sichtbar"] if id_ in alt and alt[id_]["status"] == "offen" else True`. Zwei Zeilen, ein Test in `tests/test_db.py`.
   - Wenn nicht: Täglich tauchen aussortierte Stellen wieder auf; der Digest zählt sie als „neu“.

4. **Digest geht verloren, wenn der Lauf über Mitternacht UTC läuft** (`scraper/digest.py:117`)
   - Was: `main` nimmt `heute = date.today()` zum Digest-Zeitpunkt und verlangt `laeufe[0]['stand'] == heute`.
   - Problem: Der Lauf vom 11.12. (Start 21:05 UTC, 4 h) endete am 12.12.; `stand` = 11.12., Digest: „Kein heutiger Lauf; nichts gesendet“ (P102). Mit Finding 1 passiert das regelmäßig.
   - Fix: Den Lauf nicht über das Datum, sondern über `workflow_lauf` (GitHub-Run-ID, schon gespeichert) auswählen; `heute = laeufe[0]['stand']`. Drei Zeilen.
   - Wenn nicht: Nutzer bekommt an langen Lauftagen keine Nachricht.

5. **Die Testsuite kann den produktiven Lauf stoppen** (`.github/workflows/taeglich.yml:56`)
   - Was: Der Job führt vor dem Scraper `python -m pytest -q` aus (volle Suite inkl. eines Live-Tests gegen qlever.dev und `test_doku_budget.py`).
   - Problem: Ein roter Test, der nichts mit dem Abruf zu tun hat (HANDOFF über 25.000 Zeichen – heute 24.472; qlever.dev kurz nicht erreichbar), verhindert den ganzen Abruf des Tages. Dazu kostet das jede Nacht 1–2 Minuten plus Installation von Chromium.
   - Fix: Testschritt aus `taeglich.yml` entfernen; `codepruefung.yml` prüft ohnehin jeden Push. Mindestens: `python -B pruefe_offline.py` (so plant es Paket 6 Task 2), besser gar nicht.
   - Wenn nicht: Produktionsausfall durch Doku-Länge.

### Sollte behoben werden

6. **KI-Fehler werden nie wiederholt** (`scraper/ki.py:437`, `warteschlange` Zeile 406)
   - Was: Bei `Ungueltig` speichert `auswerten` `ki_modell="fehler"` mit dem aktuellen `text_hash`. `warteschlange` behandelt gleichen Hash als fertig.
   - Problem: Eine Stelle, bei der Groq einmal kaputtes JSON lieferte, bleibt ohne KI-Felder, bis sich ihr Text ändert; sie fehlt in allen Phase-5-Filtern. Kommentar in Zeile 406 bestätigt das Verhalten.
   - Fix: In `warteschlange` Zeilen mit `ki_modell == "fehler"` als Gruppe 2 aufnehmen, begrenzt (z. B. 20 pro Lauf, nur mit `ki_ausgewertet_am` älter als 7 Tage; Spalte prüfen). Ein Test.
   - Wenn nicht: Langsam wachsender Bestand unbewerteter Stellen.

7. **Durchsatz reicht nicht für das Projektziel** (`scraper/run.py:40–42`, `taeglich.yml:46`)
   - Was: Ein Job, `PARALLEL = 4`, 1 Anfrage/s je Domain, 180 Minuten Firmenbudget, 330 Minuten Job-Grenze.
   - Problem: ~210 Firmen pro Nacht bei 335 aktiven; Ziel sind 1.000–1.700. Gesamtplan Paket 11 („Firmenauswahl erweitern“) hat dafür keine Lösung; mehr Firmen bedeuten heute nur mehr Vertagung.
   - Fix (Design nötig, Freigabe): Firmen nach `registrierbare_domain` auf N GitHub-Jobs verteilen (`strategy.matrix`, öffentliches Repo = unbegrenzte Minuten), jeder Job eigenes Budget, KI/Filterwerte/Bericht in einem Folgejob (`needs`). Die Domainpause bleibt korrekt, weil keine Domain in zwei Jobs liegt. Alternative ohne Umbau: Finding 2 plus akzeptierter 2–3-Tage-Zyklus je Firma.
   - Wenn nicht: Das Ausbauziel bleibt Papier.

8. **Selbstüberwachung ist größer als das Problem** (`scraper/waechter.py` 300 Z., `doppellauf.py`, `lebenszeichen.py`, `lauf.py`, `lauf_steckbrief.py`, `backup_pruefen.py`, `restore_pruefen.py`, `freigabe.py`: zusammen 1.130 Zeilen + 1.311 Testzeilen)
   - Was: Regelwerk, Wächter, Taktgeber, Doppellauf-Sperre und Lebenszeichen prüfen GitHub-Zeitpläne und melden per Telegram.
   - Problem: Der Wächter hat bisher vor allem sich selbst beschäftigt (PR #107 behob einen Fehlalarm des Wächters; die Verspätungs-Befunde sind Folge von Finding 1). Jede Regeländerung kostet Plan, Steckbrief, Tests, Review.
   - Fix: Nach Finding 1 `doppellauf.py`, `lebenszeichen.py` und `_ausgeblieben` streichen (sie behandeln nur Verspätung). Behalten: rot/abgebrochen-Erkennung, Backup-Alarm, 401/403-Alarm. Steckbriefe (`docs/laeufe.yml`) nur noch für Läufe mit echten Ausfallregeln.
   - Wenn nicht: Wartungslast ohne Nutzen; jeder weitere Lauf braucht Steckbrief + Ausfalltests (Regel Q760).

9. **Eine Funktion erledigt sieben Aktionen** (`web/lib/bewerben-api.ts:24–110`, `bewerbenAnfrage`)
   - Was: GET Paket, POST abgeschickt, rückgängig, nachfrage-nein, Konto GET/POST/DELETE in einer ~90-Zeilen-Funktion mit vielen Zeilen über 200 Zeichen.
   - Problem: Eine Änderung an der Konto-Validierung (Zeile 44) kann den Paket-Pfad brechen; Reviewer und Agenten lesen 7 Pfade, um einen zu prüfen.
   - Fix: Pro Aktion eine kleine Funktion, gemeinsamer Kopf (Methode, Origin, Sitzung, Bewerbung laden) bleibt. Tests `bewerben-api.test.ts` decken alle Pfade ab und sichern den Umbau. Gleiche Verdichtung in 195 Zeilen > 180 Zeichen unter `web/`.
   - Wenn nicht: Fehler bei künftigen Änderungen am Bewerben-Helfer.

10. **Zweige driften auseinander** (`entwurf-ui` 84 vor / 29 hinter `origin/main`; 17 Dateien uncommittet von Codex; 59 Worktrees)
    - Was: Google-Code (038), Pendel-Ort, Codex-Korrekturen (Steckbrief, Suche) liegen nur lokal; `main` hat Wächter, Taktgeber, Paket 3/4.
    - Problem: `scraper/db.py`, `einrichtung.py`, `ki.py`, `stellen.ts`, `link-import.ts` sind auf beiden Seiten geändert → Konfliktrisiko wächst täglich; der 12.12.-Fix „75 Jahre Erfahrung“ ist live nicht wirksam.
    - Fix: Codex-Stand committen, `origin/main` in `entwurf-ui` mergen, Google als eigener PR (Code ist ohne `GOOGLE_CLIENT_ID` inaktiv: `startUrl` wirft „nicht eingerichtet“), danach `entwurf-ui` nur noch als kurzlebiger Zweig. Gemergte Worktrees nach `rmdir web/node_modules` mit `git worktree remove` löschen (Klickfrage).
    - Wenn nicht: Ein großer Konflikt-Merge, den niemand mehr überblickt.

11. **Prozess- und Doku-Last bremst jede Sitzung** (docs 1,6 MB; `fragen-und-antworten.md` 392 k, `agenten-protokoll.md` 374 k, `handoff-archiv.md` 309 k; 88 offene P-Punkte; 974 Commits / 73 PRs in 30 Tagen; Regeln in CLAUDE.md 16 k + AGENTS.md 16 k + anforderungen 40 k)
    - Was: Jede Sitzung startet mit ~45 k Zeichen Pflichtlektüre; HANDOFF ist bei 24.472 von 25.000 Zeichen.
    - Problem: Mehr Zeit für Übergabe und Protokoll als für Produkt; Budget-Test (Finding 5) wird zur Dauerbaustelle; Pakete werden mit Steckbrief, Ledger, Review und Klickfrage so teuer, dass kleine Fixes (Finding 3, 4) wochenlang als „nicht geprüft“ liegen.
    - Fix: Einmalige Triage der 88 P-Punkte auf ≤ 20 (Rest archivieren oder schließen); HANDOFF auf „gilt + nächste 3 Schritte“ (~8 k) und Protokolle nur anhängen, nie lesen; Regeln in eine Datei (CLAUDE.md), AGENTS.md verweist nur. Pro Woche ein „Hygiene-Tag“ statt täglicher Archivverschiebung.
    - Wenn nicht: Kontextfenster und Nutzerzeit gehen in Verwaltung.

12. **Jede Nacht volle Installation** (`taeglich.yml:51–57`)
    - Was: `pip install -r requirements.txt` (onnxruntime, numpy, tokenizers, cryptography) und `playwright install --with-deps chromium` vor jedem Lauf.
    - Problem: 2–4 Minuten und ~400 MB pro Nacht für Pakete, die der Tägliche Lauf nicht nutzt (CV-Abgleich und Google laufen privat).
    - Fix: Chromium nur in `nachruesten` bei Bedarf installieren (`continue-on-error`, wie Paket 6 vorsieht) oder den Nachrüst-Schritt in den Sofort-Lauf verlegen; pip-Cache ist schon an.
    - Wenn nicht: Nur Laufzeit; kein Fehler.

### Schön zu haben

13. **Doppelte Bewerbung bei gleichzeitigem Import** (`web/lib/stellen-import.ts:49`): Der Kommentar nennt es selbst: ohne Unique-Index auf `(owner_id, link)` erzeugen zwei Serverinstanzen zwei Einträge. Fix: Teil-Index `unique (owner_id, link) where link is not null` (eine Migration, Nutzer spielt ein).
14. **Erweiterung verlangt alle Hosts bei Installation** (`browser-erweiterung/chrome/manifest.json`): `https://*/*` steht in `host_permissions` **und** `optional_host_permissions`. Fix: nur optional lassen; die Erweiterung fragt beim ersten Klick. Weniger Rechte, gleiche Funktion.
15. **`.env.local` im Wurzelordner nicht ignoriert** (`.gitignore:11`): nur `.env` steht drin; `web/` ist über eigene Regel abgedeckt. Fix: `.env.*` plus `!.env.example`.
16. **Robots-Datei kann doppelt geladen werden** (`scraper/http.py:_darf`): Zwei Firmen-Threads derselben Domain prüfen `basis not in _robots` gleichzeitig. Ergebnis bleibt richtig, nur eine Anfrage zu viel; Fix wäre ein Lock um die Erstladung (3 Zeilen). Niedrig.

Kleinere Punkte weggelassen: 6 (Stil, Kommentare, Namen).

**Verdict:** Nicht „gesund“, aber solide gebaut; zuerst Finding 1 entscheiden, dann 2–5 als ein kleiner PR.
**Lean:** −450 Zeilen möglich (Finding 8), −0 Abhängigkeiten.
**Nicht geprüft:** privates Repo `jobradar-privat` (Backup, Karriere-Suche, Google-Workflows), Live-Datenbankinhalt, Vercel-Einstellungen, `einrichtung.py` (869 Z.), `karriere_suche.py`, `mandanten.py`, `pendeln.py`, `cv_abgleich.py`, Adapter `sitemap.py` ab Zeile 140, `phenom.py`, `liste.py`, Browser-Erweiterungs-Logik (`kern.mjs`), UI-Komponenten außer `stellen/page.tsx`-Abfrage, Migrationen 002–036 im Detail, Live-Tests `test_rls.py`/`test_konto_loeschen.py`, Vercel-Usage.

## Pläne geprüft

- **Gesamtplan 09.12. (E1–E17, Pakete 0–11):** Struktur gut, Entscheidungen begründet. Lücken: Paket 11 ohne Durchsatzlösung (Finding 7); Paket 6 Steckbrief-Annahme „Rotation reicht“ falsch (Finding 2); E9 „kein Umbau beim Groq-Stau“ ist richtig, aber Finding 6 gehört dazu.
- **Taktgeber-Entwurf 10.12.:** Weg A hat die Messung (5 Tage bis 15.12.) de facto nicht bestanden; Weg B jetzt entwerfen (Finding 1). Weg C (pg_cron) wurde zu schnell verworfen: „Gratis-Verfügbarkeit nicht dokumentiert“ lässt sich in 10 Minuten in der Supabase-Doku klären.
- **Paket 6 (Täglicher Lauf):** Tasks 2–4 sinnvoll (Fristen, Zwischenbericht, Ergebnisregel). Task 1 Steckbrief korrigieren; `pytest` nicht durch `pruefe_offline` ersetzen, sondern streichen (Finding 5).
- **Erlaubte Adressen / Registrierung (039):** sauber; Hook ohne `security definer` ist richtig.
- **Läufe-Regelwerk-Spec:** nach Finding 1 auf die Hälfte kürzen (Finding 8).

## Umsetzungsplan (Reihenfolge)

**Runde 1 – ein PR, reiner Code, ~60 Zeilen, Tests offline (diese Woche):**
1. Finding 5: Testschritt aus `taeglich.yml`.
2. Finding 3: `sichtbar` erhalten (`db._bestand`, `db.schreibe`).
3. Finding 4: Digest über `workflow_lauf` statt Datum.
4. Finding 2: eine Firmenliste, „älteste zuerst“.
5. Finding 6: Fehler-Stellen nach 7 Tagen erneut.
Abnahme: nächster geplanter Lauf (Logzeilen: vertagt < 60, Digest gesendet), `bericht.md`.

**Runde 2 – Entscheidung Nutzer (Klickfrage), dann 1 PR:** Finding 1 Wecker (Vercel Cron oder pg_cron; Grenzen aus offizieller Doku belegen). Danach Finding 8 Rückbau als eigener PR (nur Löschen + Tests anpassen).

**Runde 3 – Hygiene (1 Sitzung):** Finding 10 (Codex committen, main mergen, Google-PR, Worktrees), Finding 11 (P-Triage, HANDOFF-Kürzung), Finding 15.

**Runde 4 – Design mit Freigabe:** Finding 7 (Matrix-Abruf). Erst danach Paket 11 (mehr Firmen).

**Laufend / klein:** Finding 9 beim nächsten Eingriff in `bewerben-api.ts`; 12, 13, 14, 16 bei Gelegenheit.

## Nur der Nutzer kann

Zwei-Faktor (To-do 52), Website-Token eng fassen (54), Vercel-Usage prüfen (Q728b), Migration für Finding 13, Entscheidung Finding 1, Google-Projekt (Nr. 13).
