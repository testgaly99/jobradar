# Hand-Liste: nur noch Text einfügen – Bauplan (Codex)

> Für Codex: Plan Schritt für Schritt, Tests zuerst, kleine Commits mit `Agent: Codex`. Kein Push, keine Live-Daten, keine Migration selbst einspielen.

**Ziel:** Auf `/admin/ranglisten` fügt der Admin nur noch den kopierten Text einer Website ein. Alles andere (Listenname, Herausgeber, Jahr, Quell-Link, Kategorie, Sichtbarkeit, Lizenzvermerk) kommt automatisch aus dem gewählten Link der Linksammlung (`stoebern_links`, `art='einfuegen'`).

**Anlass (Nutzer 2026-11-28, Wortlaut):** „Es sollen nicht so viele Felder Pflicht sein. Die Nutzungserlaubnis z.b. ist unnötig. Wir haben bereits festegestellt, dass wir hier in einer Grauzone arbeiten. Das selbe gilt für Herausgeber etc. Ich möchte einfach den gesamten Text von der Website einfügen können und fertig. Es soll automatisch alles nötige extrahiert werden“ und „Ich habe die Links ja von dir. Ich möchte das nicht nochmal einfügen“. Entscheidungen Q375–Q378.

## Global Constraints

- Nur Admin; Sichtbarkeit jeder Hand-Liste fest `admin` (kein Auswahlfeld). Freunde sehen weiter nur Kategorien (CLAUDE.md 4.8, Q41/Q96).
- Lizenz: kein Feld; gespeichert wird der feste Text `Hand-Liste, nur Admin` (Q377; die Spalte `ranking_ausgaben.lizenz` bleibt `not null`). Offene Quellen sind nicht betroffen.
- Rang: hat der Text keine Platznummern, gilt die Reihenfolge im Text (erste Firma = Platz 1) (Q376). Höchstens Platz 1–200 (Q94).
- Nie automatischer Abruf der verlinkten Seiten; nur der eingefügte Text wird gelesen. An Groq gehen nur öffentliche Listentexte.
- Im öffentlichen Repo keine Listen-, Herausgeber- oder Seitennamen, auch nicht in Tests/Fixtures (nur erfundene Beispiele wie „Beispiel AG“, `example.invalid`). Kategorien und Herausgeber der echten Links trägt Claude nach dem Einspielen der Migration selbst in die Datenbank ein.
- Kanban-Animationen unverändert. Keine neuen Pakete.

## Task 1: Migration 029 – Kategorie und Herausgeber je Link

- `supabase/migrations/029_link_kategorie.sql`: `alter table public.stoebern_links add column if not exists kategorie text, add column if not exists herausgeber text;` mit Checks wie bestehende Spalten (`kategorie` nur Werte aus `web/lib/listen-kategorien.ts` oder `null`; `herausgeber` 1–200 Zeichen oder `null`). Wiederholbar (`if not exists`, Checks per `drop constraint if exists`). Keine Grant-/Policy-Änderung.
- Offline-Test mit lokalem Postgres wie bei den bisherigen Migrationen (001–029, 029 zweimal).
- 🛑 Der Nutzer spielt 029 ein (Anleitung im Abschlussbericht: Supabase → SQL Editor → Datei einfügen → Run → „Success. No rows returned“). Danach trägt Claude die 20 Kategorien/Herausgeber ein.

## Task 2: Text aufräumen und in Stücken lesen (`web/lib/listen-import.ts`)

- Vor der Erkennung Zeilen entfernen, die keine Firma sind: Zeilen, die auf „ logo“ enden; Zeilen nur aus Jahreszahl, Beträgen (`$396M`, `€1,2 Mrd.`), Prozenten, Branchenwort + Zahlen; leere Zeilen. Reihenfolge der übrigen Zeilen bleibt.
- `leseRangZeilen` unverändert zuerst. Findet sie nichts: bereinigten Text in Stücke ≤ 6.000 Zeichen an Zeilengrenzen teilen und nacheinander an Groq geben (bestehendes `erkenneListe`), Ergebnisse in Textreihenfolge zusammenfügen; aufhören, sobald 200 Firmen erkannt sind. Ohne Platznummern `rang` = Position (1, 2, …). Die Grenze „höchstens 12.000 Zeichen“ entfällt; die 200.000-Zeichen-Grenze bleibt.
- Groq-Minutengrenze: zwischen Stücken warten, wenn Groq 429 meldet; bricht die Erkennung ab, Meldung „Nur ein Teil erkannt (N Firmen). Bitte den Rest später erneut einfügen.“ und Vorschau mit dem erkannten Teil (Speichern ergänzt dieselbe Ausgabe, wie heute).
- Tests (erfundener Text): „X logo“/Branche/Jahr/Betrag-Zeilen werden entfernt; Reihenfolge → Rang; Stückelung bei langem Text (Groq-Attrappe zählt Aufrufe, keine echten Aufrufe); 429 → Teilergebnis mit Meldung; Abbruch bei 200.

## Task 3: Formular nur mit Text (`web/app/admin/ranglisten/`)

- `page.tsx`: neben jedem Link (Kopf: `stoebern_links` zusätzlich `kategorie,herausgeber`) ein Knopf „Diese Liste einfügen“; er öffnet das Formular für genau diesen Link (z. B. `?link=<id>`; kein neues Fenster). Grau-Logik aus c6e416f bleibt. Satz „Nur Listen mit geklärter Nutzungserlaubnis einfügen.“ entfällt (Q377).
- `formular.tsx`: sichtbar nur Überschrift (Titel des Links), Textfeld, „Vorschau“, Vorschau-Tabelle, „Speichern“. Kein Listenname-, Herausgeber-, Jahr-, Quell-Link-, Lizenz-, Kategorie- oder Sichtbarkeitsfeld.
- `actions.ts`: Werte serverseitig aus der Link-Zeile laden (nie aus dem Formular vertrauen, nur die Link-ID kommt mit): Name = Titel; Herausgeber = Spalte, sonst Host der Adresse; Jahr = erste Jahreszahl 2000–2099 im Titel, sonst aktuelles Jahr; Quell-Link = Adresse; Kategorie = Spalte (fehlt sie: Meldung „Kategorie fehlt für diesen Link – bitte Claude Bescheid geben“ statt Speichern); Sichtbarkeit `admin`; Lizenz `Hand-Liste, nur Admin`. `baueAusgabe` unverändert nutzen (Listen-ID bleibt dadurch je Link stabil).
- Tests: Formular ohne Pflichtfelder außer Text; Action ignoriert manipulierte Formularwerte und nutzt die Link-Zeile; fehlende Kategorie → Meldung, nichts gespeichert; Nicht-Admin → „Nicht berechtigt.“
- `npm test`, `npx tsc --noEmit`, `npm run build` grün. Klicktest nur localhost mit Wegwerf-Konto ohne echte Listen (kein Speichern in die echte DB).

## Abschluss

- Agentenprotokoll, STATUS (P37), Warteschlange → 🛑 wartet auf Nutzer (Migration 029) und Claude (Kategorien eintragen, Prüfung). Kein Push.
