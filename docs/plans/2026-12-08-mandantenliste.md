# Abgleich mit der offenen Mandantenliste – Entwurf und Umsetzungsplan

Stand 08.12.2026 (Claude). **Entwurf zur Freigabe, noch kein Code.**

## Ziel

Offene Firmen (keine Karriereseite, kein ATS gefunden) bekommen ihr Board bei einem **schon unterstützten** ATS
(Greenhouse, Ashby, Personio, Recruitee), indem wir sie mit einer offenen Liste von ATS-Mandanten abgleichen
(Mandant = Firmenbereich in einem ATS, z. B. `firma.jobs.personio.de`). Das dient dem Oberziel „jede gelistete Firma
wird ausgelesen“ und erreicht auch Firmen ohne bekannte Website, an denen die Einrichtung schon beim ersten Schritt scheitert.

## Bezug auf Entscheidungen

- **Q643 (07.12.2026):** „Plan ausarbeiten (Empfohlen)“: Abgleich + Gegenprobe gegen Namensvettern, Lauf nur auf
  GitHub Actions, kostenlos, kein neues Konto. Dieser Plan ist die Antwort darauf.
- Teil C (Karriere-Suche): öffentliche Funde nur als Korrekturzeilen per PR, private Funde nur in die DB; Q634: ohne
  bekannte Website nur mit Gegenprobe über Firmennamen auf Seite/Impressum.
- Q411: Einrichtungsdaten werden nachts automatisch übernommen; Korrekturzeilen kommen weiter nur per PR.
- CLAUDE.md 3.5/3.8/9/10: nur offizielle ATS-Schnittstellen, robots.txt, ≤ 1 Anfrage/s je Domain, eindeutiger
  User-Agent, keine Live-Abrufe vom Nutzer-PC, Tests offline mit gespeicherten Antworten.

## Ausgangsmessung (07.12., lokal, nur Liste, kein Firmenabruf)

Liste `storesignalhq/ats-job-boards`, CC BY 4.0, 31.647 Boards auf 12 ATS (4 MB). Davon bei unterstützten ATS:
Greenhouse 5.591, Ashby 3.440, Personio 2.974, Recruitee 2.133 (zusammen 14.138 Zeilen, ≈ 1,8 MB).
Spalten: `ats, slug, company_name, open_jobs, board_url, api_url`; **keine Firmen-Domain, kein Länderfeld.**

| Gruppe | nicht aktiv | Namenstreffer | davon unterstütztes ATS |
|---|---|---|---|
| öffentlich | 354 | 23 | 11 |
| privat | 961 | 202 | 154 |

Exakter Vergleich normalisierter Namen; Fehltreffer-Quote unbekannt. Die Trefferliste mit Namen bleibt lokal.

## Der menschliche Weg (Maßstab für jeden Schritt)

1. **Erst filtern:** Nur meine offenen Firmen nehmen, und in der fremden Liste nur die vier ATS, die ich auslesen kann.
2. **Dann nachschlagen:** Für jede offene Firma den Namen in der Liste suchen, ohne Rechtsform; kurze oder
   allgemeine Namen („Group“, „Jobs“) gar nicht erst suchen.
3. **Nur bei Treffer etwas öffnen:** die Board-Seite beim ATS. Steht dort ein Link auf die Website, die ich für die
   Firma kenne (Logo, Impressum, Stellenlinks auf der Firmendomain)? Dann gehört das Board zur Firma.
   Steht dort das Impressum einer anderen Firma: Namensvetter, weg damit.
4. **Hat das Board Stellen in Deutschland/remote?** Wenn nicht, nicht eintragen (Auslandstochter oder totes Board).
5. **Gehört das Board schon einer anderen Firma bei mir?** Dann nicht doppelt eintragen.
6. **Eintragen:** öffentliche Firma per Korrekturzeile mit Quelle, private Firma direkt in der Datenbank.
   Unklare Fälle lege ich zur Seite, statt zu raten.

Die Pipeline unten macht genau das, in dieser Reihenfolge: Filtern und Abgleich laufen rein lokal im Runner;
abgerufen werden nur Board-Seiten der Kandidaten (≈ 165, nicht 14.000).

## Entwurf

### 1. Bezug und Aktualisierung der Liste

- **Download im Workflow** (empfohlen, Frage F1): `curl -fsSL --max-filesize 20M` von `raw.githubusercontent.com`
  (öffentlich, anonym, keine Firmenseite). Nichts davon kommt ins Repo; der Runner verwirft die Datei nach dem Lauf.
  Pfad der Datei im fremden Repo in Schritt 1 bestätigen (lokal hieß sie `boards.csv`).
- Die Datei ist **Fremddaten**: nur mit dem `csv`-Modul lesen, Spalten `board_url`/`api_url` ignorieren. Die
  Board-Adresse bauen wir selbst aus `ats` + `slug` nach festen Mustern und prüfen sie mit `erkenne_portal`
  (Greenhouse, Ashby, Personio) bzw. dem vorhandenen Recruitee-Muster (`[a-z0-9-]+.recruitee.com`) aus `einrichtung.py`.
  Ungültige Slugs fallen still weg.
- **Rhythmus:** Die Liste wird monatlich aktualisiert. Der Workflow startet nur von Hand (wie Teil C, Halt C);
  ob er monatlich geplant läuft, entscheidet der Nutzer nach dem ersten Schreiblauf (F4).
- **Kein Lauf-Gedächtnis:** Jeder Lauf prüft alle offenen Firmen neu. Begründung: Der Abgleich ist lokal und billig,
  abgerufen werden nur ≈ 165 Kandidaten. Ein eigener Suchstand würde Teil Cs `firmen_diagnose.suche` mitbenutzen und
  dessen Codes überschreiben können. Alternative „Suchstand je Listenstand“ verworfen: mehr Code für wenige gesparte Abrufe.
- **Namensnennung CC BY 4.0:** jede öffentliche Korrekturzeile trägt in `quelle`
  „ATS-Mandantenliste storesignalhq/ats-job-boards (CC BY 4.0), abgerufen JJJJ-MM-TT; Beleg: <Adresse>“;
  zusätzlich ein Eintrag auf der vorhandenen Seite „Quellen“ (Q433/Q434), falls sie Nicht-Ranglisten ohne
  Codeänderung aufnimmt, sonst eine Zeile in der README.

### 2. Abgleichregeln

- **Nur offene Firmen:** `karriere_suche.kandidaten()` wiederverwenden (ohne `_suchstand`, damit der Teil-C-Hash nicht
  filtert). Zusätzlich weg: Firmen mit eigener Quellenkorrektur in `firmen_korrekturen.csv` (`_quellenkorrekturen`),
  sonst konkurrieren zwei Korrekturen.
- **Nur unterstützte ATS:** `greenhouse, ashby, personio, recruitee` (= Schlüssel von `ADAPTER` ohne
  sitemap/liste/phenom). SmartRecruiters, Teamtailor, Workable usw. werden nicht geschrieben (Schritt 1 zählt sie nur).
- **Normalisierung:** vorhandenes `_kern()` aus `scraper/quellen/websites.py` (entfernt Rechtsformen wie GmbH, AG,
  SE, KG, Inc., Ltd., Holding, Group), dann `casefold`, Umlaute → ae/oe/ue/ss (Slugs sind ASCII), nur Buchstaben und
  Ziffern. Verglichen wird gegen `company_name` **und** `slug` (Bindestriche raus).
- **Exakt gleich, keine unscharfe Suche.** Schlüssel < 4 Zeichen oder in `einrichtung._GENERISCH` → kein Abgleich.
- **Eindeutigkeit:** Ein Board passt auf mehrere unserer Firmen, oder eine Firma auf mehrere Boards, die beide die
  Gegenprobe bestehen → Sichtprüfung, nie raten.

### 3. Gegenprobe gegen Namensvettern

Abgerufen wird nur, was Actions fair abrufen darf: die Board-Seite beim ATS (eine Anfrage) und die Stellen über den
vorhandenen Adapter (dieselbe Probe wie in der Einrichtung). Alles über `http.hole` mit `zielschutz`/`pruefe_ziel`,
robots.txt, 1 Anfrage/s je Domain, `USER_AGENT`. Keine Jobportale (`http.ist_portal`), Sperrhosts der Firma gelten.

**Belege aus den Board-Daten** (Richtung Board → Firma, denn den Weg Website → Board hat die Einrichtung schon erfolglos versucht):
- Links und Quelltext-Adressen der Board-Seite (`_Links`, `_quelltext_adressen`): Logo-/„Zur Website“-Link, Impressum.
- Stellenadressen aus dem Adapter (`url`): Greenhouse `absolute_url` und Recruitee `careers_url` liegen oft auf der Firmendomain.

**Einstufung** (bekannte Website = `companies.csv`/DB, sonst wie Teil C über `websites_zu_namen`/Wikidata ergänzt):

| Ergebnis | Bedingung |
|---|---|
| **Treffer** | Bekannte Website vorhanden **und** mind. ein Beleg mit `_gleiche_firma(website, beleg)`, **und** kein fremdes Impressum, **und** Probe `aktiv` (Stellen in DE/remote, `_probe`), **und** (ats_typ, ats_id) gehört noch keiner anderen Firma |
| **Verworfen** | Impressum-Link auf einer fremden Domain (Regel wie bei den Marken-Adressen in `_finde_portal_geprueft`); Probe nicht `aktiv` (keine DE-Stellen, Fehler, robots, 403); Board schon bei einer anderen Firma |
| **Sichtprüfung** | Keine Belege in beide Richtungen; mehrdeutig (siehe 2.); keine Website bekannt (siehe F2) |

- Warum die Probe *vor* dem Schreiben: Ein falsches Board ohne DE-Stellen würde nachts `keine_stellen_de` setzen,
  und dieser Code sperrt die Firma für Teil C (`kandidaten()` überspringt ihn).
- **Ohne bekannte Website** (F2, empfohlen): Die vom Board verlinkte Domain ist Kandidat; Treffer nur, wenn deren
  Impressum den vollen Firmennamen trägt (`_name_auf_seite`, wie Q634 in `belegt()`). Das ist der einzige Abruf
  auf einer Firmendomain, je Kandidat höchstens zwei Seiten.

### 4. Datenfluss

- **Öffentlich:** Treffer → Korrekturzeilen `careers_url`, `ats_typ`, `ats_id` (bei F2-Treffern zusätzlich `website`)
  mit Quelle (siehe 1.) → PR auf Zweig `mandantenliste`, nur `data/firmen_korrekturen.csv` geändert (gleicher
  Prüfschritt wie `karriere-suche.yml`). Nach Merge: neuer **Korrektur-Hash** → `faellig()` → Nachtlauf ruft
  `richte_ein(f, ats_korrektur=…)` → `_probe` → `aktiv`. `ats_typ/ats_id` werden mitgeschrieben, weil
  `erkenne_portal` Recruitee-Links nicht direkt erkennt. Sichtprüfungsfälle öffentlicher Firmen stehen nur im PR-Text.
- **Privat:** wie Teil C `db.setze_einrichtung(name, {careers_url, status: 'offen', status_grund: ''})`
  (bei F2 auch `website`); gab es Sperrhosts, vorher `speichere_suchstand(..., gesperrte_hosts)` wie Teil C.
  Der nächste Nachtlauf (`_db_firmen`, `nur_neue`, leerer Grund) richtet ein. Ausgabe und Logs nur Zahlen;
  private Schritte laufen in `redirect_stdout` wie `_db_firmen`. Private Sichtprüfungsfälle: F3.
- **„Erster Halter gewinnt“** (`db.sync_companies`): Vor dem Schreiben alle belegten (ats_typ, ats_id) aus
  `companies.csv` und `db.db_firmen()` sammeln; ein schon belegtes Board ist „verworfen“. Sonst würde die Dateizeile
  nachts übersprungen bzw. die DB mit 409 ablehnen.
- **Schreibcode teilen statt kopieren:** Den Schreibblock aus `karriere_suche.main` (CSV anhängen / DB setzen)
  in eine Funktion `uebernehmen(modus, funde, quelle, …)` herausziehen und von beiden Läufen nutzen. Teil-C-Tests
  bleiben unverändert grün. Alternative „neues Modul kopiert die 20 Zeilen“ verworfen: zwei Stellen für dieselbe Regel.
- **Neue Dateien:** `scraper/mandanten.py` (laden, abgleichen, Gegenprobe, Modi `messen|oeffentlich|privat`),
  `.github/workflows/mandantenliste.yml` (nur `workflow_dispatch`, Gruppe `firmen-dateien`, startet nicht, solange
  Zweig `karriere-suche` oder `mandantenliste` offen ist, sonst Konflikte in derselben CSV).

## Schritte (jeder einzeln testbar)

**Schritt 1 – Messung der Fehltreffer-Quote (nur Zahlen, schreibt nichts).**
- Dateien: `scraper/mandanten.py` (nur Modus `messen`), `.github/workflows/mandantenliste.yml` (nur `messen`,
  Berechtigung `contents: read`), `tests/test_mandanten.py`, kleine Fixtures (Board-HTML mit eigenem/fremdem
  Impressum; Jobs aus vorhandenen `greenhouse_helsing.json`, `ashby_taktile.json`, `personio_plato.xml`).
- Ablauf auf Actions: Liste laden → Abgleich → Gegenprobe → Ausgabe je Gruppe und ATS:
  Kandidaten, Treffer, Verworfen (je Grund), Sichtprüfung, Anteil mit Beleg je ATS.
- **Kalibrierung an bekannter Wahrheit:** dieselbe Namenssuche für *aktive* Firmen mit bekanntem (ats_typ, ats_id).
  Ein Namenstreffer auf ein **anderes** Board ist ein sicherer Namensvetter. Gezählt wird: wie oft der Name auf
  ein fremdes Board zeigt (Fehltreffer-Quote der Namenssuche) und wie viele davon die Gegenprobe korrekt verwirft
  (Stichprobe ≤ 50 Abrufe). Das ist die gesuchte Fehltreffer-Quote, ohne Handprüfung.
- Öffentliche Treffer dürfen mit Namen und Board in der Job-Zusammenfassung stehen (Namen sind ohnehin öffentlich)
  → Sichtkontrolle der ≤ 11 Fälle. Private: nur Zahlen.
- Tests: Normalisierung (Rechtsform, Umlaut, Slug mit Bindestrich, kurze/generische Namen), nur offene Firmen,
  nur 4 ATS, Slug-Validierung (`../`, Sonderzeichen, Fremd-Host), alle drei Einstufungen, Mehrdeutigkeit,
  Halter-Konflikt, Kalibrierungszählung; Modus `messen` ruft keine Schreibfunktion (Fake-DB), CSV unverändert,
  Ausgabe ohne private Namen (`capsys`).
- Prüfung: `pytest` grün; Workflow einmal von Hand auf Actions; **Halt: Nutzer sieht die Zahlen** und
  beantwortet F5/F6, bevor Schritt 2 beginnt.

**Schritt 2 – Schreibcode aus Teil C herausziehen (ohne Verhaltensänderung).**
- Dateien: `scraper/karriere_suche.py` (Funktion `uebernehmen`), keine neuen Tests nötig.
- Prüfung: `tests/test_karriere_suche.py` unverändert grün.

**Schritt 3 – Öffentlicher Schreibmodus.**
- Dateien: `scraper/mandanten.py` (Modus `oeffentlich`), Workflow um Modus + PR-Schritt (aus `karriere-suche.yml`).
- Tests: Zeilen `careers_url/ats_typ/ats_id` mit CC-BY-Quelle angehängt, vorhandene Zeilen unverändert;
  Korrektur-Hash ändert sich → `faellig()` wahr; `richte_ein` mit gespeicherter Probe → `aktiv`
  (über vorhandene Muster in `tests/test_einrichtung_korrekturen.py`).
- Prüfung: ein Lauf auf Actions → PR nur mit `data/firmen_korrekturen.csv`; Nutzer prüft und merged; nach dem
  nächsten Nachtlauf sind die Firmen `aktiv` in `companies.csv`.

**Schritt 4 – Privater Schreibmodus.**
- Dateien: `scraper/mandanten.py` (Modus `privat`).
- Tests: Fake-DB erhält `setze_einrichtung` mit Board-Adresse und leerem Grund; Sperrhosts werden vorher gesichert;
  Halter-Konflikt schreibt nichts; Ausgabe nur Zahlen.
- Prüfung: Lauf auf Actions; nach dem nächsten Nachtlauf Zahl privater aktiver Firmen gestiegen (nur Zahl, über
  Admin-Ansicht oder Nachprüfabfrage).

**Schritt 5 – Doku.** Namensnennung (Quellen-Seite oder README), `docs/STATUS.md`, `docs/ENTSCHEIDUNGEN.md`
(Antworten F1–F6), Codex-Warteschlange falls Codex etwas umsetzen soll.

## Antworten F1–F6 (08.12.2026) und Umsetzung

Der Nutzer hat am 08.12. geantwortet; die Antworten gelten und ändern den Plan an einer Stelle (F5).

- **F1 (Download im Workflow):** umgesetzt (`curl -fsSL --max-filesize 20 MB`, Datei nur auf dem Runner).
- **F2 (ohne Website Impressum-Gegenprobe):** umgesetzt (Q634-Regel in `einstufen`); bei Treffern ohne bekannte Website
  schreibt der Lauf zusätzlich `website` (die geprüfte Domain).
- **F3 (Q661):** private Sichtprüfungsfälle werden nur gezählt, nichts gespeichert.
- **F4 (Q662):** nur von Hand (`workflow_dispatch`), kein Zeitplan.
- **F5 (Q663), Abweichung vom Plan:** öffentliche Treffer werden **automatisch übernommen**, nicht erst nach Prüfung durch
  den Nutzer. Umsetzung wie Q411 in `einrichtung.yml`: PR auf Zweig `mandantenliste`, Offline-Tests (`pruefe_offline`)
  aus dem vertrauenswürdigen main-Stand mit nur der Korrekturdatei vom Vorschlag, dann `scraper.uebernahme` (akzeptiert
  jetzt `data/firmen_korrekturen.csv`, aber nur angehängte Zeilen bekannter Firmen mit gültigen Adressen/ATS-Angaben und
  nichtleerer Quelle), dann `gh pr merge --merge --match-head-commit`; bei Fehlschlag Kommentar, PR bleibt offen.
  Danach wird der Zweig gelöscht (sonst blockiert die Startsperre). Das Risiko, das die Alternative vermied (Namensvetter
  ohne Blick des Nutzers), tragen die Gegenprobe und Claudes anschließende Nachprüfung aller Treffer.
- **F6 (Q664):** private Treffer direkt in die Datenbank (`setze_einrichtung`: `careers_url`, `status offen`, leerer Grund;
  bei Website-Fund auch `website`), Sperrhosts vorher per `speichere_suchstand` (Code `websuche_treffer`, wie Teil C).
  Ausgabe nur Zahlen. Claude prüft alle Treffer danach blind nach.

Schritt 2 ist `karriere_suche.uebernehmen`, Schritte 3/4 sind die Modi `oeffentlich`/`privat` in `scraper/mandanten.py`;
Workflow: Eingabe `modus` (messen | oeffentlich | privat), Berechtigung nur im Job `oeffentlich` erhöht.
Namensnennung: Spalte `quelle` jeder Korrekturzeile und README (die Seite „Quellen“ nimmt Nicht-Ranglisten nur mit Codeänderung auf).

## Risiken

- **Namensvetter mit gleicher Marke, anderer Endung:** `_gleiche_firma` akzeptiert `marke.de` ~ `marke.com`. Eine
  fremde Firma mit gleicher Marke würde durchrutschen. Gemildert durch Probe (DE-Stellen) und Kalibrierung.
- **Auslandstochter mit einzelnen DE-Remote-Stellen** besteht alle Proben. Gleiche Lage wie heute beim Tochterportal-Problem;
  die wöchentliche Firmen-Stichprobe fängt solche Fälle.
- **Board-Seiten ohne Links** (Ashby rendert per JavaScript): dann bleibt nur „Sichtprüfung“. Schritt 1 misst den
  Beleg-Anteil je ATS; ist er bei einem ATS fast null, ist der Ertrag dort klein, nicht falsch.
- **Fremddatei:** Größe begrenzt, nur CSV-Parser, Adressen selbst gebaut; Lizenz kann sich ändern → bei jedem
  Workflow-Update die LICENSE-Datei von Hand ansehen.
- **Private Namen:** nur DB; Logs nur Zahlen; Test sichert das ab.
- **Gleichzeitige PRs auf dieselbe CSV:** Startsperre im Workflow (siehe 4.).
- **Nutzer-Risiko:** keins vom PC; alle Abrufe auf Actions mit Runner-IP, nur ATS-Hosts (+ bei F2 Impressumsseiten).

## Nicht-Ziele

- SmartRecruiters-, Teamtailor-, Workable-Adapter (eigenes Paket; 9 öffentliche + 16 private Namenstreffer bei SmartRecruiters
  sind dafür ein Argument, aber nicht Teil dieses Plans).
- DNS-Spuren (CNAME-Abfragen), Common-Crawl-Index, Web Data Commons, Wikidata-Eigenschaft P10311.
- Unscharfe Namenssuche (Fuzzy-Matching), weitere Listen (`7bshiup/ats-career-boards` u. a.).
- Eigener Suchstand/Gedächtnis je Firma, Admin-Oberfläche für Sichtprüfung, geplanter Zeitplan (erst nach F4).
- Recruitee in `erkenne_portal` aufnehmen (nicht nötig, da `ats_typ/ats_id` mitgeschrieben werden; privat erkennt
  die Einrichtung das Board über das vorhandene Recruitee-Muster; Schritt 1 zählt, ob das trägt).

## Offene Fragen an den Nutzer

Jede Frage einzeln als Klickfrage stellen; Vorgeschichte: Q643 „Plan ausarbeiten“, dies ist der Plan dazu.

**F1 – Wie kommt die Liste in den Lauf?**
- **Download im Workflow bei jedem Lauf (Empfohlen):** nichts Fremdes im Repo, immer aktueller Stand.
- Gefilterter Auszug im Repo (≈ 1,8 MB, 4 ATS): nachvollziehbar und offline testbar, aber monatlich große Diffs.
- Download eines festgehaltenen Stands (Commit-Kennung im Code): reproduzierbar, aber jede Aktualisierung braucht einen PR.

**F2 – Firmen ohne bekannte Website?**
- **Impressum der vom Board verlinkten Domain prüfen (Empfohlen):** wie Q634; erreicht die Firmen, für die der Plan am meisten bringt.
- Nur Sichtprüfung: kein Abruf auf Firmendomains, aber diese Firmen bleiben offen.
- Ganz weglassen.

**F3 – Private Sichtprüfungsfälle?**
- **Nur zählen (Empfohlen):** nichts Privates gespeichert; nach der Messung neu entscheiden.
- In `firmen_diagnose` als „Mandant prüfen“ vormerken: braucht später eine Anzeige für den Admin.

**F4 – Wie oft läuft der Abgleich?**
- **Nur von Hand (Empfohlen):** wie Teil C; Zeitplan erst nach dem ersten guten Schreiblauf.
- Monatlich nach dem Listen-Update geplant.

**F5 – Öffentliche Treffer übernehmen?**
- **PR wie Teil C, Übernahme nur nach Prüfung durch dich (Empfohlen).**
- Automatische Übernahme wie die Einrichtungsdaten (Q411): schneller, aber ohne Blick auf Namensvettern.

**F6 – Private Treffer schreiben?**
- **Direkt in die DB wie Teil C (Empfohlen):** nachts eingerichtet; Boards ohne Stellen fallen über die Selbstheilung zurück, ein falsches Board mit DE-Stellen nicht.
- Erst nach Admin-Sichtung: sicherer, braucht aber eine Ansicht, die es noch nicht gibt.
