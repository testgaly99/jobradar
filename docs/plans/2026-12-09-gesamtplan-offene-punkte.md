# Gesamtplan: alle offenen Punkte (Stand 09.12.2026 ~19:15 Berlin, Claude)

## Kontext

Nutzer 09.12.: „Lass uns alle offenen Punkte planen, damit es keine Fragen mehr an mich gibt. Führe erst intern Analysen zu allen Vor- und Nachteilen durch, bevor du mir Entscheidungen vorlegst.“ Dazu kommen Q765 (Telegram nur, wenn du handeln musst), Q766 (neue Stellen zu gespeicherten Suchen per Telegram) und Q767 (Merge-Freigabe per Telegram-Knopf).

Quellen dieses Plans: HANDOFF Abschnitt 2/6, STATUS (Nutzer-To-dos, P1–P98, P72), Ledger Plan 1, Spec Läufe-Regelwerk 6.7, Code (`scraper/telegram.py`, `digest.py`, `gesundheit.py`, `waechter.py`, `web/lib/stellen.ts`, `filter.ts`, `nutzerfilter.ts`, Migration 033 `suchen`, privates `backup.yml`).

**Ergebnis nach Freigabe:**
- Eine einzige Entscheidungsrunde, nämlich diese.
- Danach arbeitet Claude die Pakete der Reihe nach ab.
- Neue Fragen gibt es nur noch, wenn etwas Unvorhergesehenes passiert: ein Rechtsbefund, Kosten, Datenverlust-Gefahr oder ein Widerspruch zu CLAUDE.md 3.
- Was nur du selbst tun kannst, steht gebündelt in Abschnitt 5, ohne Termin.

## 1. Rahmen, damit keine Fragen mehr nötig sind

1. **Freigaberahmen (Klickfrage F1):** Mit der Plan-Freigabe gelten die folgenden Freigaben.
   - **Teilpläne:** Teilpläne, die nur die Entscheidungen aus Abschnitt 2 umsetzen, gelten als freigegeben. Claude schreibt sie trotzdem als Datei.
   - **Hochladen und Mergen:**
     - Bedingung: Tests grün, Sperrprüfung 0, bei Code ein Review (opus bei riskanten Teilen) und GitHub-Prüfungen grün.
     - Routine-Änderungen (Doku, Tests, Daten-PRs, reine Wächter-/Telegram-Texte) mergt Claude selbst.
     - **F1 (Nutzer 09.12.: „Routine selbst, Rest per Telegram ODER per Claude Code chat“):** Änderungen an Website-Code oder Lauf-Logik gibst du entweder per Telegram frei (E4) oder per Klickfrage im Chat, falls du gerade in einer Sitzung bist. Was zuerst kommt, gilt. Claude schickt beides gleichzeitig. Wird im Chat freigegeben, mergt Claude und vermerkt das im PR.
   - **Echte Läufe:** auf GitHub, nur die im Paket genannten und nur innerhalb der genannten Grenzen.
   - **Ausgenommen bleiben:** Migrationen (kann nur der Nutzer einspielen), Kosten, Löschen von Daten, Historie umschreiben, neue Konten und neue Datenquellen ohne bestandene Rechtsprüfung.
2. **Entscheidungsregeln, die Claude ohne Rückfrage anwendet:**
   - CLAUDE.md 3 (gratis, legal, robots, nie vom Nutzer-PC)
   - „Rechtliches hat Vorrang“ (Wortlaut zitieren)
   - „Simpelste Lösung zuerst“
   - Bei Zweifel die strengere oder sicherere Variante. Ergebnis und Grund kommen ins Fragenprotokoll als „Claude-Entscheidung“, nicht als Frage.
3. **Sitzungsbeginn:**
   - Claude liest beide Wächter-Ergebnisse (`gh run list/view` für `waechter.yml`, öffentlich und privat).
   - Claude bearbeitet Befunde, ohne dich zu fragen.
   - Das ersetzt die technischen Telegram-Meldungen (Q765).

## 2. Entscheidungen mit Abwägung (gelten mit der Plan-Freigabe; F1–F4 als Klickfrage)

| # | Thema | Empfehlung | Vorteil | Nachteil / Risiko | Verworfen, weil |
|---|---|---|---|---|---|
| E1 | Technische Telegram-Meldungen (Q765) | Telegram nur noch bei: (a) Backup oder Wiederherstellungsprobe auch nach Nachstart gescheitert, (b) abgelaufener Schlüssel oder Token (401/403 bei Groq/Cloudflare/Claude/GitHub), (c) Actions-Minuten privat ≥ 80 % und Claude kann nicht selbst drosseln, (d) Wächter fehlt (der private Wächter prüft den öffentlichen, wie schon gebaut; das private Backup prüft den privaten Wächter). Diese Fälle machen den Lauf zusätzlich rot. So kommt die GitHub-Fehler-Mail auch dann, wenn der Telegram-Schlüssel selbst abgelaufen ist. Alles andere steht nur im Wächter-Protokoll: Gesundheitscheck, Wächter-Befundliste, Wochenbericht. **Bleiben, weil du handeln musst:** Sicherheits-Erinnerung am 3. (deine Wahl Q309) und Linksammlung („neue Ranglisten-Ausgabe, bitte einfügen“). | Nur Nachrichten, auf die eine Handlung folgt | Ein Fehler kann bis zur nächsten Claude-Sitzung liegen bleiben. Abgefedert, weil der Wächter Ausgefallenes einmal nachstartet und Datenverlust-Fälle weiter melden | „Alle aus“: Ein Backup-Ausfall bliebe tagelang unbemerkt |
| E2 | Neue Stellen (Q766) | Der vorhandene Digest (`digest.py`) bleibt der Absender: Zeitfenster `digest_fenster`, Sichtbarkeit `sichtbare_firmen` und Versand bleiben unverändert. **Neu:** ein Node-24-Schritt (eigener Job in `taeglich.yml` mit `needs:` + `if: always()`) liefert je gespeicherter Suche nur die passenden Stellen-IDs. Er nutzt dafür den Filter der Website `web/lib/stellen.ts`, gibt `ladeAbfrageOpt` einen `owner`-Parameter, prüft die Pendelzeit des Kontos im Speicher und übernimmt die Website-Voreinstellungen (Deutsch, Pendeln wie `page.tsx:78/89`). Je Suche höchstens 10 Stellen, gesamt höchstens 50, dazu der Link zur Suche. **Wunschfirmen/Stichwörter bleiben** als eigener Abschnitt, ebenso „Fällig heute“. Im öffentlichen Log stehen nur Zahlen. | Ein Filtercode für Website und Telegram; bewährter Versand; keine Migration | **Bekannte Grenze:** Stellen, deren Angaben die KI erst Tage später liefert (Groq-Stau), können eine Suche mit „nur mit Angabe“ verpassen. Gegenmittel: Als „geliefert“ zählen nur schon bewertete Stellen oder Stellen älter als 3 Tage | Alles in Node: Der Generalschlüssel umgeht die Zeilenrechte (fremde Zusatzfirmen, gemischte Sperrlisten, Pendelfilter still aus). Filter in Python nachbauen: doppelter Code. Vercel-Endpunkt: Angriffsfläche |
| E3 | Welche Suchen melden (**F3 Nutzer: „Alle Suchen melden“**) | Alle gespeicherten Suchen melden; wer eine nicht will, löscht oder benennt sie um mit „(still)“ | Keine Migration, also kein SQL-Schritt für dich | Kein Schalter in der Oberfläche | Schalter je Suche: braucht eine Migration (du spielst SQL ein) und eine Oberflächenänderung |
| E4 | Merge-Knopf (Q767; **F2 Nutzer: „Jetzt nur Link Knopf. Wenn alles final gebaut ist, können wir nochmal zum Merge Knopf in Telegramm sprechen“** → Wiedervorlage nach Paket 11 in STATUS) | **Link-Knopf:** Claude startet `freigabe-anfrage.yml`. Der Lauf liest Titel, Inhalt in einem Satz und Kopf-Commit des PRs von GitHub und schickt dir eine Telegram-Nachricht mit dem Knopf „PR ansehen und mergen“. Der Knopf öffnet den PR in der GitHub-App, dort tippst du „Merge“. Gilt für öffentliche und private PRs. Claude prüft danach selbst den Vercel-Status. | Kein neuer Endpunkt, kein neues Geheimnis; geht auch für PRs mit Lauf-Dateien (`.github/workflows`); GitHub vermerkt dich als Merger; nach dem Merge laufen die normalen Prüfungen auf `main` | Zwei Tipps statt einem; GitHub-App angemeldet nötig | Echter Merge-Knopf über Vercel: Die Website hätte mit dem vorhandenen Start-Token praktisch einen Merge-Schlüssel (sicher nur mit signierter Anfrage). Außerdem darf `github.token` keine PRs mit Lauf-Dateien mergen, das sind die meisten aus Paket 6. Zusätzlich starten danach keine Prüf-Läufe auf `main` |
| E5 | Backup-Wachstum (P97) | Teilen in 90-MB-Stücke beibehalten. Die Wächter-Meldung „größte Datei“ kommt erst **über 90 MB** und heißt dann „Teilung kaputt“, denn die Stücke sind nach Bauart ≤ 90 MB. Repo-Größe überwacht der Wächter weiter (0,8 GB). | Funktioniert seit heute; keine Daten weniger gesichert | Das Repo wächst; Git speichert nur Änderungen, heute 21 MB | Nur Anzeigentexte von Bewerbungen sichern: Nach einer Wiederherstellung müssten alle Texte neu geladen und neu per KI bewertet werden (Groq-Stau). gzip: macht Git-Delta kaputt, +15 MB je Tag |
| E6 | Wiederherstellung nie geprüft (P85) | Monatlicher Lauf im privaten Repo: Wegwerf-PostgreSQL aus dem offiziellen Supabase-Postgres-Image (echtes `auth`-Schema, kein Stub, denn die Sicherung enthält `auth.users`/`auth.identities` und du willst dein Konto nie neu anlegen). Darauf alle **live eingespielten** Migrationen (038 erst, wenn live), dann `cat backup/jobradar.sql.* \| psql`. Ausgegeben werden nur Zeilenzahlen je Tabelle gegen die COPY-Zahlen, einschließlich „Konten wiederherstellbar ja/nein“. Telegram nur bei Fehlschlag (E1a). | Belegt, dass die Sicherung wirklich zurückspielbar ist; keine Kosten; kein Nutzer-PC | ~5 Actions-Minuten/Monat privat | Einmalprobe lokal: lädt echte Daten auf den PC, wiederholt sich nicht |
| E7 | Pendeln ohne Nominatim (P96) | Erst Rechtsprüfung (Wortlaut) für den OSM-Auszug Geofabrik Oberbayern (ODbL). Ist sie positiv: Firmenbüros offline auf GitHub aus dem Auszug suchen (`pyosmium`, neue Abhängigkeit, gepflegt), mit Quellenangabe „© OpenStreetMap“. Ist sie negativ: Fahrzeit zum Ortszentrum, also zur Haupthaltestelle des Arbeitsorts aus den vorhandenen GTFS-Daten. Danach `firmen_standort_suche`-Sperre zurücksetzen und Pendelzeiten wieder einplanen. | Offline: keine robots-Grenze, keine Sperre | Ortszentrum ist ungenau bei großen Städten (München) | Geoapify/LocationIQ/Photon: Konto oder robots-Verbot; „Hauskoordinaten Bayern“: Lizenz unklar |
| E8 | Reparatur-Automatik (To-do 43, **F4 Nutzer: „Freischalten“**, gegen Claudes Empfehlung „Streichen“) | Freischalten, wenn der Link-Knopf (Paket 2) live ist. Du richtest `CLAUDE_CODE_OAUTH_TOKEN`, `GITHUB_ISSUE_TOKEN` und `GITHUB_REPOSITORY` ein, Claude legt die Labels an. Abnahme: Test-Issue → Lauf → Reparatur-PR auf einem Wegwerf-Zweig → Telegram-Link; nie Auto-Merge. Wächter-Grenze: Reparatur-Läufe höchstens 3 pro Nacht (Abo-Kontingent). | Nächtliche Reparatur-Vorschläge ohne Claude-Sitzung | Verbraucht nachts Abo-Kontingent; Qualität erst nach der Abnahme bekannt | – |
| E9 | Groq-Stau (P89) | Kein weiterer Umbau: Region/Remote stehen vorn (~7 Nächte Abbau), Cloudflare springt ein. Nur Messung bleibt (Wächter-Grenze „wartend Region > 600“ als Befund für Claude). Qwen-Probe gestrichen (CLAUDE.md 3.2: nur gpt-oss-120b). | Kein Aufwand, regelkonform | Stellen außerhalb der Region bleiben unbewertet; sie sind ohnehin nachrangig | Prompt-Caching: geringer Hebel, Aufwand |
| E10 | Actions-Minuten privat (P95) | Wächter-Grenze 80 %. Beim Überschreiten setzt Claude die Karriere-Suche selbst von 4 auf 2 Läufe pro Nacht (Rahmen F1) | Backup wird nie blockiert | Weniger Firmen je Nacht | Bezahlen: Kosten |
| E11 | Phenom-Umstellung (P73 5–8) | (5) Remote-Stellen ohne DE-Ort bleiben offen (Remote ist Suchziel); (6) französische Detailseiten nur, wenn ein DE-Ort vorhanden ist; (7) `verworfen` auch für phenom; (8) Originalsuche kennt phenom. Danach Portal-Probe an ≥ 2 Firmen, dann CSV-PR | Folgt CLAUDE.md 2/9 | Etwas mehr Code | – |
| E12 | Recruitee-Frist (P92) | Bis Mitte Januar Rechtsprüfung des XML-Feeds; ist sie positiv, den Adapter umstellen, sonst die 2 privaten Firmen auf `portal_nicht_unterstuetzt` | Läuft nicht am 10.02. in Fehler | – | – |
| E13 | Konzernportale (P86) | Portal ohne Markenfilter gehört der Muttergesellschaft (Bertelsmann). Töchter bekommen den Hinweis „über Konzernportal“ und werden nicht doppelt gezählt. Vorher Diagnose per GitHub-Lauf (nur Zahlen) | Keine Stellen unter falschem Namen | Töchter ohne eigene Liste | Sichtprüfung durch dich |
| E14 | Dubletten (P55) | Firmen mit gleichem normalisierten Namen (Groß/klein, Rechtsform) und gleichem Portal zusammenführen; Ranglisten werden vereinigt; nichts wird gelöscht, die zweite Zeile wird als Alias markiert | Hand-Listen ordnen sauber zu | Migration nötig (Alias-Spalte) → einmal SQL für dich | Weiter von Hand je Liste |
| E15 | robotparser (P93) | Q747 bereits „Bauen + testen“: RFC-9309-Auswertung (längste Regel) in `http._darf` | Firmen werden nicht fälschlich gesperrt | Mehr Firmen werden abrufbar, aber nur, was robots erlaubt | – |
| E16 | „Meine Suchen“ Deutsch (P83-2) | Die persönliche Deutsch-Voreinstellung zählt nicht als aktiver Filter für „Suche speichern“; gespeichert wird sie nur, wenn sie ausdrücklich in der Adresse steht | Kein leeres „Suche speichern“ | – | – |
| E17 | Kleinkram | P9 künftige Commits mit noreply-Adresse (Historie bleibt); P23 Vercel-Kommentare aus (`vercel.json` `github.silent`); Transitous (12a) schließen, weil die eigene GTFS-Berechnung gebaut ist; P81-Minors nach den Empfehlungen (M3 B, Giftmail C, Seitentext B, Knopf A, M5 A); Codex-Warteschlange: Claude übernimmt offene Einträge, Codex nur, wenn du es selbst startest; Backlog „Absolventen“ bleibt geparkt bis zu deinem Wunsch | Weniger Hängepartien | – | – |

## 3. Arbeitspakete in Reihenfolge

Jedes Paket folgt diesem Ablauf: Teilplan in `docs/superpowers/plans/`, Bau mit Helfern (Skill subagent-driven-development), Review, Veröffentlichung nach F1, Eintrag in STATUS/HANDOFF. **Jeder neue Lauf** (Suchen-Abgleich, `freigabe-anfrage.yml`, `restore-probe.yml`) bekommt vor seinem ersten Start einen Steckbrief in `docs/laeufe.yml` und Ausfalltests (Regel Q760).

0. **Sofort, vor dem Wächter-Lauf morgen 10:17 UTC: Telegram-Filter E1**
   - Wächter: Befundliste und Wochenbericht nur ins Protokoll; Telegram plus roter Lauf nur in den Fällen E1a–d.
   - `gesundheit.py`: kein Telegram mehr.
   - Gelungenen Nachstart im Protokolltext nennen.
   - E5 Meldung erst über 90 MB.
   - Öffentlich und privat veröffentlichen (privat holt sich den Code aus öffentlichem `main`).
   - Klein, deshalb eigener PR. Claude mergt selbst (Routine nach F1: nur Meldetexte und Bedingungen).
1. **Doku-Commit `entwurf-ui`:** dieser Gesamtplan als `docs/plans/2026-12-09-gesamtplan-offene-punkte.md`, Spec, Plan, Fragen Q748–Q767 + F1–F4 (Wortlaut der Antworten) + Claude-Entscheidungen E1–E17 (auch in `docs/ENTSCHEIDUNGEN.md`), STATUS, Archiv, CLAUDE/AGENTS (Regel „Sitzungsbeginn: Wächter-Ergebnis lesen“). Sperrprüfung `scan_pr.py`.
2. **E4 Link-Knopf und Wächter-Rest (Plan 2a):**
   - `freigabe-anfrage.yml` + Steckbrief.
   - Lesefenster `_untergrenze` 8 → 35 Tage (geparkter Punkt).
   - CAN-WAIT-Minors aus dem Ledger: M-2 vor dem ersten `umgebaut: true`, `budget_min`-Pflicht, Grenztests, `created_at`-None, Fehlertexte mit Pfad.
2b. **Reparatur-Automatik freischalten (E8, To-do 43):** Steckbrief für `reparatur.yml`/`firmendaten.yml` prüfen (Kontingent-Grenze), Labels anlegen, nach deinen Secrets Test-Issue-Abnahme.
3. **Backup = Lauf 1 des Regelwerks (Plan 2):** Steckbrief, Ergebnisregel, Ausfalltests; E6 Wiederherstellungsprobe (`restore-probe.yml` privat, monatlich).
4. **Gespeicherte Suchen → Telegram (E16 zuerst, dann E2/E3):**
   - E16 („Meine Suchen“ Deutsch) bauen, weil es festlegt, was eine gespeicherte Suche enthält. **Schon gebaut: PR #69 (2396e3c, Q658; Vermerk 10.12.)**
   - Task 0: Offline-Probe mit Attrappe, dass `stellenFilter` mit `owner`-Parameter in Node 24 dieselben IDs liefert wie die Website, einschließlich Pendel- und Deutsch-Voreinstellung.
   - Node-Schritt als eigener Job, nur Zahlen im Log.
   - `digest.py` nimmt die IDs je Suche entgegen und bleibt alleiniger Absender und Fensterführer (`digest_erfolg`).
   - Wunschfirmen und „Fällig heute“ bleiben.
   - Keine Migration.
5. **Entfällt.** E4 ist der Link-Knopf in Paket 2. Den echten Merge-Knopf besprechen wir wieder, wenn alles gebaut ist (F2). Dann gilt das Design mit signierter Anfrage aus dem Review: HMAC-Schlüssel nur in GitHub, Vercel reicht nur weiter, Prüfung von Absender-ID, Ablauf, Fork und Kopf-Commit.
6. **Läufe-Regelwerk, Läufe 2–7** (Spec 6.7, je Lauf: Steckbrief, Aufnahmen/Ausfalltests, Ergebnisregel, Grenzen):
   - Reihenfolge: Täglicher Lauf → Einrichtung → private Karriere-Suche → Mandantenliste/Common Crawl → Linksammlung (mit zurückgehaltenem Zweig `linksammlung-objekt` 34d259d) → Pendelzeiten (nach Paket 8).
   - Danach die übrigen 14 Läufe.
   - Handstart-Pause Q753 endet je Lauf mit seinem Umbau.
7. **Abruf und Datenqualität:**
   - E15 robotparser
   - E11 Phenom + CSV-PR
   - E12 Recruitee
   - P91 private Workday-Firmen auf `portal_nicht_unterstuetzt` (Q708 folgt daraus)
   - E13 Konzernportale
   - E14 Dubletten
   - Radancy (Probe Palo Alto/Barclays auf GitHub, sonst streichen)
   - DHL (Korrektur prüfen)
   - Mandantenliste: blinde Nachprüfung der 31 Firmen und Q638/Q646 offline aus der Sicherung
   - Teil C höchstens 1 Lauf/Woche
   - Firmen-Stichprobe KW 51
8. **Pendeln (E7):** Rechtsprüfung → Bau → Sperre zurücksetzen → Handlauf → fünf Fahrzeiten prüfen → Zeitplan an.
9. **Kleinkram (E16/E17)** plus Minors P27/P30–P33, P84 M10/M11; Klicktest P28 mit Wegwerf-Konto durch Claude (Rahmen F1).
10. **Bewerben-Helfer 11a:** Workday/SmartRecruiters unabhängig verifizieren (Recherche; beide bleiben bis zum Ergebnis gesperrt).
11. **Firmenauswahl erweitern (P18)**, erst wenn die Laufzeit des Täglichen Laufs stabil ist (Paket 6); vorher EU-Sanktionsliste prüfen.

**Beobachten ohne Bau** (Claude, zu den genannten Terminen):
- **10.12.:** Karriere-Suche-Logzeile/Dauer (P94/P95)
- **13.12.:** Einrichtung „Websites-Schritt nach N min“ und P88 < 330 min
- **16.12.:** Actions-Minuten privat (E10)
- **Nach zwei Nachtläufen:** P90 Parallelabruf
- **Laufend:** offene Punkte P72; P64 Cache; P71 Vercel `.npmrc`; „Bayer AG“ 0 Stellen

## 4. Migrationen (einziger SQL-Schritt für dich, gebündelt)

Eine Datei mit Prüfabfrage, so wie bisher (Memory „Migrationen nachprüfen“). Sie enthält nur die E14 Alias-Spalte. Die gespeicherten Suchen (E2/E3) brauchen keine Migration.

Google 038 bleibt bei Paket „Google Nr. 13“.

## 5. Was nur du tun kannst (keine Fragen, Reihenfolge nach Wichtigkeit, wann du willst)

1. **Sicherheit:** To-do 52 Zwei-Faktor (GitHub, Supabase, Vercel, Google); To-do 54 Website-Token eng fassen.
2. **Für E4:** GitHub-App auf dem Handy installieren und anmelden (falls noch nicht). **Für E8 (To-do 43):** drei Secrets eintragen; Claude liefert die Klick-Anleitung, sobald Paket 2b dran ist.
3. **Für Paket 7/E14:** eine SQL-Datei einspielen (Abschnitt 4).
4. **~11.12.:** Vercel Usage-Screenshot (Q728b).
5. **Nach Paket 8:** Konto → Pendeln → Start-Haltestelle.
6. **Kurztests mit deinem Admin-Konto auf der echten Website** (ein Durchgang, ~20 min): To-dos 46, 60, 61, 62 (Erweiterung neu laden), 36 (Link einfügen), 41/P41 („Zusteller“ suchen), P24 „Empfohlen“. Die Klicktests 4/14 übernimmt Claude mit Wegwerf-Konto.
7. **Optional, ohne Eile:** To-do 48 CV-Probelauf, 58 Passwortmanager, 59 Terminal-Modus, 68 Öffnen für alle, P59 Industrie-Liste, Google-Projekt (Nr. 13).

## 6. Prüfung

- Je Paket: `python -B <wt>/pruefe_offline.py` (nie nacktes pytest), `node <wt>/web/node_modules/typescript/bin/tsc --noEmit -p <wt>/web`, Budget-Test, `scan_pr.py` 0/0, GitHub-Checks grün, Vercel-Status nach jedem Merge.
- **Telegram (E1):** Wächter-Handlauf nach Paket 2 → Log zeigt Befunde, Telegram schweigt (außer E1a–d). Test mit künstlichem 401 schickt eine Nachricht.
- **Gespeicherte Suchen:** Offline-Test mit Attrappe (2 Suchen, 3 neue Stellen) → genau die passenden IDs. Erster echter Lauf → du bekommst eine Nachricht, die zu deiner Suche auf `/stellen` passt.
- **Link-Knopf:** Offline-Test für den Nachrichtentext (keine privaten Firmennamen bei öffentlichen PRs). Danach echter Test-PR (Doku-Änderung): Die Telegram-Nachricht kommt, der Knopf öffnet den PR, du mergst, und Claude sieht, dass `main` und Vercel grün sind.
- **Wiederherstellungsprobe:** erster Handlauf grün, Zeilenzahlen gleich wie im Dump.

## 7. Bewusst nicht im Plan

- Kein Bezahl-Upgrade.
- Kein Ausweichen auf andere KI-Modelle.
- Keine neuen Portale ohne Rechtsprüfung.
- Workday/SmartRecruiters bleiben gesperrt bis 11a.
- Keine Änderung an Q435 (7 Tochterportale nur auf deine Anweisung).
- Backlog „Absolventen“ und „lernende Wortfilter“ bleiben geparkt.
