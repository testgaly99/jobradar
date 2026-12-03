# Hand-Liste: nur noch Text einfügen – Bauplan (Codex)

> Für Codex: Plan Schritt für Schritt, Tests zuerst, kleine Commits mit `Agent: Codex`. Kein Push, keine Live-Daten, keine Migration selbst einspielen.

**Ziel:** Auf `/admin/ranglisten` fügt der Admin nur noch den kopierten Text einer Website ein. Alles andere (Listenname, Herausgeber, Jahr, Quell-Link, Kategorie, Sichtbarkeit, Lizenzvermerk) kommt automatisch aus dem gewählten Link der Linksammlung (`stoebern_links`, `art='einfuegen'`).

## Fortsetzung und Präzisierung – 2026-11-28

Klarstellung des Nutzers vom 30.11.2026: Sortiereinheit ist die Firma; die zugehörigen Stellen werden darunter aufgeklappt. Kacheldarstellung und Ranglisten-Sortierung widersprechen sich nicht. Die Rückfrage nach zwei alternativen Darstellungen war unnötig und ist keine neu gewünschte Designänderung. Die bestehende Umsetzung sortiert bereits die Firmen nach ihrer Listenbewertung.

Nutzer bestätigt 029 mit „Ist drin“. Fortsetzung ab Task 2; eigene echte SQL-Abnahme von 029 dadurch nicht nachgewiesen. Kategorien/Herausgeber der echten Links trägt weiterhin Claude ein.

Auf Rückfrage zur tatsächlichen bestehenden Darstellung wählt der Nutzer ausdrücklich „Firmenkacheln mit den neuen Top-Stufen und der neuen Reihenfolge (empfohlen)“. Das geht der Annahme einer seitenweise sortierten Stellenliste in Task 4 vor. Die Firmenkacheln laden bereits alle Stellen-/Zuordnungsseiten vor der Gruppierung (`ladeListenAnsicht`); die neue Gesamtwertung wird deshalb über den vollständigen Firmenbestand gebildet, nicht auf einer einzelnen Trefferseite. Keine Migration 030 und keine neue SQL-Sortierung nötig; bestehende SQL-/RLS-Regeln bleiben unverändert. Einzelne Listen behalten genaue Plätze. Ohne Einzelliste eine Kachel je Firma mit höchstens zwei Kategorien und „+N weitere“ statt Wiederholungen je Liste; vorhandenes Aufklappen bleibt.

Tasks 2–4 lokal umgesetzt; vollständige Offline-Tests, Typprüfung, isolierter Produktionsbuild und Browserprüfung 1280/390 grün (Zahlen/Befehle im Agentenprotokoll). Zusätzlich zu Task 2 wird bei weiteren nummernlosen Textteilen die bestehende Ausgabe gelesen, damit neue Firmen hinter dem bisherigen höchsten Rang anschließen und bestehende Ränge erhalten bleiben. Exakte, bereits validierte Firmennamen verwenden, keine Gleichsetzung unterschiedlicher Rechtsformen. Kein Push; Claude ergänzt echte Link-Metadaten und prüft unabhängig. Echte Groq-/SQL-/Importabnahme nicht als durchgeführt markieren.

**Anlass (Nutzer 2026-11-28, Wortlaut):** „Es sollen nicht so viele Felder Pflicht sein. Die Nutzungserlaubnis z.b. ist unnötig. Wir haben bereits festegestellt, dass wir hier in einer Grauzone arbeiten. Das selbe gilt für Herausgeber etc. Ich möchte einfach den gesamten Text von der Website einfügen können und fertig. Es soll automatisch alles nötige extrahiert werden“ und „Ich habe die Links ja von dir. Ich möchte das nicht nochmal einfügen“. Entscheidungen Q375–Q378; Anzeige/Sortierung nach Fragerunde Q379–Q399 (Nutzer 2026-11-28: „Eigentlich ist mir ja egal, ob eine Firma auf Platz 1 oder 3 ist, es geht mir darum, dass sie krass ist. Wie wäre es, wenn wir statt den genauen Platz sowas wie Top 3, Top 10, Top 20, etc. haben? Dann wird das sortieren auch einfacher weil wir einfach am Anfang die, die in mehreren Listen oben vorkommen, und dann alle die in einer liste oben kommen, dann rest z.b.“).

## Global Constraints

- Nur Admin; Sichtbarkeit jeder Hand-Liste fest `admin` (kein Auswahlfeld). Freunde sehen weiter nur Kategorien (CLAUDE.md 4.8, Q41/Q96).
- Lizenz: kein Feld; gespeichert wird der feste Text `Hand-Liste, nur Admin` (Q377; die Spalte `ranking_ausgaben.lizenz` bleibt `not null`). Offene Quellen sind nicht betroffen.
- Rang: hat der Text keine Platznummern, gilt die Reihenfolge im Text (erste Firma = Platz 1) (Q376) – **außer** die erkannten Firmennamen sind alphabetisch sortiert: dann alle `rang = null` („in der Liste“) (Q397). Höchstens 200 Firmen je Liste (Q94).
- Stufen statt Plätze (Q392–Q399): Top 3 · 10 · 20 · 50 · 100 · 200 nach Platz; `rang = null` zählt wie Top 200. „Oben“ = Top 10. Freunde sehen weiter nur Kategorien, nie Stufen.
- Nie automatischer Abruf der verlinkten Seiten; nur der eingefügte Text wird gelesen. An Groq gehen nur öffentliche Listentexte.
- Im öffentlichen Repo keine Listen-, Herausgeber- oder Seitennamen, auch nicht in Tests/Fixtures (nur erfundene Beispiele wie „Beispiel AG“, `example.invalid`). Kategorien und Herausgeber der echten Links trägt Claude nach dem Einspielen der Migration selbst in die Datenbank ein.
- Kanban-Animationen unverändert. Keine neuen Pakete.

## Task 1: Migration 029 – Kategorie und Herausgeber je Link

Stand Codex 2026-11-28: Migration und synthetische SQL-Probe `tests/sql/link_kategorie.sql` vorbereitet; Offline-Vertragsprüfungen grün. Lokale echte PostgreSQL-Ausführung noch offen: psql/postgres/initdb sowie Docker/WSL nicht gefunden, keine Installation oder echte Datenbankverbindung vorgenommen. Task 1 deshalb noch nicht vollständig abgenommen. Vor produktivem Einspielen zuerst mit Claude auf einem leeren lokalen Wegwerf-Postgres 001–029, 029 zweimal und SQL-Probe prüfen. Anschließend untenstehenden Haltepunkt erfüllen; Tasks 2–4 nicht begonnen.

- `supabase/migrations/029_link_kategorie.sql`: `alter table public.stoebern_links add column if not exists kategorie text, add column if not exists herausgeber text;` mit Checks wie bestehende Spalten (`kategorie` nur Werte aus `web/lib/listen-kategorien.ts` oder `null`; `herausgeber` 1–200 Zeichen oder `null`). Wiederholbar (`if not exists`, Checks per `drop constraint if exists`). Keine Grant-/Policy-Änderung.
- Offline-Test mit lokalem Postgres wie bei den bisherigen Migrationen (001–029, 029 zweimal).
- 🛑 Der Nutzer spielt 029 ein (Anleitung im Abschlussbericht: Supabase → SQL Editor → Datei einfügen → Run → „Success. No rows returned“). Danach trägt Claude die 20 Kategorien/Herausgeber ein.

## Task 2: Text aufräumen und in Stücken lesen (`web/lib/listen-import.ts`)

- Vor der Erkennung Zeilen entfernen, die keine Firma sind: Zeilen, die auf „ logo“ enden; Zeilen nur aus Jahreszahl, Beträgen (`$396M`, `€1,2 Mrd.`), Prozenten, Branchenwort + Zahlen; leere Zeilen. Reihenfolge der übrigen Zeilen bleibt.
- `leseRangZeilen` unverändert zuerst. Findet sie nichts: bereinigten Text in Stücke ≤ 6.000 Zeichen an Zeilengrenzen teilen und nacheinander an Groq geben (bestehendes `erkenneListe`), Ergebnisse in Textreihenfolge zusammenfügen; aufhören, sobald 200 Firmen erkannt sind. Ohne Platznummern `rang` = Position (1, 2, …). Die Grenze „höchstens 12.000 Zeichen“ entfällt; die 200.000-Zeichen-Grenze bleibt.
- Groq-Minutengrenze: zwischen Stücken warten, wenn Groq 429 meldet; bricht die Erkennung ab, Meldung „Nur ein Teil erkannt (N Firmen). Bitte den Rest später erneut einfügen.“ und Vorschau mit dem erkannten Teil (Speichern ergänzt dieselbe Ausgabe, wie heute).
- Alphabetische Liste erkennen: erkannte Namen ohne Platznummern sind (nach `localeCompare("de")`, ohne Groß/Klein) aufsteigend sortiert → alle `rang = null`; Vorschau zeigt dann „ohne Rang (alphabetische Liste)“.
- Tests (erfundener Text): „X logo“/Branche/Jahr/Betrag-Zeilen werden entfernt; Reihenfolge → Rang; alphabetische Liste → alle ohne Rang; nicht-alphabetische Liste ohne Nummern → Reihenfolge; Stückelung bei langem Text (Groq-Attrappe zählt Aufrufe, keine echten Aufrufe); 429 → Teilergebnis mit Meldung; Abbruch bei 200.

## Task 3: Formular nur mit Text (`web/app/admin/ranglisten/`)

- `page.tsx`: Links unter je einer Überschrift pro Kategorie (Reihenfolge wie `KATEGORIEN`, Links ohne Kategorie unter „Ohne Kategorie“); innerhalb einer Kategorie zuerst die noch nicht eingetragenen, darunter die grauen (Q389). Neben jedem Link (Kopf: `stoebern_links` zusätzlich `kategorie,herausgeber`) ein Knopf „Diese Liste einfügen“; er öffnet das Formular für genau diesen Link (z. B. `?link=<id>`; kein neues Fenster). Grau-Logik aus c6e416f bleibt. Satz „Nur Listen mit geklärter Nutzungserlaubnis einfügen.“ entfällt (Q377).
- `formular.tsx`: sichtbar nur Überschrift (Titel des Links), Textfeld, „Vorschau“, Vorschau-Tabelle, „Speichern“. Kein Listenname-, Herausgeber-, Jahr-, Quell-Link-, Lizenz-, Kategorie- oder Sichtbarkeitsfeld.
- `actions.ts`: Werte serverseitig aus der Link-Zeile laden (nie aus dem Formular vertrauen, nur die Link-ID kommt mit): Name = Titel; Herausgeber = Spalte, sonst Host der Adresse; Jahr = erste Jahreszahl 2000–2099 im Titel, sonst aktuelles Jahr; Quell-Link = Adresse; Kategorie = Spalte (fehlt sie: Meldung „Kategorie fehlt für diesen Link – bitte Claude Bescheid geben“ statt Speichern); Sichtbarkeit `admin`; Lizenz `Hand-Liste, nur Admin`. `baueAusgabe` unverändert nutzen (Listen-ID bleibt dadurch je Link stabil).
- Tests: Formular ohne Pflichtfelder außer Text; Action ignoriert manipulierte Formularwerte und nutzt die Link-Zeile; fehlende Kategorie → Meldung, nichts gespeichert; Nicht-Admin → „Nicht berechtigt.“
- `npm test`, `npx tsc --noEmit`, `npm run build` grün. Klicktest nur localhost mit Wegwerf-Konto ohne echte Listen (kein Speichern in die echte DB).

## Task 4: Stufen, Sortierung und Anzeige in der Stellenliste (nur Admin bzw. wer Ränge sehen darf)

**Dateien (Einstieg):** `web/lib/rankings.ts` (`ladeRankingZuordnungen`, `rankingHinweis`), `web/lib/filter.ts` (Sortierung `rangliste`), `web/app/stellen/page.tsx`, Sortier-SQL aus Migration 027/028 (Sortierung muss in der Datenbank passieren, weil die Liste seitenweise lädt → voraussichtlich Migration 030; dann 🛑 Nutzer spielt sie ein).

- Reine Funktion (TS, mit Tests) `rangStufe(rang: number | null): 3|10|20|50|100|200` (null → 200) und je Firma und Bereich (gefilterte Kategorie bzw. alle Kategorien ohne Filter): beste Stufe, Anzahl Listen mit Stufe ≤ 10 („oben“).
- **Sortierung „nach Rang“** (Q393/Q394/Q386): Gruppe 1 = in ≥ 2 Listen oben, Gruppe 2 = in genau 1 Liste oben, Gruppe 3 = sonst mit Liste, Gruppe 4 = ohne Liste; innerhalb: bessere Stufe zuerst, dann mehr Listen oben, dann mehr Listen insgesamt, dann Firmenname. Mit Kategoriefilter zählen nur Listen dieser Kategorie, ohne Filter alle Listen, die der Nutzer sehen darf. SQL und TS-Funktion mit denselben Testfällen.
- **Einzelne Liste** (eingeklappter Zusatzfilter unter der Kategorie, Q387/Q399): Anzeige „Platz N“ und Sortierung nach genauem Platz wie bisher.
- **Anzeige** an der Firma (Q388/Q395/Q390): „<Kategorie> · Top <Stufe>“, bei ≥ 2 Listen oben zusätzlich „(N Listen)“; Firma in mehreren Kategorien: höchstens zwei, gefilterte Kategorie vorn, dann „+N weitere“. Kein Listenname. `rang = null` überall „Top 200“.
- Tests: Stufen-Grenzen (3/4, 10/11, 20/21, 50/51, 100/101, 200, null); Gruppen und Gleichstand; Kategorie- vs. Gesamtbereich; Einzelliste exakt; Freunde/Gäste sehen keine Stufen (bestehende RLS-Tests müssen grün bleiben).

## Abschluss

- Agentenprotokoll, STATUS (P37), Warteschlange → 🛑 wartet auf Nutzer (Migration 029) und Claude (Kategorien eintragen, Prüfung). Kein Push.
