# Auslandsstellen dauerhaft richtig erkennen – Umsetzungsplan (Paket „Erst stabil“, Teil B)

> **Für Agenten:** Umsetzung mit superpowers:executing-plans (Aufgaben 2–6 bauen aufeinander auf). Schritte mit `- [ ]` abhaken. Zwei 🛑 Halte-Punkte.

**Ziel:** Keine Auslandsstellen mehr in Liste und Telegram, ohne dass deutsche Stellen verschwinden, und eine Warnung am selben Tag, wenn es doch kippt.

**Weg:** Der Filter liest den Ort dort, wo er schon steht (Adresse, Titel, Kopfzeilen der Anzeige), statt bei leerem Ortsfeld zu raten. Eine feste Beispielsammlung prüft jede Änderung in beide Richtungen, eine Probe misst sie vor dem Einschalten am echten Bestand. Keine Migration, kein neues Paket, keine Kosten.

**Technik:** Python 3.12, pytest offline, vorhandene Workflows `taeglich`, `ort-probe`, `waechter`.

**Auftrag:** Q1128 (30.12.2026). Grundlage: `.pruefung/ausland-befund-2026-12-30.md` und die Nachzählung unten.

## Befund (30.12.2026 ~18:50, in der Datenbank nachgezählt)

42.503 sichtbare Stellen, davon 40.307 mit erkanntem deutschem Ort und **2.196 ohne erkanntes Land**:

| Gruppe | Stellen | Was es wirklich ist |
|---|---|---|
| Randstad-Suchseiten | 916 | keine Stellen („104 Jobs … gefunden“). Alle 1.255 echten offenen Randstad-Stellen haben `_c0…` in der Adresse, keine Suchseite hat es |
| CWS, 14 Länderfassungen außer `/de-DE/` | rund 135 | `/pl-PL/`, `/nl-NL/`, `/de-CH/` …: Ausland oder Zweitfassung einer Stelle, die unter `/de-DE/` ohnehin gelesen wird |
| Eine US-Firma, „REMOTE“ | 83 | USA, Bundesstaat steht im Titel |
| Ort steht in Adresse oder Kopfzeile | mindestens 177 | deutsche Stellen: LBBW 51 („/job/Berlin-…“), DERTOUR 28 („Idstein (PLZ 65510)“), Selgros 20 … |
| Ort gelesen, Land trotzdem leer | rund 100 | „Wiesmoor“, „Tostedt“ (Friedrich Vorwerk): deutsche Orte, die nicht in der 60-Städte-Liste stehen |
| Rest | rund 780 | kein Ort lesbar (Zalando 105, SMS 48 …) oder erlaubtes Remote (Q44) |

**Warum das Problem immer wiederkam:** Fehlt das Ortsfeld, entscheidet der Filter nach einer Annahme. Am 26./27.12. hieß die Annahme „eher Deutschland“ (Folge: Australien, Dänemark im Telegram), am 29.12. wurde sie verschärft (Folge: mindestens 2 deutsche Johnson-&-Johnson-Stellen wohl zu Unrecht geschlossen). Jede Korrektur wurde nur in ihrer eigenen Richtung geprüft, und niemand zählte, was sie im Bestand anrichtet.

## Feste Vorgaben

- Unverändert gelten: Remote Europa/EMEA/EU und weltweit sind erlaubt (Q44); ohne jeden Beleg bleibt eine Stelle bei deutscher Seite oder deutschem Sitz (Q1062); R15 (Q1066) und der Textbeleg (Q1119); Österreich/Schweiz bleiben draußen (Backlog).
- Stellen mit Bewerbung bleiben immer erhalten (`db.schliesse_ausland` leistet das schon).
- Öffentliches Protokoll und `bericht.md`: nur Zahlen, Beispiele nur von Firmen aus `data/companies.csv`.
- Kein Abruf echter Seiten vom Nutzer-PC. Tests nur offline: `python -B pruefe_offline.py` im Worktree.
- Datenbank-Änderungen nur gebündelt über `db.schreibe_werte` (P201: nie eine Anfrage je Zeile).
- Worktree `.pruefung/wt-ausland`, Zweig `ort-beleg` ab `origin/main`. Push, PR, Merge und Läufe nur per Klick.

## Worauf die Prüfung besonders achtet

1. Ort und fremdes Land in derselben Zeile („Halle / Belgium“, „Schaffhausen / Switzerland“; beide Namen gibt es auch in Deutschland): Das Land gewinnt (Aufgabe 2).
2. Alltagswörter, die zugleich Orte sind: Das Verzeichnis kennt 33.490 Namen, darunter ein Dorf „Deutsch“ (Aufgabe 2).
3. Ortsverzeichnis nicht geladen: kein Ort wird ergänzt, am Bestand wird nichts geschlossen (Aufgaben 2 und 5).
4. Ein Fehler im Filter würde massenhaft schließen: Bremse greift, Bestand bleibt (Aufgabe 5).
5. Deutsche Anzeige mit fremdem Land im Titel („Vertriebsleiter Österreich“, Arbeitsort München): bleibt (Aufgabe 2).

---

### Aufgabe 1: Suchseiten sind keine Stellen

**Dateien:** Ändern `data/companies.csv` (Zeile „Randstad Deutschland“), `scraper/stellenseite.py`; Test `tests/test_stellenseite.py`, `tests/test_sitemap.py`

- [ ] **Test zuerst:** `stelle_aus_html` gibt `None` für die Überschriften „104 Jobs im Bereich Industrie und Handwerk in Voerde gefunden“, „1.204 offene Stellen“, „17 Treffer“; eine Stelle bleibt es bei „2 Research Software Engineers for Secure Federated AI“ und „3D-Konstrukteur (m/w/d)“.
- [ ] **Test zuerst:** Aus der Randstad-Zeile der CSV kommt ein Filter, der `/jobs/abfueller-mwd_frankfurt-am-main_c01363640/` durchlässt und `/jobs/b-industrie-und-handwerk/bayern/simbach-am-inn/` nicht.
- [ ] Umsetzen: in der CSV `#/jobs/` → `#_c0`; in `stellenseite.py` ein Muster `_TREFFERLISTE` (Zahl am Anfang, dann „offene“ optional, dann Jobs/Stellen/Stellenangebote/Treffer/Ergebnisse/results/open positions), geprüft neben `_TOT`.
- [ ] Beide Testdateien grün, Commit „Suchseiten mit Trefferzahl nicht mehr als Stelle lesen“.

Wirkung: Die 916 Seiten fehlen danach in der Liste und schließen im nächsten Lauf über den normalen Weg. Einmal möglich ist die Meldung „Stellenzahl um mehr als 50 % gefallen“ für Randstad; das ist dann kein Fehler.

### Aufgabe 2: Beispielsammlung und Ortsbeleg (noch ohne Wirkung)

**Dateien:** Neu `tests/fixtures/orte_beispiele.csv`, `scraper/ortsbeleg.py`, `tests/test_ortsbeleg.py`

**Schnittstelle:** `mit_ort(stelle: dict, firma: dict, orte: dict) -> dict`. Gibt eine Kopie zurück, bei der `ort` belegt und `ort_unbekannt` entfernt ist; ohne Beleg die Stelle unverändert. Bei belegtem Ausland setzt sie zusätzlich `ausland: True`; `filter.relevant_fuer_firma` gibt dann nach der Prüfung der Stellenart `(False, "Ausland")` zurück. `ausland` kommt in `stellenseite.HILFSSCHLUESSEL` (wird nie gespeichert). In allen anderen Fällen entscheidet `relevant_fuer_firma` wie bisher.

Spalten der Sammlung: `titel, ort, remote, url, textsprache (de|en), kopfzeile, hauptsitz, sprache, erwartet (behalten|ausland), ort_danach, herkunft`. Texte sind kurze eigene Sätze (`_DE`/`_EN` wie in `test_filter.py`), keine kopierten Anzeigen.

- [ ] **Sammlung anlegen**, mindestens 25 Zeilen je Richtung, jede aus dem Befund oder einer Nutzermeldung. Pflichtzeilen:

| Titel / Quelle | erwartet | ort_danach |
|---|---|---|
| „Solution Engineer“ (Nutzermeldung), Ort „: Australia Sydney office, Australien“ | ausland | unverändert |
| J&J Dänemark, Ort „København Ø“, Kronen-Gehalt | ausland | unverändert |
| „Trading Specialist- Greater Phoenix, AZ Area (REMOTE)“, remote, ohne Ort | ausland | |
| „Sales Training Manager - Remote US“, remote, ohne Ort | ausland | |
| Caterpillar „Technical Remote Expert“, remote, Ort „Beijing , Beijing , China“ | ausland | unverändert |
| J&J „Laborant:in EFZ Biologie 2027“, Kopfzeile „Career Programs Schaffhausen / Switzerland“ | ausland | |
| CWS „Kierowca- serwisant (k/m)“, Adresse `/pl-PL/…`, ohne Ort | ausland | |
| Rational „Regionaler Verkaufsleiter Wien“, Adresse `/job/Salzburg-…` | ausland | |
| Dormakaba „Leiter Facility Management Schweiz (w/m/d)“, deutscher Text, Sitz Schweiz | ausland | |
| Kopfzeile „Halle / Belgium“ | ausland | |
| LBBW, Ort „Nach Standort suchen“, Adresse `/job/Berlin-Lead-Engineer-…` | behalten | Berlin, Deutschland |
| DERTOUR, Kopfzeile „Idstein (PLZ 65510)“ | behalten | Idstein, Deutschland |
| J&J „Associate Clinical Consultant“, englisch, Kopfzeile „MedTech Sales Norderstedt / Germany“ | behalten | Norderstedt, Deutschland |
| BLG, Kopfzeile „am Standort Cuxhaven“ | behalten | Cuxhaven, Deutschland |
| Neoplan „Betriebsleiter (m/w/d) am Standort Göppingen“, Adresse `/job/EislingenFils-…` | behalten | Göppingen, Deutschland |
| Vorwerk, Ort „Wiesmoor“ | behalten | Wiesmoor, Deutschland |
| „Vertriebsleiter Österreich (m/w/d)“, deutscher Text, Sitz München, ohne Ort | behalten | unverändert |
| Kopfzeile „Deutsch“ (Sprachangabe) | behalten | unverändert |
| J&J „Berufsausbildung …“ bleibt Titelfilter; „Operator (m/w/d), befristet für 6-9 Monate“, deutscher Text, ohne Ort | behalten | unverändert |
| Orte „Remote“ und „UK / EU“, Bayer „Worldwide“, je remote (Q44) | behalten | unverändert |
| Bayer, Ort „Leverkusen, Germany“, Adresse `/zh-cn/…` | behalten | unverändert |
| Zalando „Senior Lead Tax Compliance (all genders)“, englisch, Sitz Berlin, ohne Ort | behalten | unverändert |

- [ ] **Test** `test_beispiele(zeile)`: je Zeile `mit_ort` und danach `relevant_fuer_firma`, vergleicht Ergebnis und Ort. Dazu `test_ohne_verzeichnis_kein_ort_ergaenzt` (`orte={}`: „Idstein (PLZ 65510)“ bleibt ohne Ort, „Schaffhausen / Switzerland“ bleibt Ausland).
- [ ] Test läuft rot: Funktion fehlt.
- [ ] **Umsetzen**, Reihenfolge fest, erster Beleg gewinnt:
  1. **Ortsfeld brauchbar** (deutscher Ort nach `land()`, fremdes Land, Österreich/Schweiz, Remote-Gebiet) → unverändert. Platzhalter gelten als leer: `suchen|zurücksetzen|filter|navigator|^telefon$|^hybrid`.
  2. **Ausdrückliches Land** in Kopfzeile („… / Switzerland“) oder am Anfang des Adressteils nach `/job/` („Schweiz-Sales-…“). Bei Deutschland: Wort davor, wenn im Verzeichnis, sonst nur „Deutschland“.
  3. **Ort im Verzeichnis**: Ortsfeld; dann Adresse nach `/job/` (1–4 Wörter, längster Treffer); dann Titel nur hinter „am Standort“, „in“ oder in Klammern; dann ganze Kopfzeile ohne „(PLZ …)“. „Standort“ und „am Standort“ davor zählen nicht mit. Zählt nur bei deutschem Text, deutschem Sitz, `.de`-Adresse oder `sprache == "de"`. Mindestens 4 Buchstaben, nicht in `_KEIN_ORT = {"deutsch"}`. Ergebnis „<Ort>, Deutschland“.
  4. **Ausland im Titel:** Wien, Zürich, Genf, Basel immer; US-Bundesstaat als Kürzel nach Komma („, AZ“) und „Remote US“ nur bei nicht deutschem Text; ein Ländername nur, wenn die Firma keinen deutschen Sitz und keine `.de`-Adresse hat (sonst ist es oft das Verkaufsgebiet).
  5. **Länderfassung** `/xx-YY/` in der Adresse mit YY außer DE, US, GB, EU, INT.
  - Kopfzeilen = die ersten 2 Abschnitte, je Titel und erste 6 Punkte, jede höchstens 60 Zeichen.
- [ ] Tests grün, dazu `tests/test_filter.py` unverändert grün. Commit „Ortsbeleg aus Adresse, Titel und Kopfzeilen, mit Beispielsammlung“.

### Aufgabe 3: Probe misst beide Richtungen am echten Bestand

**Dateien:** Ändern `scraper/ort_probe.py`, `.github/workflows/ort-probe.yml` (Eingabe `firma`: „alle“ erlaubt); Test `tests/test_ort_probe.py`

- [ ] **Test zuerst:** `gegenprobe(zeilen, firmen, orte)` leert bei Stellen mit deutschem Ort das Ortsfeld und zählt, wie viele danach „Ausland“ wären; `bestand(zeilen, firmen, orte)` liefert je Firma die Zahlen `schliessen`, `ort_ergaenzen`, `unklar`. Private Firmen erscheinen nie in der Ausgabe, auch nicht als Name.
- [ ] Umsetzen für „alle“: 2.000 offene Stellen mit `land = Deutschland`, sortiert nach `text_hash` (quasi zufällig), plus alle ohne Land. Ausgabe: Gegenprobe mit jedem Fehltreffer, Bestand je Firma mit 3 Beispielen, die 100 häufigsten Kopfzeilen-Orte (zum Finden weiterer Wörter wie „Deutsch“).
- [ ] Tests grün, Commit, ganze Suite mit `.pruefung/suite_teile.sh`.

🛑 **Halt 1 (Klick):** Zweig hochladen, PR, nach grünen Prüfungen mergen, dann die Ort-Probe einmal mit „alle“ starten (liest nur). Live ändert sich bis hier nur Aufgabe 1.

**Weiter nur, wenn:** Gegenprobe höchstens 10 von 2.000 (0,5 %) zu Unrecht „Ausland“; in 30 gelesenen „schliessen“-Beispielen keine deutsche Stelle; in 30 „ort_ergaenzen“-Beispielen kein falscher Ort. Jeder Fehltreffer kommt zuerst als Zeile in die Sammlung, dann wird die Regel geändert.

**Ergebnis der ersten Ort-Probe (30.12.2026, Lauf 52813540096):** Gegenprobe 1.031 geprüft, 12 zu Unrecht „Ausland“ (1,2 %, erlaubt 0,5 %), 18 abweichende Orte; Bestand 165 schließen, 650 Ort ergänzen, 999 unklar. Darum Aufgabe 3b vor Aufgabe 4.

### Aufgabe 3b: Fehltreffer der Probe (Zweig `ortsbeleg-2`)

- 7 × „Potsdamer Straße 88, 10785 Berlin“: Stadt hinter dem Komma galt als fremdes Land. Behoben, PLZ + Ort ist jetzt ein Beleg.
- 5 × Länderfassung (`/zh-cn/`, `/de-at/`, `/pt_br/`): Die Regel 5 aus Aufgabe 2 **entfällt**, viele Portale zeigen jede Stelle unter jeder Fassung. CWS bekommt stattdessen den Adressfilter `#/de-DE/#/job/` (beide Teile nötig).
- Sprachmenü „Deutsch (Deutschland)“, „(m/w/d/ohne Angabe)“ und Alltagswörter sind kein Ort.
- Rund 4.300 Orte stehen nur als „göppingen, lkr. göppingen“ im Verzeichnis und wurden nie gefunden: `orte_aus` ergänzt den Kurznamen (Entfernungen: P206).
- Probe zählt jetzt auch private Firmen, nur als Zahlen. Danach Probe wiederholen, Grenzen wie oben.

### Aufgabe 4: Ortsbeleg einschalten

**Dateien:** Ändern `scraper/run.py` (vor `relevant_fuer_firma` in der Filterung), `scraper/einrichtung.py` (`_probe`), `scraper/stellenseite.py` (`_SAMMELTEXT` um die Platzhalter aus Aufgabe 2 ergänzen); Test `tests/test_run.py`, `tests/test_einrichtung_suche.py`, `tests/test_stellenseite.py`

- [ ] **Test zuerst:** Neue Stelle mit Adresse `/job/Berlin-…` und ohne Ort wird mit `ort = "Berlin, Deutschland"`, `staedte = ["Berlin"]`, `land = "Deutschland"` gespeichert; eine „Trading Specialist … AZ Area (REMOTE)“ wird als „Ausland“ verworfen; in `_probe` gilt eine Firma nur mit solchen Stellen als `keine_stellen_de`.
- [ ] Umsetzen: `s = mit_ort(s, f, ORTE)`. In `einrichtung._probe` ist das Verzeichnis leer, dort greifen nur Land, Titel und Länderfassung.
- [ ] Tests grün, Commit.

### Aufgabe 5: Bestand jeden Tag prüfen, reparieren, mit Bremse

**Dateien:** Ändern `scraper/db.py` (`unzugeordnete_offene`), `scraper/run.py` (`auslandsstellen`, `_ausland_nachpruefen`, Konstanten `AUSLAND_SEIT`/`AUSLAND_BIS` entfallen); Test `tests/test_run.py`, `tests/test_ort_probe.py`

**Schnittstelle:** `auslandsstellen(firmen)` liefert `(zeile, art, stelle)` mit `art` in `"ausland" | "ort" | ""`. `_ausland_nachpruefen` gibt `{"ohne_land", "geschlossen", "ort_ergaenzt", "bremse"}` zurück.

- [ ] **Test zuerst:** (a) Remote-Stelle „Beijing , Beijing , China“ wird geschlossen; (b) Stelle mit Kopfzeile „Idstein (PLZ 65510)“ bekommt `ort`, `land`, `staedte` über **einen** gebündelten Aufruf; (c) 501 Schließungen → keine einzige, `bremse = 501`, Orte werden trotzdem ergänzt; (d) `ORTE` leer → nichts passiert; (e) der Schritt läuft auch am 01.06.2027.
- [ ] Umsetzen: Abfrage ohne Datumsgrenze und ohne `remote=eq.false`, zusätzlich `url,remote`; `AUSLAND_BREMSE = 500` je Lauf; Schreiben über `db.schreibe_werte("jobs", "id", …)`. Die Kilometer rechnet `_entfernung_nachruesten` danach von selbst.
- [ ] Tests grün, Commit.

Warum dauerhaft statt bis 03.01.: Gespeicherte Seiten werden nicht neu geladen. Nur so wirkt jede spätere Filteränderung auch auf den Bestand.

### Aufgabe 6: Zähler und Warnung

**Dateien:** Ändern `scraper/run.py` (Bericht), `scraper/waechter.py` (`_laufwerte`), `docs/laeufe.yml` (Eintrag `taeglich`), `CLAUDE.md` Abschnitt 7 und `AGENTS.md` (je ein Satz); Test `tests/test_waechter.py`, `tests/test_lauf_steckbrief.py`

- [ ] **Test zuerst:** Wächter meldet bei `bremse > 0`, `neu_ohne_beleg > 150` oder `ohne_land > 1000`; meldet nichts, wenn das Feld fehlt (alter Bericht).
- [ ] Umsetzen: `bericht["ausland"]` = Rückgabe aus Aufgabe 5 plus `neu_ohne_beleg` (Summe der Gründe „ort unbekannt, deutsch“ und „ort nicht zugeordnet, deutsch“). Bisher: 906, 673, 690, 168 (27.–30.12.). Grenzen im Wächter als `GRENZE_NEU_OHNE_BELEG`, `GRENZE_OHNE_LAND`.
- [ ] Regel in `CLAUDE.md`/`AGENTS.md`: „Jede gemeldete falsche Stelle kommt zuerst als Zeile in `tests/fixtures/orte_beispiele.csv`; vor jeder Änderung am Ortsfilter läuft die Ort-Probe mit ‚alle‘.“
- [ ] Ganze Suite grün, Commit.

🛑 **Halt 2 (Klick):** hochladen, PR, nach grünen Prüfungen mergen. Vorher unabhängiger Prüfer über den ganzen Zweig (opus, weil ein Fehler Stellen für 60–120 Tage aussortiert).

## Fertig heißt

- 3 Tagesläufe in Folge: `bremse` 0, `ohne_land` unter 1.000 (heute 2.196), `neu_ohne_beleg` unter 150, keine Auslandsstelle im Telegram-Digest (Digest jedes Laufs gelesen).
- Stichprobe nach dem ersten Lauf: 20 geschlossene und 20 mit ergänztem Ort, je 0 Fehler. Weil geschlossene Stellen ihren Text verlieren, vorher aus der Probe auswählen.
- Rückweg: PR aus Halt 2 zurücknehmen. Ergänzte Orte bleiben dann stehen (richtig und unschädlich); geschlossene Stellen kommen nach Ablauf der Merker wieder, schneller nur durch Löschen der Merker.

## Nicht in diesem Plan

- **Falsche Titel** (359 sichtbare Stellen: Friedrich Vorwerk 291 × „STOLZ AUFS MITEINANDER“, Zalando 33, Bertrandt 2, zwei weitere Firmen 33) → STATUS P204.
- **Rest ohne lesbaren Ort** (Zalando, SMS und andere): bleibt nach Q1062 sichtbar; der Zähler zeigt, ob er wächst.
- Kleine Orte im Stadt-Filter: Er kennt weiter nur die 60 großen Städte; „Idstein“ erscheint mit richtigem Ort und Entfernung, nicht als eigener Filterwert.
- Österreich/Schweiz aufnehmen (Backlog).
