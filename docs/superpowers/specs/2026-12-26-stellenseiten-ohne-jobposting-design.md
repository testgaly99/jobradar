# Stellenseiten ohne JobPosting lesen (Entwurf, Teilplan 2 des Pakets Erreichbarkeit)

Stand 26.12.2026 15:2x Berlin, Claude. Entscheidungen Q1053 (W1 = Hebel 1), Q1060 (Mindestanforderung), Q1061 (Bauweise A), Q1062 (ohne Ort). Vorgänger: `2026-12-25-erreichbarkeit-design.md` (§8 sah diesen Leser als eigenes Paket vor, Schwelle 15 %; gemessen 50 %).

## 1. Absicht und Warum

Nutzerauftrag 25.12.: „Es ist inakzeptabel, dass 1100 Firmen nicht abgerufen werden.“ Der Messlauf (417 Firmen, 397 Karriereseiten, Bericht privat `docs-privat/erreichbarkeit-messung-2026-12-26.md`) zeigt: **200 Firmen veröffentlichen ihre Stellenadressen in der Sitemap (25.118 Adressen), aber die Seiten tragen kein `JobPosting`** (JSON-LD/Microdata). 156 davon gehören zu den 304 heute unlesbaren Firmen (Klassen H/I). Der heutige Sitemap-Leser (`scraper/ats/sitemap.py`) wirft solche Seiten weg (`KeinJobPosting`) und merkt sie 90 Tage als verworfen; die Einrichtung (`scraper/einrichtung.py`) erkennt eine Sitemap-Quelle nur, wenn 2 von 4 Stichproben `JobPosting` tragen (`_bestaetigt` → `_stellenseite`). Deshalb werden diese Firmen nie aktiv.

**Der menschliche Weg** (Memory `simpelste-loesung-zuerst`): Ein Mensch öffnet die Seite, liest die große Überschrift als Titel, sucht den Ortsnamen, liest den Text darunter und erkennt am „Jetzt bewerben“, dass es eine Stelle ist. Genau das macht der neue Rückfall.

## 2. Ziele, Nicht-Ziele, Anti-Ziele

**Ziele**
- Z1 Der Sitemap-Leser liest eine Stellenseite ohne `JobPosting`, wenn sie eine Überschrift und ein Bewerbungs-Signal hat (Q1060); Ort darf fehlen.
- Z2 Die Einrichtung bestätigt eine Sitemap-Quelle (und eine Listen-Quelle) mit derselben Prüfung, damit die 200 Firmen aktiv werden.
- Z3 Alle heute nicht aktiven Firmen werden einmal neu eingerichtet (öffentlich und privat), verteilt über die Nächte.
- Z4 Stellen ohne Ort bleiben erhalten, wenn die Seite deutsch ist oder die Firma ihren Sitz in Deutschland hat (Q1062); sonst wie bisher „Ausland“.
- Z5 Fehltreffer (Blog, Teamseite, Suchseite) landen nicht als Stelle in der Datenbank.

**Nicht-Ziele**
- Kein neuer `ats_typ`, keine neue Spalte, keine Änderung an Website oder Datenbankschema.
- Kein Zurücksetzen der 220.255 verworfenen Seiten (313 Firmen, seit 05.12.); sie laufen nach 90 Tagen aus (Q850 gegen Abrufwellen).
- Keine JavaScript-Seiten (Klasse H ohne Sitemap-Stellen), keine Portal-Adapter, keine Ursachenanalyse 403/Timeout (eigene Pakete).
- Keine KI beim Lesen (CLAUDE.md 3.2/3.4).

**Anti-Ziele** (wäre ein Fehlschlag, auch wenn es läuft)
- Eine Welle von Abrufen oder eine Verlängerung des Täglichen Laufs über sein Budget.
- Firmen, die bisher sauber per `JobPosting` gelesen wurden, liefern plötzlich schlechtere Felder (der Rückfall darf nur greifen, wenn kein `JobPosting` da ist).
- Private Firmennamen oder Listennamen im öffentlichen Repo (Sperrprüfung).

## 3. Rahmenbedingungen

- Abrufe nur auf GitHub Actions, ≤ 1 Anfrage/s je Host, `robots.txt`, eindeutiger User-Agent; nie vom Nutzer-PC (CLAUDE.md 3.5, 3.8).
- `MAX_NEU = 300` neue Seiten je Firma und Nacht bleibt (Aldi Nord 1.322 Adressen → 5 Nächte).
- Tests nur mit gespeicherten oder synthetischen Seiten, kein Netz; Suite über `.pruefung/suite.py`.
- Platz: Datenbank 575 MB bei Grenze 450 MB (D8 Teil B offen). Die Textkürzung ab 0,45 GB (Q983) greift bereits; neue Stellen entfernter Firmen verlieren also ihren Text, bis D8 Teil B durch ist. Das ist bekannt und kein Blocker (Nutzer: Erreichbarkeit hat Vorrang).
- Einrichtung: Budget 285 min je Nacht, werktags nur neue Firmen, sonntags alle offenen; `faellig` macht nicht aktive Firmen fällig, sobald `SUCHVERSION` steigt.

## 4. Bauweisen

- **A (gewählt, Q1061): bestehenden Sitemap-Leser erweitern.** `_jobposting` wirft `KeinJobPosting` → neuer Rückfall `stelle_aus_html` liest Überschrift, Bewerbungs-Signal, Ort, Text aus dem HTML. Einrichtung und Listen-Leser nutzen dieselbe Funktion. Kleinste Änderung, ein Leser, keine neuen Dateien in `data/`.
- **B: eigener Leser `seite`.** Getrennt auswertbar, aber Einrichtung, `companies.csv`, Datenbank und Tests müssten zwei Quellenarten kennen; doppelte Sitemap-Logik.
- **C: KI liest die Seite.** Verworfen: Scraping ohne KI (Regel), 25.000 Seiten sprengen das Groq-Kontingent.

## 5. Festlegungen

### 5.1 Rückfall im Sitemap-Leser (`scraper/ats/sitemap.py`)

- Neue Funktion `stelle_aus_html(seite, url) -> dict | None` (öffentlich, weil `liste.py` und `einrichtung.py` sie nutzen). Sie liefert dieselben Felder wie `_stelle` (ext_id setzt der Aufrufer): `titel, ort, remote, url, beschreibung_kurz, text, abschnitte, abteilung='', arbeitsmodell, arbeitsorte=[], vertragsart` plus zwei neue Schlüssel nur für die Filterung: `ort_unbekannt: bool` und `sprache: 'de' | 'en' | ''`.
- **Titel:** erste `<h1>`, die nicht zu einem Cookie-Banner gehört (Muster wie `browser_seite.py:22`: „privacy“, „cookie“, „consent“, „datenschutz“), sonst `og:title`, sonst `<title>`; Firmen- und Rubrikanhänge nach ` | `, ` – `, ` - ` abschneiden, wenn der Rest ≥ 8 Zeichen hat. Leerer Titel → `None`.
- **Bewerbungs-Signal (Pflicht, Q1060):** im HTML ein Link oder Knopf mit Text oder `href`, der auf `bewerb|apply|candidatar|postuler|jetzt-bewerben|application` passt, **oder** ein `<form>`, dessen `action` darauf passt. Fehlt es → `None` (Seite wird wie heute verworfen).
- **Ort (drei Zustände, Builder-Check Frage 1):** (a) **Ortsfeld gefunden** = Element, dessen Klasse/ID `location|standort|ort|city|place` enthält, oder Beschriftung `Standort|Ort|Location|Arbeitsort|Einsatzort` gefolgt von einem kurzen Wert (≤ 80 Zeichen): dieser Wert ist der Ort, auch wenn er keine deutsche Stadt ist („Shanghai“ → `ist_relevant` sagt Ausland). (b) **Kein Ortsfeld, aber deutsche Stadt** (`filter.deutsche_staedte`) in `ort_aus_url(url)`, im Titel oder im `<h1>`-Umfeld (± 400 Zeichen): das ist der Ort. (c) **Weder noch** → `ort=''`, `ort_unbekannt=True`. Keine Suche im Fließtext (Firmensitz im Footer, „Essen“ in der Kantine wären Fehltreffer). „Remote“/„Homeoffice“ im Titel → `remote=True`.
- **Sprache:** `<html lang>` (erste zwei Buchstaben); fehlt es: `de`, wenn ≥ 3 der Wörter „und, oder, Stelle, Bewerbung, Aufgaben, Profil, Wir bieten“ im Text stehen, sonst `en`.
- **Text:** `<script>`, `<style>`, `<nav>`, `<header>`, `<footer>`, `<aside>` entfernen; dann `<main>` oder `<article>`, sonst der `<div>`/`<section>` mit dem meisten Text; daraus `text_aus_html` und `abschnitte(roh)`; `beschreibung_kurz = text[:300]`. Weniger als 200 Zeichen Text → `None` (Such-/Übersichtsseiten).
- **Vertragsart:** aus Text per Muster (`Vollzeit|Full[- ]time` → Vollzeit, `Teilzeit|Part[- ]time` → Teilzeit, `befristet|temporary|fixed[- ]term` → Befristet), sonst `''`.
- Aufruf **nur in `sitemap.hole_stellen`** um `_stelle` herum (nicht in `_stelle` selbst, weil `eightfold.py` und `phenom.py` `_stelle` mitnutzen und dort kein Rückfall greifen darf): `try: s = _stelle(...) except KeinJobPosting: s = stelle_aus_html(seite, url); if s is None: raise; s['ext_id'] = ext_id`. Der `validThrough`-Ablauf entfällt beim Rückfall (Seite gilt, solange sie in der Sitemap steht, wie der bestehende shortcut).
- Statistik: `zaehler["ohne_jobposting"]` (gelesen per Rückfall) und `zaehler["kein_bewerben"]` (verworfen), damit der Lauf-Bericht zeigt, wie oft der Rückfall greift.

### 5.2 Listen-Leser (`scraper/ats/liste.py`)

Nach dem Avature-Rückfall: kein `JobPosting`, kein Avature → `stelle_aus_html`. Damit werden die K-Firmen (28 im Messlauf) ohne weiteren Code lesbar. Die Blätter-Pflicht (`_blaetterseite`) bleibt (W1a ist nicht Teil dieses Teilplans).

### 5.3 Einrichtung (`scraper/einrichtung.py`)

- `_stellenseite(holen, url)`: nach `JobPosting` und Avature als drittes `sitemap.stelle_aus_html(seite, url) is not None`. `_bestaetigt` (2 von bis zu 4 Proben) bleibt.
- `SUCHVERSION = 3` mit Kommentar (Q1053/Q1061): alle nicht aktiven Firmen werden einmal neu fällig; `faellig` ändert sich nicht.
- Reihenfolge der Neusuche: wie heute (Rang, Name); keine Sonderbehandlung der 200 Firmen, weil der Messlauf privat ist und seine Firmenliste nicht ins öffentliche Repo darf.

### 5.4 Filterung im Lauf (`scraper/run.py`, `scraper/filter.py`)

- Neue gemeinsame Funktion `filter.relevant_fuer_firma(stelle, firma) -> (ok, grund)`: ist `stelle.get('ort_unbekannt')` und (`stelle.get('sprache') == 'de'` oder `deutsche_staedte(firma.get('hauptsitz') or '')` oder die Karriereadresse endet auf `.de`), ruft sie `ist_relevant(titel, '', True)` (nur der Titel filtert) und meldet den Grund `ort unbekannt, deutsch`; sonst `ist_relevant(titel, ort, remote)` unverändert. **Beide Aufrufer** nutzen sie: `run.py` Schritt „Filterung“ (Firmenzeile `f` liegt vor; Zähler `gruende["ort unbekannt, deutsch"]`) **und** `einrichtung._probe` (Builder-Check: sonst würde eine Firma ohne erkennbaren Ort in der Probe `keine_stellen_de` und nie aktiv).
- Die beiden Hilfsschlüssel `ort_unbekannt`/`sprache` werden vor dem Speichern entfernt (kein neues Feld in `jobs`).

### 5.5 Steckbrief, Doku, Tests

- `docs/laeufe.yml`: Eintrag `taeglicher-lauf`/`einrichtung` um den Hinweis „Rückfall ohne JobPosting“ unter `mindestergebnis` ergänzen (keine neuen Dienste, keine neuen Ausfälle).
- Tests (synthetische Seiten in `tests/fixtures/stellenseite_*.html`, keine echten Firmennamen): (1) h1 + Bewerben-Link → Stelle mit Titel/Ort/Text; (2) Blog-Seite ohne Bewerben → `None`; (3) Cookie-Banner-h1 übersprungen, `og:title` greift; (4) Ort aus URL, Ort aus `class="location"`, Ort aus Beschriftung „Standort:“, Ortsfeld „Shanghai“ → Ausland, deutsche Stadt nur im Footer → `ort_unbekannt` (kein Fließtext-Treffer); (5) kein Ort + `lang="de"` → `ort_unbekannt`, in Lauf **und** Einrichtungs-Probe behalten; (6) kein Ort + `lang="en"` + Sitz USA → Ausland; (6b) `eightfold`/`phenom` unverändert ohne Rückfall; (7) Titel-Anhang „ | Firma“ abgeschnitten; (8) Seite mit `JobPosting` unverändert (Rückfall greift nicht); (9) `_stellenseite` der Einrichtung bestätigt eine Rückfall-Seite, eine Suchseite nicht; (10) `SUCHVERSION == 3` und ein `stand`-Eintrag mit `suche: 2` ist fällig; (11) `liste.py` nutzt den Rückfall nach Avature; (12) Zähler `ohne_jobposting`/`kein_bewerben` im Ergebnis.
- Ponytail-Review nach dem Bau; Sperrprüfung vor dem PR.

### 5.6 Reihenfolge, Halte, Abnahme

1. Bau im Worktree `.pruefung/wt-stellenseite` (Zweig `stellenseiten-leser` ab main 3774165), Suite grün, Review → **🛑 Klick: PR + Merge**.
2. Erste Nacht (Einrichtung ≈ 01:1x; Sonntag = alle offenen Firmen): Claude liest am Morgen `gh run view` und zählt lesend in der Datenbank, wie viele Firmen neu `aktiv` mit `sitemap`/`liste` wurden.
3. Nach dem ersten Täglichen Lauf mit neuen Firmen: Stichprobe 10 neuer Stellen (Titel, Ort, Textanfang; privat, lesend) → Fehltreffer-Quote. Ziel ≤ 5 %. Darüber: Bewerbungs-Signal oder Textmindestlänge nachschärfen (Klickfrage). **Bestand bei Nachschärfen (Builder-Check Frage 2, Claude-Festlegung):** per Rückfall gelesene Stellen sind an Firma und `erstmals_gesehen ≥ Merge-Datum` erkennbar (keine neue Spalte); falsch gespeicherte Stellen einer Firma werden dann mit einer Nur-Lese-Abfrage gelistet und per Klickfrage als SQL zum Löschen vorgelegt (Nutzer spielt ein); falsch verworfene Seiten bleiben bis zum Ablauf der 90 Tage gesperrt (bewusst, Q850). Kein gestufter Start, weil die Einrichtung ohnehin nur so viele Firmen je Nacht schafft, wie ihr Budget zulässt.
4. Erfolgsmaß nach einer Woche (privater Bericht): Zahl aktiver Firmen vorher/nachher über alle ~1.700 Datenbank-Firmen (Memory `firmenzahl-gesamt`), Anteil der Sitemap-Firmen aus dem Messlauf, die aktiv wurden.

## 6. Was der Bauer entscheidet

Genaue Regex-Formulierungen innerhalb der Festlegungen; wie der größte Textblock bestimmt wird; ob `stelle_aus_html` in `sitemap.py` bleibt oder nach `scraper/stellenseite.py` zieht (keine Doppelung mit `liste._avature`); Fixture-Inhalte; Reihenfolge der Tasks im Plan; Wortlaut der Zähler.

## 6a. Builder-Check 26.12. (Helfer Sonnet) und Antworten

1. „Kein Ort“ = keine deutsche Stadt erkannt oder Seite nennt keinen Ort? → **Claude-Festlegung** (im Sinne von Q1062): drei Zustände, Ortsfeld mit fremdem Wert zählt als Ausland, keine Fließtextsuche (§5.1).
2. Bestand bei Nachschärfen? → **Claude-Festlegung:** Erkennung über Firma + `erstmals_gesehen`, Löschen per Klickfrage/SQL, kein gestufter Start (§5.6).
3. Rückfall nicht in `_stelle` (eightfold/phenom) → übernommen (§5.1). 4. Ohne-Ort-Regel auch in `einrichtung._probe` → übernommen als gemeinsame Funktion (§5.4).

## 7. Nicht geprüft, Risiken

- Ob die Sitemap-Adressen der 200 Firmen wirklich Anzeigen sind (Stichproben von Hand nur auf GitHub, nicht vom Nutzer-PC): das Bewerbungs-Signal ist die Absicherung.
- Fehltreffer-Quote des Bewerbungs-Signals (Teamseiten mit „Initiativbewerbung“-Link). Gegenmaßnahme Textmindestlänge 200 Zeichen und Titelfilter `stellenart`; Nachschärfen nach der Stichprobe (5.6 Punkt 3).
- Sprachheuristik ohne `lang`: grob; betrifft nur Seiten ohne Ort. Wie oft `hauptsitz` in `companies` gefüllt ist, ist nicht geprüft (Rückfall `.de`-Adresse).
- Die Website zeigt Stellen ohne Ort bereits (Remote-Stellen); wie „Ort unbekannt“ in Filter/Karte wirkt, ist nicht geprüft (Entfernung = null wie Remote).
- Last der Neusuche: ~525 nicht aktive Firmen × ≤ 12 Anfragen, verteilt über Nächte (Budget 285 min); keine zusätzliche Anfrage je Stelle gegenüber heute (die Seite wurde ohnehin geladen und dann verworfen).
- 49 Timeouts und 48 × 403 im Bestand bleiben ungelöst (Paket c).
