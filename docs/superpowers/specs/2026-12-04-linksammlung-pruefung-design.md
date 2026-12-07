# Linksammlung (Teil B) und Listen-Prüflauf (Teil C) – Design

Stand 2026-12-04 (Claude). Entscheidungen Q474, Q475, Q512–Q517 in `docs/fragen-und-antworten.md`.
**Öffentliche Datei:** Admin-Listen-Daten (Namen, Firmen, Adressen) stehen nur in der Datenbank.

## 1. Warum

Der Admin trägt Ranglisten von Hand ein (Admin → Ranglisten, „Diese Liste einfügen“). Zwei Lücken:

1. **Neue Ausgaben fallen nicht auf.** Ranglisten erscheinen jährlich neu; heute merkt niemand, wann. Nutzerwunsch
   (2026-11-28): bei neuer Ausgabe Telegram-Meldung und farbige Markierung, „damit klar ist, dass das eingetragen werden muss“.
2. **Eingetragene Firmen bleiben ohne Stellen.** Viele Firmen aus Listen haben „Karriereseite nicht gefunden“ oder
   „keine Website bekannt“ (öffentlich 180 + 12, dazu Admin-Listen-Firmen (nur Datenbank)). Nutzer: „Im Nachgang müssen alle
   offenen Karriereseiten aber wieder gefunden werden“ und „Sei kreativ bei der Suche nach Karriereseiten“.

**Erfolg:** Der Admin sieht jede neue Ausgabe ohne selbst zu suchen, und offene Firmen bekommen ihre Karriereseite
ohne Handarbeit, ohne dass Regeln zu Fairness, Kosten oder Datenschutz aufgeweicht werden.

## 2. Ziele, Nicht-Ziele, Anti-Ziele

**Ziele**
- B1 Monatlicher Lauf findet je Link die aktuelle Ausgabe und aktualisiert die Linksammlung.
- B2 Neue (oder unsicher erkannte) Ausgabe → Link gelb mit Text „Neue Ausgabe – eintragen“, bis sie gespeichert ist.
- B3 Telegram-Nachricht je Lauf an den Admin mit den betroffenen Links.
- C1 Offene Firmen (öffentlich und privat) bekommen Website und Karriereseite, gestuft: Regeln → Diagnose → Claude.
- C2 Gefundene Firmen werden für die **nächste** Nacht zum Einrichten freigegeben (nicht erst sonntags/nach 30 Tagen).
- C3 Admin-Übersicht je eingetragener Ausgabe: alle Firmen mit Stand.

**Nicht-Ziele**
- Keine Namensprüfung der Listen im Lauf (läuft schon im Chat, Q512).
- Kein automatisches Eintragen von Ranglisten; Einfügen bleibt Handarbeit des Admins (CLAUDE.md 4.8).
- Keine neuen Adapter für unbekannte Bewerbersysteme (eigene Pakete); Teil C findet nur die Adresse.

**Anti-Ziele (wäre ein Fehlschlag, auch wenn es technisch läuft)**
- Abrufe vom PC des Nutzers, Umgehen von robots.txt/403, Abruf von Jobportalen oder Ranglisten-Seiten.
- Admin-Listen-Daten in öffentlichen Dateien, Logs, Artefakten, Commits.
- Zuordnung `hand-link-<Nr>` ↔ gespeicherte Ausgaben geht verloren.
- Falsche Karriereseite einer anderen Firma (Namensgleichheit) wird übernommen.

## 3. Rahmen

- Läuft nur auf GitHub Actions (CLAUDE.md 3.8). KI mit Firmen-/Listenbezug nur über `claude -p` mit Abo-Token
  `CLAUDE_CODE_OAUTH_TOKEN`, kleinstes passendes Modell (Haiku), nur Werkzeug Websuche (CLAUDE.md 3.2). Kein Groq.
- Scraping-Regeln unverändert: 1 Anfrage/s/Domain, robots.txt, eigener User-Agent, 403 = Verbot (Q288).
- Secrets im privaten Repo vorhanden: `CLAUDE_CODE_OAUTH_TOKEN`, `SUPABASE_DB_URL`, `SUPABASE_URL`,
  `SUPABASE_SERVICE_KEY`. **Fehlen:** Telegram-Secrets (Nutzer-To-do 42) → B3 wirkt erst danach; B2 sofort.
- Admin-Listen und ihre Firmen existieren nur in der Datenbank; öffentliche Firmen in `data/companies.csv`.

## 4. Bauwege (Approaches)

**Teil B, Markierung (Q517):**
- **Gewählt: kleine Datenbank-Ergänzung.** Zwei Spalten an `stoebern_links`; gelb, bis eine Ausgabe nach dem Fund
  gespeichert ist. Erkennt auch Seiten mit gleichbleibender Adresse und unsichere Fälle (Q516). Kostet eine Migration.
- Verworfen: ohne Datenbank-Änderung nur die Adresse tauschen (gelb, wenn gespeicherte Ausgabe andere Adresse hat):
  versagt bei gleichbleibender Adresse, kann „unsicher“ nicht ausdrücken.
- Verworfen (Claudes Befund, früherer Plan): „Tabelle ersetzen“ – zerstört `id` und damit `hand-link-<id>`.

**Teil C, Suche (Q514):**
- **Gewählt: Stufen Regeln → Diagnose → Claude.** Billige Regeln zuerst (ohne KI, nachts), Claude nur für den Rest.
- Verworfen: Claude-Websuche für alle (Abo-Kontingent, ~200 Firmen); nur Regeln + Diagnose (lässt die schweren Fälle offen).

## 5. Teil B im Detail

**Eine Migration für B und C (nächste freie Nummer beim Bau; heute 035, Pendelzeit Task 1 braucht ebenfalls eine):**
`stoebern_links` + `neue_ausgabe_jahr int null` (gefundenes Jahr, null = unsicher) + `neue_ausgabe_seit date null`
(Datum des Funds; null = nichts Neues); neue Tabelle `firmen_diagnose` (Stufe 2, Abschnitt 6:
`name` → `companies(name)`, Text der Diagnose, Datum), wie `verworfene_stellen` (034): `revoke all` von `anon` und
`authenticated`, nur `service_role`; die Admin-Seite liest sie serverseitig mit dem Admin-Client nach der
Admin-Prüfung. (Eine Spalte in `companies` ginge nicht: `authenticated` liest `companies` ganz, Freunde sähen sie.)
Rechte an `stoebern_links` wie bestehend (Lesen `authenticated`, Schreiben nur `service_role`). Idempotent, Rückfall der Seite ohne Migration (Spalten fehlen → keine
Markierung, keine Diagnose, kein Fehler).

**Gelb-Bedingung passt zu den Rechten (geprüft):** Der Admin sieht über `ranking_ausgabe_aktuell` alle noch gültigen
Ausgaben; eine gerade gespeicherte ist sichtbar. Ist die letzte Ausgabe abgelaufen (13 Monate), zählt sie nicht –
richtig so, dann muss ohnehin neu eingetragen werden.

**Monatslauf (privates Repo, `.github/workflows/linksammlung.yml`, 1. des Monats + von Hand):**
1. Skript liest per DB alle `stoebern_links` (beide Arten) und je `einfuegen`-Link das Jahr der neuesten gespeicherten
   Ausgabe der Liste `hand-link-<id>` (aus `ranking_ausgaben`).
2. `claude -p` (Haiku, nur Websuche) bekommt je Link Nummer, Titel, Adresse, letztes Jahr; liefert genau ein JSON-Array
   `[{"id": 12, "url": "https://…", "jahr": 2026 | null, "neu": true | false | "unsicher"}]`, keine Ränge, keine Firmennamen.
   Für `stoebern`-Links und neue Sammlungs-Links gilt der alte Plan (Katalog privat, Titel + Adresse).
3. Prüfung ohne KI (sonst nichts schreiben, Lauf rot): nur bekannte `id`s oder neue `stoebern`-Zeilen, nur `https://`,
   Titel 1–120 Zeichen, keine Jobportale, höchstens 40 Einträge, `jahr` 2000…aktuelles Jahr+1.
4. Schreiben in einer Transaktion, **je Nummer** (`update … where id=`), nie löschen/ersetzen:
   neue Adresse übernehmen; bei `neu` = true oder „unsicher“ `neue_ausgabe_seit = heute` (nur wenn bisher null) und
   `neue_ausgabe_jahr`; `geprueft_am = heute`. Bei bekanntem neuen Jahr wird **nur die Jahreszahl im Titel** ersetzt
   (Claudes Entscheidung): Das Speichern liest das Ausgabejahr aus dem Titel (`listen-speichern.ts`), sonst landete die
   neue Ausgabe unter dem alten Jahr und überschriebe die alte (Ausgabe-ID `hand-link-<Nr>-<Jahr>`). Der Listenname
   (Titel ohne Jahr) und die Liste `hand-link-<Nr>` bleiben gleich. Bei „unsicher“ bleibt der Titel; speichert der
   Admin dann, ersetzt er die Ausgabe desselben Jahres – bewusst hingenommen (Q516).
5. Telegram (sobald Secrets da): eine Nachricht an den Admin mit den Titeln der markierten Links, getrennt nach
   „neu“ und „unsicher“. Fehlen die Secrets, wird die Nachricht übersprungen, der Lauf bleibt grün und schreibt nur
   „Telegram nicht eingerichtet“ ins Log (Claudes Entscheidung: To-do 42 ist bekannt, ein monatlich roter Lauf wäre
   Lärm). Logs/Artefakte nur Zahlen.

**Website (`web/app/admin/ranglisten/page.tsx`, nur Admin):**
- Gelb (Q515), wenn `neue_ausgabe_seit` gesetzt und **keine** Ausgabe der Liste `hand-link-<id>` mit
  `veroeffentlicht_am >= neue_ausgabe_seit` existiert. Text „Neue Ausgabe – eintragen“ (bei unsicher zusätzlich
  „(Jahr unklar)“), Knopf „Diese Liste einfügen ↗“ sichtbar, auch wenn eine ältere Ausgabe noch gültig ist.
  Gelb hat Vorrang vor grau „✓ eingetragen“. Gelbe Links stehen in ihrer Kategorie oben.
- Speichert der Admin die Ausgabe, verschwindet gelb von selbst (Bedingung oben). Kein Zurücksetzen nötig;
  der nächste Monatslauf setzt `neue_ausgabe_seit` wieder auf null, wenn er nichts Neues findet.
- Farbe nur in `web/app/stil/utilitaer.css`, Kontrast nach WCAG AA, Text trägt die Bedeutung (nicht nur Farbe).
- **Folge von Q516 (bewusst):** Liefert eine Seite dauerhaft kein Jahr, kann derselbe Link jeden Monat erneut gelb
  werden, obwohl die Ausgabe schon eingetragen ist. Vom Nutzer so gewählt.

## 6. Teil C im Detail

**Wer:** alle Firmen mit `status` ≠ aktiv und Grund „Karriereseite nicht gefunden“, „keine Website bekannt“,
„Website nicht erreichbar“ oder „Probe fehlgeschlagen“. **Nie** bei „robots.txt verbietet Abruf“, „lehnt Abruf ab
(403)“, „Website ist ein Jobportal“ – dort nur dann, wenn eine **andere** Adresse (z. B. Bewerbersystem) gefunden wird,
deren Host selbst erlaubt ist.

**Stufe 1 – Regeln (ohne KI, im nächtlichen Einrichtungslauf, `scraper/einrichtung.py`):**
Neue Kandidaten-Adressen aus der Musteranalyse der 233 aktiven Firmen (Q514-Notiz im Fragenprotokoll), zusätzlich zu
`PFADE`/`UNTERADRESSEN` auf derselben Domain:
- andere Endung derselben Marke: `.com`↔`.de`↔`.group`, `<marke>-group.com`;
- Karriere-Hosts der Marke: `jobs.<marke>.com`, `careers.<marke>.com`, `karriere.<marke>.de`, `<marke>.jobs`,
  `<marke>-jobs.com`, `jobs-<marke>.com`;
- Bewerbersysteme mit öffentlicher Schnittstelle, Kennung aus dem Firmennamen (Greenhouse, Lever, Ashby,
  SmartRecruiters, Personio; nur Abruf der öffentlichen Stellenliste, kein Formular);
- Treffer zählt nur, wenn die Seite zur Firma gehört (`_gleiche_firma`/Impressum-Domain) und Stellen liefert.
`SUCHVERSION` erhöhen, damit alle offenen öffentlichen Firmen einmal neu versucht werden. Private Firmen erreicht
Stufe 1 im bestehenden Sonntagslauf (`privat_alle`), ohne Daten-Eingriff (Claudes Entscheidung: höchstens 6 Tage
Verzögerung, dafür kein Zurücksetzen von `status_grund` per Hand).

**Stufe 2 – Diagnose (ohne KI):** Je Firma ein maschinenlesbarer Grund, was versucht wurde und warum es scheiterte
(z. B. „nur JavaScript“, „kein Karriere-Link“, „mehrere Portale“, „andere Endung erreichbar, keine Stellen“).
Gespeichert in der neuen Admin-Tabelle `firmen_diagnose`, **nicht** in `status_grund` (Claudes Entscheidung:
`status_grund` ist fester Wortlaut, an dem Code hängt, z. B. „keine Website bekannt“, robots/403-Ausschluss).
Öffentlich nur für öffentliche Firmen zusätzlich in `karriereseite_nicht_gefunden.md`.
Stufe 3 bekommt nur Firmen, bei denen eine Websuche helfen kann.

**Stufe 3 – Claude-Websuche (Haiku, Bündel, Tagesgrenze):**
- Öffentliche Firmen: eigener Workflow im öffentlichen Repo nach dem Sicherheitsmuster von `firmendaten.yml`
  (Claude ohne Bash, nur Websuche; ein Skript ohne KI prüft die Antwort und schreibt allein
  `data/firmen_korrekturen.csv`, `name,feld,wert,quelle`) → PR, Zweitprüfung durch Claude (Q298), Merge nach
  Klick-OK (Q449). Die Korrektur macht die Firma sofort fällig (`korrektur_hash`). (Claudes Entscheidung: eigener
  Workflow statt Wiederverwendung, weil `firmendaten.yml` an Issue-Labels hängt.)
- Private Firmen: im privaten Repo, Ergebnis direkt in die Datenbank (`setze_einrichtung`: `website`, `careers_url`,
  `status_grund` leer) → die nächste Nacht richtet sie als „neu“ ein (C2).
- Nur eindeutige Treffer (offizielle Domain der Firma, keine Jobportale, kein Namensvetter); sonst offen lassen mit
  Grund „Claude: nicht eindeutig“. Höchstens N Firmen je Lauf (Kontingent), einmalig ~200, danach nur neue.

**Übersicht (C3, Q475):** Auf Admin → Ranglisten je eingetragener Ausgabe aufklappbar alle Firmen mit Stand
(aktiv mit Stellen / Karriereseite gefunden / keine Website bekannt / Grund aus Stufe 2). Verknüpfung über
`ranking_firmen.unternehmen` → `companies.name` (Fremdschlüssel, jede Listenfirma hat also einen Firmeneintrag).
Daten nur aus der Datenbank, nur Admin (RLS), Code generisch.

## 7. Reihenfolge

B vor C (Claudes Vorschlag, Q512). Innerhalb C: Stufe 1+2 (ohne KI, sofort Nutzen) → Übersicht → Stufe 3.

## 8. Dem Bauenden überlassen

Spaltennamen im Detail, genaue Muster-Reihenfolge und Grenze N, JSON-Prüfskript, Aufbau der Prompts, Darstellung
der Übersicht im Hausstil, Tests (Attrappen, kein Netz; SQL in Wegwerf-PostgreSQL).

## 9. Halte-Punkte

- Migration: Nutzer spielt ein (nach Veröffentlichung der Seite, die sie liest).
- Erster Monatslauf und erster Stufe-3-Lauf von Hand; Claude prüft Ergebnis vor Freigabe des Zeitplans.
- Telegram erst nach Nutzer-To-do 42.

## Technischer Umsetzungsnachtrag 07.12.2026

Nach unabhängigem Abschlussreview: 040 ergänzt die Codes aus Q602 sowie ein admin-exklusives JSON-Objekt für Suchversuch (URL/Suchversion-Hash, Tag, ursprüngliche Sperrhosts). Leeren einer Diagnose erhält diese Metadaten. Öffentliche DB-Zeilen müssen tatsächlich Herkunft datei haben; private Namensvetter und noch nicht synchronisierte CSV-Firmen werden nicht als öffentliche DB-Datensätze behandelt. Eindeutigkeit erfordert einen tatsächlichen Quellenlink, geratene Domains zusätzlich Rückverweis und erfolgreiche Stellenprobe. Unbekannte Websites werden nur über die bestehende unabhängige Wikidata-Zuordnung bestätigt; andernfalls offenlassen. Nutzerentscheidung Q634 (07.12.): Ein Claude-Fund für eine Firma ohne bekannte Website zählt auch ohne Wikidata, wenn die Belegseite abrufbar ist (robots.txt, Domainpause, eigener User-Agent) und der normalisierte Firmenname auf ihr oder im Impressum derselben Domain steht; er bleibt Vorschlag (CSV/PR), nie direkt aktiv. Belegseiten werden nur im Actions-Lauf über denselben geschützten HTTP-Weg geprüft, nie lokal gegen echte Firmen. Zuerst 035, dann 040; Halt C bleibt Voraussetzung echter Läufe.
