# Erreichbarkeit: eigene Karriereseiten lesen (Entwurf)

Stand 25.12.2026 (Claude, Brainstorming mit dem Nutzer; Zahlen per Supabase-MCP nur lesend, 16:0x Berlin). Zweig `erreichbarkeit`, Arbeitskopie `.pruefung/wt-erreichbarkeit`. **Freigegeben vom Nutzer 25.12.2026 18:47 (Klickfrage „Freigabe“: „Ja, freigeben“).**

## 1. Absicht und Warum

Oberstes Ziel des Nutzers: **jede gelistete Firma wird ausgelesen** (Memory `vollstaendig-auslesen`; Nutzer 25.12. 15:0x: „Es ist inakzeptabel, dass 1100 Firmen nicht abgerufen werden.“). Von 1.686 Firmen liefern 412 Stellen. Rund 1.200 nicht.

Dieses Paket nimmt den **technisch lösbaren Kern**: die **433 Firmen**, deren Karriereseite bekannt und erreichbar ist, die der Scraper aber nicht lesen kann (Status `offen`, Grund „Karriereseite nicht gefunden“, `careers_url` gesetzt), plus die **20 Firmen** mit erkanntem, aber nicht unterstütztem kleinen System (Lever 10, softgarden 7, JOIN 3). Nutzer-Entscheidung 25.12. (Klickfrage „Umfang“): „Lösbare ~450 zuerst“. Nutzer-Entscheidung (Klickfrage „Bauweise“): „Weg 1 und 2 zusammen planen“.

## 2. Ausgangslage

### 2.1 Zahlen (25.12.)

| Gruppe | Firmen | Lage | In diesem Paket |
|---|---|---|---|
| Eigene Karriereseite, kein Leser passt | 433 (175 öffentlich in `data/companies.csv`, 258 nur Datenbank/privat) | 391 auf eigener Domain (373 Hosts), 42 auf fremden Hosts ohne dominierenden Anbieter | **Ja** |
| Kleine Systeme ohne Adapter | 20 | Lever 10, softgarden 7, JOIN 3 | **Ja** (Stufe K) |
| Keine Website / kein Karriere-Link | 379 | Vier Suchwege ausgeschöpft (Wikidata, Website-Crawl, Claude-Websuche, ChatGPT-Agent) | Nein |
| Technisch gesperrt | 195 | 403: 88 (keine hatte je Stellen), robots: 64, nicht erreichbar: 43 | Nein, nie umgehen |
| Rechtlich gesperrt | 125 | Workday 92, SuccessFactors 17, SmartRecruiters 16 (Q76, 11a) | Nein, eigener späterer Schritt |
| Rest | 45 | leer 33, Ratenlimit 6, 404: 4, Mischfälle 2 | Nein |

Diagnose-Codes (`firmen_diagnose`) der 520 Firmen „Karriereseite nicht gefunden“, davon in Klammern mit `careers_url`: `kein_karriere_link` 394 (351), `andere_endung_ohne_stellen` 64 (62), `claude_nicht_eindeutig` 41 (2), `anbieter_greenhouse` 9 (8), `anbieter_successfactors` 5 (3), `nur_javascript` 2 (2), `anbieter_ashby` 2 (2), `anbieter_eightfold` 1 (1), ohne 2 (2).

### 2.2 Wie der Scraper heute sucht (`scraper/einrichtung.py`)

`_finde_portal_geprueft` nimmt `careers_url` oder `website`, versucht `erkenne_portal` (bekanntes System an der Adresse), sonst `_suche`: Breitensuche ab der Adresse (Unteradressen `jobs|karriere|careers|career`, Pfade `/karriere|/careers|/jobs|…`, Karriere-Links derselben Firma, höchstens `MAX_SEITEN` Seiten, Tiefe `MAX_TIEFE`). Kandidaten entstehen nur auf vier Wegen:

1. **Portal-Links** im Quelltext (`portal_links`, `anbieter_im_quelltext`: Greenhouse, Personio, Phenom, Radancy …).
2. **`_sitemap_quelle(host)`**: Sitemap aus `robots.txt` (nur gleiche registrierbare Domain) oder `/sitemap.xml`; höchstens 3 Karten, `MAX_SITEMAPS` Dateien; Stellenadressen nur per Regex `STELLE` (`/job|jobs|stelle|stellen|offer|position|vacancy|requisition…/…` oder `?job_id=`) oder Rückfall „`-…-` plus vierstellige Zahl“; bestätigt durch zwei Stellenseiten mit `JobPosting` (JSON-LD/Microdata) oder Avature-Feldstruktur.
3. **`_sitemap_portal`**: nur wenn ein Link `/job/` auf demselben Host enthält und `robots.txt` eine Sitemap desselben Hosts nennt.
4. **`_listen_quelle`**: mindestens 3 Links desselben Hosts **mit Stellenwort im Pfad** (`_merkmal`), **plus ein Blätterlink** (`liste._blaetterseite`: `page|offset|start|seite|…`), bestätigt per `JobPosting`.

Adapter dazu (`scraper/ats/__init__.py`): **`sitemap`** (`ats_id` = Sitemap-URL `#` Filter-Teilstring; 1 Anfrage je neue Stelle, `MAX_NEU` 300) und **`liste`** (`ats_id` = Listen-URL `#` Merkmal; blättert bis `MAX_SEITEN` 150, Stellenseiten per `JobPosting` oder Avature). Beide lesen jede Nacht ohne KI.

Wiederholung: `faellig()` = nie versucht, Korrektur-Hash geändert, `suche < SUCHVERSION` (heute 2, Q679) oder ≥ 30 Tage. Nachts nur neue Firmen; **sonntags** (Cron `13 21 * * 0`, `EINRICHTUNG_PRIVAT`) und per Handstart alle offenen Datenbank-Firmen. Die private Karriere-Suche (`karriere_suche.py`, `such_hash`) hat ihr Pensum erledigt: 25.12. „4 Firmen ausgewählt, 1 gefunden“.

### 2.3 Der menschliche Weg (Memory `simpelste-loesung-zuerst`)

Ein Mensch öffnet die Karriereseite, sieht die Stellenliste, klickt eine Stelle. Er braucht **kein Stellenwort in der Adresse, keinen Blätterknopf und keine in der robots.txt angekündigte Sitemap**. Jede Vorbedingung des Scrapers, die der Mensch nicht braucht, ist ein Verdächtiger für die 351 „kein Karriere-Link“-Fälle. Welche davon wie oft greift, weiß niemand: deshalb zuerst messen.

## 3. Ziele, Nicht-Ziele, Anti-Ziele

**Ziele**
- Z1: Von den 433 Firmen so viele wie möglich aktiv; Zielmarke wird nach dem Messlauf aus den Klassen abgeleitet und im HANDOFF festgehalten.
- Z2: Das nächtliche Lesen bleibt ohne KI; KI (Claude) nur einmalig je Firma zur Einrichtung.
- Z3: Alles läuft über die bestehenden Adapter `sitemap`/`liste` und die bestehende Einrichtung/Probe; der Tägliche Lauf wird nicht umgebaut.
- Z4: Die 20 kleinen Systeme bekommen Adapter, **nach** Rechtsprüfung mit Wortlaut.
- Z5: Ein Messbericht (Klassen je Firma) als belegte Grundlage; Erfolg wird als Zahl aktiver Firmen unter den 433 vorher/nachher gemessen (MCP lesend).

**Nicht-Ziele**: die 379 Such-Fälle, die 195 gesperrten, die 125 rechtlich gesperrten, der Rest 45; neue Adapter für Workday/SuccessFactors/SmartRecruiters; Umbau des Täglichen Laufs; Browser-Rendering als Nachtweg.

**Anti-Ziele** (Misserfolg, auch wenn es technisch läuft)
- Schutzmaßnahmen umgehen: `robots.txt`, 403, Bot-Erkennung, Ratenlimits. Niemals.
- Interne JSON-Schnittstellen einer Seite anzapfen (Linie von Q76 „nie `/wday/cxs/`“): nur verlinkte HTML-Seiten, Sitemaps und ausdrücklich öffentliche Feeds.
- Tarnung als Mensch (Memory `abrufe-anonym`): `USER_AGENT` bleibt `jobradar/1.0 (+github)`.
- Namen privater Firmen (Handlisten, Datenbank) in öffentlichen Dateien, Logs oder PRs (`_db_firmen`-Regel).
- Täglicher Lauf roter oder über seinem Zeitbudget (Q448); mehr aktive Firmen teilen sich das bestehende Budget (dann seltener je Firma, bis das Paket Durchsatz greift). Server mit weniger als `PAUSE` 1,0 s Abstand belasten.
- Abrufe vom PC des Nutzers (Memory `keine-liveabrufe-lokal`).

## 4. Rahmenbedingungen

- HTTP wie bisher: `scraper/http.py` (`USER_AGENT`, `TIMEOUT` 30 s, `PAUSE` 1,0 s, `MAX_ANTWORT_BYTES` 20 MB, RFC-9309-Robots, gepinnte Abrufe `zielschutz`/`pruefe_ziel`).
- Private Firmen nur in Workflows des privaten Repos (Vorbild `jobradar-privat/.github/workflows/karriere-suche.yml`: Code aus `testgaly99/jobradar@main`, Secrets `SUPABASE_URL`, `SUPABASE_SERVICE_KEY`, für Claude `CLAUDE_CODE_OAUTH_TOKEN`, `permissions: contents: read`, Timeout 90 min).
- Claude nur über `scraper/claude_cli.frage(prompt, …, timeout=900, websuche=…)`; Abo-Limit und Ausfälle (STATUS P164) sind erwartbar → jeder Lauf ist fortsetzbar.
- Echte Läufe, Push/Merge, Migrationen, Erhöhen von `SUCHVERSION` nur per Klick-OK des Nutzers (HANDOFF „Grenzen“). Vor jedem PR Sperrprüfung `scan_pr.py`.
- Rechtliches vor neuen Quellen/Adaptern: Nutzungsbedingungen und `robots.txt` mit Zitaten, Abgleich mit früheren Entscheidungen (Memory `rechtliches-vorrang`).
- Tests ohne Netz (`pruefe_offline.py`, `python -B`), Fixtures aus echten Seiten (gekürzt, keine privaten Firmen); `node … tsc` ist hier nicht betroffen (kein Web-Code).
- Doku-Budget: HANDOFF ≤ 25.000 Zeichen; Details in diesem Entwurf und im Plan.

## 5. Bauweisen

| Weg | Idee | Kosten | Grenze |
|---|---|---|---|
| **1 Vorhandene Leser verbreitern, vorher messen** | Messlauf klassifiziert die 433; dann werden die Vorbedingungen von `_listen_quelle`/`_sitemap_quelle` genau dort gelockert, wo die Messung Ertrag zeigt | Kein KI-Verbrauch; ein Lesedurchlauf (~3.500 Anfragen bei 1 s Abstand ≈ 1 h) | Seiten ohne `JobPosting` und reine JavaScript-Listen bleiben draußen |
| **2 Claude richtet einmal ein, Code liest nachts** | Für den Rest nach Weg 1 bekommt Claude Seite, Links und Sitemaps und nennt eine Adresse im Format der bestehenden Adapter; `_probe()` prüft, erst dann wird gespeichert | ~1 Claude-Aufruf je Firma, einmalig, ≤ 40 je Nacht | Rezepte brechen bei Umbau der Seite (dann greift die bestehende Selbstheilung: nach 7 Tagen Fehler oder 0 Stellen wird die Zuordnung gelöscht, Firma wieder offen, siehe 6.3); Abo-Limit |
| 3 Browser-Rendering (Playwright, `browser_seite.py`) | JavaScript-Listen rendern | 10–30 s je Firma, Actions-Minuten | zerbrechlich, nicht als Nachtweg; hier nur Messgröße „JS vermutet“ |
| verworfen: KI liest jede Nacht alles | | 433 × jede Nacht sprengt jedes Kontingent | |
| verworfen: Abruf von anderer IP / PC des Nutzers | | | Anti-Ziel |
| verworfen: Jobbörse der Bundesagentur als Ersatzquelle | | | CLAUDE.md 3.5 „nur offizielle Karriereseiten“ |

**Gewählt (Nutzer 25.12.): Weg 1 und Weg 2 als Stufen eines Pakets.** Weg 3 wird nicht gebaut; der Messlauf weist den JavaScript-Anteil nur aus, damit der Nutzer später entscheiden kann.

## 6. Festlegungen

### 6.1 Stufe M: Messlauf (einmalig, privat, nur lesend)

- Neues Modul `scraper/erreichbarkeit.py` (öffentliches Repo), Aufruf `python -m scraper.erreichbarkeit messen [--ab N] [--anzahl N]`. Neuer privater Workflow `erreichbarkeit-messung.yml` (nur `workflow_dispatch`, Vorbild `karriere-suche.yml`, **ohne** Claude, Timeout 90 min).
- Eingabe: alle Firmen aus der Datenbank mit `status = 'offen'`, `status_grund = 'Karriereseite nicht gefunden'`, `careers_url` gesetzt (433); nie `data/companies.csv` als Quelle (sonst fehlen die privaten).
- Je Firma höchstens ~12 Anfragen, `robots.txt` beachtet, 1,0 s Abstand; Reihenfolge:
  - **M1 Seite**: `careers_url` laden. Statisch erfassen: Links derselben Firma (`_gleiche_firma`), `JobPosting`/`ItemList` als JSON-LD auf der Seite selbst, `<link rel="alternate" type="application/rss+xml|atom+xml">`, Anbieter im Quelltext (bestehend), JavaScript-Hinweise (sichtbarer Text ohne stellenartige Links; Marker gängiger Frontend-Frameworks; „mehr laden“-Knöpfe) als **Vermutung**.
  - **M2 Stellenlinks ohne Stellenwort-Zwang**: Links desselben Hosts nach gemeinsamem Pfadpräfix gruppieren; aus der größten Gruppe höchstens 3 Adressen laden und mit `_stellenseite` prüfen. Ergebnis: Präfix (Merkmal-Kandidat), Gruppengröße, Treffer.
  - **M2b Unterseite** (Nutzerentscheidung Q1026 am 25.12.): Bestätigt M2 keine Gruppe, wird der erste Link derselben Firma, der nach Stellensuche aussieht (`_SUCHSEITE`, z. B. „Alle Stellen“), zusätzlich geladen (1 Anfrage innerhalb der 12) und dort M1, M2 und M4 wiederholt. Bestätigt die Unterseite Stellen oder zeigt sie mehr Stellenlinks, gelten ihre Belege; JavaScript-Hinweise beider Seiten zählen; ist sie nicht ladbar, bleibt es bei der ersten Seite (Weiterleitung auf ein Portal: Marker `portal-weiterleitung`). Grund: Nur 76 von 418 gespeicherten Karriereadressen sehen selbst nach einer Stellenliste aus.
  - **M3 Sitemap erweitert**: alle `Sitemap:`-Zeilen der `robots.txt` (auch anderer Hosts derselben Firma), dazu `/sitemap.xml`, `/sitemap_index.xml`, `/sitemap-index.xml`, `/sitemaps.xml`, `/sitemap-jobs.xml`, `/jobs/sitemap.xml`, `/karriere/sitemap.xml`; höchstens `MAX_SITEMAPS` Dateien; Stellenadressen per `STELLE`-Regex **oder** Stichprobe von höchstens 5 Adressen auf `JobPosting`.
  - **M4 Blättern**: Blätterlink vorhanden (`liste._blaetterseite`) ja/nein.
  - **M5 Klasse** (genau eine, erste zutreffende): `A sitemap_jobposting` · `B liste_lesbar_heute` (erfüllt alle heutigen Regeln; Kontrollgruppe) · `C liste_ohne_blaettern` · `D liste_ohne_stellenwort` · `E jobposting_auf_liste` · `F feed` · `G anbieter_embed` (Greenhouse/Ashby/… erkannt, Kennung ableitbar) · `H js_vermutet` · `K stellenlinks_ohne_jobposting` (Stellenlinks gefunden, Stichproben tragen kein `JobPosting`; Builder-Check Frage 1) · `I erreichbar_ohne_stellen` · `J fehler_neu` (403/robots/Timeout/404 jetzt).
- Ausgabe: JSON je Firma (Name, Klasse, Belege: Adressen, Präfix, Sitemap, Zähler) und Markdown-Zusammenfassung (Klassen-Zählung, je Klasse bis 5 Beispiel-Firmen) als **Workflow-Artefakt** des privaten Repos (`actions/upload-artifact`, 14 Tage). **Im Log nur Zählungen**, keine Firmennamen. Keine Schreibzugriffe auf die Datenbank.
- Zeitbudget 80 min; bei Ablauf endet der Lauf sauber mit dem Stand; Fortsetzung per `--ab`.
- Abnahme: Claude lädt das Artefakt (`gh run download`), legt den Bericht im privaten Repo ab (`docs-privat/erreichbarkeit-messung-2026-12-xx.md`) und stellt die Klassenverteilung dem Nutzer vor; daraus die Auswahl für W1 (Schwelle: Klassen mit ≥ 15 Firmen werden gebaut, kleinere gehen in W2).

### 6.2 Stufe W1: Leser verbreitern (nach der Messung, öffentliches Repo, PR)

Nur die Erweiterungen, deren Klasse die Schwelle erreicht; jede einzeln testbar:
- **W1a** `_listen_quelle`: Blätterlink nicht mehr Pflicht, wenn ≥ 3 bestätigte Stellenseiten vorliegen (`liste.stellenlinks` liest dann nur die Startseite; `MAX_SEITEN` unverändert). **Schutz vor Teillisten** (Builder-Check Frage 2): nicht aktivieren, wenn die Seite auf weitere Seiten hindeutet, denen der Adapter nicht folgen kann („mehr laden“-Knopf, Blättern per JavaScript, Pfad-Blättern wie `/seite/2` oder `/page/2`, angezeigte Stellenzahl größer als die gefundenen Links); `liste._blaetterseite` lernt Pfad-Blättern (`/seite/N`, `/page/N`); sieht der Adapter Anzeichen weiterer Seiten, meldet er `vollständig=False`, damit `run.py` nichts schließt.
- **W1b** Merkmal aus dem **gemeinsamen Pfadpräfix** der bestätigten Stellenlinks statt aus dem Stellenwort; Schutz: Mindestlänge, nie `/` allein, nie der Pfad der Liste selbst, Treffer müssen ≥ 3 und ≤ 2.000 sein; `liste._ext_id` muss mit dem Präfix eindeutige Kennungen liefern (prüfen, sonst Kennung = Pfad ohne Präfix).
- **W1c** `_sitemap_quelle`: die weiteren Standardnamen aus M3; Sitemaps anderer Hosts derselben Firma; Stichproben-Bestätigung (≤ 5 Abrufe) statt Regex-Zwang.
- **W1d** `JobPosting`/`ItemList` auf der Listenseite selbst → `liste`-Kandidat mit Merkmal aus den `url`-Feldern.
- **W1e** Feed nur, wenn Klasse F ≥ 20 Firmen: neuer Adapter `feed` (RSS/Atom → Stellen mit Titel, Adresse, Ort), sonst W2.
- **W1f** Greenhouse/Ashby-Einbettung → Board-Kennung aus Script-/iframe-Adresse (`portal_links` erweitern); betrifft heute 9 + 2 Firmen.
- Jede Erweiterung: Unit-Tests mit Fixtures (echte Seiten gekürzt, nur öffentliche Firmen), `pruefe_offline.py` grün; Entscheidung aktiv/nicht trifft wie bisher `_probe()` mit dem echten Adapter.
- Ausrollen: PR → Sperrprüfung → Merge (Klick) → **`LESERVERSION`** erhöhen (neue Konstante nur in `faellig()`, Feld `leser` im Einrichtungsstand; **nicht** `SUCHVERSION`, denn die steckt in `such_hash` und würde die Claude-Websuche für ~800 Firmen neu anstoßen und Abo-Kontingent verbrennen; Builder-Check Frage 5) → öffentliche Firmen nachts in Rangfolge über das bestehende Budget; private Firmen laufen sonntags ohnehin alle (`_db_firmen(nur_neue=False)`, Cron So 21:13 UTC, nächster 27.12.) oder per Handstart `einrichtung.yml` mit `EINRICHTUNG_PRIVAT`. **Gestaffelt mit Platz-Stopp** (Nutzer 25.12., Klickfrage „Tempo“): D8 Teil B (Datenbank verkleinern) vor dem ersten Freischalten; vor jedem Sonntags- oder Handstart Platz messen (`pg_database_size`, WAL, Formel aus dem D8-Ablaufblatt); unter 50 MB frei kein Start, sondern Klickfrage. Danach Zählung aktiver Firmen unter den 433.

### 6.3 Stufe W2: Claude-Rezepte (Rest nach W1, privat)

- Neues `python -m scraper.karriere_rezept` im privaten Workflow `karriere-rezept.yml` (Vorbild `karriere-suche.yml`, mit Claude; nur `workflow_dispatch`, Zeitplan erst nach Klick). **Ein Lauf für öffentliche und private Firmen** (Builder-Check Frage 4): Claude-Token und Datenbank gibt es nur dort; Ergebnisse privater Firmen gehen direkt in die Datenbank, Ergebnisse öffentlicher Firmen als Korrektur-Zeilen ins Workflow-Artefakt, aus dem Claude den öffentlichen PR baut (wie `karriere_suche` öffentlich). `claude_cli.frage` bekommt einen Parameter `modell` (Standard bleibt `haiku`, heute fest in Zeile 32); Rezepte nutzen `sonnet`.
- Kandidaten: Firmen der Klassen H, I und ungelöste C–F nach W1; Bündel ≤ 40 je Lauf; Fortschritt wie `such_hash` (gleicher Hash → nicht wiederholen bis `SUCHVERSION` steigt).
- Eingabe an `claude_cli.frage`: Firmenname, `careers_url`, sichtbarer Text der Seite (≤ 8.000 Zeichen), Links derselben Firma (≤ 300), gefundene Sitemap-Adressen, Messklasse. `websuche=True` erlaubt (z. B. „site:… sitemap jobs“).
- Erlaubte Antworten (JSON, erste Klammer wie Ruling 4 der Linksammlung): `{"ats_typ":"sitemap","ats_id":"<Sitemap#Filter>"}` · `{"ats_typ":"liste","ats_id":"<Liste#Merkmal>"}` · `{"ergebnis":"keine_statische_quelle","grund":"…"}`. Nur Adressen derselben Firma (`_gleiche_firma`), nie Jobportale (`ist_portal`), nie interne JSON-Endpunkte (Anti-Ziel), nie fremde Hosts.
- **Nie direkt speichern**: zuerst `_probe()` mit dem bestehenden Adapter (≥ 1 Stelle mit Titel, Zielschutz wie Einrichtung); nur dann `db.setze_einrichtung` (private Firma) bzw. Korrektur-Zeile für den öffentlichen PR (wie `karriere_suche`). Fehlversuch → `setze_diagnose(name, 'rezept_keine_quelle')`.
- Kosten: ≤ 40 Claude-Aufrufe je Lauf, ~10 Läufe für den Rest; bei Limit-Fehler (`claude_cli._LIMIT`) sauber beenden, nächster Lauf macht weiter. Log ohne Firmennamen. Bricht ein Rezept später, greift die bestehende Selbstheilung (7 Tage Fehler oder 0 Stellen → `careers_url`/`ats_typ`/`ats_id` gelöscht, Firma wieder `offen`, `einrichtung.py` ~704/744); das ist gewollt und gilt für jede Firma. Der Hash ändert sich dadurch, W2 darf einmal erneut versuchen, diesmal ab der Website; die W2-Auswahl verlangt deshalb `careers_url` **oder** `website`.

### 6.4 Stufe K: kleine Systeme (parallel, unabhängig von M–W2)

- **K1 Rechtsprüfung mit Wortlaut** (Helfer, Websuche): Lever (öffentliche „Postings API“), softgarden (Stellen-Feeds), JOIN (öffentliche Stellenliste/Widget): Nutzungsbedingungen, `robots.txt`, Entwickler-Doku zitieren; Abgleich mit Q76/11a; je System eine Klickfrage.
- **K2 Adapter** je freigegebenem System nach Vorbild `scraper/ats/recruitee.py`/`personio.py`: Funktion `hole_stellen(ats_id, bekannte, verworfen)`, Register in `scraper/ats/__init__.py`, Erkennung in `portal_art`/`erkenne_portal` (heute landen sie als `portal_nicht_unterstuetzt`), Tests mit Fixtures. Danach müssen die 20 Firmen zurück in die Einrichtung: Sie stehen auf `portal_nicht_unterstuetzt`, und `_db_firmen` lädt nur `offen` (`einrichtung.py:792`, Builder-Check); deshalb lädt `_db_firmen` künftig zusätzlich Firmen mit `portal_nicht_unterstuetzt`, deren `status_grund` jetzt im Adapter-Register steht (2 Zeilen). Öffentliche Firmen aus `companies.csv` werden über `faellig()` (`LESERVERSION`) fällig.

### 6.5 Reihenfolge, Halte, Erfolgsmaß

1. M bauen (Modul + privater Workflow) → **Klick: Handstart** → Bericht → **Klick: W1-Auswahl**.
2. D8 Teil B abschließen (eigenes Ablaufblatt) → W1 bauen → PR → **Klick: Merge** (`LESERVERSION` im selben PR) → Einrichtung gestaffelt (Sonntag 27.12. oder Handstart, je mit Platz-Messung; unter 50 MB frei: Stopp und Klickfrage) → Zählung.
3. W2 bauen → **Klick: erster Handstart** → nach Prüfung von 5 Rezepten **Klick: Zeitplan**.
4. K1 ab sofort parallel (Helfer), K2 nach Klick je System.

Erfolgsmaß je Stufe: `select count(*) from companies where status = 'aktiv'` unter den 433 Namen (Liste aus dem Mess-Artefakt), vorher 0. Ergebnis und Rest je Klasse ins HANDOFF (höchstens 3 Zeilen) und STATUS.

## 7. Was der Bauer entscheidet

Funktionsschnitt und Dateinamen innerhalb der genannten Module; genaue Präfix-Heuristik (W1b) und Stichprobengrößen innerhalb der Obergrenzen; Artefaktformat; Fixture-Auswahl; Test-Reihenfolge; Wortlaut des Claude-Prompts (W2) im Rahmen von 6.3; ob M2/M3 Hilfsfunktionen aus `einrichtung.py` wiederverwenden oder dorthin ziehen (keine Doppelung).

## 8. Nicht geprüft, Risiken

- Stellenseiten ohne `JobPosting` (Klasse K) kann kein Adapter dieses Pakets lesen; liegt ihr Anteil nach M bei ≥ 15 % der 433, folgt eine Klickfrage zu einem eigenen Paket (generischer Detailleser).
- Mehr aktive Firmen = mehr Stellen in der Datenbank (Größe je Stelle nicht gemessen); deshalb Platz-Stopp (6.2) und D8 Teil B zuerst.
- Anteil JavaScript-Listen (Klasse H) ist bis M unbekannt; ist er groß, bleibt nach W1+W2 ein Rest, für den nur Weg 3 oder Verzicht bleibt.
- Claude-Abo-Limit und Ausfälle der privaten Läufe (P164) verzögern W2.
- Budget des Sonntagslaufs reicht vielleicht nicht für alle 433 in einer Nacht → mehrere Wochen oder Handstart.
- `liste`-Adapter: Verhalten von `_ext_id`/`MAX_SEITEN` mit Präfix-Merkmalen nicht geprüft (W1b prüft es).
- Workflow-Artefakte des privaten Repos sind nur für Repo-Mitglieder sichtbar; das reicht, solange das Repo privat bleibt.
- Zahlen in 2.1 sind der Live-Stand vom 25.12.; der Nachtbericht `data/karriereseite_nicht_gefunden.md` im Repo ist vom 10.12. und veraltet.

## 9. Builder-Check 25.12. (Helfer, Sonnet) und Antworten

1. Stellenseiten ohne `JobPosting` → neue Messklasse K; Lesen außerhalb dieses Pakets (Claude-Festlegung, Risiko in §8).
2. Teillisten ohne Blättern → Schutzregel in W1a (Claude-Festlegung).
3. Lauf- und Platzgrenze → **Nutzer: gestaffelt mit Platz-Stopp**, D8 Teil B zuerst (6.2, 6.5).
4. W2 auch öffentlich → ja, ein privater Lauf für beide, öffentliche Ergebnisse als Korrektur-Zeilen (Claude-Festlegung).
5. `SUCHVERSION` würde Claude-Websuche neu auslösen → eigene `LESERVERSION` (Claude-Festlegung).
Korrigiert: K2 (`portal_nicht_unterstuetzt` wird von `_db_firmen` nicht geladen), private Firmen sonntags ohnehin alle, Selbstheilung löscht die Zuordnung nach 7 Tagen, `frage()` fest `haiku`, Sonntag ist der 27.12.
