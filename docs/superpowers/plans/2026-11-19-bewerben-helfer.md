# Bewerben-Helfer Implementation Plan

## Ausdrücklich offenes Claude-To-do – 2026-11-30

- [ ] **Workday erneut unabhängig verifizieren:** zwei aktuelle Arbeitgeberformulare, tatsächlich verlinkte/geltende Bedingungen und deren Reichweite sowie Feld-/Datei- und zugängliche Bestätigungsmerkmale prüfen. Datum, Quellen und begründetes Ergebnis „freigeben / gesperrt lassen / ungeklärt“ im Rechercheprotokoll nachtragen. Kein echtes Absenden; bis dahin gesperrt.
- [ ] **SmartRecruiters erneut unabhängig verifizieren:** zwei aktuelle aktive Arbeitgeberformulare, dort geltende Bedingungen sowie Feld-/Datei- und zugängliche Bestätigungsmerkmale prüfen. Datum, Quellen und begründetes Ergebnis wie oben dokumentieren. Abgelaufene/unzugängliche Formulare ersetzen keinen Nachweis; kein echtes Absenden, bis dahin gesperrt.

Ausdrücklicher Nutzerauftrag: „Ich möchte, dass er das erneut verifiziert“. Codex' bisherige Vorprüfung dient nur als Ausgangspunkt; beide Aufgaben bleiben bis zu Claudes dokumentierter unabhängiger Prüfung offen.

## Erweiterungsauftrag – 2026-11-30

Nutzer beauftragt ausdrücklich Erweiterung und bisher Claude zugeordnete Formularprüfung. Öffentliche Vorprüfung nun durch Codex per bereitgestellter Websuche, keine unabhängige Claude-Abnahme behaupten. Tasks 6–8 lokal fortsetzen, bekannte Sperren nicht durch den allgemeinen Adapter umgehen. Tests mit vorhandenem Chrome und künstlichen Formularen statt neuer jsdom-Abhängigkeit; kein neuer Dienst oder Live-Abruf von der Nutzer-IP. Freigabestand/Belege gesondert dokumentieren; unzugängliche Formularmerkmale nicht erfinden.

**Ergebnis:** Website und Erweiterung 0.2.0 lokal gebaut. [Öffentliche Vorprüfung](../../bewerben-formularpruefung-2026-11-30.md) mit begrenzter Grundlage für Greenhouse/Personio/Lever, Workday und SmartRecruiters gesperrt. Task 0 nicht insgesamt erledigt: zwei aktive Formulare je System, konkrete Arbeitgeberbedingungen und tatsächliche Danke-Merkmale fehlen teilweise. Tasks 6–8 technisch lokal geprüft einschließlich echter entpackter Erweiterung mit künstlichem Server; unabhängige Endabnahme/SQL weiterhin offen. Ältere Zwischenstände unten sind historisch. Keine Veröffentlichung.

## Fortsetzung auf Nutzerauftrag – 2026-11-30

„Arbeite weiter“: Tasks 3–5 unabhängig von den noch fehlenden konkreten Adapterfreigaben fortsetzen. Bestehende Status-/Datei-/Abgleich-Bausteine verwenden; ohne neue Pakete und ohne Änderung von Erweiterungsrechten. Task 0 bleibt für den eigentlichen Formularadapterbau verbindlich. Lokale Prüfungen ausschließlich mit künstlichen Daten und Netzsperre. Migration 030 nicht erneut anfordern.

Website-Teil Tasks 3–5 inzwischen lokal gebaut. Vollständige Webtests, Typprüfung und isolierter Produktionsbau grün; neue Klickfälle für Desktop/Handy vorhanden, Abnahmeverlauf im Agentenprotokoll. Task 0 und Tasks 6–8 weiter offen; die ältere Grundlagen-Teilabgabe darunter ist historisch.

## Nutzermeldung Migration 030 – 2026-11-30

„030 ist drin“: Migration laut Nutzer eingespielt; kein erneuter Einspielauftrag. Ältere Hinweise zum noch ausstehenden Einspielen sind damit überholt. Tatsächliche SQL-/RLS-/Wiederholbarkeitsabnahme bleibt unbestätigt; keine Live-Abfrage durch Codex. Task 0 und Tasks 3–8 bleiben offen, keine Erweiterungs-Neuladung jetzt erforderlich.

## Lokaler Beginn – 2026-11-30

Nutzer beauftragt das nächste Arbeitspaket, während Claude Nr. 14 erst später übernimmt. Unabhängige Grundlagen vorziehen: wiederholbare Schema-Erweiterung als Datei und reine Berechnungen/Auswahl-/Nachfrageregeln. Task 0 (konkrete Adapterfreigaben und echte Feld-/Danke-Merkmale) ist nicht erledigt und bleibt bei Claude; keine systemspezifischen Adapter oder echte Autofill-Abnahme vorwegnehmen. Keine Erweiterungsberechtigungen/produktiven Daten ändern und keine neue Abhängigkeit installieren. Nr. 11a dadurch noch nicht insgesamt fertig.

Nummernkorrektur: Die unten historisch genannte Migration 024 ist durch `024_cv_einwilligung_fassung.sql` belegt. Für dieses Paket `030_bewerben_helfer.sql` verwenden; vor Einspielen durch Nutzer alle Verweise auf 030 beachten. Die vorhandene 024 nicht verändern. Nr. 14 benötigt nach bestätigter Kachelwahl keine eigene 030. Designwiderspruch „nie automatisch erkennen“ ist durch spätere konkrete Entscheidung Q192 zu lesen: Bestätigungserkennung nur nach Nutzer-Absenden, niemals selbst absenden.

**Zwischenstand 30.11.:** Tasks 1–2 lokal gebaut und mit statischen Verträgen/reinen Funktionstests geprüft, Task 1 ohne echte SQL-Abnahme. Tasks 0 und 3–8 offen; keine API/Oberfläche/Adapter oder Manifeständerung. `danke.mjs` bleibt direktes Browsermodul ohne ungenutzten Re-Export aus der Webbibliothek; Webtest importiert es direkt, der isolierte Produktionsbau braucht dadurch keinen Browserquellbaum. SQL-Probe und Anleitung unter `tests/sql/`; kein Einspielen veranlasst. Dies ist eine vorbereitete Teilabgabe, keine Gesamtfertigmeldung.

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** „Bewerbung anlegen“ → „Bewerbung vorbereiten“ (CV, Anlagen, Anschreiben, Eckdaten) → „Bewerben“ öffnet die Karriereseite, die Chrome-Erweiterung füllt sie aus, der Nutzer prüft und schickt selbst ab, jobradar erfährt davon auf vier Wegen.

**Architecture:** Migration **030** (Profilwerte, Konto-Merker, `helfer_geoeffnet_am`, `abgeschickt_quelle`; laut Nutzer eingespielt). Die jobradar-Seite holt das Paket über `GET /api/bewerben/<id>` und reicht es per `window.postMessage` an das Inhalts-Skript der Erweiterung auf der jobradar-Origin; der Hintergrund öffnet den Tab, merkt sich Tab → Bewerbung, lädt die Dateien (signierte Links) und gibt Paket + Dateien an das Inhalts-Skript im Ziel-Tab. Dort füllen Adapter (5 Systeme) oder die allgemeine Erkennung; Rückmeldungen gehen über einen jobradar-Tab wie beim heutigen Import (`uebertrageImAppTab`).

**Tech Stack:** Next.js 16, Supabase, Chrome-Erweiterung MV3 (`browser-erweiterung/chrome/`), `node --test`, neu als Test-Abhängigkeit `jsdom@30.1.3` (MIT, Oktober 2026; nur `web/` devDependencies).

**Spec:** `docs/superpowers/specs/2026-11-19-bewerben-helfer-design.md` (dazu `docs/phasen-vorarbeit.md` „Bewerben-Helfer: Vorab-Prüfung“)

## Global Constraints

- Voraussetzungen: Runde 1 (Migration 023, `documents.anlage_art`, Anschreiben-Bausteine), Phase 6a/6b (`cv_ergebnisse`, Browser-Abgleich), Phase 4g-1 (`applications.link` = Originalseite).
- Codex nach `AGENTS.md`: kein `.env`, keine Live-DB, kein Push, Migration nicht einspielen; Protokoll; Commits deutsch mit `Agent: Codex`; nie `git add -A`/`-a`/`-f`.
- **Nie** absenden, nie „Weiter/Next/Submit/Absenden/Bewerben“ auf der Karriereseite klicken; nie Einwilligungs-/Datenschutz-/AGB-Häkchen setzen; nie Passwortfelder füllen; keine Captchas; keine künstlichen Verzögerungen oder Tipp-Simulation (Q184).
- Ausfüllen **nur** in Tabs, die über jobradars „Bewerben“ geöffnet wurden, dort auch Folgeseiten derselben registrierbaren Domain, höchstens 2 Stunden; **nie** auf Hosts aus `PORTALE` (`kern.mjs`).
- Bereits gefüllte Felder nie überschreiben; unklare Felder leer lassen.
- Texte wörtlich: Kasten „Jobradar hat {n} Felder ausgefüllt · {m} Pflichtfelder leer · Bitte prüfen und selbst absenden“; Knopf „Abgeschickt → als beworben markieren“; „Als beworben gespeichert (automatisch erkannt) · Rückgängig“; „Hast du bei {Firma} abgeschickt?“ mit „Ja“/„Nein“; „Auf Jobportalen füllt Jobradar nicht aus.“; „Konto vorhanden ({E-Mail}, seit {Datum}) – Chrome füllt dein Passwort“; „Hast du hier ein Konto?“ mit „Ja, merken“/„Nein, registrieren“; „Konto angelegt?“ mit „Ja“.
- Status nur über `aufBeworben` (`web/lib/bewerbung-schutz.ts`); zusätzlich nur wenn leer: `bewerbungsweg` = „Karriereseite“, `starttermin` = `fruehesterStart(...)`.
- Danke-Erkennung nur nach Absenden-Klick des Nutzers und innerhalb von 60 s; Nachfrage ab 30 min nach `helfer_geoeffnet_am`.
- Dateien nur über kurzlebige signierte Links (≤ 10 min); Paket nie in `chrome.storage.local`, nur `storage.session` (Zugriff `TRUSTED_CONTEXTS`, wie heute).
- Test-Formulare sind nachgebaut und gekürzt, keine Kopien fremder Seiten; keine echten persönlichen Daten in Tests.

## Review Focus

1. Greenhouse-Formular als iframe in der Firmenseite → wird gefüllt (Inhalts-Skript in allen Frames; Frames bekannter Bewerbungssysteme im gebundenen Tab erlaubt) (Test in Task 6).
2. Formular mit nur einem Datei-Feld „Dokumente“ (mehrfach) → CV, Anschreiben, alle Anlagen dort; einfach (nicht mehrfach) → nur CV, Hinweis (Test in Task 7).
3. Nutzer klickt „Absenden“, Seite zeigt Fehlermeldung statt Danke → kein Status (Test in Task 7).
4. Nutzer öffnet im gebundenen Tab eine fremde Website (anderer Host) → nichts wird gefüllt (Test in Task 6).
5. „Rückgängig“ nach Erkennung, aber Nutzer hat inzwischen selbst den Status auf „Im Gespräch“ gesetzt → nichts zurücksetzen (Test in Task 3).

---

### Task 0 (Claude, vor Codex): Bedingungen und Merkmale echter Seiten

- [ ] Je System 2 echte Karriereseiten (Greenhouse, Personio, Workday, SmartRecruiters, Lever): verlinkte Bedingungen lesen (Workday: Verweis auf die Workday-Website-Bedingungen?), Ergebnis je System „Adapter bauen: ja/nein“ hier eintragen.
- [ ] Je System notieren (ohne Absenden): Feldnamen/Beschriftungen, Datei-Felder, Absenden-Knopf, Merkmal der Danke-Seite (Adresse/Text, aus Hilfeseiten des Systems). Daraus die nachgebauten Fixtures in Task 7 vorgeben.
- [ ] Ergebnis in `docs/agenten-protokoll.md` und diesem Plan.

### Task 1: Migration 030 (ursprünglich 024)

**Files:** Create `supabase/migrations/030_bewerben_helfer.sql`; Test `web/tests/bewerben-migration.test.ts`; vorbereitete SQL-Abnahme `tests/sql/bewerben_helfer.sql`

**Interfaces — Produces:** `briefkopf` + `gehalt_wunsch integer check (gehalt_wunsch between 1 and 10000000)`, `kuendigung_menge integer check (kuendigung_menge between 0 and 24)`, `kuendigung_einheit text check in ('wochen','monate')`, `kuendigung_termin text check in ('beliebig','monatsende','quartalsende','sofort')`; `applications` + `helfer_geoeffnet_am timestamptz`, `abgeschickt_quelle text check in ('knopf','erkannt','nachfrage','hand','mail')`; `bewerberkonten(owner_id uuid default auth.uid() → auth.users on delete cascade, host text not null, email text, angelegt_am date not null default current_date, quelle text not null check in ('helfer','hand'), primary key (owner_id, host))`, RLS `owner_id = auth.uid()`, `revoke all … from anon`.

- [x] Step 1: Failing test liest die SQL-Datei (Regex wie `unterlagen-migration.test.ts`): alle Spalten/Checks oben, RLS + Policy + revoke für `bewerberkonten`, kein `drop table`, kein Passwortfeld (`/passw/i` kommt nicht vor).
- [x] Step 2: FAIL → Step 3: Migrationsdatei → Step 4: statischer PASS. Lokaler Grundlagencommit mit Task 2; echte SQL-/RLS-/Wiederholbarkeitsabnahme bleibt offen.

### Task 2: Reine Funktionen

**Files:** Create `web/lib/bewerben.ts`; Test `web/tests/bewerben.test.ts`

**Interfaces — Produces:**
- `fruehesterStart(heute: Date, menge: number, einheit: "wochen"|"monate", termin: "beliebig"|"monatsende"|"quartalsende"|"sofort"): Date`
- `vorauswahl(empfohlen: string[] | null, cvIds: string[], anlagen: {id: string}[]): { cv: string | null; alternative: string | null; anlagen: string[]; mussAbgleichen: boolean }` — `empfohlen` nur mit IDs aus `cvIds`; `null` → `mussAbgleichen: true`.
- `nachfrageNoetig(a: { status: string; helfer_geoeffnet_am: string | null }, jetzt: Date): boolean`
- `darfRueckgaengig(a: { status: string; abgeschickt_quelle: string | null }): boolean` — nur `status === "beworben" && abgeschickt_quelle === "erkannt"`.
- `istDankeSeite(url: string, text: string): boolean` (allgemeine Merkmale aus dem Design; von Task 7 importiert, deshalb als `.mjs`-taugliches reines Modul ohne Next-Imports, Datei `browser-erweiterung/chrome/danke.mjs`; kein ungenutzter Web-Re-Export).
- [x] Step 1: Failing tests:
```ts
fruehesterStart(new Date(2026,10,19), 3, "monate", "beliebig") → 2027-02-20
fruehesterStart(new Date(2026,10,19), 3, "monate", "monatsende") → 2027-03-01
fruehesterStart(new Date(2026,10,19), 3, "monate", "quartalsende") → 2027-04-01
fruehesterStart(new Date(2026,10,19), 3, "monate", "sofort") → 2026-11-19
fruehesterStart(new Date(2026,11,20), 4, "wochen", "beliebig") → 2027-01-18
fruehesterStart(new Date(2027,0,31), 1, "monate", "beliebig") → 2027-03-01   // Fristende 28.02.
vorauswahl(["b","a"], ["a","b"], [{id:"z"}]) → { cv:"b", alternative:"a", anlagen:["z"], mussAbgleichen:false }
vorauswahl(null, ["a"], []) → { cv:null, alternative:null, anlagen:[], mussAbgleichen:true }
vorauswahl(["fremd"], ["a"], []).cv === null
nachfrageNoetig({status:"gemerkt", helfer_geoeffnet_am: <jetzt-31min>}, jetzt) === true; <jetzt-29min> → false; status "beworben" → false; null → false
darfRueckgaengig({status:"im_gespraech", abgeschickt_quelle:"erkannt"}) === false   // Review Focus 5
istDankeSeite("https://x.example/jobs/1/thank-you", "") === true
istDankeSeite("https://x.example/apply", "Vielen Dank für Ihre Bewerbung") === true
istDankeSeite("https://x.example/apply", "Bitte füllen Sie alle Pflichtfelder aus") === false   // Review Focus 3
```
- [x] Step 2: FAIL → Step 3: implementieren → Step 4: PASS; lokaler Grundlagencommit zusammen mit Task 1. Noch kein produktiver Aufrufer, Task 7 muss Nutzer-Klick und 60-Sekunden-Fenster zusätzlich erzwingen.

### Task 3: Schnittstellen

**Lokaler Stand 30.11.:** gebaut. Zusätzlich `POST /api/bewerben/<id>/nachfrage-nein`, weil „Nein“ den Zeitstempel löschen muss. GET aus der eigenen App mit `X-Jobradar: bewerben` und Browser-Header `Sec-Fetch-Site: same-origin` (oder passender Origin); private Antworten `no-store`. Nur HTTPS-Ziele außerhalb von `PORTALE`, eigene Speicherpfade/Arten, 600-Sekunden-Links. Bestehende Datenbank-/Statusfehler geschlossen behandeln. Automatisch erkannte Bestätigung mit bereits vorhandenem Bewerbungsdatum liefert 409; Nutzer bestätigt dann bewusst von Hand. Quelle und Status in einem bedingten Schreibbefehl über `aufBeworben`, statt nachträglicher Quellenänderung. Manuelle Status-/Datumseingaben als `hand` markieren. Tatsächliche RLS-/SQL-Ausführung bleibt offen.

**Files:** Create `web/app/api/bewerben/[id]/route.ts` (GET), `web/app/api/bewerben/[id]/abgeschickt/route.ts` (POST), `web/app/api/bewerben/[id]/rueckgaengig/route.ts` (POST), `web/app/api/bewerberkonten/route.ts` (POST, DELETE), `web/lib/bewerben-api.ts`; Test `web/tests/bewerben-api.test.ts`

**Interfaces — Produces:**
- GET → `{ bewerbung: {id, firma, titel, link}, profil: {vorname, nachname, strasse, plz, ort, telefon, email, linkedin, gehalt_wunsch, kuendigungsfrist_text, fruehester_start: "YYYY-MM-DD"}, dateien: [{art: "cv"|"anschreiben"|"zeugnis"|"zertifikat"|"sonstiges", name, url}], konto: {email, angelegt_am} | null }`; setzt `helfer_geoeffnet_am = now()`. Vorname/Nachname aus `briefkopf.name` (letztes Wort = Nachname). Dateien: CV, Anschreiben, angehakte Anlagen (`bewerbung_anlagen`); signierte Links 600 s.
- POST abgeschickt `{quelle: "knopf"|"erkannt"|"nachfrage"}` → `aufBeworben` + Felder aus Global Constraints + `abgeschickt_quelle` (nur wenn Status vorher `gemerkt`); Antwort `{ok: true, status}`.
- POST rueckgaengig → nur wenn `darfRueckgaengig`; setzt `status='gemerkt'`, `beworben_am=null`, `abgeschickt_quelle=null` mit Bedingung auf unveränderten Status.
- POST bewerberkonten `{host, email, quelle}`; DELETE `?host=`.
- Alle: Anmeldung wie `/api/stellen-import` (gleiche Origin-/Sitzungsprüfung), fremde ID → 404.
- [x] Step 1: Failing tests mit Fetch-Attrappen-Muster aus `tests/stellen-import.test.ts`: GET fremde Bewerbung → 404; GET setzt `helfer_geoeffnet_am`; Dateien mit Art und `expiresIn 600`; abgeschickt bei `gemerkt` → `abgeschickt_quelle` gesetzt; bei `im_gespraech` → unverändert, `ok`; rueckgaengig bei `im_gespraech` → 409, nichts geschrieben (Review Focus 5); fremde Origin → 403.
- [x] Step 2: FAIL → Step 3 → Step 4: PASS; gemeinsamer lokaler Website-Commit mit Tasks 4–5, da Oberfläche und Schnittstellen zusammengehören.

### Task 4: „Unterlagen“: Profilwerte und Konto-Merker

**Lokaler Stand 30.11.:** gebaut; bestehendes Briefkopf-Format um optionale Profilwerte ergänzt, alte Aufrufer ohne Zusatzfelder bleiben kompatibel. Konto-Host/E-Mail vor dem Schreiben geprüft, Besitzer ausschließlich aus Sitzung; bestehende Merker werden nicht still überschrieben. Formulare bewahren Eingaben bei Fehlern.

**Files:** Modify `web/app/unterlagen/briefkopf.tsx`, `web/lib/unterlagen.ts` (`pruefeBriefkopf` um die neuen Felder), Create `web/app/unterlagen/konten.tsx`; Test `web/tests/unterlagen.test.ts`
- [x] Step 1: Failing tests: `gehalt_wunsch` „85.000“ → 85000; negativ → fehler; `kuendigung_menge` 25 → fehler; `kuendigung_termin` „irgendwann“ → fehler.
- [x] Step 2–4: Felder Gehaltswunsch (€/Jahr), Kündigungsfrist (Zahl + Wochen/Monate + Endtermin), darunter „Frühester Start heute gerechnet: {Datum}“ (`fruehesterStart`); Liste „Konten auf Karriereseiten“ (Host, E-Mail, seit, Löschen) und „Konto hinzufügen“.
- [x] Step 5: Gemeinsamer lokaler Website-Commit mit Tasks 3/5.

### Task 5: „Bewerbung anlegen“ und „Bewerbung vorbereiten“

**Lokaler Stand 30.11.:** gebaut; Direktseite und abgefangenes Seitenfenster angebunden. Bei fehlender Empfehlung läuft der bestehende Abgleich an; ausdrückliche eigene CV-Wahl ist möglich. Nach einer früheren Vorbereitung bleiben gespeicherte Anlagen-Haken erhalten. „Ohne“ löst nur die Anschreiben-Verknüpfung, das Dokument bleibt in Unterlagen. „Vorlage übernehmen“ nutzt denselben PDF-/Speicherbaustein wie Runde 1. Übergabe nur nach erfolgreichem Speichern; Antwort binnen 1 s als `{jobradar: "bewerben-ok", id: bewerbungId}`. Das Inhalts-Skript muss in Task 6 diese Bestätigung sofort geben, bevor Dateien geladen werden. Kein ACK → normaler Link + Anleitung, auch wenn der Browser den neuen Tab blockiert. Keine neue Erweiterung oder Berechtigung aktiviert. Mehrteilige Auswahl-Speicherung ist als `shortcut:` mit Wiederholung bei Fehler dokumentiert; Fehler verhindern die Übergabe.

**Files:** Create `web/app/bewerbung/[id]/vorbereiten.tsx`; Modify `web/app/stellen/page.tsx`, `web/app/stellen/[id]/page.tsx` (Knopf „Bewerbung anlegen“ unter „Merken“), `web/app/stellen/actions.ts` (`bewerbungAnlegen(jobId)` = `anlegenAusJob` + Weiterleitung `?vorbereiten=1`), `web/app/bewerbung/[id]/inhalt.tsx` (Knopf bei `gemerkt`, Nachfrage-Leiste); Test `web/tests/bewerben-ui.test.ts`
- [x] Step 1: Failing tests (reine Teile): Nachfrage-Leiste erscheint genau bei `nachfrageNoetig`; Knopf „Bewerben“ wartet auf CV-Wahl/Empfehlung; Link ist Portal → Hinweis „Auf Jobportalen füllt Jobradar nicht aus.“ statt Weitergabe an die Erweiterung.
- [x] Step 2–4: Fenster in der Reihenfolge des Designs; CV aus `vorauswahl`, bei `mussAbgleichen` startet der 6b-Abgleich (vorhandene Funktion aus 6b) mit „Wird abgeglichen …“; Anschreiben-Bausteine aus Runde 1; Eckdaten einklappbar. „Bewerben“: speichert Auswahl (CV, Anschreiben, Anlagen-Haken, `gehalt_wunsch`, `kuendigungsfrist`), holt `GET /api/bewerben/<id>`, sendet `window.postMessage({jobradar: "bewerben", paket}, location.origin)` und öffnet **nicht** selbst; antwortet die Erweiterung binnen 1 s nicht mit passender Bewerbungs-ID, öffnet die Seite `link` selbst mit Hinweis und sichtbarem Ersatzlink. Kanban-Animationen unverändert.
- [x] Step 5: Gemeinsamer lokaler Website-Commit mit Tasks 3/4.

### Task 6: Erweiterung: Übergabe und Tab-Bindung

**Files:** `browser-erweiterung/chrome/manifest.json`, `background.js`, `kern.mjs`, neu `helfer.mjs`, `inhalt.js`, `helfer.test.mjs`; bestehende Import-Vertragstests angepasst.

**Umgesetzt:** `erstelleHelfer` prüft tatsächliche Chrome-Absender und aktuelle Top-Tab-Adresse; Bindungen im Sitzungsspeicher zwei Stunden. Erlaubt nur ursprünglichen Host und seine Unterdomains nach Entfernen von `www.`, bei geteilten Greenhouse-/Lever-Hosts zusätzlich denselben Mandantenpfad. Bekannte unterstützte ATS-Frames nur innerhalb eines weiterhin gültigen Ziel-Tabs. Schließen, Beenden oder App-Wechsel entfernen Bindung/Registrierung. Signierte ausgewählte Dateien nur im Hintergrund, ohne Cookies/Weiterleitungen, maximal 50 MB, kleine Nachrichtenblöcke und flüchtiger begrenzter Cache.

**Abweichungen mit Grund:** HTTPS statt `<all_urls>`; schmale statische ATS-Skripte plus dynamische Registrierung auf eigener App/genauem Firmenziel statt Skripten auf allen Seiten. Damit keine Skriptausführung auf Jobportalen. Keine unsichere Vermutung registrierbarer Domains aus den letzten zwei Namensteilen; Geschwisterdomains gegebenenfalls neu vorbereiten. Workday/SmartRecruiters trotz älterer Hostliste gesperrt. API nutzt den tatsächlichen Chrome-Sender statt vom Inhalt übergebener Tab-ID.
- [x] Step 1: Neue Testdatei zunächst rot ohne Implementierung; anschließend Origin/Frame/Top-Tab, Ablauf, Subdomain, Mandantenwechsel, Portal-/Systemsperren, Aufräumen und geschützter Dateitransport geprüft.
- [x] Step 2–4: implementiert; neue und bestehende Importtests grün.
- [x] Step 5: gemeinsamer lokaler Erweiterungscommit mit Tasks 7–8 und Website-Anschluss, da das Protokoll beide Seiten benötigt; Hash im Agentenprotokoll.

### Task 7: Erweiterung: Ausfüllen, Erkennen, Konto

**Files:** gemeinsame Erkennung/Kasten in `browser-erweiterung/chrome/inhalt.js`; gemeinsame Danke-Regel in `danke.js`, kompatibler ESM-Import über `danke.mjs`; künstliche Fixtures `tests/formular.html`, `tests/allgemein.html` und Chrome-Proben `tests/ausfuellen.py`, `tests/erweiterung.py` unter dem Erweiterungsordner. Website-Anschluss: Konto-GET, globale Rückmeldung/Aktualisierung, ausdrückliche Ablehnung mit normalem Ersatzlink; Profil-/Merkerexport mit Eigentümerfilter.

**Umgesetzt:** native Feldsetter/Ereignisse und `DataTransfer`; nur eindeutige sichtbare Standardfelder, vorhandene Werte geschützt. Verdecktes Datei-Feld nur mit sichtbarer zugehöriger Beschriftung. Unbekannte Arbeitgeberfragen/Passwörter/Einwilligungen bleiben manuell. Generisch mehrfach: alle ausgewählten Dateien; einfach: nur CV plus Hinweis. Spezifische Arten gehen vor „Sonstiges“, Mehrdeutigkeit bleibt manuell. Benutzerkasten mit Wiederholen/Beenden/Bestätigen/Rückgängig/Konto-Merker. Nur echte Nutzeraktion, gültiges Formular und neue positive Bestätigung innerhalb 60 Sekunden können `erkannt` auslösen; programmatisches `requestSubmit`, Registrierungen, sichtbare Fehler und schon vorher vorhandener Danke-Text genügen nicht.

**Abweichungen mit Grund:** Eine Beschriftungserkennung statt unbewiesener interner IDs oder fünf gleicher Adapterdateien. Kein Workday-/SmartRecruiters-Adapter und keine Umgehung durch allgemeinen Fallback. Installierter Chrome statt neuem jsdom; isolierte DOM-Probe plus tatsächlich entpackte Erweiterung im frischen künstlichen Profil. Freie Fixtures statt kopiertem Arbeitgeber-HTML. Kein produktives Arbeitgeber-Ausfüllen getestet.
- [x] Step 1: Tests zuerst rot ohne Inhalts-Skript; verdeckter beschrifteter Upload danach zunächst rot und korrigiert. Konto-GET und Export ebenfalls vor Implementierung rot. Erhalt vorhandener Werte, Dateizuordnung, echte Nutzeraktion und Registrierung/Fehler in den künstlichen Proben geprüft.
- [x] Step 2–4: implementiert; Konto-/Statusmeldungen ausschließlich über verbundenen App-Tab, globale Aktualisierung dort. DOM-Proben Desktop/Handy und native künstliche Chrome-Erweiterungsprobe grün.
- [x] Step 5: gemeinsamer lokaler Commit mit Tasks 6/8; Hash im Agentenprotokoll.

### Task 8: Datenschutz, Doku, Halt

**Files:** Modify `web/app/datenschutz/page.tsx` (Satz aus Design Abschnitt 5), `browser-erweiterung/chrome/README.md` (neue Berechtigung, Neu laden, Grenzen), `docs/STATUS.md`, `docs/agenten-protokoll.md`, `docs/codex-warteschlange.md`
- [x] Step 1: Vollständige Web-/Erweiterungstests mit Netzsperre, direkte lokale Typprüfung, Erweiterungs-ZIP 0.2.0 und isolierter Produktionsbau grün. Neue Website-/Formularklickfälle auf 1280/390 sowie tatsächlich geladene Erweiterung gegen künstlichen lokalen Server grün. Exakte Befehle/Zahlen/Grenzen im Agentenprotokoll; kein ungeschützter Normalbuild mit echten Umgebungsdateien.
- [x] Step 2: Datenschutz, README/Optionen/Installationshinweis, Rechercheprotokoll, Plan, STATUS, Entscheidungen, Warteschlange und Agentenprotokoll im gemeinsamen lokalen Erweiterungscommit.
- [ ] Step 3: 🛑 Unabhängige Prüfung und isolierte SQL-/RLS-Abnahme fehlen. Migration **030** ist laut Nutzer bereits eingespielt, nicht erneut anfordern. Nach separat freigegebener Veröffentlichung Erweiterung neu laden, neue HTTPS-Berechtigung bestätigen und App-Tab neu laden. Claude prüft mit Wegwerf-Konto `…@example.com` und lokaler Test-Karriereseite den ganzen Ablauf (anlegen → vorbereiten → bewerben → ausgefüllt → Absenden auf der Testseite → „automatisch erkannt“ → Rückgängig → Nachfrage), dann auf je einer echten Seite der freigegebenen Systeme **nur bis zum Ausfüllen, ohne Absenden**; Wegwerf-Konto löschen. Workday/SmartRecruiters bleiben bis belastbarer Freigabe gesperrt. Vor jedem Push P35; kein automatischer Beginn von Nr. 11b.
