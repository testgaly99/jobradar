# Projektweite Fragen und Antworten

## Q865 – 2026-12-15 20:04 Berlin (Claude; Import 1.5 Schritt (d), Handstart des Import-Laufs; Vorsorge, kein Vorfall)

- Frage (Klick): Import 1.5, Schritt (d) von 4: Der private Workflow und der Datenordner sind auf main (PRs #12 und #13 gemergt); der öffentliche Import-Code (PR #126) wartet noch auf die 9 Checks, ich merge ihn danach. Der Handstart liest dann die 855 bereinigten Korrekturen, prüft jede wie die Websuche (Regeln plus Beleg durch Abruf der Karriereseite, von GitHub aus, nicht von deinem PC), trägt private Firmen direkt in die Datenbank ein und gibt öffentliche Firmen als Korrekturzeilen aus, für die ich anschließend einen Korrektur-PR öffne. Aktive und vergebene Firmen werden übersprungen, das Zeitbudget sind 100 Minuten, der Rest wird vertagt und bei einem zweiten Start nachgeholt. Soll ich den Lauf nach dem Merge von #126 starten?
- Optionen: „Ja, nach Merge von #126 starten (Empfohlen)“ / „Nur #126 mergen, Lauf später“ / „Stopp, erst Fragen klären“.
- **Antwort (Nutzer, Klick): „Ja, nach Merge von #126 starten (Empfohlen)“.** Lauf-ID und Ergebnis im HANDOFF/Agentenprotokoll 15.12.

## Q864 – 2026-12-15 20:01 Berlin (Claude; Import 1.5 Schritt (c), zwei Code-PRs; Vorsorge, kein Vorfall)

- Frage (Klick): Import 1.5, Schritt (c) von 4: Zwei Code-Änderungen müssen live, damit der Import laufen kann. Erstens der Import-Code im öffentlichen Repo (Zweig `chatgpt-import`, gebaut am 14.12., Q809): Ich habe `origin/main` hineingemergt (keine Konflikte), 72 Tests der betroffenen Dateien sind grün, Sperrprüfung 0 Treffer, 0 Sperrmuster. Zweitens der private Workflow `chatgpt-import.yml` (Zweig `chatgpt-import` im privaten Repo, nur Handstart, gleiche Sperre wie die Karriere-Suche). Für beide würde ich hochladen, PR öffnen, CI abwarten und mergen. Soll ich beide PRs so durchziehen?
- Optionen: „Beide PRs hochladen + mergen (Empfohlen)“ / „Nur PRs öffnen, Merge nach Klick“ / „Später, nächste Sitzung“.
- **Antwort (Nutzer, Klick): „Beide PRs hochladen + mergen (Empfohlen)“.** PR-Nummern und Merge-Commits im HANDOFF/Agentenprotokoll 15.12.

## Q863 – 2026-12-15 20:00 Berlin (Claude; Import 1.5 Schritt (b), Recherche-Ordner ins private Repo; Vorsorge, kein Vorfall)

- Frage (Klick): Import 1.5, Schritt (b) von 4: Der ganze Recherche-Ordner (ChatGPT-Teile 1–3, Fable-Teile 4–6, Prüfberichte, Skripte, Sicherungskopien) liegt bisher nur auf deiner Platte und ist im privaten Repo nicht erfasst. Der Import-Workflow liest ihn aus dem privaten Repo (Zweig main), darum muss er dorthin. Ich würde einen neuen Zweig `chatgpt-daten` ab `origin/main` anlegen, den Ordner committen, hochladen, einen PR im privaten Repo öffnen und ihn mergen. Nichts davon ist öffentlich; das private Repo enthält schon die Firmenlisten. Soll ich das so machen?
- Optionen: „Committen + hochladen + PR + mergen (Empfohlen)“ / „Nur committen + hochladen, PR offen lassen“ / „Später, nächste Sitzung“.
- **Antwort (Nutzer, Klick): „Committen + hochladen + PR + mergen (Empfohlen)“.** Umsetzung: privater Zweig `chatgpt-daten`, 155 Dateien (1,1 MB), PR-Nummer im HANDOFF/Agentenprotokoll 15.12.

## Q862 – 2026-12-15 19:08 Berlin (Claude; Import 1.5 Schritt (a), Bereinigung der ChatGPT-/Fable-CSVs; Umsetzung von Q305/Q365, kein Vorfall)

- Frage (Klick): Import 1.5, Schritt (a) von 4: Vor dem Einspielen müssen die Korrektur-Dateien aller sechs Teile bereinigt werden, nach den früheren Entscheidungen Q305 (keine russischen Adressen) und Q365 (gleiche Karriere-URL nur einmal). Vorschau des Skripts: 4 russische Firmen (Gazprom, Sberbank, X5 Group, Magnit) verlieren ihre Adressen; 21 Gruppen teilen sich ein Portal, dort bleibt je eine Firma (Regel: kürzester Name, Ausnahme Kontron statt S&T), 24 Firmen wandern mit Grund „Dublette“ nach „nicht gefunden“, zum Beispiel bleibt Zeiss und Carl Zeiss, CARL ZEISS AG, Carl Zeiss Meditec gehen raus; Deutsche Telekom bleibt, T-Mobile Deutschland geht raus. Vorher werden Sicherungskopien angelegt. Soll ich die Bereinigung so anwenden?
- Optionen: „Ja, so bereinigen (Empfohlen)“ / „Nur russische Adressen entfernen“ / „Erst die 21 Gruppen vollständig zeigen“ / „Später, nächste Sitzung“.
- **Antwort (Nutzer, Freitext): „Passt so, solange die Firmen, die auf ein Portal zeigen dennoch separat aufgeführt werden bei der Stellensuche“.**
- Rückfrage (Klick): Die Bereinigung löscht keine Firma; alle 24 Dubletten-Firmen bleiben eigene Einträge in der Firmenliste ohne Portal-Adresse (Status offen, Grund „Dublette“), die Stellen aus dem gemeinsamen Portal erscheinen einmal unter der behaltenen Firma. Alternativ alle Firmen der Gruppe mit derselben Portal-Adresse (Portal mehrfach gelesen, Stellen mehrfach). Zuordnung nach dem im Portal genannten Firmennamen gibt es im Code nicht (wäre neue Funktion). Optionen: „Firmen einzeln, Stellen einmal (Empfohlen)“ / „Alle Firmen bekommen das Portal“ / „Neue Funktion: Zuordnung nach Firmenname“.
- **Antwort (Nutzer, Klick): „Firmen einzeln, Stellen einmal (Empfohlen)“.** Umsetzung: `fable-2026-12-15/bereinigen.py <Ordner> schreiben` (Sicherungen `*.vor-bereinigung`), danach `pruefen_offline.py` je Teil; Zahlen im HANDOFF/Agentenprotokoll 15.12.

## Q861 – 2026-12-15 15:23 Berlin (Claude; Fable-Recherche Karriereseiten nach `/goal` „Führe mit Fable 5.1 nochmal eine Recherche der Karriereseiten durch“; Vorsorge wegen 5-Stunden-Limit und Suchkontingent, kein Vorfall)

- Frage (Klick): Teil 6 ist fertig: 186 Firmen, 136 Karriereseiten gefunden (73 %), 50 offen, Prüfung ohne Formfehler. Teil 5 (200 Firmen, 9 Scheiben) und Teil 4 (155 Firmen, 7 Scheiben) liegen bereit. Zwei Grenzen zeigten sich heute: das 5-Stunden-Limit deines Abos (8 Helfer + Sitzung → Abbruch um 12:50, Helfer waren per Nachricht fortsetzbar) und ein geteiltes Kontingent von 200 Websuchen je Runde für alle Helfer zusammen. Für Teil 5 ändere ich den Auftrag: erst die bekannte Website abrufen, suchen nur bei Bedarf, höchstens 20 Suchen je Scheibe. Wie soll es mit Teil 5 weitergehen?
- Optionen: „Teil 5 jetzt, alle 9 Helfer (Empfohlen)“ (schnellster Weg; Risiko 5-Stunden-Limit, Helfer dann per Nachricht fortsetzen) / „Teil 5 jetzt, nur 5 Helfer“ / „Erst Import Teil 6 (Plan 1.5)“ / „Teil 5/4 in der nächsten Sitzung“.
- **Antwort (Nutzer, Klick): „Teil 5 jetzt, alle 9 Helfer (Empfohlen)“.** Umsetzung: Auftrag Fassung 2 (`auftrag-helfer-v2.md`, privat), 9 Helfer `fable` gestartet; Ergebnis Teil 6 in HANDOFF/Agentenprotokoll 15.12.

## Q860 – 2026-12-15 10:10 Berlin (Claude; Gesamtplan 15.12. Frage N3, als achte der „9 Fragen vor Beginn“ gestellt; Vorsorge, kein Vorfall)

- **Q860** Codex-Änderung „benachbarte gleichnamige Haltepunkte bündeln“ (Zweig `pendel-auswahl` ec17b63, Q716) kollidiert in 6 Dateien mit `origin/main` (Basis 5d46870, vor Pendel-Ort #87; Probe per `merge-tree`, nichts geändert). Jetzt als Port übernehmen (neuer Zweig ab `origin/main`, nur `web/lib/pendel-daten.ts` + Test; `tsc --noEmit`, Web-Tests, Sperrprüfung, Review sonnet, dann PR-Klickfrage und Live-Klick Konto → Pendeln) oder später? „Jetzt portieren (Empfohlen)“ / „Später“ / „Verwerfen“. **Antwort:** „Jetzt portieren (Empfohlen)“. **Erledigt ohne Port (15.12.):** Inhalt bereits auf `main` (110720f „Übernommen aus ec17b63 (Agent: Codex), von Claude geprüft“, vor 3a3005e); Helfer (sonnet) prüfte im Worktree `wt-pendel-port`: tsc 0 Fehler, `pendel-anbindung.test.ts` 13/13; Plan 1.3 entfällt.

## Q836–Q859 – 2026-12-15 ~06:15 Berlin (Claude; Rundenende nach Paket 6: Freigaben, HANDOFF-Vorgaben, Abruf-Bericht, Pendeln, Clear vorbereiten; alles Vorsorge, kein Vorfall; Wortlaut mit Listennamen privat `jobradar-privat/docs-privat/fragenrunde-2026-12-15.md`; Q831–Q834 aus der Ranglisten-Runde werden mitgestellt) · Gestellt 15.12. 09:00–10:10 Berlin als „9 Fragen vor Beginn“ (Gesamtplan Abschnitt 8) in der Reihenfolge Q859, Q838, Q836, Q837, Q850, Q856, Q852, Q860, Q851; übrige Fragen am Rundenende.

**A. Freigaben**
- **Q836** Robots-Zweig `robots-rfc9309` (P93: längste passende Regel, BOM, Q702-Kommentar; dbfa349, Suite 2.421 grün) hochladen? „Hochladen + PR + mergen (Empfohlen)“ / „Nur hochladen, PR ohne Merge“ / „Noch nicht“. **Antwort:** „Hochladen + PR + mergen (Empfohlen)“. → PR #118 gemergt 15.12. (86f38b5).
- **Q837** Bayern-Plan F1 (`docs/superpowers/plans/2026-12-15-bayern-liste.md`: Bayern-Liste aus Wikidata CC0 wie „Top 200“, Kategorie „Bayern“, Migration 041 spielt der Nutzer vor dem Merge ein, erster Lauf Handstart) freigeben? „Ja, so bauen (Empfohlen)“ / „Erst ändern (Freitext)“ / „Später“. **Antwort:** „Ja, so bauen (Empfohlen)“.
- **Q838** Paket 6 Einrichtung (Zweig `einrichtung-regelwerk`, 13 Commits bis d53ff91; Gesamtreview opus 0 Critical/0 Important/8 Minor, Fix-Welle 6/6, Suite 2510 grün, Sperrprüfung 0/0; Steckbrief geprüft: Dienste supabase/wikidata/github, Ausfälle verbindung/5xx/zugang, 5xx/zeitueberschreitung, push; Grenzen budget_min 285 (Schritt 330, Job 350); test_lauf_steckbrief grün; Verhaltensänderungen: abgelehnte Übernahme rot (Q826 A), Supabase-Ausfall vor erstem Versuch rot (R6), rot sonst nur ohne jeden Versuch (R7), eigene Fehler in Wikidata-Paketen rot (R4), sonntags Listen-Priorität + 4-Wochen-Block-Rotation (R9/R10), 401/403 beim Speichern brechen ab) hochladen und mergen? „Hochladen + PR + mergen (Empfohlen)“ / „Nur hochladen + PR, Merge später“ / „Noch nicht“. **Antwort:** „Hochladen + PR + mergen (Empfohlen)“. → PR #117 gemergt 15.12. (cf25dec).
- **Q839** Q628-Korrektur Mitsubishi Heavy Industries (Nachtlauf 09.12. setzte wieder `mhicareers.com`, überschrieb PR #56): „Korrekturzeile `status offen` per PR (Empfohlen)“ / „So lassen, Portal ist ok“ / „Später“. **Antwort:** offen.
- **Q840** kpluss: Sitemap-Adapter überspringt 19 von 73 Stellen mit AttributeError, Ursache ohne Quelltext nicht belegbar. „Diagnosezeile (URL + Fehlerort je Ausnahmetyp, ~5 Zeilen + Test) bauen (Empfohlen)“ / „Nutzer legt Quelltext einer Stelle als Fixture ab“ / „Ignorieren“. **Antwort:** offen.
- **Q841** 11a Workday (Site Terms 13.08.2026 verbieten Automaten ohne schriftliche Zustimmung; `docs/bewerben-formularpruefung-2026-12-15.md`): „Sperre bestätigen (Empfohlen)“ / „Workday um Zustimmung bitten“ / „Ungeklärt lassen“. **Antwort:** offen.
- **Q842** 11a SmartRecruiters (Candidate Terms verbieten nur Zugriff auf fremde Daten; Formular-URL 403): „Gesperrt lassen, bis der Nutzer selbst ein Formular im Browser ansieht (Empfohlen)“ / „Freigeben, Adapter bauen“ / „Dauerhaft sperren“. **Antwort:** offen.

**B. HANDOFF-Vorgaben** (`docs/plans/2026-12-15-handoff-vorgaben-pruefung.md`; Anlass: Nutzerauftrag 15.12. „Prüfe nach dem clear, inwiefern die Vorgaben für den Handoff relevant sind“; Nr. 1, 3, 7, 10 ohne Frage)
- **Q843** Nr. 2 „Stand prüfen“: „Nur für den nächsten Schritt abgleichen (Empfohlen)“ / „So lassen“. **Antwort:** offen.
- **Q844** Nr. 4 „Sofort aktualisieren“: „Pflege je Schritt behalten, Vollprüfung nur bei Clear vorbereiten und am Rundenende (Empfohlen)“ / „So lassen“. **Antwort:** offen.
- **Q845** Nr. 5 Sechs Pflichtabschnitte: „Ersetzen durch Gilt · Läuft · Nächste Schritte · Offene Fragen · Nicht geprüft · Regeln (Empfohlen)“ / „Sechs Abschnitte behalten“. **Antwort:** offen.
- **Q846** Nr. 6 Zusatz: „Satz ‚keine Kontextstände, Token-Zahlen, Uhrzeit-Herleitungen, Begleitumstände‘ aufnehmen (Empfohlen)“ / „Nicht nötig“. **Antwort:** offen.
- **Q847** Nr. 8 Agentenprotokoll: „Nur noch für fremde Agenten und Testzahlen (Empfohlen)“ / „So lassen“. **Antwort:** offen.
- **Q848** Nr. 9 Wegweiser-Block „Vertrauliche Folgearbeit 06.12.“: „Streichen, nur Verweis behalten (Empfohlen)“ / „So lassen“. **Antwort:** offen.
- **Q849** Nr. 11 Kopfzeile: „Nach der neuen Gliederung aufteilen (Empfohlen)“ / „So lassen“. **Antwort:** offen.

**C. Abruf-Bericht** (privat `analyse-abruf-2026-12-14.md` Abschnitt 5)
- **Q850** Verworfene Seiten länger merken (88.000 gemerkte Seiten laufen ab 08.01. auf einmal ab, ~15 Nächte Zusatzlast): „90 Tage für alle (Empfohlen, 1 Zeile)“ / „Ausland 90, Rest 30 (Migration)“ / „So lassen“. **Antwort:** „90 Tage für alle (Empfohlen)“ (Konstante `VERWORFEN_TAGE`, Schritt 2.1 vor dem 08.01.). → Zweig `verworfen-90`, PR #123 (Klick „Hochladen + PR + mergen“ erteilt 15.12.).
- **Q851** Karriere-Suche privat pausieren (seit 12.12. jeder Lauf am Abo-Limit, ChatGPT bearbeitet dieselben Firmen): „Pausieren bis nach dem ChatGPT-Import (Empfohlen)“ / „1 Lauf je Nacht mit 20 Firmen“ / „So lassen“. **Antwort:** zuerst Rückfrage des Nutzers „Warum sollten wir ihn pausieren?“ (Claude mit Belegen: seit 12.12. vier rote Läufe mit 0 Treffern, der Lauf nutzt das Claude-Abo des Nutzers per `CLAUDE_CODE_OAUTH_TOKEN`, ChatGPT bearbeitet dieselben 1.186 Firmen, Actions-Minuten P95, Wächter täglich rot); dann wortgleich: „Einfach weiter machen mit Claude Kontingent und alle Karriereseiten finden“ → Zeitplan bleibt (4 Läufe je Nacht), rote Läufe am Abo-Limit sind bekannt und hingenommen; Plan 4.3 „C16 Pause“ entfällt.
- **Q852** Anbieter-Diagnose der 285 „nicht gefunden“ (158× `kein_karriere_link`): „Diagnose-Lauf bauen (Empfohlen)“ / „Direkt nur Phenom (E11)“ / „Später“. **Antwort:** „Diagnose-Lauf bauen (Empfohlen)“.
- **Q853** Wikidata-Schritt sonntags (88 min am 14.12.): „Je Woche ein Achtel (Empfohlen)“ / „Eigene Grenze 30 min“ / „So lassen“ (Q826 Frage 2 sagte „keine eigene Grenze“; ein Achtel ist eine andere Stellschraube). **Antwort:** offen.
- **Q854** Neuversuch nach robots-Upload (43 Firmen, sonst erst ~07.01.): „Nur robots-Firmen sofort (Empfohlen)“ / „SUCHVERSION 3 für alle“ / „Bis Januar warten“. **Antwort:** offen.
- **Q855** KI-Stau Region (Warteschlange 1.526, Groq und Cloudflare jede Nacht erschöpft): „Ursache Cloudflare prüfen, dann entscheiden (Empfohlen)“ / „Nur Region auswerten, Rest nie“ / „So lassen“. **Antwort:** offen.

**D. Ranglisten:** Q831–Q834 (oben, 14.12.) werden in dieser Runde gestellt.

**E. Pendeln** (Rechtsprüfung 14.12., privat `pendeln-rechtspruefung-2026-12-14.md`)
- **Q856** Offline-Weg E7 (Geofabrik Oberbayern, neue Abhängigkeit `pyosmium`, ~1 GB je Aktualisierung) oder vorerst Ortszentrum als Fahrziel (Nominatim für Automaten gesperrt, Hauskoordinaten Bayern kostenpflichtig)? „Vorerst Ortszentrum (Empfohlen, 0 neue Abhängigkeiten)“ / „Offline-Weg bauen“ / „Später“. **Antwort:** „Offline-Weg bauen“ (gegen die Empfehlung: E7 mit `pyosmium`, Geofabrik-Auszug Oberbayern; vorher Geofabrik-/QLever-Bedingungen mit Wortlaut prüfen; Q857/Q858 am Rundenende).
- **Q857** Nur Oberbayern? „Nur Oberbayern (Empfohlen)“ / „Alle Regionen mit Freunden“. **Antwort:** offen.
- **Q858** Attribution „© OpenStreetMap-Mitwirkende (ODbL)“ auf `/quellen` und Pendel-Seite? „Ja (Empfohlen)“ / „Anderer Wortlaut (Freitext)“. **Antwort:** offen.

**G. Clear vorbereiten**
- **Q859** STATUS-Abschnitt „P72 – Prüfliste Nachtlauf“ (≈ 9.500 Zeichen, 06.12., vor Wächter und Regelwerk-Abnahmen) wortgleich ins Archiv, P72-Zeile bleibt? STATUS liegt bei 89.969 Zeichen, erledigte Blöcke sind aufgebraucht. „Ins Archiv (Empfohlen)“ / „Behalten“ / „Grenze auf 100.000 anheben“. **Antwort:** „Prüfliste ins Archiv (Empfohlen)“, P72-Zeile bleibt (umgesetzt 15.12., Archiv-Block „Archiviert 2026-12-15 (Q859)“). → PR #122 gemergt 15.12. (75ab95f).

## Q827–Q834 – 2026-12-14 ~22:05 Berlin (Claude; Anlass: Nutzer-Ziel „besseren Ansatz für Rankings prüfen, alle Ranglisten und Annahmen prüfen“; Bericht und Wortlaut der Fragen privat `jobradar-privat/docs-privat/analyse-ranglisten-2026-12-14.md` Abschnitt 5, weil Listennamen vorkommen)

- **Q827** Regionale offene Quelle (Wikidata, CC0, Sitz Oberbayern, ≥ 250 Mitarbeitende, 92 neue Firmen) als weitere Rangliste bauen? Optionen „Ja, bauen (Empfohlen)“ / „Nein, Listen reichen“ / „Erst die Namen prüfen“. **Antwort (Freitext):** „Wenn sie in irgendeiner weise in einem Top Raning vorkommen“ → Rückfrage **Q827b** (15.12.): Zählt eine Wikidata-Größenliste „Top 100 Arbeitgeber Oberbayern“ (wie Top 200 Arbeitgeber, Q80) als Top-Ranking? „Ja, als eigene Top-100-Liste (Empfohlen)“ / „Nein, keine neue Liste“. **Antwort (Freitext):** „Mach daraus 100 aus Bayern statt Oberbayern“ → Liste „Top 100 Arbeitgeber Bayern“ (Wikidata, Rang nach Mitarbeitenden); Bau nach Teilplan, erster Lauf per Klick.
- **Q828** (nur bei Ja) Kategorie dafür: neue Kategorie „Bayern“ (Empfohlen; nach Q827b statt „Region München“) / unter „Große Unternehmen“. **Antwort:** „Neue Kategorie „Bayern“ (Empfohlen)“.
- **Q829** ChatGPT-Teile in der Reihenfolge 6 → 5 → 4 und Firmen, die nur auf zwei Auslandslisten stehen, in Teil 4 weglassen? „Ja, 6 → 5 → 4 und streichen (Empfohlen)“ / „6 → 5 → 4, nichts streichen“ / „Wie geplant“. **Antwort:** „Ja, 6 → 5 → 4 und streichen (Empfohlen)“ (45 Firmen bleiben in der DB, nur ohne ChatGPT-Suche).
- **Q830** Private Einrichtung und Karriere-Suche: Firmen deutscher/bayerischer Listen zuerst (Teilplan Paket 6)? „Ja, deutsche Listen zuerst (Empfohlen)“ / „Nein“. **Antwort:** „Ja, deutsche Listen zuerst (Empfohlen)“ → Sortierschlüssel Listen-Priorität vor „am längsten nicht versucht“. Q831–Q834 noch nicht gestellt (Nutzer 15.12. ~00:25: „Bereite ein clear vor …“); erster Schritt nach dem Clear.
- **Q831** Vier gewählte, nie eingefügte Hand-Listen nachholen (Mehrfachauswahl)? **Antwort:** offen.
- **Q832** Eine weitere staatliche bayerische Liste von Hand einfügen? „Ja (Empfohlen)“ / „Nein“. **Antwort:** offen.
- **Q833** Monatslauf warnt 60 Tage vor Ablauf einer Ausgabe (Bericht + Telegram)? „Ja (Empfohlen)“ / „Nein“. **Antwort:** offen.
- **Q834** Prozessregel: aus Auslandslisten nur Firmen mit Deutschland-Bezug übernehmen? „Ja (Empfohlen)“ / „Nein“. **Antwort:** offen.

## Q825-Q826 - 2026-12-14 ~21:50 Berlin (Claude; Anlass: PR #116 nach CodeQL-Fix 17a1d07 komplett gruen; Helfer-Teilplan Einrichtung `docs/superpowers/plans/2026-12-14-paket6-einrichtung.md` fertig)

- **Q825** PR #116 (`entwurf-ui` -> `main`, 40 Commits, 95 Dateien) mergen (Merge-Commit)? Optionen "Mergen (Empfohlen)" / "Noch nicht". **Antwort: "Mergen (Empfohlen)".** Gemergt 0ebba1b.
- **Q826** Teilplan Einrichtung (Laeufe-Regelwerk Lauf 3, 6 Tasks) freigeben, mit den drei Empfehlungen (gescheiterte Uebernahme rot; keine eigene Wikidata-Zeitgrenze, ab 20.12. messen; private Firmen sonntags reihum)? Optionen "Freigeben mit Empfehlungen (Empfohlen)" / "Erst lesen, spaeter entscheiden" / "Aenderungen besprechen". **Antwort: "Freigeben mit Empfehlungen (Empfohlen)".**

## Q822–Q824 – 2026-12-14 ~20:55 Berlin (Claude; Anlass: HANDOFF Schritt (6) Review Finding 10 (`docs/plans/2026-12-14-review-gesamt.md`): `entwurf-ui` liegt 36 Commits vor `origin/main` (Codex 12.12., Google-Code inaktiv ohne `GOOGLE_CLIENT_ID`, Erinnerungs-Schritt im Täglichen Lauf, Doku); Sperrprüfung 0 Treffer / 0 neue Zeilen mit Muster / 208 Andeutungen gesichtet; 59 Worktrees unter `.pruefung/`, 43 gemergt)

- **Q822** Sichtung der 208 Andeutungen ergab nur generische Begriffe, Kennungen `hand-link-<id>` und private Pfade; einzige Auffälligkeit: privater Dateiname `unicorn-ergaenzung-2026-12-08` (Thema von Link 4) in `docs/agenten-protokoll.md` und `docs/handoff-archiv.md`; „unicorn“ steht auf `main` schon in `docs/fragen-und-antworten.md` und `docs/ranking-recherche-v2.md`. So lassen? Optionen „So lassen (Empfohlen)“ / „Vor dem Hochladen neutralisieren“. **Antwort: „So lassen (Empfohlen)“.**
- **Q823** `entwurf-ui` hochladen und PR auf `main` öffnen (Merge später je eigene Klickfrage; Migration 038 wird nicht eingespielt; Google-Code bleibt ohne Secret inaktiv)? Optionen „Hochladen + PR (Empfohlen)“ / „Noch nicht“. **Antwort: „Hochladen + PR (Empfohlen)“.** (Merge bleibt eigene Klickfrage.)
- **Q824** 43 gemergte Worktrees löschen (vorher Ledger `.superpowers/` von 8 nach `.pruefung/ledger-archiv/<name>/` kopieren, 10 Junctions `web/node_modules` per `rmdir` lösen, dann `git worktree remove`; Zweige bleiben; `wt-robots` mit ungesicherter P93-Arbeit und alle ungemergten bleiben)? Optionen „Löschen (Empfohlen)“ / „Behalten“. **Antwort: „Behalten“.**

## Q820 – 2026-12-14 ~19:05 Berlin (Claude; Anlass: HANDOFF-Schritt (4) ChatGPT-Runde 2: Teil 2 und 3 offline geprüft (je 200/200 zugeordnet, 151 bzw. 154 geklärt, 49/46 offen, 31/43 Hinweiszeilen, fast alle „Karriere-Host ≠ Firmendomain ohne bekanntes ATS“; Teil 2 zwei, Teil 3 eine Zeile mit `.ru`-Host → Q305 vor dem Lauf entfernen), Teile 4–6 ausstehend; Q809-Zusatz als Plan `docs/superpowers/plans/2026-12-14-chatgpt-import.md`: `karriere_suche.chatgpt()` liest `korrekturen-teil-*.csv`, prüft mit `pruefe_antwort`/`belegt` (gleiche Regeln wie die Claude-Websuche), schreibt private Firmen in die DB und öffentliche als Korrekturzeilen ins Lauf-Log; privater Workflow `chatgpt-import.yml` nur Handstart; Steckbrief `privat/chatgpt-import`; Nicht-Ziele: keine Lockerung der Host-Regel (Ablehnliste des ersten Laufs entscheidet), abweichende Websites bei bekannter Website nur protokolliert, Q305/Q365 per Hand an den CSVs)
- **Q820** Plan ChatGPT-Import freigeben, damit Claude ihn lokal baut und testet (Worktrees ab `main`; Hochladen, Lauf und PR je eigene Klickfrage nach Teil 6)? Optionen „Freigeben (Empfohlen)“ / „Erst Änderungen besprechen“ / „Später“. **Antwort: „Freigeben (Empfohlen)“.**
- **Q821** Wie bauen (nur bei „Freigeben“)? Optionen „Claude selbst, Review am Ende (Empfohlen)“ (3 kleine Tasks, ~60 Zeilen Code, Schnittstellen stehen im Plan; zum Schluss ein opus-Review des ganzen Zweigs) / „Helfer je Task, sonnet“ (wie Q814; je Task eigener Helfer + Review, teurer). **Antwort: „Helfer je Task, sonnet“.** Danach Nutzer „Clear vorbereiten“ (19:20): Bau noch nicht begonnen.

## Q815–Q819 – 2026-12-14 ~16:25 Berlin (Claude; Anlass: HANDOFF-Schritt (3): Wecker-Plan Q813/Q814 gebaut, opus-Gesamtreview „No“ → Fix-Welle 1 (öffentlich 90bfea6, privat 05c49ae) → Re-Review: alle 10 Befunde behoben, Rest N1 geparkt; volle Offline-Suite auf 90bfea6 grün (Zahlen im Agentenprotokoll); Ledger `.pruefung/wt-wecker/.superpowers/sdd/2026-12-14-wecker-vercel-cron/progress.md`. Vorsorge, kein Vorfall; Hintergrund: Wächter 14.12. melden weiter 12-h-Verspätungen (privat 9 Befunde, Karriere-Suche 3 von 4 Slots ohne Lauf, Lauf 49117749435 rot); genau das soll der Wecker beheben)
- **Q815** N1 Karriere-Rückfall: Ohne funktionierenden Wecker (Vercel fällt aus) verliert die neue Slot-Sperre Läufe der Karriere-Suche: Wächter-Nachstart um 11:00 UTC (Slot 03:41) sperrt die vier verspäteten GitHub-Läufe 12:41–15:41 → 1 statt 5; ein ausgefallener Wecker-Aufruf + 12 h Verspätung → 3 statt 4. Mit Wecker laufen alle 4 Slots. Optionen „Jetzt bauen (Empfohlen)“ (Entscheidungen der Läufe kleinerer ID nachspielen + Zählregel n je 24 h; ~1 Task + Tests vor dem Upload; Q810 verlangt „nie weniger Läufe als heute“) / „Als Risiko annehmen“ (Wächter meldet ausgebliebene Läufe ohnehin; der Rückfall ist heute schon durch Verspätung unzuverlässig) / „schedule-Einträge der Karriere-Suche streichen“ (Wächter-Nachstart als einziger Rückfall). **Antwort: „Jetzt bauen (Empfohlen)“.**
- **Q816** Slot-Regel weicht vom freigegebenen Plan ab. Plan: Slot = letztes Cron-Vorkommen vor dem Start. Review-Befund C3: Vercel feuert laut Doku „at any point within the specified hour“, also auch vor der Minute → der Wecker-Lauf fiel in den Vorgänger-Slot; C2: zwei Läufe im selben Slot sperrten sich gegenseitig. Ruling (gebaut, getestet): Slot = Cron-Vorkommen in der Startstunde, nur Läufe kleinerer ID sperren, schedule sperrt nie schedule. Alternativen (a) Slot im Laufnamen / (b) Zählregel n/k: mehr Code bzw. API-Aufrufe. Optionen „Ruling annehmen (Empfohlen)“ / „Alternative a“ / „Alternative b“. **Antwort: „Ruling annehmen (Empfohlen)“.**
- **Q817** Minuten-Mehrverbrauch privat: Übersprungene private Läufe (karriere-suche, cv-abgleich, backup) kosten je ~1–2 min für Checkout und Sperrprüfung; nach dem I2-Fix (Sperre vor der Paketinstallation) bleiben ~200 min/Monat Mehrverbrauch bei P95 ~2.200 > 2.000 Gratis-Minuten → Risiko, dass das Backup am Monatsende stoppt. Optionen „Annehmen, nach einer Woche messen (Empfohlen)“ / „schedule-Einträge der privaten Läufe später streichen“ / „Erst besprechen“. **Antwort: „Annehmen, nach 1 Woche messen (Empfohlen)“.**
- **Q818** Zweig `wecker` (c79af85 → baf8bff, 14 Commits, inkl. N1-Fix aus Q815 und Review-Fixes C1/I1/Zwillingsfilter; technische Folgen: Zeitplan-Läufe und Nachstarts bedienen den jüngsten freien Soll-Zeitpunkt der letzten 20 h, die Ausnahme „Zeitplan sperrt nie Zeitplan“ entfällt; Nachstart + 4 späte Zeitplan-Läufe ergeben 4 Läufe statt heute 5 mit 1 Doppellauf; API-Fenster ab Stundenbeginn) hochladen, PR öffnen, Vercel-Check abwarten (prüft den `.ts`-Import der Route) und nach grünen Prüfungen mergen? Steckbrief geprüft: Wecker-Zeile in `docs/laeufe.yml`, betroffene Läufe taeglich (Dienste supabase/groq/cloudflare/wikidata/karriereseiten/playwright/telegram/github, budget_min 300), einrichtung, privat/backup (supabase/docker/github, budget_min 5); Ausfälle: Vercel aus → GitHub-schedule als Rückfall (Q815), Doppelzustellung → Slot-Sperre; Grenzen: Hobby 1×/Tag je Cron, Jitter ≤ 59 min, 10 Crons; `test_lauf_steckbrief` grün. M3: die Sperrprüfung im Backup läuft mit dem `contents: write`-Token (vertretbar). M2 Einrichtung Sonntag/Montag über Kreuz geparkt. Vor dem Merge Nutzer-To-do 69: `CRON_SECRET` in Vercel, `GITHUB_DISPATCH_TOKEN` (fine-grained, beide Repos, Actions: write, kurze Laufzeit) in Vercel. Nicht geprüft: `0,2-6` bei Vercel, echte Feuer-Minute (erste Nacht beobachten). Ohne die Secrets antwortet die Route 503 und GitHubs eigener Zeitplan läuft wie heute weiter, der Merge ist also auch vor To-do 69 ungefährlich. Optionen „Hochladen + mergen, To-do 69 danach (Empfohlen)“ / „Nur hochladen, Merge nach To-do 69“ / „Noch nicht“. **Antwort: „Hochladen + mergen, To-do 69 danach (Empfohlen)“.**
- **Q819** Privaten Zweig `wecker` (a869c5e → 55c066f, 5 Commits, Scratchpad-Worktree; inkl. Review-Fix C2: CV-Abgleich trägt den Fahrplan im Laufnamen, die Sperre ignoriert den Jahreszeit-Zwilling) danach hochladen und mergen? Optionen „Ja, nach Q818 (Empfohlen)“ / „Noch nicht“. **Antwort: „Ja, nach Q818 (Empfohlen)“.**

## Q813–Q814 – 2026-12-14 ~13:35 Berlin (Claude; Anlass: HANDOFF-Schritt (3) nach Q810 „Vercel Cron“; Plan `docs/superpowers/plans/2026-12-14-wecker-vercel-cron.md`; Vercel-Doku per Helfer belegt (Hobby 100 Crons, 1×/Tag, Jitter ≤ 59 min, kein Retry, nur Production, Header `x-vercel-cron-schedule`, `CRON_SECRET` als Bearer, UTC; Cron Jobs „legacy“, Nachfolger „Schedules“ Beta); Befund nebenbei: `einrichtung.yml` setzt `EINRICHTUNG_PRIVAT` bei jedem `workflow_dispatch` – ein Wecker-Lauf würde täglich den privaten Teil starten, Plan Task 2 behebt das; Claude-Entscheidung im Plan: je Lauf eigene Cron-Einträge (10) statt Kette über den Täglichen Lauf, Doppellauf-Sperre bekommt Slot-Regel „ein Lauf je Soll-Zeitpunkt“)
- **Q813** Plan Wecker Vercel Cron freigeben (Tasks 1–5: Sperre-Slot-Regel, öffentliche Workflows mit Eingabe `zeitplan`, Route `/api/wecker/<lauf>` + `web/vercel.json`, private Workflows, Doku/Abnahme; Nutzer-Voraussetzungen: `CRON_SECRET` in Vercel, `GITHUB_DISPATCH_TOKEN` auf beide Repos mit Actions: write)? Optionen „Freigeben (Empfohlen)“ / „Erst Änderungen besprechen“ / „Später“. **Antwort: „Freigeben (Empfohlen)“.**
- **Q814** Wie bauen? Optionen „Helfer je Task, sonnet (Empfohlen)“ (wie Q795/Q801; Task 1 Sperre-Logik ggf. opus-Review) / „Claude selbst in dieser Sitzung“. **Antwort: „Helfer je Task, sonnet (Empfohlen)“.**

## Q811–Q812 – 2026-12-14 ~12:35 Berlin (Claude; Anlass: Review-Punkt S3 aus `docs/plans/2026-12-14-review-gesamt.md` und Upload von Paket 6; Zweig `taeglich-regelwerk` c643235 = Paket 6 + Review-Runde 1 + Fix-Runde, opus-Gesamt-Review „hochladbar, 0 Muss“, Suite 2.376 bestanden/1 übersprungen, `scan_pr.py` 0/0; Wächter 14.12. beide grün, seit 12:25 kein neuer Lauf. Vorsorge, kein Vorfall: Code in `run.main` zählt „N Firmen verschoben“ als Teilergebnis-Grund; Zeitbudget-Verschiebungen passieren praktisch täglich, z. B. 11.12.: 121 Firmen)
- **Q811** Soll „N Firmen verschoben“ (Zeitbudget) weiter als Teilergebnis zählen? Folge heute: Schritt „Teilergebnis“ läuft täglich, der Wächter meldet ab Tag 3 dauerhaft „3× Teilergebnis in Folge“ (nur Protokoll, kein Telegram), echte fremde Ausfälle fallen nicht mehr auf. Optionen „Verschobene nur als Notiz, teilweise = nur fremde Ausfälle (Empfohlen)“ (kleiner Fix in `run.main`: `gruende` ohne verschoben/frist, nur `_anhaengen`-Notiz, plus Test) / „So lassen, im Steckbrief vermerken“. **Antwort: „Verschobene nur als Notiz (Empfohlen)“.**
- **Q812** Zweig `taeglich-regelwerk` (ggf. nach dem Q811-Fix) hochladen, PR öffnen und nach grünen Prüfungen mergen? Steckbrief geprüft: Dienste supabase/groq/cloudflare/wikidata/karriereseiten/playwright/telegram/github, Ausfälle je Dienst in `docs/laeufe.yml` taeglich, Grenzen budget_min 300; `test_lauf_steckbrief` grün. Abnahme = nächster geplanter Lauf (Logzeilen: vertagt < 60, Digest gesendet, `bericht.md`). Nicht geprüft: echter Lauf; Adapter mit Unterprozess-Ausgabe umgehen den Ausgabefilter `_OhnePrivat` (wie vorher). Optionen „Hochladen + mergen (Empfohlen)“ / „Nur hochladen, Merge später“ / „Noch nicht“. **Antwort: „Hochladen + mergen (Empfohlen)“.**

## Q810 – 2026-12-14 ~11:45 Berlin (Claude; Anlass: Review 14.12. Finding 1 + Wächter-Befunde 14.12.: alle GitHub-Zeitpläne 12–17 h zu spät (Täglicher Lauf 11.–13.12. Start 21:05/19:51/19:16 UTC statt 04:23; Einrichtung 13.12. kein Lauf; private Karriere-Suche 13.12. 13:51 statt 00:41 → rot „Abo-Limit erreicht“, weil das Claude-Tageskontingent tagsüber schon verbraucht war); Taktgeber Weg A (P100, Q792–Q797, 10.12.) hat die 5-Tage-Messung nicht bestanden. Belege aus offizieller Doku (Helfer 14.12.): Vercel Hobby „Hobby accounts are limited to cron jobs that run once per day“, „will trigger anywhere between 1:00 am and 1:59 am“, „Cron jobs are included in all plans“, bis 100 Cron-Jobs, keine Wiederholung bei Fehler; Supabase Cron (pg_cron): minutengenau („every second to once a year“), „no more than 8 Jobs run concurrently“, Tarifverfügbarkeit in der Doku nicht genannt, HTTP nur per pg_net (POST/JSON, 2 s Timeout), Token müsste im Supabase-Vault liegen; GitHub: „The schedule event can be delayed during periods of high loads“. Vorhanden: `web/lib/github-anstoss.ts` stößt bereits per `GITHUB_DISPATCH_TOKEN` aus Vercel einen Workflow an; keine `vercel.json`)
- **Q810** Welcher externe Wecker soll die GitHub-Läufe künftig per `workflow_dispatch` starten (ein Wecker, der Tägliche Lauf stößt danach die übrigen an)? Optionen „Vercel Cron (Empfohlen)“ (kostenlos im bestehenden Hobby-Projekt, Start innerhalb der geplanten Stunde statt 12–17 h zu spät, nutzt vorhandenes Token-Muster; Grenze: je Cron-Eintrag einmal täglich, bis 100 Einträge) / „Supabase pg_cron“ (minutengenau, aber Tarifaussage fehlt, Token in der DB, pg_net als weiteres Bauteil) / „Nichts ändern, GitHub-Zeitplan behalten“. **Antwort (Nutzer, Wortlaut): „Wir nehmen Vercel Cron solange der Umfang der abgerufenen Firmen und Websites nicht darunter leidet“.** Folge: kleiner Plan Wecker (Vercel Cron → `workflow_dispatch`) zur Freigabe; Bedingung: Firmen-/Website-Abrufumfang darf nicht sinken (Abnahme: `vertagt`/abgerufene Firmen im Bericht vor/nach dem Umbau vergleichen).

## Q809 – 2026-12-11 ~20:30 Berlin (Claude; Anlass: Nutzer lieferte ChatGPT-Ergebnisse Teil 1/6; Offline-Prüfung: 200/200 zugeordnet, 155 geklärt (35 öffentlich in companies.csv, 120 nur DB), 45 offen; Russland-Firmen nach Q305 raus, Dubletten nach Q365; Admin-Seite kann Karriereseiten nicht ändern; `karriere_suche.pruefe_antwort/belegt/uebernehmen` vorhanden; Ergebnis `jobradar-privat/docs-privat/karriereseiten-chatgpt-2026-12-11/pruefung-teil-1-offline.txt`)
- **Q809** Wie sollen die ChatGPT-Ergebnisse übernommen werden? Optionen „Alle 6 Teile, dann ein Prüflauf (Empfohlen)“ / „Teil 1 sofort prüfen“ / „Später entscheiden“. **Antwort: „Alle 6 Teile, dann 1 Lauf (Empfohlen)“.** Folge: Zusatz (ChatGPT-CSV → `karriere_suche.pruefe_antwort/belegt/uebernehmen`) lokal bauen; nach Teil 6 ein privater Lauf; Upload + Laufstart je Klickfrage. Ohne Frage angewandt: Q305 (Russland raus: Sberbank, Gazprom), Q365 (Dubletten: je ein Eintrag, schlechterer Name abgeschaltet).

## Q808 – 2026-12-11 ~19:45 Berlin (Claude; Anlass: HANDOFF-Schritt (4) Paket 6, erster Lauf = Täglicher Lauf; Teilplan `docs/superpowers/plans/2026-12-11-paket6-taeglicher-lauf.md`; setzt nur Spec Q756 + E1 um)
- **Q808** Teilplan Paket 6 / Täglicher Lauf freigeben, damit Claude ihn lokal baut und testet (Hochladen weiter per eigener Klickfrage)? Optionen „Freigeben (Empfohlen)“ / „Erst Änderungen besprechen“ / „Später“. **Antwort: „Freigeben (Empfohlen)“.**

## Q807 – 2026-12-11 ~19:05 Berlin (Claude; Anlass: privater Wächter 48708949518 rot + Telegram wegen Wiederherstellungsprobe 48509973141 rot, obwohl 48511111325 7 min später grün; Fenster Q759 rückt nur nach grünem Wächter vor → Folge-Wächter blieben rot bis ~17.12.; Fix lokal Zweig `waechter-ueberholt` 0e3ce7e, Offline-Suite 2310 grün)
- **Q807** Wächter-Korrektur hochladen, als PR öffnen und nach grünen Prüfungen mergen? Optionen „Hochladen + mergen (Empfohlen)“ / „Nur hochladen, Merge später“ / „Noch nicht“. **Antwort: „Hochladen + mergen (Empfohlen)“.**

## Q806 – 2026-12-11 16:15 Berlin (Claude; Anlass: geplantes privates Backup 11.12. 05:11 UTC bis 15:05 UTC nicht gestartet, letztes Backup 10.12. 08:13 UTC; GitHub-Verspätung P100; Steckbrief privat/backup umgebaut, test_lauf_steckbrief 14 grün)
- **Q806** Privates Backup jetzt einmal von Hand starten? Optionen „Jetzt starten (Empfohlen)“ / „Auf den geplanten Lauf warten“. **Antwort: „Jetzt starten (Empfohlen)“.**

## Q805 – 2026-12-10 ~19:10 Berlin (Claude; Anlass: Paket 4 fertig: Tasks 0–3 je Review sauber, Abschluss-Review opus + Fixwelle 49d43d7 + Nachprüfung ✅, Mutationsprobe, ponytail-review „Ship“, scan_pr 0/0, Suite 2307/1 skip, node 786, tsc 0; F1-Grenze; Steckbrief geprüft: taeglich umgebaut: false)
- **Q805** Zweig `suchen-telegram` (49d43d7) hochladen, PR öffnen und nach grünen Prüfungen mergen? Optionen „Hochladen und mergen (Empfohlen)“ / „Nur hochladen, PR offen lassen“ / „Noch nicht“. **Antwort: „Hochladen und mergen (Empfohlen)“.**

## Q803–Q804 – 2026-12-10 ~18:40 Berlin (Claude; Anlass: Abschluss-Review opus Paket 4, Zweig `suchen-telegram` 35d1a0f: Important 1 „Ranglisten-Suchen nachts stumm“ – `ranking_kategorien` nur bei `auth.uid()` (015:85/96), `ranking_ausgabe_aktuell` prüft `ist_admin()`, beides mit Generalschlüssel leer; Minor 3 Überschrift zählt nur Gezeigte)
- **Q803** Gespeicherte Suchen mit Rangliste/Rangkategorie bekommen nachts keine Treffer. Wie umgehen? Optionen „Überspringen + Hinweis, später Migration (Empfohlen)“ / „Jetzt richtig lösen (Migration)“ / „Hinnehmen ohne Hinweis“. **Antwort: „Überspringen + Hinweis (Empfohlen)“.**
- **Q804** Überschrift je Suche bei mehr als 10 Treffern? Optionen „„10 von 37 neu“ (Empfohlen)“ / „„10 neu“ wie im Plan“. **Antwort: „„10 von 37 neu“ (Empfohlen)“.**

## Q799–Q802 – 2026-12-10 ~14:30 Berlin (Claude; Anlass: Teilplan Paket 4 `docs/superpowers/plans/2026-12-10-paket4-suchen-telegram.md` auf Zweig `suchen-telegram` a45c938; E16 schon durch #69 gebaut; Wächter 10.12. noch nicht gelaufen)
- **Q799** Teilplan Paket 4 freigeben (Tasks 0–4)? Optionen „Freigeben (Empfohlen)“ / „Änderungen“. **Antwort: „Freigeben (Empfohlen)“.**
- **Q800** Hinweissatz auf der Konto-Seite (nur Admin) zu Telegram und „(still)“? Optionen „Ja, Hinweis zeigen (Empfohlen)“ / „Nein, kein Hinweis“. **Antwort: „Ja, Hinweis zeigen (Empfohlen)“.**
- **Q801** Wie bauen? Optionen „Helfer je Task, sonnet (Empfohlen)“ / „Claude selbst“. **Antwort: „Helfer je Task, sonnet (Empfohlen)“.**
- **Q802** `docs/anforderungen.md` Phase 5 „Suchen speichern (ohne Benachrichtigung)“ an E2 anpassen? Optionen „Anpassen (Empfohlen)“ / „So lassen“. **Antwort: „Anpassen (Empfohlen)“.**

## Q798 – 2026-12-10 ~13:45 Berlin (Claude; Anlass: Taktgeber live, Nutzer „Alle Fragen immer mit klicken“ → nächster Schritt als Klickfrage)
- **Q798** Womit weiter? Optionen „Paket 4 beginnen (Empfohlen)“ / „Erst Wächter abwarten“ / „Pause“. **Antwort: „Paket 4 beginnen (Empfohlen)“.**

## Q796–Q797 – 2026-12-10 ~13:20 Berlin (Claude; Anlass: Taktgeber Weg A gebaut, Task-Reviews + Abschluss-Review opus + Fix-Welle + Nachprüfung ✅, scan_pr 0/0, Suite 2301 passed; F1-Grenze)
- **Q796** Öffentlichen Zweig `taktgeber` (f4da9e3) hochladen, PR öffnen und mergen? Optionen „Hochladen und mergen (Empfohlen)“ / „Noch nicht“. **Antwort: „Hochladen und mergen (Empfohlen)“.**
- **Q797** Danach privaten Zweig `taktgeber-privat` (c4b1a62) hochladen, PR öffnen und mergen (erst nach dem öffentlichen Merge)? Optionen „Ja, nach dem öffentlichen (Empfohlen)“ / „Noch nicht“. **Antwort: „Ja, nach dem öffentlichen (Empfohlen)“.**

## Q794–Q795 – 2026-12-10 ~12:50 Berlin (Claude; Anlass: Plan `docs/superpowers/plans/2026-12-10-taktgeber.md` fertig, Plan-Review + Ausführungsart offen; Wächter 10.12. noch nicht gestartet, Einrichtung 12 h zu spät)
- **Q794** Plan Taktgeber Weg A freigeben (4 Tasks, Präzisierungen P1–P3)? Optionen „Freigeben (Empfohlen)“ / „Änderungen“. **Antwort: „Freigeben (Empfohlen)“.**
- **Q795** Wie bauen? Optionen „Helfer je Task, sonnet (Empfohlen)“ / „Claude selbst in dieser Sitzung“. **Antwort: „Helfer je Task, sonnet (Empfohlen)“.**

## Q792–Q793 – 2026-12-10 ~12:00 Berlin (Claude; Anlass: Nutzer „Kannst du was mit den GitHub timings machen“, P100)
- **Q792** „Welchen Weg soll ich in einem kurzen Entwurf ausarbeiten?“ Optionen „Erst A, dann ggf. B (Empfohlen)“ / „Gleich B (Vercel-Cron)“ / „Nur A“. **Antwort: „Erst A, dann ggf. B (Empfohlen)“.**
- **Q793** Entwurf `docs/superpowers/specs/2026-12-10-taktgeber-design.md` freigeben? Optionen „Freigeben (Empfohlen)“ / „Änderungen“. **Antwort: „Freigeben (Empfohlen)“.**

## Q791 – 2026-12-10 ~11:45 Berlin (Claude; Anlass: Nutzer „Was hat der Wächter ergeben?“; Wächter 10:17 UTC nicht gestartet, Zeitpläne 12–15 h verspätet, STATUS P100)
- **Q791** „Wie soll ich vorgehen?“ Optionen „Abwarten (Empfohlen)“ / „Wächter jetzt per Hand starten“. **Antwort: „Abwarten (Empfohlen)“** → kein Handstart.

## Q785–Q790 – 2026-12-10 ~09:40–10:05 Berlin (Claude; Anlass: Paket 3 Task 2 Wiederherstellungsprobe fertig geprüft, F1-Grenze)
- **Q785** öffentlicher Teil hochladen + mergen? Optionen „Hochladen + mergen (Empfohlen)“ / „Noch nicht“. **Antwort: „Hochladen + mergen (Empfohlen)“** → PR #99 6154f8f.
- **Q786** privater Teil `restore-probe.yml` nach #99 hochladen + mergen? Gleiche Optionen. **Antwort: „Hochladen + mergen (Empfohlen)“** → privat PR #8 f4a6d65.
- **Q787** erster Handlauf (Steckbrief-Satz Q760 genannt)? Optionen „Ja, direkt starten (Empfohlen)“ / „Nein, Zeitplan abwarten“. **Antwort: „Ja, direkt starten (Empfohlen)“** → Lauf 48509973141 rot (storage.buckets fehlt).
- **Q788** Korrektur öffentlich (Grund ins Protokoll) hochladen + mergen? **Antwort: „Hochladen + mergen (Empfohlen)“** → PR #100 c9e294f.
- **Q789** Korrektur privat (Storage-Ersatz) hochladen + mergen? **Antwort: „Hochladen + mergen (Empfohlen)“** → privat PR #9 a725d95.
- **Q790** zweiter Handlauf? **Antwort: „Ja, direkt starten (Empfohlen)“** → Lauf 48511111325 ✅ vollständig 40.

## Q784 – 2026-12-10 09:20 Berlin (Claude; Anlass: Nutzeridee „Claude-Oberfläche nur für den Admin … Suche … und mich dann direkt darüber … bewerbe. Geht das? Nur mal so als Idee.“)
- **Q784** „Was soll ich mit der Idee Claude-Suchfeld tun?“ Optionen „Als Idee vormerken (Empfohlen)“ / „Jetzt Entwurf machen“ / „Verwerfen“. **Antwort: „Als Idee vormerken (Empfohlen)“** → STATUS Backlog.

## Q781–Q783 – 2026-12-10 09:12 Berlin (Claude; Anlass: Auto-Modus blockierte nach dem Clear `gh pr merge 98`, weil er die Freigaben Q778–Q780 nicht sieht)
- **Q781** Bestätigung Q778: „Darf ich PR #98 jetzt in main mergen?“ Optionen „Mergen (Empfohlen)“ / „Noch nicht“. **Antwort: „Mergen (Empfohlen)“** → #98 gemergt ee07450.
- **Q782** Bestätigung Q779: privaten Zweig nach #98 hochladen, PR, mergen? Optionen „Hochladen + mergen (Empfohlen)“ / „Noch nicht“. **Antwort: „Hochladen + mergen (Empfohlen)“** → privat PR #7 gemergt e479324.
- **Q783** Bestätigung Q780: erster echter Backup-Lauf per Hand? Optionen „Ja, direkt starten (Empfohlen)“ / „Nein, Zeitplan abwarten“. **Antwort: „Ja, direkt starten (Empfohlen)“** → Lauf 48502521295 ✅ (siehe HANDOFF).
- Hinweis: Uhrzeiten „~10:00“/„~08:50“ bei Q777–Q780 waren geschätzt; laut `Get-Date` war es am 10.12. um 09:09 Berlin, die Fragen fielen also früher.

## Q778–Q780 – 2026-12-10 ~10:00 Berlin (Claude; Anlass: Paket 3 Task 1 fertig geprüft, F1-Grenze + Q753)
- **Q778** „Paket 3 Task 1, öffentlicher Teil (Code backup_pruefen + lebenszeichen, Steckbrief): … Darf ich ihn hochladen und nach grünen Prüfungen in main mergen?“ Optionen „Hochladen + mergen (Empfohlen)“ / „Noch nicht“. **Antwort: „Hochladen + mergen (Empfohlen)“.**
- **Q779** „Paket 3 Task 1, privater Teil (backup.yml …): Darf ich ihn NACH dem öffentlichen Merge hochladen und mergen? …“ Optionen „Hochladen + mergen (Empfohlen)“ / „Noch nicht“. **Antwort: „Hochladen + mergen (Empfohlen)“.**
- **Q780** „Erster echter Lauf des umgebauten Backups per Hand (endet die Handstart-Pause Q753 fürs Backup) … Darf ich ihn direkt nach dem privaten Merge starten und das Ergebnis prüfen?“ Optionen „Ja, direkt starten (Empfohlen)“ / „Nein, Zeitplan abwarten“. **Antwort: „Ja, direkt starten (Empfohlen)“.**
- **Nutzer danach (Wortlaut, Abbruch des Hochladens):** „Halte die Freigaben fest. Sie sollen als erstes nach dem clear laufen“ → Zweig `backup-regelwerk` 43cafbf war schon gepusht, **kein PR erstellt**; Ausführung Q778→Q779→Q780 als erster Schritt nach dem Clear.

## Q777 – 2026-12-10 ~08:50 Berlin (Claude; Anlass: Nutzer „Kannst du die private Karriere Suche automatisch laufen lassen?“; Zeitplan nie ausgeführt, Q753-Pause)
- **Q777** „Private Karriere-Suche heute: … Wie soll ich vorgehen?“ Empfehlung „Wächter abwarten (Empfohlen)“; Optionen „Wächter abwarten (Empfohlen)“ / „Jetzt einmal von Hand starten“ / „Pause Q753 aufheben“. **Antwort (Klickfrage, 10.12.): „Wächter abwarten (Empfohlen)“** → kein Handstart, Q753 bleibt; Wächter-Nachstart ~10:47 UTC prüfen.

## Q776 – 2026-12-10 ~08:10 Berlin (Claude; Anlass: Paket 2 privater Teil)
- **Q776** „Darf ich sie [privat `.github/workflows/freigabe-anfrage.yml`] im privaten Repo hochladen und den PR nach grünen Prüfungen mergen?“ (mit Steckbrief-Satz Q760). Empfehlung „Hochladen + mergen (Empfohlen)“; Optionen „Hochladen + mergen (Empfohlen)“ / „Nur hochladen“ / „Noch nicht“. **Antwort (Klickfrage, 10.12.): „Hochladen + mergen (Empfohlen)“** → privat PR #6 → main a13915e (privates Repo hat keine PR-Checks; Workflow-Test lokal von Hand).

## Q775 – 2026-12-10 ~07:55 Berlin (Claude; Anlass: Paket 2 lokal fertig, F1-Grenze „Lauf-Logik per Klickfrage“)
- **Q775** „Darf ich den Zweig auf GitHub hochladen, einen PR öffnen und ihn nach grünen Prüfungen in main mergen?“ (mit Steckbrief-Satz Q760). Empfehlung „Hochladen + mergen (Empfohlen)“; Optionen „Hochladen + mergen (Empfohlen)“ / „Nur hochladen“ / „Noch nicht“. **Antwort (Klickfrage, 10.12.): „Hochladen + mergen (Empfohlen)“** → PR #97 → main 95ea607 (alle Checks + Vercel grün).

## Q774 – 2026-12-09 ~22:15 Berlin (Claude; Anlass: Paket 1 Doku-Commit, CLAUDE.md „Ändert eine Entscheidung etwas … nach Rückfrage anpassen“)
- **Q774** `docs/anforderungen.md` 4.3 Z. 87 („Zusätzlich bekomme ich eine Telegram-Nachricht mit Link“) und 6 Phase 4 Z. 314 („Gesundheitscheck mit Issue, Telegram und Selbstreparatur“) an E1 anpassen? Empfehlung „An E1 anpassen (Recommended)“; Optionen „An E1 anpassen (Recommended)“ / „So lassen“. **Antwort (Klickfrage, 09.12.): „An E1 anpassen (Recommended)“** → umgesetzt Z. 87 + Z. 314. (Fragetext nannte versehentlich „gestern umgesetzt“; #96 war am selben Tag.)

## Q773 – 2026-12-09 19:35 Berlin (Claude, nach Clear; Anlass: Gesamtplan Paket 0 Telegram-Filter E1 lokal fertig, Zweig `telegram-filter` ced8328, Suite 2207 passed/1 skipped, scan_pr 0/0)
- **Q773** Zweig `telegram-filter` hochladen, PR auf main öffnen und nach grünen Checks selbst mergen (vor Wächter 10.12. 10:17 UTC)? Empfehlung: „Hochladen + mergen (Recommended)“; Optionen „Hochladen + mergen (Recommended)“ / „Nur hochladen, nicht mergen“ / „Noch nicht“. **Antwort (Klickfrage, 09.12.): „Hochladen + mergen (Recommended)“.**

## Q768–Q772 – 2026-12-09 ~19:30 Berlin (Claude; Anlass: Nutzer „Lass uns alle offenen Punkte Planen, damit es keine Fragen mehr an mich gibt. Führe erst intern Analysen zu allen Vor und Nachteilen durch, bevor du mir Entscheidungen vorlegst“; Gesamtplan `docs/plans/2026-12-09-gesamtplan-offene-punkte.md`, Entscheidungen E1–E17 dort mit Abwägung, gelten mit Plan-Freigabe)
- **Q768 (F1)** Wie viel darf Claude nach der Plan-Freigabe selbst? Optionen „Routine selbst, Rest per Telegram (Recommended)“ / „Alles selbst“ / „Wie bisher“. **Antwort (eigener Text): „Routine selbst, Rest per Telegramm ODER per Claude Code chat“.**
- **Q769 (F2)** Merge per Telegram: Optionen „Link-Knopf zur GitHub-App (Recommended)“ / „Echter Mergen-Knopf“. **Antwort (eigener Text): „Ist der echte Mergen Knopf viel aufwendiger? Wie lange wird das dauern? Basierend auf deiner Antwort werde ich entscheiden“.** Nachfrage nach Aufwand (Link ~1–2 h; echter Knopf +4–6 h Claude + ~10 min Nutzer, Lauf-PRs wohl nicht mergebar): Optionen „Nur Link-Knopf (Recommended)“ / „Link jetzt, echter Knopf später“ / „Beide jetzt“. **Antwort (eigener Text): „Jetzt nur Link Knopf. Wenn alles final gebaut ist, können wir nochmal zum Merge Knopf in Telegramm sprechen“.**
- **Q770 (F3)** Alle gespeicherten Suchen per Telegram melden? Optionen „Alle Suchen melden (Recommended)“ / „Schalter je Suche“. **Antwort: „Alle Suchen melden (Recommended)“.**
- **Q771 (F4)** To-do 43 Reparatur-Automatik: Optionen „Streichen (Recommended)“ / „Freischalten“. **Antwort: „Freischalten“.**
- **Q772** Plan-Freigabe des Gesamtplans (ExitPlanMode): **Antwort: freigegeben (09.12. ~19:30).**

## Q765–Q767 – 2026-12-09 ~18:50 Berlin (Claude; Anlass: Nutzer während der ersten Wächter-Läufe: „Ich möchte nur relevante Infos auf Telegram kriegen. Also wenn neue Position für meine Suchanfrage dazu kommt oder so oder wenn relevante Merges oder so über Telegram ausgelöst werden sollen“)
- **Q765** Technische Telegram-Meldungen (Wächter inkl. Wochenbericht, „Handlungsbedarf“ der Läufe, Gesundheitscheck, Sicherheits-Erinnerung): Optionen „Nur wenn du handeln musst (Recommended)“ (Datenverlust-Gefahr wie Backup gescheitert, oder nur vom Nutzer lösbar wie Schlüssel/Kontingent/Kosten; Rest liest Claude zu Sitzungsbeginn) / „Alle technischen aus“ / „So lassen“. **Antwort: „Nur wenn du handeln musst (Recommended)“.**
- **Q766** Neue Stellen per Telegram: Admin-Digest (`scraper/digest.py`, täglich neue Stellen zu Wunschfirmen/Stichwörtern + fällige Erinnerungen) existiert, Ankunft nicht geprüft. Optionen „Digest erst prüfen (Recommended)“ / „An ‚Meine Suchen‘ koppeln“ (neues Paket, Entwurf + Freigabe) / „Kein Stellen-Telegram“. **Antwort: „An gespeicherte Suchen koppeln“** (eigener Text des Nutzers statt Option „An ‚Meine Suchen‘ koppeln“; gleicher Inhalt).
- **Q767** „Merges über Telegram“: Optionen „Hinweis, wenn Freigabe nötig (Recommended)“ (Freigabe weiter im Chat) / „Freigabe per Telegram-Knopf“ (Empfangspunkt nötig, P20, eigenes Paket mit Sicherheitsprüfung) / „Nur Info nach Merge“. **Antwort: „Freigabe per Telegram-Knopf“.**

## Q759–Q760 – 2026-12-09 abends Berlin (Claude; Anlass: Schlussprüfung Plan 1 Regelwerk, Restbefund der Nachprüfung)
- **Q759** Wächter-Zeitfenster: Ein roter Lauf, der kurz vor dem Wächter endet, kann bei verspätetem Wächter zwischen zwei Durchgänge fallen und nie gemeldet werden. Optionen „Ab letztem Wächter-Lauf (Recommended)“ (Untergrenze = Ende des letzten Wächter-Laufs; keine Lücke, keine Doppelmeldung; fällt ein Wächter-Tag aus, wird er mitgeprüft; ~20 Zeilen + Tests, eine weitere Helfer-Runde) / „3 h Überlappung“ (eine Zeile; seltene doppelte Meldung) / „So lassen, Plan 2“. **Antwort: „Ab letztem Wächter-Lauf (Recommended)“.**
- **Q760** Prozessregel Spec 6.6 („vor jeder Klickfrage zu echtem Lauf/geändertem Lauf: Steckbrief geprüft …; nach unerwartetem Ausgang erst Steckbrief + Test, dann Code“) in `CLAUDE.md` Abschnitt 7 und `AGENTS.md` eintragen? Optionen „Eintragen (Recommended)“ / „Nicht eintragen“. **Antwort: „Eintragen (Recommended)“.**
- **Q761** Wächter-Nachstart für die pausierten Problem-Läufe mit Zeitplan (Täglicher Lauf, Backup privat, Karriere-Suche privat; Q753) bis zu ihrem Umbau? Optionen „Nur melden bis Umbau (Recommended)“ (`nachstart: melden` in `docs/laeufe.yml`, je Lauf-Plan zurück auf `ja`) / „Nachstarten wie Q754“. **Antwort: „Nachstarten wie Q754“** (keine Änderung, alle bleiben `nachstart: ja`).
- **Q762** Öffentlichen Zweig `regelwerk-fundament` (10 Commits, Tests 2200 grün, Sperrprüfung 0) hochladen, PR anlegen und mergen? Optionen „Hochladen + mergen (Recommended)“ / „Nur hochladen, PR offen lassen“ / „Noch behalten“. **Antwort: „Hochladen + mergen (Recommended)“.**
- **Q763** Danach privaten Zweig `waechter-privat` (nur `waechter.yml`) hochladen, PR anlegen und mergen? Optionen „Hochladen + mergen (Recommended)“ / „Nur hochladen“ / „Noch behalten“. **Antwort: „Hochladen + mergen (Recommended)“.**
- **Q764** Nach beiden Merges je einen ersten Wächter-Lauf von Hand starten (öffentlich, dann privat)? „Steckbrief geprüft: Dienste GitHub-API (eingebauter Schlüssel), Telegram; Ausfälle API 401/403/404/5xx/falsche Antwort → Meldung ‚konnte Läufe nicht lesen‘ + rot, Telegram-Fehler → rot, Absturz → Meldung ‚Wächter abgestürzt‘; Grenzen 10 min.“ Optionen „Beide starten (Recommended)“ / „Nur öffentlich“ / „Auf Zeitplan warten“. **Antwort: „Beide starten (Recommended)“.**

## Q748–Q751 – 2026-12-09 ~13:00–13:40 Berlin (Claude, nach Clear; Anlass: CC-Probe 48290934936 und Linksammlung 48294196728 rot)

- **Q748** Korrektur beider Lauf-Fehler (Zweig `lauf-fehler` 20aecbd: CC trennt Indexzeilen nur an `b"\n"`; Linksammlung nennt Typ+Anzahl) hochladen + mergen? Optionen „Hochladen + mergen (Recommended)“ / „Nur hochladen, nicht mergen“ / „Noch nicht“. **Antwort: „Hochladen + mergen (Recommended)“** → PR #91 gemergt 11bb451.
- **Q749** Nach Merge Linksammlung neu starten? Optionen „Neu starten (Recommended)“ / „Nicht neu starten“. **Antwort: „Neu starten (Recommended)“** → 48300968967 ❌ „Ungültige Einträge (dict, 2)“.
- **Q750** Nach Merge CC-Probe (Personio) neu starten? Optionen „Neu starten (Recommended)“ / „Nicht neu starten“. **Antwort: „Neu starten (Recommended)“** → 48300963075 ❌ HTTP 504 (beide Indizes).
- Nutzer danach (/goal, wörtlich in HANDOFF Abschnitt 2): wasserdichter Plan gegen fehlgeschlagene Läufe, Ursache statt Symptome. Zweig `linksammlung-objekt` 34d259d zurückgehalten.
- **Q751** Fremder Dienst fällt aus, Lauf schafft nur einen Teil: wie soll der Lauf aussehen? Optionen „Rot nur bei Handlungsbedarf (Recommended)“ (fremder Ausfall = grün mit Notiz, weiter beim nächsten Lauf; grün ohne Ergebnis künftig rot) / „Gelb/eigener Hinweis“ (Telegram bei Teilergebnis) / „Jeder Ausfall rot“. **Antwort: „Rot nur bei Handlungsbedarf (Recommended)“.**
- **Q752** Grundlage des Plans? Optionen „A: Gemeinsames Regelwerk (Recommended)“ (Steckbrief je Lauf vorab, eine Ausfall-Regel im Code, echte Antworten als Testdaten, Grenzen-Wächter + tägliche Kontrolle; erst 7 Problem-Läufe, dann 14 übrige) / „B: Jeden Lauf einzeln härten“ / „C: Probeläufe ohne Wirkung“. **Antwort: „A: Gemeinsames Regelwerk (Recommended)“** → Entwurf `docs/superpowers/specs/2026-12-09-laeufe-regelwerk-design.md` (in Arbeit).
- **Q753** (aus Builder-Check) Ab wann Handstart-Pause der 7 Problem-Läufe bis zum Umbau? Optionen „Sofort pausieren (Recommended)“ / „Erst nach Freigabe“. **Antwort: „Sofort pausieren (Recommended)“.**
- **Q754** Ausgebliebener geplanter Lauf? Optionen „Einmal automatisch nachstarten (Recommended)“ / „Nur melden“. **Antwort: „Einmal automatisch nachstarten (Recommended)“.**
- **Q755** Gegenseitige Wächter-Überwachung mit neuem Schlüssel? Erste Fassung: Optionen „Nein, jeder nur sein Repo (Recommended)“ / „Ja, gegenseitig“. **Antwort (Freitext): „Bitte genauer erläutern, was die Vor und Nachteile und Gefahren sind“.** Nach Erläuterung zweite Fassung: Optionen „Ohne Schlüssel + Wochen-Nachricht (Recommended)“ / „Mit Schlüssel, voll gegenseitig“ / „Jeder nur sein Repo“. **Antwort: „Ohne Schlüssel + Wochen-Nachricht (Recommended)“.**
- **Q756** Entwurf `docs/superpowers/specs/2026-12-09-laeufe-regelwerk-design.md` freigeben und Umsetzungsplan schreiben? Optionen „Freigeben, Plan schreiben (Recommended)“ / „Erst selbst lesen“ / „Änderungen“. **Antwort: „Freigeben, Plan schreiben (Recommended)“.** Code erst nach Plan-Freigabe.
- **Q757** Plan 1 „Fundament + Kontrolllauf“ (`docs/superpowers/plans/2026-12-09-laeufe-regelwerk.md`, 6 Aufgaben) zum Bauen freigeben? Optionen „Freigeben (Recommended)“ / „Erst selbst lesen“ / „Änderungen“. **Antwort: „Freigeben (Recommended)“.** Hochladen/Merge/erster Wächter-Lauf weiter einzeln per Klickfrage.
- **Q758** Bauart? Optionen „Helfer je Aufgabe (Recommended)“ / „Direkt durch Claude“. **Antwort: „Helfer je Aufgabe (Recommended)“.**

## Q746–Q747 – 2026-12-09 ~12:35 Berlin (Claude, /goal; Handstart Linksammlung vom Auto-Modus blockiert → frische Bestätigung)

- **Q746** Linksammlung (Q689 „Nach Karriere-Suche“, Bedingung erfüllt) jetzt von Hand starten? Optionen „Jetzt starten (Empfohlen)“ / „Später“. **Antwort: „Jetzt starten (Empfohlen)“** → Linksammlung privat 48294196728 (11:42 UTC).
- **Q747** P93 robotparser (erste statt längste Regel, RFC 9309): allgemeine Lösung in `http._darf` bauen? Optionen „Bauen, lokal testen, dann Upload-Frage (Empfohlen)“ / „Nicht nötig“. **Antwort: „Bauen + testen (Empfohlen)“** → nächste Sitzung (Clear), Upload nur per Klickfrage.

## Q744–Q745 – 2026-12-09 ~12:00 UTC (Claude, /goal „Vorlauf + Suche fixen“)

- **Q744** 🛑 Zweig `vorlauf-wikidata` (470884d CC-5xx, 3240089 Statistik, c152dbf Karriere-/Portal-Suche ohne erneutes Wikidata, + Einrichtung reihum; Suite 2090 grün, Sperrprüfung 0) hochladen + mergen? Optionen „Hochladen + mergen (Empfohlen)“ / „Nur PR“. **Antwort: „Hochladen + mergen (Empfohlen)“** → PR #90 gemergt 4844082 (alle Prüfungen grün). Nutzer danach: „Clear vorbereiten nach den beiden merges“ → privat PR #4 Zeitplan gemergt f419d1c.
- **Q745** Nach Merge: Common-Crawl-Probe (Personio) neu starten? Optionen „Ja (Empfohlen)“ / „Später“. **Antwort: „Ja, nach Merge (Empfohlen)“** → 48290934936 (11:23 UTC, messen, cc-personio).

## Q737–Q741 – 2026-12-09 ~09:00–09:40 UTC (Claude, nach Clear; Anlass: HANDOFF Nr. 0)

- **Q737** Täglicher Lauf 09.12. von GitHub nicht erzeugt (Workflow „active“, Cron 04:00 UTC, kein `schedule`-Ereignis bis 08:58 UTC; letzter 08.12. 05:00) – von Hand starten? Optionen „Jetzt von Hand starten (Empfohlen)“ / „Bis morgen warten“. **Antwort: „Jetzt starten (Empfohlen)“** → 48267057123 (09:04 UTC).
- **Q738** Pendel-Ort live (#87) – Haltestellen-Handlauf `pendelzeiten.yml` (privat) starten? Optionen „Jetzt starten (Empfohlen)“ / „Später“. **Antwort: „Jetzt starten (Empfohlen)“** → 48267063446 (09:04 UTC).
- **Q739** (Karriere-Suche privat ✅ 40/10; letzte Sicherung 08:38 UTC lag vor der Suche) Private Sicherung jetzt von Hand starten, um die 10 Treffer offline blind zu prüfen (Q638/Q646)? Optionen „Jetzt sichern (Empfohlen)“ / „Auf Zeitplan morgen warten“. **Antwort: „Jetzt sichern (Empfohlen)“** → Backup privat 48284523304 (10:46 UTC).
- **Q740** (P95: ~2.000 Gratis-Minuten privat, 4 Läufe/Nacht ≈ 2.200 min) Wie Q691 umsetzen? Optionen „2 Läufe/Nacht, Vorlauf untersuchen (Empfohlen)“ / „Erst Vorlauf beschleunigen, dann 4“ / „4 Läufe trotzdem“. **Antwort: „4 Läufe trotzdem“** (Risiko Monatsende-Sperre inkl. Backup bewusst getragen); Zeitplan weiterhin erst nach sauberer Offline-Prüfung (Q691), ohne Mo 00–03 UTC (So-Einrichtung privat).
- **Q741** (P96: Nominatim-robots.txt sperrt `/search`, alle Pendelzeiten unbekannt) Wie sollen Büroadressen in Koordinaten umgewandelt werden? Optionen „Anderen freien Dienst prüfen (Empfohlen)“ / „Stadtmitte als ungefähres Ziel“ / „Nominatim trotz robots (Ausnahme 3.5)“ / „Pendeln pausieren“. **Antwort: „Anderen Dienst prüfen (Empfohlen)“** → Recherche mit Originalwortlaut (Nutzungsbedingungen + robots), dann Plan zur Freigabe. Ergebnis STATUS P96.
- **Q742** 🛑 (Backup 48284523304 ❌ 120,98 MB > 100 MB, P97) Sofort-Fix privat 9152fe4 (Haltestellen-Daten aus der Sicherung) hochladen, mergen und Sicherung neu starten? Optionen „Hochladen + mergen + neu sichern (Empfohlen)“ / „Nur PR, nicht mergen“ / „Anders lösen“. **Antwort: „Hochladen + mergen (Empfohlen)“** → privat PR #2 gemergt 50c35ef; Backup 48285331923 ✅ (0b87548), aber 100.768.259 Bytes (96,1 MiB; `jobs` 96,5 MB / 11.653 Zeilen, wächst durch Täglichen Lauf 48267057123).
- **Q743** 🛑 (Vorfall: Sicherung morgen > 100 MiB) Wie Sicherung dauerhaft unter die Grenze bringen? Optionen „Datei in Stücke < 90 MB teilen (Empfohlen)“ / „gzip-komprimieren (16,5 MB, Repo +~500 MB/Monat)“ / „Stellentexte nur mit Bewerbung sichern (Plan nötig)“. **Antwort: „In Stücke teilen (Empfohlen)“** → privat PR #3 gemergt a87c48c; Backup 48286448390 ✅ 9a89f31: `backup/jobradar.sql.00` 94.370.241 + `.01` 6.655.516 Bytes; offline vorab geprüft (zusammengefügt sha256-gleich).

## Q729–Q731 – 2026-12-09 ~08:10 Berlin (Claude, nach Clear; Anlass: Nachtläufe ausgewertet, Nutzer: „Die Bezeichnung Mandantenliste ist Irreführend, ich habe keine Ahnung was das sein soll“)

- **Q729** CC-Probe 48185785318 rot nach 23 s (504 Gateway Time-out vom Common-Crawl-Server) – neu starten? Optionen „Ja, neu einreihen (Empfohlen)“ / „Erst Wiederholung bei 504 einbauen“ / „Nein, später“. **Antwort: „Ja, neu einreihen (Empfohlen)“** → 48249903752.
- **Q730** P94: Wikidata-Schritt brauchte 149 von 285 min (Lauf 48184704698 grün) – eigene Zeitgrenze? Optionen „Erst beobachten (Empfohlen)“ / „Eigene Grenze 60 min“. **Antwort: „Erst beobachten (Empfohlen)“** → Sonntagslauf erneut messen.
- **Q731** Workflow „Mandantenliste“ umbenennen (nur Anzeigename, Datei bleibt)? Optionen „Portal-Abgleich (Empfohlen)“ / „Portalkunden-Suche“ / „So lassen“. **Antwort (Freitext): „Karriereseiten-Suche passt meiner Meinung nach besser“.**
- **Q732** (Rückfrage zu Q731: Workflow `karriere-suche.yml` heißt schon „Karriere-Suche“, Verwechslungsgefahr) Wie benennen? Optionen „Beide: Karriereseiten-Suche (Portale) / (KI) (Empfohlen)“ / „Nur diese: Karriereseiten-Suche (Portale)“ / „Trotzdem Karriereseiten-Suche“. **Antwort: „Beide umbenennen (Empfohlen)“** → öffentlich 1a7efd3 (Zweig `workflow-namen`, Worktree `.pruefung/wt-namen`), privat „Private Karriereseiten-Suche (KI)“ d9e4739 (Zweig `workflow-namen` in `jobradar-privat`); nur `name:`-Zeilen, Logtexte/PR-Titel „Mandantenliste“ bleiben.
- **Q733** (Nutzer: „Wie viele neue Firmen wurden heute Nacht identifiziert?“; Log nennt keine Zahl, private Ergebnisse stehen nur in der DB, Sicherung 09.12. noch nicht gelaufen) Private Sicherung von Hand starten, um zu zählen? Optionen „Nach der Karriere-Suche sichern (Empfohlen)“ / „Sofort sichern“ / „Auf den Zeitplan warten“. **Antwort: „Nach Karriere-Suche (Empfohlen)“** → nach Ende 48249199250 Backup privat von Hand, dann zählen (`scratchpad 424363834369/zaehle.py`, Vorher-Stand HANDOFF Nr. 6./7.).
- **Q734** Umbenennung hochladen? Optionen „Mit nächstem Doku-PR bündeln (Empfohlen)“ / „Jetzt eigene PRs + mergen“. **Antwort: „Mit Doku-PR bündeln (Empfohlen)“** → 1a7efd3 beim nächsten Doku-PR mitnehmen (cherry-pick), d9e4739 mit nächstem privaten Upload.
- **Q735** 🛑 Pendel-Ort (Zweig `pendel-ort`, 6 Commits bis 3a3005e, inkl. Codex ec17b63; Tests grün, opus-Review-Funde behoben, Sperrprüfung 0) hochladen? Optionen „Hochladen + mergen (Empfohlen)“ / „Nur PR, nicht mergen“ / „Erst nach Vercel-Check ~11.12.“. **Antwort: „Hochladen + mergen (Empfohlen)“.** → PR #87 gemergt f17ea86.
- **Q736** (Karriere-Suche 48249199250 nach 90 min abgebrochen; Fix 29ff961 Wikidata nur für die 40 ausgewählten) Hochladen + Karriere-Suche neu? Optionen „Hochladen + mergen, Umbenennung mitnehmen, dann neu starten (Empfohlen)“ / „Nur Fix hochladen, Umbenennung wie Q734“ / „Noch nicht“. **Antwort: „Hochladen + neu starten (Empfohlen)“** → PR #88 (öffentlich, inkl. Umbenennung), PR #1 (privat).

## Q723–Q726 – 2026-12-09 Berlin (Claude, nach Clear; Anlass: Einrichtung 48099876705 und CC-Probe 48129751724 rot)

- **Q723** Reparatur 1 Einrichtung (harte Frist, Zweig `einrichtung-frist` 2c0d7ea) PR erstellen + nach grünen Prüfungen mergen? Optionen „Hochladen + mergen (Empfohlen)“ / „Nur PR, nicht mergen“ / „Noch nicht“. **Antwort: „Hochladen + mergen (Empfohlen)“.**
- **Q724** Reparatur 2 Common Crawl (`/collinfo.json` in Q702-Ausnahme, Zweig `cc-collinfo` 1bf700f) PR + mergen? Optionen wie Q723. **Antwort: „Hochladen + mergen (Empfohlen)“.**
- **Q725** Nach Merge Q723 Einrichtung „nur privat“ von Hand neu starten (bis ~5 h), Q688 danach? Optionen „Ja, nach Merge starten (Empfohlen)“ / „Erst Q688, dann Einrichtung“ / „Nein, Nachtlauf reicht“. **Antwort: „Ja, nach Merge starten (Empfohlen)“.**
- **Q727** (Nutzer meldete Vercel-Mail „100 % Deployment Storage 10 GB“, fragte „Ein merge wird doch jetzt nicht hochgeladen wenn der Speicher voll ist, oder?“) Wie umgehen? Optionen „Vorschauen abschalten (Empfohlen)“ / „Erst abwarten“ / „Erst Nutzung ansehen“. **Antwort: „Erst Nutzung ansehen“** → Claude gibt Klickschritte Usage → Deployment Storage. Beleg danach: #86 Vorschau 23:15 UTC und Live cdac09c erfolgreich ausgeliefert.
- **Q728** (nach Nutzer-Screenshot Usage: Total 10,01 GB, Projekt jobradar 5,6 GB, Anstieg ab 2.12. ~1 GB/Tag; 68 PRs seit 2.12., ~50 MB je Deployment geschätzt; Vorschauen seit 08.12. kürzeste Frist) Aufbewahrungsfrist Production-Deployments verkürzen? Optionen „Auf kürzeste Frist (Empfohlen)“ / „Auf 7 Tage“ / „Erst abwarten“. **Antwort: „Auf 7 Tage“** → Nutzer klickt (Project → Settings → Build and Deployment → Deployment Retention Policy). **Q728b** (Nutzer: „Macht es Sinn erstmal 2 Tage abzuwarten bis die anderen Limits auf 1 tag gesetzt wurden?“) Optionen „Erst 2 Tage abwarten (Empfohlen)“ / „Trotzdem jetzt 7 Tage“. **Antwort: „Erst 2 Tage abwarten (Empfohlen)“** → ersetzt Q728; ~11.12. neuer Usage-Screenshot.
- **Q726** Nach Merge Q724 CC-Probe (modus=messen, quelle=cc-personio, wie Q706) neu starten? Optionen „Ja, Probe neu starten (Empfohlen)“ / „Nein, später“. **Antwort: „Ja, Probe neu starten (Empfohlen)“.**

## Q717–Q722 – 2026-12-08 ~21:05–22:25 Berlin (Claude, nach Clear)

- Nutzer, Wortlaut: „Ich habe eine Stelle angelegt bei der ich mich beworben habe (also den Link eingefügt) und es wurde nur eine unbekannte Stelle angelegt.“ (tacto.ai-Link mit `?job=<uuid>`; Ursache eingebettetes Ashby-Board, Browser-Lauf `TimeoutError`).
- **Q717** Ashby-Einbettung hochladen + mergen? Optionen „Ja, hochladen + mergen (Empf.)“ / „Nur hochladen“ / „Nein“. **Antwort: „Ja, hochladen + mergen“** → #81.
- **Q718** Cloudflare `.strip()` hochladen + mergen, wenn Tests grün? Optionen „Ja, wenn grün (Empf.)“ / „Nur hochladen“ / „Nein, Secret neu eintragen“. **Antwort: „Ja, wenn grün“** → #82; Probe 48155956911 nach **Q719** („Ja, Probe starten (Empf.)“ / „Später“; **Antwort: „Ja, Probe starten“**) weiter `InvalidHeader` → Zeilenumbruch mitten im Secret. Nutzer: „bei mir steht beim token sowas wie curl … -H "Authorization: Bearer xxxx"“; danach „Der Cloudflare token is drin“.
- Nutzer: „Es hat teilweise geklappt“ (Titel da, Firma fehlt, Zeile „Beworben · …“ fehlt).
- **Q720** Firmenname aus Ashby-Board hochladen + mergen? **Antwort: „Ja, hochladen + mergen (Empf.)“** → #83. **Q720b** Kartenzeile reparieren? Optionen „Ja, reparieren“ / „Nein, egal“. **Antwort: „Ja, reparieren“**; **Q721** Hochladen + mergen? **Antwort: „Ja“** → #84. Nutzer: „Das funktioniert jetzt bei Tacto“.
- **Q722** Plan `docs/superpowers/plans/2026-12-08-pendel-ort.md` freigeben, wer baut? Optionen „Freigeben, Claude baut (Empf.)“ / „Freigeben, je Schritt ein Helfer“ / „Noch nicht freigeben“. **Antwort: „Freigeben, Claude baut (Empf.)“.**

## Q713–Q715 – 2026-12-08 ~20:05–20:30 Berlin (Claude, nach Clear)

- **Q713** Nutzer: „Was für Arbeitspakete kannst du noch abarbeiten?“ → Klickfrage (Mehrfachauswahl) „Welche Pakete soll ich in der Zwischenzeit erledigen?“ Optionen „Rechtsprüfung neu (Empf.)“ / „Codex-Pendelarbeit prüfen“ / „main → entwurf-ui“ / „Barclays-Titel-Parser“. **Antwort: alle vier.**
- Nutzer während der Arbeit, Wortlaut: „Das Problem beim Pendeln ist noch nicht behoben“ (Screenshot: Auswahl mit 6× „Buchenau“, je 2× „Buchenau (Lahn) Bahnhof“/„Buchenau (S) Süd“, ohne Ort).
- **Q714** „Wie soll die Auswahl gleichnamige Orte unterscheidbar machen?“ Optionen „Entfernung zu München (Empf.)“ / „Nur Umkreis 150 km“ / „Gemeinde/Landkreis“. **Antwort: „Gemeinde/Landkreis“.** → eigener Entwurf/Plan mit Datenquelle + Rechtsprüfung, dann Freigabe.
- **Q715** Barclays-Titel-Parser bei rechtlich unklarem Radancy? Optionen „Nicht bauen (Empf.)“ / „Trotzdem bauen“ / „Bei Radancy anfragen“. **Antwort: „Nicht bauen (Empf.)“.** Barclays bleibt auf dem Sitemap-Weg, kein Radancy-Ausbau; Punkt geschlossen.
- **Q714b** Weg für Gemeinde/Landkreis: Optionen „A: Exakt (Empf.)“ / „B: Nächster Mittelpunkt“. **Antwort (Freitext): „Exakt solange nicht jeder Nutzer dafür etwas runterladen muss“.**
- Telegram-Einrichtung (To-do 42) auf Nutzerwunsch „Richte Telegram mit mir ein“; Testlauf-Frage „Ja, starten (Empf.)“; Nutzer „hat geklappt“.
- **Q716** Freigabe Kurzentwurf `docs/superpowers/specs/2026-12-08-pendel-ort-design.md`? Optionen „Ja, freigeben (Empf.)“ / „Erst Datei lesen“ / „Änderungswunsch“. **Antwort: „Ja, freigeben (Empf.)“.**

## Q-Codex-Hand-Ergaenzung – 2026-12-08 (nach Pendel-Korrektur)

- **Speicherbestätigung 08.12.2026 19:32 Europe/Berlin, Wortlaut:** „Done“. Bezieht sich auf die unmittelbar vorausgegangene Anleitung (zwölf Firmen, Link 4, Vorschau/Speichern). Als laut Nutzer gespeichert dokumentiert; ältere Zwischenstände „nicht gespeichert“ überholt. Keine unabhängige Live-Prüfung und keine Aussage über vorhandene Stellen. Keine Freigabe zur separaten Pendel-Veröffentlichung aus „Done“ abgeleitet.

- **Später eingegangene Antwort im Wortlaut:** „Ja, diese Ergänzung im Browser speichern (Empfohlen)“. Damit ist die eng begrenzte Browserbedienung für diese zwölf Firmen und diese vorhandene Liste ausdrücklich freigegeben; keine allgemeine Aufhebung von Q651, keine Freigabe für direkte DB-/Secret-Zugriffe oder andere Pakete. Die zuvor als gegenstandslos bezeichnete Frage wurde also doch beantwortet. Technischer Blocker bleibt: benötigtes Computer-Use-Werkzeug nicht verfügbar. Plugin-Suche nach Browserautomation findet nur einen nicht verbundenen Cloud-Browser als passende Alternative; keine bestehende Browserverbindung, keine neue Installation/Anmeldung/Datenweitergabe veranlasst. Ergebnis weiterhin vorbereitet, nicht gespeichert.

- Nutzerauftrag im Wortlaut: „Ich möchte diese Firmen in eine der Unicorns Listen aufnehmen. Mach das irgendwie:“ samt Screenshot mit zwölf Firmen. Namen/Inhalt/Ziellistentitel ausschließlich privat dokumentiert: `../jobradar-privat/docs-privat/linksammlung-plan.md` Teil D, Nachtrag 08.12.; Einfügetext und Zielmetadaten daneben.
- Freigabefrage: „Darf ich diese Ergänzung direkt über deine angemeldete Admin-Seite speichern?“ mit konkretem Ziel/zwölf Firmen/keiner Löschung und Verweis auf bisheriges Q651, Optionen „Ja, diese Ergänzung im Browser speichern (Empfohlen)“ / „Fertige Liste zum Selbsteinfügen bereitstellen“. **Gegenstandslos nach Werkzeugprüfung:** Computer-Use-Skill benötigt `node_repl`; dieses Werkzeug ist hier nicht verfügbar. Nutzer darüber informiert, keine Antwort mehr nötig und keine UI-/Live-Aktion ausgeführt. Q651 wird dadurch nicht pauschal aufgehoben.
- Ergebnis: zwölf alphabetische eindeutige Firmen ohne Rang mit bestehendem Parser und Payload-Builder netzgesperrt ohne KI geprüft; Ziel bestehender Link 4, Ausgabe 2026, nur Admin. Keine neue Liste/Metadatenänderung/Löschung, kein Live-Bestand gelesen, noch nicht gespeichert. Nutzer muss vorhandenen Einfügeweg einmal bedienen; Erfolg erst nach Speicherbestätigung behaupten. Pendel-Veröffentlichungsfrage bleibt separat unbeantwortet.

## Q-Codex-Pendeln-Mehrfachtreffer – 2026-12-08 18:56 Europe/Berlin

- Folgeauftrag im Wortlaut: „Korrigiere das.“ Umsetzung lokal im eigenen Worktree `pendel-auswahl` freigegeben; keine Veröffentlichung oder Live-Aktion daraus abgeleitet. Technischer Ansatz: Bündelung gleicher Namen/Orte bis 400 m direkt zur ausgewählten ID, weil vorhandenes Routing diese Nachbarhalte samt Fußweg bereits berücksichtigt; entfernte Halte bleiben getrennt. Keine neue Datenbankmigration nötig.
- Abschluss 19:14: ec17b63 lokal geprüft und gesichert. Konkrete Veröffentlichungsfrage: „Darf ich die geprüfte Korrektur der Pendel-Auswahl auf GitHub hochladen und in die laufende Website übernehmen? Gleich benannte nahe Haltepunkte erscheinen einmal; es ist keine Datenbankänderung nötig. Die Projektregeln verlangen vor dem Veröffentlichen dein ausdrückliches Okay.“ Optionen „Ja, veröffentlichen (Empfohlen)“ / „Noch nicht“. Empfehlung: veröffentlichen. Antwort ausstehend; keine Zustimmung aus der Vorauswahl ableiten. Vor Upload nur diesen Commit auf frischen main-Zweig übernehmen; alten Basiszweig nicht insgesamt hochladen.

- Nutzer fragt anhand eines Screenshots im Wortlaut: „Ich sehe hier bei "Pendeln" so viele gleiche Optionen. Warum ist das so?“ Konkrete Ortsangaben aus dem Screenshot nicht übernommen.
- Codebefund: `scraper/pendeln.py::_stopps` übernimmt jeden GTFS-Haltepunkt (`location_type` 0/leer) mit eigener ID; keine Gruppierung über `parent_station`, kein Gleis/Steig im Katalog. `web/lib/pendel-daten.ts::haltestellenAntwort` liefert die ersten 20 nach Name/ID ohne Gruppierung; `web/app/konto/pendeln.tsx` zeigt nur Name/Ort. Verschiedene IDs können deshalb identische sichtbare Beschriftungen haben; der aus dem Namen abgeleitete Ort kann zudem die Beschriftung redundant machen.
- Erklärung: Typischerweise mehrere Bahnsteige, Fahrtrichtungen oder Bushaltepositionen derselben Station. Konkrete Live-Datensätze nicht gelesen, diese Zuordnung daher nicht für einzelne Treffer bestätigt. Korrektur muss Stationen sinnvoll gruppieren oder Haltepunkte verständlich unterscheiden; bloßes Löschen gleicher Namen kann die Startauswahl/Fahrzeit verfälschen. Nur Diagnose, keine Umsetzung oder Live-Freigabe.

## Q-Codex-Gehaltsschaetzung – 2026-12-08 18:54 Europe/Berlin

- Nutzerfrage im Wortlaut: „Ist der Baustein mit der Gehaltsschätzung je Stelle schon fertig?“
- Antwort: Ja, implementiert einschließlich Nachtlauf-Anbindung, Anzeige mit Herkunft/Anzahl und optionaler Berücksichtigung im Gehaltsfilter. Quellen: `scraper/gehalt_schaetzung.py`, `scraper/filterwerte.py`, `scraper/run.py`, `web/lib/stellendaten.ts`, `web/lib/stellen.ts`, `web/app/stellen/stellen-karten.tsx`. Tests für Berechnung/Anzeige vorhanden; heute nicht erneut ausgeführt. Phase 5 laut Statusarchiv veröffentlicht, 033 eingespielt und allgemeine Live-Klickprüfung erfolgt; keine spezielle aktuelle Live-Abnahme der Schätzwerte behauptet.
- Grenze: Keine Schätzung für jede Stelle garantiert. Ohne eigene Gehaltsangabe und mit Erfahrungslevel braucht es mindestens zwei ähnliche Anzeigen derselben Firma oder drei ähnlicher Stellen anderer Firmen (Stufe 2 ohne AT/CH). Bei zu wenigen Vergleichsdaten bleibt das Feld leer. Aktuelle Live-Abdeckung und Schätzqualität nicht geprüft. Keine neue Entscheidungsfrage oder Freigabe.

## Q-Codex-Fertigstellung – 2026-12-08 18:52 Europe/Berlin

- Nutzerfrage im Wortlaut: „Wann sind wir etwa fertig mit dem Bau der kompletten Website?“
- Auskunft/Arbeitsannahme: Bei regelmäßiger Weiterarbeit und gleichbleibendem Umfang grob 2–4 Wochen bis zu einer verlässlich nutzbaren Gesamtversion, 4–8 Wochen bis zum Abschluss des vereinbarten Hauptumfangs samt praktischer Abnahmen (Januar 2027, Puffer bis Anfang Februar). Keine Terminzusage oder gemessene Restaufwandsermittlung. Späterer Backlog separat; keine Umfangsentscheidung des Nutzers unterstellt.
- Grundlage: aktueller HANDOFF, gezielte STATUS-/Phasen-/Warteschlangenlektüre. Engpässe: Firmen-/Stellenabdeckung, KI-Rückstau, Google-/Pendel-Inbetriebnahme, reale Bewerbungs-/Portal-/Betriebsabnahmen. Keine erneute Code-Gesamtprüfung oder Live-Prüfung. Antwortoptionen entfallen; keine Umsetzung oder Freigabe aus der Statusfrage.

## Q712 – 2026-12-08 ~20:10 Berlin (Claude, Clear-Sperre)

- Nutzerfrage im Wortlaut: „Warum wurde ein so langes Handoff überhaupt für den Clear Befehl übergeben? Das sollte nie vorkommen“. Antwort: Claude hatte beim Clear vorbereiten (Kontext 85 %) das Kürzen auf „nach dem Clear“ verschoben (HANDOFF 38.539 > 25.000); der Budget-Test lief nicht, weil HANDOFF auf `entwurf-ui` seit 06.12. uncommittet ist; neue „Stand“-Blöcke wurden gestapelt statt ersetzt. Behoben: 28 Zeilen wortgleich ins Archiv („~20:00“), HANDOFF 21.444; Memory `clear-vorbereiten` ergänzt.
- **Q712** „Soll zusätzlich eine automatische Sperre dafür sorgen, dass das nicht wieder passiert?“ Optionen „Hook bei „Clear vorbereiten“ (Empfohlen)“ / „Hook bei jeder Antwort“ / „Nur Gedächtnis-Regel“. **Antwort:** „Hook bei „Clear vorbereiten“ (Empfohlen)“. Umgesetzt als Erweiterung des vorhandenen Kontext-Wächters (`~/.claude/hooks/kontext-waechter.py`, außerhalb des Repos; settings.json unverändert): bei „Clear vorbereiten“ im Prompt und bei der 85-%-Warnung misst er HANDOFF/STATUS und verlangt zuerst das Kürzen. Probe mit 6 künstlichen Fällen grün.

## Q710–Q711 – 2026-12-08 ~20:45 Berlin (Claude, Upload-Freigaben)

- **Q710** Zweig `workday-aussetzen` (fb658f7, Suite 2064/5, Sperrprüfung 0/0) jetzt hochladen und mergen (wirkt ab Nachtlauf)? Optionen „Ja, hochladen und mergen (Empfohlen)“ / „Nur hochladen, Merge später“. **Antwort: „Ja, hochladen und mergen (Empfohlen)“.**
- **Q711** Zweig `phenom-blaettern` (f18ee0d, Suite 2065/5, Sperrprüfung 0/0) hochladen und mergen? Optionen „Ja, hochladen und mergen (Empfohlen)“ / „Nur hochladen, Merge später“ / „Noch nicht“. **Antwort: „Ja, hochladen und mergen (Empfohlen)“.**

## Q708–Q709 – 2026-12-08 ~20:20 Berlin (Claude, nach Rechtsrecherche Workday/Phenom)

- **Q708** Workday: Site-Terms verbieten Robots zur Datenextraktion auf workday.com „and all associated websites“, Karriereseiten nicht ausdrücklich; heute lesen ≥ 4 Einträge Workday per Sitemap (Q76). Optionen „Workday ganz aussetzen (Empfohlen)“ / „Sitemap-Weg (Q76) behalten“ / „Aussetzen + Workday fragen“. **Antwort: „Workday ganz aussetzen (Empfohlen)“** → ersetzt Q76; Zweig `workday-aussetzen`.
- **Q709** Phenom-Blättern Weg B1 (zweiter Durchgang nur bei Lücke, höchstens einer) bauen? Rechtslage: Phenom-Terms gelten nicht für Kundenplattformen. Optionen „Ja, B1 bauen (Empfohlen)“ / „Noch nicht“. **Antwort: „Ja, B1 bauen (Empfohlen)“.**

## Q704–Q707 – 2026-12-08 ~19:55 Berlin (Claude, nach Clear: Rundenende F4a-Merge/F2/Workday)

- **Q704** PR #77 (F4a, Suite 2054/5, 8 Checks grün; Q701 vor dem Clear, Auto-Modus verlangt Bestätigung in der Sitzung) jetzt mergen? Optionen „Ja, mergen (Empfohlen)“ / „Noch nicht“. **Antwort: „Ja, mergen (Empfohlen)“** → gemergt, main cf341b8.
- **Q705** F2 Common Crawl nach grüner Suite und Sperrprüfung hochladen und nach #77 mergen? Optionen „Ja, hochladen und mergen (Empfohlen)“ / „Nur hochladen, Merge später“ / „Noch nicht“. **Antwort: „Ja, hochladen und mergen (Empfohlen)“** → PR #78.
- **Q706** Nach F2-Merge einmal Probe `mandantenliste.yml modus=messen quelle=cc-personio` (≤ 30 Indexseiten, 1/s, GitHub, nur Zahlen)? Optionen „Ja, Probe starten (Empfohlen)“ / „Nein, noch nicht“. **Antwort: „Ja, Probe starten (Empfohlen)“.**
- **Q707** Workday: Entwurf nannte fälschlich 11a; Q76 verbietet `/wday/cxs/`. Q76-konforme Diagnose-Probe (robots-Sitemap/Seitenbereich/JSON-LD) bauen? Optionen „Ja, Diagnose bauen (Empfohlen)“ / „Workday zurückstellen“. **Antwort (eigener Text): „Prüfe erneut, ob wir Workday verwenden dürfen. Der rechtliche Aspekt hat immer Vorrang“.**

## Q700–Q703 – 2026-12-08 ~18:50 Berlin (Claude, nach Clear: Rundenende groq-stau/F4a/F2/F1)

- **Q700** Zweig `groq-stau` (Token-Messung, Groq-Probe Modellwahl, Cloudflare-Ausweichweg; volle Suite 2051/5, Sperrprüfung 0/0; ohne Cloudflare-Secrets nur Groq) hochladen, PR, mergen? Optionen „Ja, hochladen und mergen (Empfohlen)“ / „Nur hochladen, Merge später“ / „Noch nicht“. **Antwort: „Ja, hochladen und mergen (Empfohlen)“.**
- **Q701** Zweig `parallel-abruf` (F4a, f99e0f7: 4 Firmen gleichzeitig, Sperre je Domain; Suite 2046/5, Opus-Review ohne kritische/wichtige Befunde) hochladen, PR, mergen? Optionen „Ja, hochladen und mergen (Empfohlen)“ / „Nur hochladen, Merge später“ / „Noch nicht“. **Antwort: „Ja, hochladen und mergen (Empfohlen)“.**
- **Q702** F2 Common Crawl: robots.txt von index.commoncrawl.org sperrt alles außer Startseite/`collinfo.json`, Kommentar erlaubt die CDX-API ausdrücklich. Eng begrenzte Ausnahme (nur dieser Host, wenige Abfragen im Monat, 1/s) erlauben? Optionen „Ja, Ausnahme nur für diesen Host (Empfohlen)“ / „Nein, F2 streichen“. **Antwort: „Ja, Ausnahme nur hier (Empfohlen)“** (Fragetext: nur dieser Host, wenige Abfragen im Monat, 1/s, nur von GitHub).
- **Q703** F1 BA-Jobbörse: Nutzungsbedingungen (Ziffer 2a Abs. 3) verbieten Robots und unautorisierte Schnittstellen zur Datensammlung. F1 streichen? Optionen „Ja, F1 streichen (Empfohlen)“ / „Erst genauer prüfen“. **Antwort: „Ja, F1 streichen (Empfohlen)“.**

## Q683–Q684 – 2026-12-08 ~17:25 Berlin (Claude, nach Clear: Groq-Rückstand, 31 Mandantenfirmen)

- **Q683** Titel-Probe 2 (Q594, gemischt, max. 10 je Firma) jetzt auf GitHub starten? Anlass: Groq wertet ~60 Stellen/Nacht voll aus, `wartend` 4.369 (Region 438), steigend; 20b hat eigenes Tageskontingent. Optionen „Ja, Probe starten (Empfohlen)“ / „Erst nach dem Nachtlauf“ / „Nein, 120b bleibt“. **Antwort: „Ja, Probe starten (Empfohlen)“.** Ergebnis Lauf 48104765331: 39 Titel, 87,2 % gleich, 4× 20b nein/120b unklar, 0 Gegenfälle, 0× ja→nein.
- **Q685** Titel-Vorprüfung künftig mit 20b? Optionen „Ja, nur Titel auf 20b (Empfohlen)“ / „Noch eine größere Probe“ / „Nein, alles bleibt 120b“. **Antwort (Wortlaut): „Ja die Titel auf 20b, aber lieber zu viele reinnehmen, als wichtige auszusortieren. Das ist nur eine vorläufige Lösung. Später müssen wir uns etwas überlegen um das Problem zu lösen“** → Umsetzung als Doppelprüfung (20b, „nein“ nur mit 120b-Bestätigung), Zweig `titel-20b`; Dauerlösung offen (STATUS).
- Nutzer (Wortlaut, ~18:00): „Lass und das machen: Pendeln (12a) … Kleinere Fragen: Google-Feinheiten (P81), Bertelsmann (P86 …), Live-Proben (P82), 5 Firmen prüfen (Q638), Phenom-Portalprobe, Dependabot-Update #42 und der Halt B der Linksammlung (Nr. 15). Warum läuft das noch nicht? Firmen-Abdeckung …“ Antwort Claude: Nr. 15 Tasks 5–9 seit 07.12. auf main (#59/#61/#62/#72, 040 eingespielt); private Karriere-Suche, Linksammlung, Pendelzeiten im privaten Repo fertig, aber nie gelaufen (jeder Start braucht Klick-OK).
- **Q687** Pendelzeiten erster Handlauf jetzt? **Antwort: „Ja, jetzt starten (Empfohlen)“.**
- **Q688** Erster privater Karriere-Suche-Lauf (40 Firmen, Abo-Kontingent) wann? Optionen „Direkt nach Einrichtung (Empfohlen)“ / „Sofort“ / „Noch nicht“. **Antwort: „Direkt nach Einrichtung (Empfohlen)“.**
- **Q689** Linksammlung (Teil B, Halt B) erster Handlauf? Optionen „Ja, jetzt starten (Empfohlen)“ / „Nach Karriere-Suche“ / „Später“. **Antwort: „Nach Karriere-Suche“.**
- **Q690** Phenom-Portalprobe (EnBW, Thales, PwC) jetzt? **Antwort: „Ja, jetzt starten (Empfohlen)“.**
- Nutzer (Wortlaut): „Was brauchst du von mir, damit du alle Websites der Firmen suchen kannst?“ → Antwort Claude: technisch nichts; Zeitplan-Erlaubnis (Halt C) und Abo-Kontingent sind der Engpass.
- Nutzer `/goal` (Wortlaut): „egal wie, Finde einen Weg, wie wir P89 lösen können. Sei kreativ. Durchsuche das Internet nach Optionen für ähnliche Probleme. Zweite VM? Zweites GitHub? Beseitige das Bottleneck“ → Entwurf `docs/plans/2026-12-08-groq-stau-p89-entwurf.md`.
- Nutzer `/goal` (Wortlaut): „finde eine Lösung, um alle Karriereseiten zuverlässig zu finden und alle Stellen auszulesen. Dieses Bottleneck muss beseitigt werden. Sei kreativ.“ → Entwurf `docs/plans/2026-12-08-abdeckung-entwurf.md`.
- **Q696** F4 paralleler Abruf (je Domain weiter 1 Anfrage/s) bauen? **Antwort: „Ja, F4 bauen (Empfohlen)“.**
- **Q697** F2 Common-Crawl-Mandantenverzeichnis bauen (erst Probe 1 ATS)? **Antwort: „Ja, F2 bauen (Empfohlen)“.**
- **Q698** F1 BA-Jobbörse als Wegweiser: Probe 5 Firmen vorbereiten (Bedingungen/Feldnamen zuerst, Start per Klickfrage)? **Antwort: „Ja, Probe vorbereiten (Empfohlen)“.**
- **Q699** F3 Adapter, beginnend mit Workday (11a robots/Bedingungen zuerst)? **Antwort: „Ja, mit Workday (Empfohlen)“.**
- **Q693** Schritt 0 Token-Messung bauen? **Antwort: „Ja, bauen (Empfohlen)“.**
- **Q694** Qwen-Probe vorbereiten (Workflow-Eingabe `modell`, Probe 20 Stellen, nur Qwen-Kontingent)? **Antwort: „Ja, Probe vorbereiten (Empfohlen)“.**
- **Q695** Cloudflare Workers AI (gpt-oss-120b, 10.000 Neurons/Tag gratis) als zweiter Anbieter, Nutzer legt Konto an, CLAUDE.md 3.2 erweitern? Optionen „Ja, Konto anlegen (Empfohlen)“ / „Erst Messung + Qwen“ / „Nein“. **Antwort: „Ja, Konto anlegen (Empfohlen)“.**
- **Q691** Zeitplan private Karriere-Suche nach sauberem erstem Lauf? Optionen „2 Läufe je Nacht (Empfohlen)“ / „1 Lauf je Nacht“ / „4 Läufe je Nacht“ / „Erst nach Prüfung fragen“. **Antwort: „4 Läufe je Nacht“.** (Bedingung: erster privater Lauf offline geprüft und sauber; Verbrauch nach erster Woche messen und melden.)
- **Q692** Dependabot-PR #42 (6 Actions-Updates, Checks grün) übernehmen? **Antwort: „Ja, übernehmen (Empfohlen)“.**
- **Q686** Titel-20b (d7e739a) hochladen, PR, nach grünen Checks mergen? Optionen „Hochladen + mergen (Empfohlen)“ / „Nur PR, Merge später“ / „Noch nicht“. **Antwort: „Hochladen + mergen (Empfohlen)“.**
- **Q684** Weg der Stichprobe zu den 31 Mandanten-Firmen (Q664)? Optionen „Lokal aus Sicherung (Empfohlen)“ (Sicherung 09.12., offline Name ↔ Portal-Kennung/Domain, nur Auffällige an Nutzer) / „Du schaust in Admin“ / „Privater Handlauf“. **Antwort: „Lokal aus Sicherung (Empfohlen)“.**

## Q-Codex-Aktivierung – 2026-12-08 00:08 Europe/Berlin

- Veröffentlichungsvorlage nach Abschluss lokaler Prüfung: „Darf ich die geprüften privaten Betriebsdateien aus Commit 17b6ac3 hochladen und in das private main übernehmen? Enthalten sind Google-/Pendel-Handläufe, Backup-Ausschlüsse und Tests. Die neuen Zeitpläne bleiben aus; dieser Schritt startet keine echte Mail- oder Pendelverarbeitung.“ Optionen „Hochladen und übernehmen“ / „Nur als Änderungsvorschlag hochladen“ / „Noch nicht“. Antwort ausstehend; keine neue Live-Freigabe daraus ableiten.
- Folgefrage: „Ist das neue Projekt „Jobradar Gmail Kalender“ in der Google Cloud Console angelegt und oben ausgewählt? Das ist der erste Schritt der vorbereiteten Einrichtung.“ Optionen „Projekt ist angelegt“ / „Ich bin noch dabei“ / „Google zeigt ein Hindernis“. Nutzerantwort im Wortlaut: **„noch nicht“**. Einrichtung weiterhin offen, keine Wiederholung derselben Frage erforderlich.
- Nutzerauftrag (Wortlaut): „Führe folgende Arbeiten durch: Google-Anbindung sarten, Pendelzeiten aktivieren, Bewerbungfunktionen praktisch abnehmen“.
- Rückfrage: „Ist das separate Google-Projekt für Gmail/Kalender schon eingerichtet und sind die vorgesehenen Schlüssel in Vercel und im privaten GitHub-Repo hinterlegt? Bitte keine Schlüssel oder Adressen schicken.“ Optionen: „Noch nicht eingerichtet“ / „Teilweise eingerichtet – Details folgen“ / „Alles eingerichtet“. Antwort: **„Noch nicht eingerichtet“**.
- Rückfrage: „Sind bei Claude die Modellverbesserung ausgeschaltet und bei Vercel die Funktionsregion Frankfurt eingestellt? Das sind dokumentierte Voraussetzungen für die Verarbeitung echter Bewerbungsmails.“ Optionen: „Noch nicht geprüft“ / „Beides bestätigt“ / „Nur teilweise bestätigt“. Antwort: **„Beides bestätigt“**.
- Fortsetzung: notwendige Vorbereitung und künstliche Prüfungen, dann konkrete Einrichtung/Veröffentlichung am bestehenden Halt. Echte Google-Konten, Tokens und Live-DB bleiben gemäß Plan für Codex gesperrt; keine pauschale Datenschutz-/Live-Freigabe behauptet.

## Q-Codex-Offene-Arbeitspakete – 2026-12-07 23:52 Europe/Berlin

- Nutzerfrage im Wortlaut: „Was für Arbeitspakete sind noch offen?“
- Statusauskunft nach lokalem Abgleich von HANDOFF, STATUS, Warteschlange, aktuellen Fragen und Git-Arbeitsbaum: Registrierung/Linksammlung veröffentlicht, aber Migrationen 035/039/040, Hook und echte Proben offen; Karriereseiten-Korrekturen und Teil-C-Fixes lokal fertig (Q642/Q645), Quellenabgleich und Weg für private Firmen noch zu entscheiden (Q643/Q644). Weitere Gruppen: Abrufmodell/Phenom, Google-Inbetriebnahme, Pendelzeit-Inbetriebnahme, echte CV-/Bewerben-/Portal-Abnahmen, Betriebsschutz und Kleinbefunde. Telegram-Steuerung, Firmenauswahl und Komfortfunktionen bleiben spätere Planung; Wortfilter-Lernliste geparkt.
- Empfehlung: zuerst veröffentlichte Registrierung/Linksammlung in Betrieb nehmen, danach Karriereseiten-Abdeckung und Nachtlauf verbessern. Keine neue Entscheidungsfrage, Antwortoptionen entfallen; keine Umsetzung oder Live-Freigabe aus der Statusfrage.
- Grenze der Auskunft: dokumentierter Stand, keine erneute Code-Gesamtprüfung, keine Live-Systeme oder echten Daten gelesen. Ältere Warteschlangenzeilen sind teilweise überholt; neuester HANDOFF-/STATUS-Eintrag hat Vorrang.

## Q661–Q664 – 2026-12-08 nach /clear Berlin (Claude, Plan-Fragen F3–F6 Mandantenliste)

Vorgeschichte: Halt nach Schritt 1 (Q647); Messlauf 48037373055 grün (privat 25 Treffer, davon 8 über Impressum; 54 Sichtprüfung; öffentlich 0 Treffer; Kalibrierung 3 Namensvetter → Gegenprobe 1 fälschlich Treffer, 1 verworfen, 1 Sichtprüfung).
- **Q661 (F3)**: „Was soll mit den 54 privaten Firmen in ‚Sichtprüfung‘ passieren …?“ Optionen „Nur zählen (Empfohlen)“ / „Als ‚Mandant prüfen‘ vormerken“. Antwort: „Nur zählen (Empfohlen)“.
- **Q662 (F4)**: „Wie oft soll der Abgleich laufen?“ Optionen „Nur von Hand (Empfohlen)“ / „Monatlich geplant“. Antwort: „Nur von Hand (Empfohlen)“.
- **Q663 (F5)**: „Wie sollen Treffer bei öffentlichen Firmen übernommen werden? (Diesmal gab es 0 …)“ Optionen „PR, du prüfst (Empfohlen)“ / „Automatisch übernehmen“. Antwort: **„Automatisch übernehmen“** (weicht von Empfehlung ab).
- **Q664 (F6)**: „Sollen die 25 privaten Treffer direkt in die Datenbank geschrieben werden? Die Kalibrierung hat 1 von 3 Namensvettern durchgelassen …“ Optionen „Direkt + Stichprobe (Empfohlen)“ / „Nur die 17 mit Website“ / „Erst Admin-Sichtung“. Antwort: „Direkt + Stichprobe (Empfohlen)“.
- Schritte 2–4 damit noch nicht freigegeben (Q647 gab nur Schritt 1 frei) → eigene Klickfrage.
- **Q665**: „Mandantenliste: Darf ich die Plan-Schritte 2–4 bauen? …“ Optionen „Schritte 2–4 freigeben (Empfohlen)“ / „Nur Schritt 2+4 (privat)“ / „Noch nicht“. Antwort: „Schritte 2–4 freigeben (Empfohlen)“ → Helfer sonnet in `.pruefung/wt-mandanten-schreiben` (Zweig `mandantenliste-schreiben`).
- **Q666** (Vorsorge nach „Hook ist an“): „Hook-Live-Probe: … tests/test_rls.py … Registrierung mit nicht erlaubter @example.com-Adresse …“ Optionen „Ja, prüfen (Empfohlen)“ / „Noch nicht“. Antwort: „Ja, prüfen (Empfohlen)“ → lokal nicht möglich: Checkout hat absichtlich keine Supabase-Zugangsdaten (Tests übersprungen); öffentliches Repo hat kein Anon-Secret.
- **Q667**: „Teil C: … ersten echten öffentlichen Handlauf von karriere-suche.yml … starten?“ Optionen „Ja, jetzt starten (Empfohlen)“ / „Später (Kontingent schonen)“ / „Noch nicht“. Antwort: „Ja, jetzt starten (Empfohlen)“ → Lauf 48046235294 rot: Secret `CLAUDE_CODE_OAUTH_TOKEN` fehlt im öffentlichen Repo (nur privat hinterlegt); nichts geschrieben.
- **Q668**: „P83 ‚Meine Suchen‘ … hochladen und nach grünen Checks in main übernehmen?“ Optionen „Hochladen + übernehmen (Empfohlen)“ / „Erst nach Vercel-Umstellung“ / „Noch nicht“. Antwort: „Hochladen + übernehmen (Empfohlen)“ → PR #69 gemergt (b0d4be0).
- **Q669**: „Vercel-Speicher: Wie lange sollen alte Produktionsversionen … aufbewahrt werden?“ Optionen „Kurz, z. B. 7 Tage (Empfohlen)“ / „30 Tage lassen“ / „Claude soll erst messen“. Antwort: **„30 Tage lassen“**.
- **Q670**: „Teil C: Hinterlegst du den Claude-Schlüssel … auch im öffentlichen Repo …?“ Optionen „Ja, mache ich (Empfohlen)“ / „Teil C nur über privates Repo“ / „Noch nicht“. Antwort (Freitext): „Erkläre vor und Nachteile davon“ → erklärt, erneut gefragt.
- **Q671**: „Hook-Probe: … kleinen Handlauf auf GitHub bauen?“ Optionen „Ja, Handlauf bauen (Empfohlen)“ / „Ich teste selbst“ / „Später“. Antwort: „Ja, Handlauf bauen (Empfohlen)“ → 2badf3c lokal.
- **Q674** (nach Erklärung Vor-/Nachteile): „Teil C: Hinterlegst du nach dieser Erklärung den Claude-Schlüssel … auch im öffentlichen Repo …?“ Optionen „Ja, mache ich (Empfohlen)“ / „Nur privates Repo (Umbau)“ / „Noch nicht“. Antwort: „Ja, mache ich (Empfohlen)“.
- **Q672**: „Hook-Probe: … hochladen und nach grünen Checks in main übernehmen?“ Optionen „Hochladen + übernehmen (Empfohlen)“ / „Noch nicht“. Antwort: „Hochladen + übernehmen (Empfohlen)“ → PR #70 gemergt (5bac134).
- **Q673**: „Hook-Probe: Darf ich den Handlauf nach dem Merge einmal auf GitHub starten? …“ Optionen „Ja, einmal starten (Empfohlen)“ / „Noch nicht“. Antwort: „Ja, einmal starten (Empfohlen)“ → Lauf 48052423534 bestanden (P1, P2).
- **Q675**: „Mandantenliste: … Schritte 2–4 … hochladen und nach grünen Checks in main übernehmen?“ Optionen „Hochladen + übernehmen (Empfohlen)“ / „Noch nicht“. Antwort: „Hochladen + übernehmen (Empfohlen)“ → PR #71 gemergt (0c37980).
- **Q676**: „Mandantenliste: Darf ich nach dem Merge den privaten Schreiblauf starten? …“ Optionen „Ja, privat starten (Empfohlen)“ / „Privat + öffentlich“ / „Noch nicht“. Antwort: „Ja, privat starten (Empfohlen)“ → Lauf 48054685677.
- **Q677**: „Teil C hat 11 Karriereseiten gefunden (PR #72) … übernehmen?“ Optionen „Übernehmen (Empfohlen)“ / „Ohne China/NTT/Tencent“ / „Noch nicht“. Antwort: „Übernehmen (Empfohlen)“ → gemergt a24b17a, Zweig gelöscht.
- **Q678**: „Mandantenliste privat: … Wikidata diesmal 57 Minuten … Wie weiter?“ Optionen „Einfach neu starten (Empfohlen)“ / „Erst Zeitgrenze einbauen“ / „Heute Abend neu starten“. Antwort: „Einfach neu starten (Empfohlen)“ → Lauf 48091266552.
- **Q679**: „SUCHVERSION 2: Sollen alle nicht aktiven Firmen (rund 1.390) … sofort neu eingerichtet werden …?“ Optionen „Nach dem Nachtlauf (Empfohlen)“ / „Jetzt erhöhen“ / „Nein, so lassen“. Antwort: **„Jetzt erhöhen“** (gegen Empfehlung) → PR #73; als Klick-OK für Upload+Merge dieser Änderung gewertet.
- **Q680** (Nutzer, Freitext nach Erklärung, dass SUCHVERSION nur öffentliche Firmen betrifft): „Private Firmen sollen schon jetzt die verbesserte Erkennung kriegen“ → Schalter `nur_privat` gebaut (5cc8c00).
- **Q681**: „Private Firmen sofort: … Ankreuzfeld ‚nur privat‘ … hochladen und nach grünen Checks in main übernehmen?“ Optionen „Hochladen + übernehmen (Empfohlen)“ / „Noch nicht“. Antwort: „Hochladen + übernehmen (Empfohlen)“ → PR #74.
- **Q682**: „Private Firmen sofort: Darf ich danach die Einrichtung einmal mit ‚nur privat‘ auf GitHub starten? …“ Optionen „Ja, starten (Empfohlen)“ / „Nur hochladen, Lauf später“. Antwort: „Ja, starten (Empfohlen)“.
- Nutzer ohne Klickfrage: „Token ist drin“, „Vercel ist umgestellt“, „Ich habe mich neu angemeldet mit Google“.
- Nutzer ohne Klickfrage: Screenshot Vercel-Mail 08.12. 11:30 „You're close to your Deployment Storage limit … 75 % … (10 GB). If you exceed the limit, older deployments will be automatically deleted.“

## Q656–Q660 – 2026-12-08 ~10:05–11:12 Berlin (Claude)

- **Q656** (Vorgeschichte: Claude-Prüfung Codex 17b6ac3, Vorsorge): „Backup-Lücke … Protokoll automatischer Änderungen verweist auf ausgelassene Mails … Wie lösen?“ Optionen „Protokoll auch auslassen (Empfohlen)“ / „Anleitung um Zusatzschritte erweitern“. Antwort (Klick): „Protokoll auch auslassen (Empfohlen)“ → privat 7f74675.
- **Q657**: „Codex' private Betriebsdateien … nach meiner Backup-Korrektur ins private Repo hochladen und übernehmen?“ Optionen „Ja, nach Korrektur (Empfohlen)“ / „Noch nicht“. Antwort: „Ja, nach Korrektur (Empfohlen)“ → privat main 7f74675.
- **Q658** (P83 (2)): „Soll dein gespeichertes Deutsch-Niveau als aktiver Filter zählen?“ Optionen „Nein, zählt nicht (Empfohlen)“ / „Ja, wie bisher“. Antwort: „Nein, zählt nicht (Empfohlen)“ → lokal `meine-suchen-p83` (zählt nur bei Abweichung von der Speicherung).
- **Q659** (P86): „Bertelsmann-Portal … Wie prüfen wir das?“ Optionen „Du schaust nach (Empfohlen)“ / „Diagnose auf GitHub bauen“. Antwort: „Du schaust nach (Empfohlen)“ → Klickschritte noch zu geben.
- **Q660**: „Mandantenliste … Hochladen, als PR übernehmen und den Messlauf neu starten?“ Optionen „Ja, alles drei (Empfohlen)“ / „Nur PR, Lauf später“ / „Noch nicht“. Antwort: „Ja, alles drei (Empfohlen)“ → PR #68 gemergt, Lauf 48037373055 grün.
- Nutzer ohne Klickfrage (Wortlaut): „Warum sprichst du schon wieder von 40% bei 236 Firmen? Es sind doch über 1500!!!“ → Memory `firmenzahl-gesamt`. „Das mit der Hook muss ich noch erledigen“, später „Hook ist an“.

## Q655 – 2026-12-08 ~09:22 Berlin (Claude, nach /clear, Messlauf läuft; Antwort vor 09:43)

- Vorgeschichte: Nutzer fragte „Was kannst du parallel machen?“. **Q655** (Mehrfachauswahl, nur lokal, kein Upload): „Welche Aufgaben soll ich starten?“ Optionen „Codex-Tests nachlaufen (Empfohlen)“ / „Google-Restbefunde P81 (Empfohlen)“ / „Meine Suchen P83 (1)“ / „Entwurf Sortierung P73 (3)“. Antwort (Klick 08.12.): alle vier.

## Q642–Q654 – 2026-12-07 ~23:50 Berlin (Claude, Runde nach Merge #58/#59, Karriereseiten-Recherche, alternative Wege, Teil-C-Befunde)

- Nutzer (Wortlaut, ~23:00): „Was kannst du sonst noch parallel machen?“ → Antwort im Chat ~23:50: Teil-C-Kleinbefunde M1/M2 (gestartet, Helfer sonnet), danach P84-Rest, P81 Google-Kleinpunkte, P83 „Meine Suchen“-Kleinigkeit, Google-Task-0-Bericht prüfen, Verifikationsrunde der Recherche (braucht frisches Suchbudget, also die nächste Nutzernachricht); nur mit Klick-OK: Dependabot #42 (Q563), Wiederherstellungsprobe P85.
- Nutzer (Wortlaut, ~23:00): „Starte so viele Helfer wie nötig“.
- Nutzer (Wortlaut, ~23:00): „Ich dachte wir haben über 1500 Firmen insgesamt“ → Antwort ~23:50: stimmt, die Datenbank hat 1.685 Firmen (590 aus den Ranglisten in der öffentlichen `data/companies.csv`, 1.085 vom Admin, 10 von Nutzern); die öffentliche Datei enthält nur die 590.
- Nutzer (Wortlaut, ~23:30): „Suche nach alternativen Ansätzen für die Suche nach Karriereseiten“ → Recherche mit 5 Helfern + Bericht `../reports/Alternative Wege zu Karriereseiten.md` (Notizen `../research_notes/Alternative Wege zu Karriereseiten/`); Websuche-Budget der Runde (200, von allen Helfern geteilt) erschöpft → viele Angaben UNVERIFIZIERT; Nachtrag mit Messung der offenen Mandantenliste.
- **Q642** (Karriereseiten-Recherche 07.12.; Vorsorge, kein Vorfall): „Korrekturen für 14 offene Firmen (16 Zeilen) hochladen und in main übernehmen?“ Hintergrund: 15 der 23 öffentlichen Trefferfirmen sind inzwischen aktiv und bleiben unberührt; Zweig `firmen-korrekturen-1207` 8fb01cb, Tests grün, Sperrprüfung 0; Wirkung: die 14 Firmen werden in der nächsten Nacht neu eingerichtet. Optionen „Hochladen + übernehmen (Empfohlen)“ / „Nur hochladen“ / „Noch nicht“. Antwort (Klick 08.12. 00:01): „Hochladen + übernehmen (Empfohlen)“ → PR #60.
- **Q643** (Bericht + Messung; Vorsorge): „Plan für den Abgleich mit der offenen Mandantenliste ausarbeiten?“ Hintergrund: 11 öffentliche + 154 private nicht aktive Firmen haben einen Namenstreffer mit bereits unterstütztem Portal; kostenlos, ohne Websuche-Kontingent; Kandidaten müssten auf Actions geprüft werden; Quellenangabe (CC BY 4.0) nötig. Optionen „Plan ausarbeiten (Empfohlen)“ / „Erst Bericht lesen“ / „Nein“. Antwort (Klick 08.12. 00:01): „Plan ausarbeiten (Empfohlen)“ → Helfer opus, Worktree `.pruefung/wt-mandanten`, Zweig `mandantenliste`.
- **Q644** (Nutzerwunsch „Karriereseiten für alle Firmen“; Kosten-Vorsorge nach CLAUDE.md 3.8): „Wie sollen die ~960 privaten offenen Firmen gesucht werden?“ Optionen „Teil C auf GitHub Actions (Empfohlen)“ (gebaut und freigegeben; nach Migrationen 035/040 und Handlauf, nachts mit Grenzen) / „Helfer hier in der Sitzung“ (~6 Mio. Token Abo-Kontingent, geteilt mit dem nächtlichen CV-Abgleich; braucht ein neues Übernahme-Modul mit Plan). Antwort (Klick 08.12. 00:01, freie Eingabe): „Beides gleichzeitig als zusätzliche Verifikationsstufe. Macht das Sinn aus deiner Sicht?“ → Einschätzung im Chat, Folgefrage Q646.
- **Q645** (Teil-C-Kleinbefunde M1–M3 aus der Übernahmeprüfung; Vorsorge vor dem Zeitplan K2, kein Vorfall): „Korrektur M1–M3 der Karriere-Suche (Zweig teil-c-kleinbefunde) hochladen und in main übernehmen?“ Hintergrund: M1 Treffer gelten im öffentlichen Lauf erst nach dem gemergten PR als gesucht; M2 `www.` zählt bei der Hostsperre als derselbe Host; M3 alte und neue gesperrte Hosts werden vereinigt. Helfer sonnet, Claude-Review ohne Befund, 1972 Tests grün, Sperrprüfung 0. Optionen „Hochladen + übernehmen (Empfohlen)“ / „Nur hochladen“ / „Noch nicht“. Antwort (Klick 08.12. 00:01): „Hochladen + übernehmen (Empfohlen)“ → PR #61.
- **Q646** (Folgefrage zur Nutzer-Rückfrage bei Q644; Vorsorge wegen Abo-Kontingent, kein Vorfall): „Wie soll die zusätzliche Verifikation aussehen?“ Hintergrund: Beide Wege nutzen dieselbe Art Beleg (Suchergebnisse, Claude-Modelle) und irren sich daher oft gleich; Helfer in der Sitzung dürfen keine Firmenseiten öffnen, Teil C auf Actions prüft die Seite selbst (`belegt()`). Optionen „Teil C + Stichprobe (Empfohlen)“ (50 zufällige Teil-C-Treffer blind nachprüfen, ~0,3 Mio. Token) / „Beides für alle 960“ (~6 Mio. Token + neues Übernahme-Modul mit Plan) / „Nur Teil C“ (nur die 5 Handprüfungen Q638). Antwort (Klick 08.12. ~00:20): „Teil C + Stichprobe (Empfohlen)“.
- Nutzer (Wortlaut, 08.12. ~00:10, während der Arbeit): „Hat Claude keine Funktionen, mit denen er entweder eine VM starten kann in der er die Klickstrecke durchläuft, oder meinen PC übernehmen kann, wie das bei Codex Computer Use Plugin der Fall ist?“ → Antwort im Chat: technisch ja (Computer Use nur Desktop-App, Claude in Chrome, Playwright lokal, GitHub Actions), für Google-Massensuche abgeraten: CAPTCHA/IP-Sperre am Nutzer-PC und Google-Konto (CLAUDE.md 3.8), Rechenzentrums-IPs werden geblockt, CAPTCHAs umgehen verboten (3.5); Websuche über Anthropic bzw. Teil C ist der legitime Weg, Mandantenliste ersetzt Massensuche.
- Plan Q643: `.pruefung/wt-mandanten/docs/plans/2026-12-08-mandantenliste.md` (Zweig `mandantenliste`, 2268990, Helfer opus; Claude-Review: Funktionen/Fixtures existieren, Schritt 1 nur Messung mit Halt). Plan-Fragen F3–F6 erst am Halt nach Schritt 1.
- **Q647** (Plan Q643 fertig; Vorsorge, kein Vorfall): „Plan Mandantenliste freigeben – zunächst nur Schritt 1 (Messung, schreibt nichts)?“ Optionen „Schritt 1 freigeben (Empfohlen)“ / „Erst Plan lesen“ / „Nein“. Antwort (Klick 08.12. ~00:20): „Schritt 1 freigeben (Empfohlen)“ → Helfer sonnet baut Schritt 1 in `.pruefung/wt-mandanten`.
- **Q648** (Plan-Frage F1): „Wie kommt die Mandantenliste in den Lauf?“ Optionen „Download im Workflow (Empfohlen)“ / „Gefilterter Auszug im Repo“ / „Festgehaltener Stand“. Antwort (Klick 08.12. ~00:20, freie Eingabe): „Download im Workflow, solange er wirklich nichts auf meinem privaten PC speichert sondern nur in GitHub oder so“ → Liste nur auf dem Runner; die lokale Messkopie `boards.csv` (07.12., Scratchpad) hat Claude gelöscht; lokal bleibt nur die eigene Trefferliste `.pruefung/karriereseiten-recherche/ats-listen-treffer.csv`.
- **Q649** (Plan-Frage F2): „Firmen ohne bekannte Website: Impressum der vom Board verlinkten Domain prüfen?“ Optionen „Impressum prüfen (Empfohlen)“ / „Nur Sichtprüfung“ / „Weglassen“. Antwort (Klick 08.12. ~00:20): „Impressum prüfen (Empfohlen)“.
- **Q650** (P84-Restbefunde der Karriere-Suche; Vorsorge, kein Vorfall): „Restkorrekturen der Karriere-Suche (Zweig teil-c-rest) hochladen und in main übernehmen?“ Hintergrund: M4 Sperrhosts gehen beim Löschen einer Diagnose nicht mehr verloren; M5 ein DB-Fehler bei einer Firma bricht die Nacht-Einrichtung nicht mehr ab; M8 „dashboard/keyboard“ gelten nicht mehr als Bewerbersystem; M9 Anzeigetext „Seite erreicht, aber kein Bewerbersystem erkannt“; N2 Impressum-Weiterleitung auf fremde Domain zählt nicht; M7/N3 Aufräumen + Tests. Helfer sonnet, Claude-Review + Textkorrektur 9e295e4. Optionen „Hochladen + übernehmen (Empfohlen)“ / „Nur hochladen“ / „Noch nicht“. Antwort (Klick 08.12. ~00:35): „Hochladen + übernehmen (Empfohlen)“ → PR #62.
- Nutzer (Wortlaut, 08.12. ~00:25): „Evaluate whether we should do that: Computer Use (desktop control, the counterpart to Codex Computer Use) Claude takes screenshots of your screen, clicks and types Only in the Claude desktop app, not in this VS Code window“ → Einschätzung im Chat: vorerst nicht (keine Aufgabe ohne bessere Alternative; Bildschirmfotos des ganzen Desktops inkl. möglicher Arbeits-/Bankdaten; Admin-Rechte in Supabase; Kosten; getrennte Sitzung).
- **Q651** (Nutzerbitte um Bewertung; Vorsorge, kein Vorfall): „Computer Use (Desktop-Steuerung in der Claude-Desktop-App) für Jobradar einsetzen?“ Optionen „Vorerst nicht (Empfohlen)“ / „Nur einzelne Aufgaben unter Aufsicht“ / „Ja, einrichten“. Antwort (Klick 08.12. ~00:35): „Vorerst nicht (Empfohlen)“.
- Nutzer (Wortlaut, 08.12. ~08:55): „Weiter“ → PR #62 gemergt (fb88d55); Helfer Mandantenliste Schritt 1 war am 5-Stunden-Limit abgebrochen, Code aber committet (d947396, Tests grün) → Claude-Review + Korrektur 870ece5 (Download über HEAD/boards.csv wie am 07.12. erprobt; jeder Fehler ohne Traceback, da Actions-Protokolle öffentlich).
- Nutzer (Wortlaut, 08.12. ~09:00): „Prüf den nächtlichen Lauf“ → Einrichtung 07.12. grün in 3 Min. (nur 9 Firmen fällig, PR #52 automatisch übernommen; Korrekturen #60 kamen danach → heute Nacht); Einrichtung 06.12. (Sonntag, privat) nach 300 Min. hart abgebrochen: Ursache aus Code: `_db_firmen(nur_neue=False)` startet die Wikidata-Ergänzung aller privaten Firmen ohne Zeitprüfung nach Minute 284 → Fix 9c4712b (Zweig `einrichtung-zeitbudget`); Täglicher Lauf 08.12. läuft noch (Prüfung nach Ende).
- **Q652** (Nachtlauf-Prüfung; Vorfall 06.12., Fortschritt gesichert): „Korrektur für den Abbruch der Sonntags-Einrichtung (Zweig einrichtung-zeitbudget) hochladen und in main übernehmen?“ Optionen „Hochladen + übernehmen (Empfohlen)“ / „Nur hochladen“ / „Noch nicht“. Antwort (Klick 08.12. ~09:20): „Hochladen + übernehmen (Empfohlen)“ → PR #63.
- **Q653** (Plan Mandantenliste Schritt 1, Q647): „Messung Mandantenliste (Zweig mandantenliste) hochladen und in main übernehmen?“ Optionen „Hochladen + übernehmen (Empfohlen)“ / „Nur hochladen“ / „Noch nicht“. Antwort (Klick 08.12. ~09:20): „Hochladen + übernehmen (Empfohlen)“ → PR #64.
- **Q654** (Plan Schritt 1, erster echter Lauf; Abrufe nur auf Actions): „Messlauf Mandantenliste nach der Übernahme einmal auf GitHub Actions starten?“ Optionen „Einmal starten (Empfohlen)“ / „Noch nicht“. Antwort (Klick 08.12. ~09:20): „Einmal starten (Empfohlen)“.
- Nicht gefragt (bereits entschieden): historische Betriebe DAW/Eibia = Q605 (ausgeschlossen; wirkt bei der nächsten Top-200-Aktualisierung).
- Nicht gefragt, von Claude festgelegt (technisch): (1) CodeQL-Funde in #59 vor dem Merge behoben (60258ea) und unter Q641 mit hochgeladen; (2) Korrekturen nur für offene Firmen, http→https-Zeilen weggelassen, Apple `de-de` statt belegtem `es-cl`; (3) Helfer für Teil-C M1/M2 gestartet (lokal, kein Push).

## Q638–Q641 – 2026-12-07 ~23:05 Berlin (Claude, Runde nach den Kontrollfragen Adressen und Linksammlung)

- Zeitkorrektur: Die Uhrzeiten der Claude-Einträge vom 07.12. ab „09:50“ (Q631–Q637, Agentenprotokoll) sind zu früh angegeben; maßgeblich sind die Commit-Zeiten (Google Q631/Q632 ~17:55–18:00, Löschknopf/PR #57 ~22:15, Doku-Lücken Adressen ~22:36).
- **Q638** (Kontrollfrage Linksammlung, `.pruefung/linksammlung-kontrollfrage.md`; Vorsorge, kein Vorfall): „Sollen Websuche-Treffer für private Firmen direkt übernommen werden?“ Hintergrund: Q634 („Zulassen mit Gegenprobe“) wurde auch damit begründet, dass Ergebnisse erst als CSV-Vorschlag geprüft werden; das gilt nur für öffentliche Firmen. Private Firmen stehen nur in der Datenbank, ihr Treffer wird ohne menschliche Sicht gespeichert (Re-Review N1). Optionen „Direkt, mit Stichprobe (Empfohlen)“ (Claude prüft nach dem Handlauf 5 Firmen von Hand; Handlauf höchstens 4 Aufrufe) / „Nur als Vorschlag“ (Code-Änderung, Teil C verzögert sich). Antwort (~23:02): **„Direkt, mit Stichprobe (Empfohlen)“**.
- **Q639** (Abschluss Paket „Liste erlaubter Adressen“, Q613–Q615): „Paket hochladen und in main übernehmen?“ Stand: Gesamt-Review, Fix-Welle, Re-Review, Kontrollfrage (Q637) samt Doku-Lücken (be2e3a6, dd33296); Python 1852, Web 746/746, Klicktest exit 0; Sperrprüfung 0; konfliktfrei mit main 84bf6e0; Code vor 039 vorgesehen (Plan Z. 36). Danach Nutzer: privates Repo zuerst (Q640), 039, Hook. Optionen „Hochladen + übernehmen (Empfohlen)“ / „Nur PR anlegen“ / „Noch nicht“. Antwort (~23:02): **„Hochladen + übernehmen (Empfohlen)“**.
- **Q640** (Halt B, privates Repo): „Privates Repo jetzt hochladen (git pull --rebase, dann push)?“ Umfang `.pruefung/privat-push-umfang.md`: 37 lokale Commits (Linksammlung-Workflows nur manuell bzw. Zeitplan auskommentiert, Backup ohne Adressliste und Schalter, README-Wiederherstellung, Protokolle), 19 neue auf GitHub (16 Backups, 3 Websuche-Probe); Konfliktprobe leer; kein Workflow startet durch den Push. Nötig vor 039 und vor dem Handlauf. Nicht dabei: Codex' uncommittete Pendelzeit-Dateien vom 04.12. Optionen „Hochladen (Empfohlen)“ / „Noch nicht“. Antwort (~23:02): **„Hochladen (Empfohlen)“**.
- **Q641** (Halt B Linksammlung, Teil A/B + C): „Linksammlung samt Karriereseiten-Suche hochladen und in main übernehmen?“ Stand: Übernahmeprüfung, Fixes I1–I4, Re-Review, Kontrollfrage (2 Doku-Lücken geschlossen, d699108); `SUCHVERSION` beim Merge 1 (Q604); Python 1966, Web 754/754; Sperrprüfung 0; Nachtlauf läuft ohne 035/040 weiter (`scraper/db.py`). Nach dem ersten Merge 5 Konflikte im zweiten Zweig lösen, Tests erneut. Danach Nutzer: 035, dann 040; erste Läufe von Hand je per Klickfrage. Optionen „Hochladen + übernehmen (Empfohlen)“ / „Nur PR anlegen“ / „Noch nicht“. Antwort (~23:02): **„Hochladen + übernehmen (Empfohlen)“**.
- Nicht gefragt, von Claude festgelegt (technisch): (1) `SUCHVERSION` beim Merge 1 statt 2: Der Handlauf braucht den Code auf main, und Q604 sagt „nur bei Bedarf“; Erhöhen nach dem Handlauf per Klickfrage mit Zahlen. (2) Löschknöpfe bleiben bis zur Hydration gesperrt (d6b3996/5d46870/f342fad): stellt den Stand vor Q625 wieder her und verhindert Löschen ohne Rückfrage.

## Q637 – 2026-12-07 ~10:35 Berlin (Claude, Kontrollfrage Adressen-Paket)

- **Q637** (Kontrollfrage „Ist alles geklärt?“ vor dem Hochladen von `erlaubte-adressen`, `…/sdd/2026-12-06-erlaubte-adressen/kontrollfrage.md`; stille Entscheidung, Vorsorge): „Soll „Entfernen“ eines Kontos in der Admin-Nutzertabelle auch dessen Freigabe in der Liste erlaubter Adressen löschen?“ Heute gebaut: ja (wie beim Selbstlöschen), aber nirgends beschrieben. Optionen „Ja, beides löschen (Empfohlen)“ (Hinweis + README um einen Halbsatz ergänzen; Datenschutzseite bleibt wahr) / „Nein, Freigabe behalten“ (Person könnte sich erneut registrieren; Code ändern). Antwort (~10:37): **„Ja, beides löschen (Empfohlen)“** → Halbsatz in Hinweis/README, kein Code.

## Q636 – 2026-12-07 ~10:15 Berlin (Claude)

- **Q636** „„Meine Suchen“ (Codex, Q591/Q595) hochladen und übernehmen?“ Anlass: Codex lokal fertig 08:53, Übernahmeprüfung ja (2 Minor: leere Box sichtbar; Deutsch-Voreinstellung zählt als aktiver Filter), eigener Zweig `meine-suchen-main` 7102675 nur mit dieser Änderung auf main (ohne unveröffentlichten Google-Code; npm 732/732, Sperrprüfung 0). Optionen „Hochladen + übernehmen (Empfohlen)“ / „Erst die 2 Kleinigkeiten beheben“ / „Noch nicht“. Antwort (~10:20): **„Hochladen + übernehmen (Empfohlen)“**.

## Q631–Q635 – 2026-12-07 ~08:55 Berlin (Claude)

- Anlass: Review Google B1–B4 (`.pruefung/google-befunde-review.md`, Vorsorge, Google nicht live), Q628-Folgefrage, Übernahmeprüfung Teil C (`.pruefung/linksammlung-c-uebernahmepruefung.md`, Halt C; Nutzer ~08:30: „Was ist mit der Suche der Karriereseiten? Wenn du damit schon starten kannst, dann mach das“).
- **Q631** „Fehlende Interview-Fragen bei Budget-Engpass stündlich nachholen?“ Optionen „Stündlich nachholen (Empfohlen)“ (Interviews der nächsten 26 h; ≤ 1 Haiku-Aufruf je Interview/Stunde übers Abo, meist einer) / „Belassen“ (nächster Versuch erst ≤ 2,5 h vorher, im ungünstigen Fall nie; Seitentext anpassen). Antwort: **„Stündlich nachholen (Empfohlen)“** (~09:00).
- **Q632** „Versuchslimit für Mails, die Claude nicht auswerten kann?“ Optionen „Limit 3 Versuche (Empfohlen)“ (danach nicht mehr automatisch an Claude, bleibt zum Zuordnen von Hand; Zählspalte jetzt in 038 ohne neue Migration) / „Kein Limit“ (stündlich weiter; kostet v. a. Actions-Minuten im privaten Repo, Schätzung bis ~720 min/Monat). Antwort: **„Limit 3 Versuche (Empfohlen)“** (~09:02).
- **Q633** „MHI-Korrektur (Q628, 565a108, 1 Zeile companies.csv, Sperrprüfung 0) hochladen?“ Optionen „Hochladen + nach grünen Checks übernehmen (Empfohlen)“ / „Nur PR, Merge später“ / „Noch nicht“. Antwort: **„Hochladen + übernehmen (Empfohlen)“** (~09:00).
- **Q634** (Teil C I4) „Website-Treffer der Karriereseiten-Suche auch ohne bekannte Website übernehmen?“ Hintergrund: Q604 „Websuche zuerst … für Firmen ohne Website/Karriereseite“; Codex verschärfte nach eigenem Review: Website nur, wenn auf bekannter Domain oder per Wikidata belegt → für Firmen ohne Website praktisch wirkungslos. Optionen „Zulassen mit Gegenprobe (Empfohlen)“ (Belegseite + Firmenname/Impressum der Seite müssen passen; Ergebnisse kommen ohnehin erst als CSV-Vorschlag zur Prüfung) / „Streng lassen“. Antwort: **„Zulassen mit Gegenprobe (Empfohlen)“** (~09:00).
- **Q635** „Wer behebt Teil-C-Befunde I1–I3?“ (I1 robots.txt-Ausfall bricht ganzen Lauf ab; I2 alte Sperrgründe sperren korrigierte Adressen, 67 Firmen; I3 Kandidatenauswahl zu breit, verbraucht Kontingent) Optionen „Claude (Empfohlen)“ (Helfer im Worktree `linksammlung-c`, danach Re-Review) / „Codex“ (nach „Meine Suchen“, über Warteschlange). Antwort: **„Claude (Empfohlen)“** (~09:00).

## Q-Codex-Naechstes-unbegonnenes-Paket – 2026-12-07 08:11 Europe/Berlin

- Startfreigabe des Nutzers im Wortlaut: „Passt“. Codex setzt genau das vorgeschlagene Paket Q591/Q595 lokal um, getrennt von Claudes Änderungen; Veröffentlichung bleibt eigener Halt.

- Nutzer im Wortlaut: „Nächstes Arbeitspaket, was noch keiner begonnen aht“.
- Antwort nach Abgleich: „Meine Suchen“ unauffälliger machen (Q591/Q595). Gespeicherte Suchen eingeklappt unter dem Filter anzeigen; „Suche speichern“ nur bei aktivem Filter/Stichwort. Bereits inhaltlich entschieden, Umsetzung noch unbegonnen: aktuelle Stellen-Seite zeigt den Block weiterhin offen oberhalb der Filter und das Speicherformular ohne Filterbedingung. Neue uncommittierte Änderungen an dieser Seite nur im alten Pendel-Worktree, dort ohne diesen Umbau; letzte einschlägige Commits vor Q591/Q595. Google-Korrekturen und Adressfreigabe bereits begonnen, Linksammlung C gebaut. Kein neuer Bau-/Veröffentlichungsauftrag aus dieser Statusauskunft abgeleitet.

## Q625–Q627 – 2026-12-07 ~07:30 Berlin (Claude, nach /clear)

- Nutzer (Wortlaut, ~07:35): „Aber es macht Sinn, wenn wir die Regeln für die Handoff-Status-Datei etwas überdenken. Oder generell für die Dateien, wo wir ein Hardcap eingefügt haben, was die Anzahl der Zeichen eingeht. Aktuell haben wir gesagt, wenn Handoff über 20.000 Zeichen ist, müssen wir das sofort beheben. Ich würde diese Grenze gerne ein bisschen lockerer machen, weil ich glaube, es hilft uns, Token zu sparen. Sag mir gerne, was du davon hältst. Wenn 25.000 Zeichen überschritten werden bei Handoff, dann muss es wieder auf unter 20.000 Zeichen fallen, und dasselbe gilt für Status. Wenn 90.000 überschritten werden, muss es wieder auf unter 80.000 Zeichen fallen. Das wäre mein Vorschlag. Aber gib mir gerne eine alternative Idee. Ich habe nämlich das Gefühl, dass es einfach sehr viele Token frisst, dass Claude jedes Mal, wenn wir auf 20.500 sind bei Handoff, dass er das dann wieder komprimiert und alles lesen muss und da eine Iteration machen muss.“
- **Q626** (Anlass: Nutzervorschlag oben; Beleg heute: Task-5-Helfer musste STATUS 81.515 → 79.550 kürzen und schob dabei einen offenen Punkt ins Archiv): „Grenzen für HANDOFF/STATUS?“ Optionen „25k→20k / 90k→80k (Empfohlen)“ (Test schlägt erst über 25.000/90.000 an; dann auf unter 20.000/80.000 kürzen) / „Wie bisher 20k/80k“. Antwort (~07:38): **„25k→20k / 90k→80k (Empfohlen)“** → Test, CLAUDE.md, AGENTS.md in 658591d; auf `erlaubte-adressen` per cherry-pick (4bed14a), dort Task-5-Archivierung zurückgenommen.
- **Q627**: „Wann kürzen, wenn die Grenze überschritten ist?“ Optionen „Beim Clear vorbereiten (Empfohlen)“ (in einem Zug mit der ohnehin fälligen Übergabe-Pflege; der Test blockiert nur das Hochladen) / „Sofort“. Antwort (Freitext, ~07:38): **„Beim Clear vorbereiten, aber z.b. nicht bei 21k Zeichen in Handoff sondern erst ab 25k“**.
- **Q628** (wöchentliche Firmen-Stichprobe KW 50, Vorsorge, kein Vorfall; STATUS P40): Mitsubishi Heavy Industries liest seit der automatischen Übernahme b3b9248 (06.12.) `mhicareers.com`; per Websuche nicht als MHI-Domain belegbar (offiziell `mhi.com/recruit`). Optionen „Auf offen setzen (Empfohlen)“ (Firma liefert keine Stellen, bis ein belegtes Portal gefunden ist; Nachtlauf sucht erneut) / „Belassen“. Antwort (~08:00): **„Auf offen setzen (Empfohlen)“** → Zweig `fix-mhi-portal` von origin/main (Worktree `.pruefung/wt-mhi`), Commit 565a108 nach Muster PR #16; Push/PR per eigener Klickfrage.
- **Q629** (gleiche Stichprobe): Schott Pharma liest `join.schott.com`, das Portal des ganzen SCHOTT-Konzerns → auch Nicht-Pharma-Stellen erscheinen unter „Schott Pharma“. Optionen „Belassen (Empfohlen)“ (Stellen sind echt und relevant, nur der Firmenname ist zu eng) / „Auf offen setzen“. Antwort (~08:00): **„Belassen (Empfohlen)“**.
- Nutzer (Wortlaut, ~08:05): „Wird der Graph regelmäßig aktualisiert? Hat er überhaupt einen spürbaren Nutzen? Sollten wir ihn regelmäßig aktualisieren?“ → Claude-Fakten (07.12., gemessen): nicht regelmäßig, nur von Hand nach Änderungen (zuletzt Codex 06.12. 20:35, also veraltet); Neuaufbau 96 s → 2.458 Knoten/6.985 Verbindungen; Beispielabfrage `affected kontoLoeschen` 7 s, Ergebnis nur „konto/page.tsx importiert es“ (gleich wie eine 1-Sekunden-Textsuche); enthält kein SQL (Migrationen) und existiert nur im Hauptordner, nicht in den Worktrees der Helfer; Claude nutzte ihn in dieser Sitzung nicht, Helfer fielen mangels Graph auf Textsuche zurück.
- **Q630** „Wie mit der Codekarte (Graphify) umgehen?“ Optionen „Nur bei Bedarf (Empfohlen)“ (Pflicht „vor größeren Änderungen abfragen / danach aktualisieren“ entfällt; wer ihn nutzt, aktualisiert direkt davor, 96 s) / „Regelmäßig aktualisieren“ (z. B. bei jedem „Clear vorbereiten“) / „Ganz abschaffen“ (Regel, Skill, Anleitung, Werkzeug entfernen). Erste Fassung vom Nutzer abgelehnt; Nutzer (Wortlaut): „Sollten wir den Graph regelmäßig aktualisieren? Spart das auf lange Sicht Zeit und kapazizäten und verbessert das die Qualität? Kritische Recherche“ → Recherche-Helfer `.pruefung/graphify-recherche.md` (RepoGraph/LocAgent: Gewinne in großen Python-Repos; Spar-Zahlen meist Hersteller; veraltete Karten schaden); Q630 ≤ 08:07 erneut gestellt. Antwort (≤ 08:07): **„Nur bei Bedarf (Empfohlen)“** → CLAUDE.md, AGENTS.md, docs/graphify.md angepasst.
- Nutzer (Wortlaut, ~07:40): „Mach parallel weiter mit dem nächsten Arbeitspaket“ → Google B1–B4 (Q621) im eigenen Worktree `.pruefung/wt-google-b` (Zweig `google-befunde`) parallel zu Adressen-Liste und Q625.

- **Q625** (Klicktest-Fund 06.12. 22:42, Vorsorge, kein gemeldeter Vorfall; STATUS P75): „Referrer-Policy auf `same-origin` ändern?“ Hintergrund: `Referrer-Policy: no-referrer` (`web/next.config.ts:13`) → Chrome sendet bei Formular-Absenden vor dem Laden von JavaScript `Origin: null` → Next bricht die Server-Action als möglichen Angriff ab (Fehlerseite 500, Eingabe weg). Traf Claudes Klicktest `entwurf-ui` (Konto löschen, 390 px) und Codex' Browserlauf 1 auf `linksammlung-c`. Optionen: „Auf same-origin ändern (Empfohlen)“ (fremde Seiten bekommen weiter keinen Referrer, nur die eigene Seite; danach `next.config.ts`, `web/scripts/offline/sicherheit.py`, Klickfall „Formular vor Hydration“) / „Belassen“ (nur Test auf geladenes JavaScript warten lassen; Fehler für Nutzer bleibt). Antwort (~07:32): **„Auf same-origin ändern (Empfohlen)“**.

## Q624 + Nutzerfragen – 2026-12-06 ~22:05 Berlin (Claude, Bereinigung Linksammlung nach /clear)

- Nutzer (Wortlaut): „Node.js ist drin“ → Claude: `node --version` v24.23.0, npm 11.21.3; P69 lösbar.
- Nutzer (Wortlaut): „Kann Codex schon loslegen?“ → Claude: noch nicht; B1 (Merge cde3a8c) und S1 (edc38ed) behoben, Tests grün, es fehlen Klicktest und der neue Prüfvermerk „bereinigt“, den die Warteschlange als Startbedingung nennt.
- Nutzer (Wortlaut, neue Anforderung): „Alle nicht erledigten Prüfungen mit node.js müssen nachgeholt werden“ → Liste in HANDOFF 0b: (A) Linksammlung Build+Klicktest, (B) `entwurf-ui`/Google Nr. 13 + P69: Web-Tests, tsc, Build+Klicktest. Ergebnisse im Agentenprotokoll.
- **Q624** (K3 aus Prüfvermerk ~21:55, Vorsorge, kein Vorfall): Der Monatslauf nimmt heute `neu: true` auch dann an, wenn das gemeldete Jahr nicht neuer ist als die zuletzt gespeicherte Ausgabe (z. B. gespeichert 2025, gemeldet 2025) → gelb „Neue Ausgabe – eintragen“ ohne „Jahr unklar“; Speichern ersetzt dann die Ausgabe desselben Jahres. Wie behandeln? Optionen: „Als ‚unsicher‘ werten (Empfohlen)“ (gelb mit „Jahr unklar“, wie Q516) / „Als ‚nicht neu‘ werten“ (keine Markierung) / „Ganzen Lauf ablehnen“ (rot, nichts geschrieben). Rückfrage des Nutzers (Wortlaut, als Antwort auf die erste Klickfrage): „geht es hier um neue Ranglisten?“ → Claude: nein, um neue Jahrgänge bereits vorhandener Ranglisten (neue Ranglisten kommen nur aus dem Katalog als Stöberlink); Frage mit Beispiel „Liste A 2025“ neu gestellt. Antwort (Klickfrage): „Als „unsicher“ werten (Empfohlen)“ → umgesetzt 6e80a11 auf `linksammlung` (Test zuerst rot), ENTSCHEIDUNGEN dort ergänzt.

## Q-Codex-Linksammlung-Teil-C-Start – 2026-12-06

- Wiederaufnahme, Nutzer im Wortlaut (06.12.2026): „Weiter“. Claude-Stand vor Umsetzung erneut abgeglichen; Grundlage 6e80a11, Umsetzung in eigenem Worktree `linksammlung-c`, Pause aufgehoben.

- Spätere Nutzeranweisung im Wortlaut (2026-12-06 21:48 Europe/Berlin): „Mach eine Pause“. Codex pausiert; keine weitere Umsetzung bis zur ausdrücklichen Wiederaufnahme. Bereits erteilte Teil-C-Freigabe bleibt dokumentiert, Startblocker aus Claudes neuem Prüfvermerk bleiben offen.

- Nutzer im Wortlaut: „Claude hat dir gerade eine Aufgabe zugewiesen“.
- Abgleich: Q622 weist Teil C der Linksammlung (Tasks 5–9) Codex zu, lokal auch vor erledigtem Halt B; Voraussetzung bleibt Claude-Prüfung Tasks 2–4 ohne blockierenden Befund. Q602/Q604 vor Umsetzung im Plan nachtragen. Q621 weist Google-Befunde B1–B4 Claude zu. Fortschrittsbuch zeigt Prüfung noch offen, Plan-Nachträge fehlen im geprüften Stand. Keine Produktänderung oder Live-Aktion.
- Startfrage gemäß AGENTS.md Abschnitt 0: „Soll ich loslegen? Ein ‚okay‘ genügt.“ Empfehlung: lokale Umsetzung nach erfüllten Vorbedingungen freigeben. Optionen: „Okay, nach erfüllten Vorbedingungen“ / „Noch warten“. Antwort offen; Schweigen ist keine Freigabe. Arbeitsort `.pruefung/wt-linksammlung`, Plan `docs/superpowers/plans/2026-12-04-linksammlung-pruefung.md`, Halt C vor erstem echten Prüflauf; kein Push/Merge/Migration live.
- Antwort des Nutzers im Wortlaut (06.12.2026, 21:45 Europe/Berlin): „okay“. Lokale Umsetzung Teil C bis Halt C freigegeben, sobald der unabhängige Claude-Prüfvermerk vorliegt. Inzwischen verbindlicher Plan-Nachtrag ae87520: eigener Zweig `linksammlung-c`, Worktree `.pruefung/wt-linksammlung-c`, origin/main lokal übernehmen; Reihenfolge 6→8→5→7→9; Migration 040. Frühere Arbeitsortangabe oben damit überholt. Kein erneutes Start-OK nötig.

## Q-Codex-Noch-unbegonnene-Pakete – 2026-12-06

- Nutzerfrage im Wortlaut: „Was für Pakete gibt es noch, die Claude noch nicht begonnen hat?“
- Antwort nach lokalem Abgleich von HANDOFF, Warteschlange, tatsächlichem Code und den Fortschrittsbüchern: Nr. 15 Teil C (Tasks 5–9: Suchregeln/Anbieter-Diagnose/Admin-Übersicht/Claude-Websuche und Abläufe) noch nicht gebaut, hinter Halt B. Kleines freigegebenes UI-Paket „Meine Suchen“ (Q591/Q595) noch ungebaut. Telegram-Steuerung P20/Q311 zur Planung vorgemerkt, noch kein Bauplan. Weitere Komfortfunktionen nur Backlog; lernende Wortfilterliste ausdrücklich geparkt. Claude hat die Adressfreigabe bereits in der Planung begonnen (Design Q616 freigegeben, Plan-Gerüst in wt-adressen), daher kein unbegonnenes Paket. Google/Pendeln und die anderen großen Warteschlangenpakete bereits gebaut/begonnen, vielfach noch Abnahmen. Keine neue Bau-/Freigabeentscheidung aus der Statusfrage.

## Q-Codex-Google-Wiederaufnahme – 2026-12-06

- Nutzer im Wortlaut: „Arbeite weiter wo du aufgehört hast“, danach „Weiter“. Hebt die ausdrücklich gewünschte Google-Pause auf; freigegebene lokale Umsetzung Nr. 13 bis zum Task-11-Halt fortsetzen. Keine erneute Startfrage und kein anderes Paket begonnen. Keine Veröffentlichung, echte Migration, Schlüssel-/Google-Einrichtung oder echte Verarbeitung daraus abgeleitet. Technische Umsetzung/Prüfungen im Agentenprotokoll; Q552/Q553 weiter maßgeblich.

## Q604–Q605 – 2026-12-06 ~17:30 Berlin (Claude, Websuche als Mensch-Schritt)

- Nutzer (Wortlaut): „Kann man nicht Karrieresche einfach so durchführen: Claude macht einfach eine Google-Suche, sucht zum Beispiel Apple Karriere München und sucht dann den ersten Link, der nicht gesponsert ist, oder sucht die ersten 5 Links ab, die dann bei Google angezeigt werden. Und meine Idee ist, dass man sowas als zusätzliche Suche für Karriereseiten hinzufügt, weil ich glaube, damit findet man am meisten. Das geht in dieselbe Richtung wie die Regel, dass wir immer zuerst den Schritt machen würden, den ein Mensch machen würde.“ Danach: „Kann man das nicht über die VM bei GitHub machen?“
- Claude: Stichprobe mit 5 öffentlichen Firmen über Claudes Websuche (Anthropic-Server, nicht Nutzer-IP), Suchbegriff „<Firma> Karriere Jobs Deutschland“: Apple → Platz 1 Indeed, offizielle Stellenseite Platz 2; Analog Devices → Plätze 1–6 Jobportale/Aggregatoren, offizielle Seite Platz 7; C.B. Boehringer Sohn (Holding) → nur Seiten des operativen Konzerns; Deutsche Ausrüstungswerke und Eibia (Bomlitz) → historische Betriebe der NS-Zeit, existieren nicht mehr (Wikidata ohne Auflösungsdatum). Lehre: „erster Link“/„erste 5“ reicht nicht, Jobportale filtern und Claude urteilen lassen, danach prüft die Einrichtung wie heute. Google direkt automatisiert abfragen verbieten Googles Bedingungen und CAPTCHAs (CLAUDE.md 3.5); auf der GitHub-VM läuft stattdessen Claudes Websuche mit dem Abo-Token (Probe bestanden, Q520) = Plan Nr. 15 Task 8.
- **Q604** Soll die Websuche (Nr. 15 Task 8, auf GitHub) zur ersten Stufe für alle Firmen ohne Website/Karriereseite werden, und die Regel-Stufe (Task 5, Marken-Adressen) erst danach und nur bei Bedarf gebaut werden? Optionen „Ja, Websuche zuerst (Empfohlen)“ / „Nein, Reihenfolge wie Q514“. Antwort (Klickfrage, ~17:40): „Ja, Websuche zuerst (Empfohlen)“ → Plan-Nachtrag Nr. 15 beim Start: Task 8 vor Task 5, Suchbegriff „<Firma> Karriere Jobs Deutschland“, ca. 10 Ergebnisse, Jobportale raus, Claude urteilt (auch „existiert nicht mehr“), Einrichtung prüft; Kontingent beim ersten Bündel messen.
- **Q605** Die zwei historischen Betriebe (Deutsche Ausrüstungswerke, Eibia) über `data/arbeitgeber_ausschluss.csv` aus „Top 200 Arbeitgeber“ ausschließen? Optionen „Ja, beide ausschließen (Empfohlen)“ / „Nein“. Antwort (Klickfrage, ~17:40): „Ja, beide ausschließen (Empfohlen)“ → zwei `name`-Zeilen in `data/arbeitgeber_ausschluss.csv`, `tests/test_quellen.py` grün, trifft genau die zwei Firmen.

## Q602–Q603 – 2026-12-06 ~16:50 Berlin (Claude, Analyse offene Firmen)

- Nutzer (während der Analyse, Wortlaut): „Sei kreativ bei der Suche nach Karriereseiten für alle Firmen. Mir ist sehr wichtig, dass alles ausgelesen wird, damit ich eine Umfassende Sammlung aller relevanter Firmen habe“ und „Wie viele Firmen werden wir stand jetzt gesamt haben in unserer Website? Fehlt noch etwas? Durchsuche frühere Unterhaltungen dazu“. → Claude: Ergebnis HANDOFF 6.0; der Wunsch entspricht dem freigegebenen Weg Q512–Q514 (Nr. 15 Teil C), frühere Nutzerziele: 07.11. „eher so 1000 Firmen“, 10.11. „grob 1.500 bis 2.000 verschiedene Firmen ist okay“.
- **Q602** Soll die Diagnose (Nr. 15 Task 6) zusätzlich den Anbieter des Bewerberportals am Quelltext der schon geladenen Karriereseite erkennen (z. B. Phenom, Radancy, Workday, Avature, Eightfold, SuccessFactors) und eingebettete Stellen-Widgets bereits unterstützter Anbieter (Greenhouse, Personio, Ashby, Recruitee) direkt einrichten? Optionen „Ja, als Nachtrag (Empfohlen)“ / „Nein, Plan wie freigegeben“. Antwort (Klickfrage, ~17:00): „Ja, als Nachtrag (Empfohlen)“ → Nachtrag in Plan Nr. 15 Task 6 beim Start von Nr. 15; Eintrag ENTSCHEIDUNGEN folgt, sobald Codex’ uncommittete Änderungen an der Datei geklärt sind.
- **Q603** Was zuerst? Optionen „Nr. 15 fortsetzen (Empfohlen)“ / „Erst Folgearbeit laut Wegweiser“ / „Erst Abruf-Engpass messen und bauen“. Antwort (Klickfrage, ~17:00): „Erst Folgearbeit laut Wegweiser“ → zuerst die drei Folgeaufträge laut Wegweiser `../CLAUDE.md`, danach Nr. 15.

## Q-Codex-Google-Fortsetzung/Pause – 2026-12-06, 13:48 Europe/Berlin

- Nutzerauftrag im Wortlaut: „Arbeite weiter an dem Google Paket“. Nach rein lesender Planung im Planmodus: „Please implement the plan.“ → lokale Umsetzung Nr. 13 bis Halt nach Task 11 autorisiert. Bereits beantwortet: Q552 `cryptography` freigegeben, Q553 nur Hauptkalender; keine erneute Freigabefrage.
- Neue Nutzeranweisung im Wortlaut: „Leg eine Pause ein bei einem Punkt, ab dem du nächstes mal wieder gut starten kannst“. Umsetzung: aktive Helfer stoppen, laufende Dateiblöcke abschließen, begrenzte Checkpoint-Prüfung und genaue Übergabe; keine neue Feature-Arbeit. **Status pausiert auf Nutzerwunsch**, Fortsetzung erst nach neuem Auftrag. Keine Veröffentlichung oder Live-Verarbeitung freigegeben.

## Q588–Q594 – 2026-12-06 ~12:45 Berlin (Claude, Website-Suche, Phenom-Probe, Titel-Probe)

- **Nutzermeldung (Wortlaut):** „Ich war gerade auf der website und die Suche funktioniert irgendwie nicht“ (+ Screenshot: Stellen-Seite, 3225 Treffer, „Name für diese Suche“ = „learning“, „Meine Suchen: learning“, „Stichwort (im Titel)“ leer, Knopf „Suchen“ fokussiert).
- **Q588** Was genau passiert? Optionen: Keine Treffer / Fehlermeldung / Nichts passiert / Falsche Treffer. **Antwort: „Nichts passiert“.**
- **Q589** Welches Suchelement? Optionen: Suchbegriff-Feld / Filter / Meine Suchen / Pendeln. **Antwort: „Suchbegriff-Feld“.**
- Diagnose Claude (angenommen, nicht live belegt): Eingabe in „Name für diese Suche“ (oberstes Feld, nie vorbelegt, `web/app/stellen/page.tsx:167`) statt „Stichwort (im Titel)“; Website-Code seit PR #46 unverändert, `FilterClient` seit 04.12., Live-Klicktest Q577 danach grün.
- **Q590** Test: Stichwort-Feld mit „learning“ → Liste kleiner? Optionen: Ja, klappt / Nein, weiterhin nichts. **Antwort: „Ja, klappt“** → Diagnose bestätigt: Bedienungsfalle, kein Codefehler.
- **Q591** Wie unauffällig soll „Meine Suchen / Suche speichern“ werden? Optionen: Eingeklappt unter Filter (Empfohlen) / Nur noch auf Konto-Seite / Nur Links, Speichern klein. **Antwort: „Eingeklappt unter Filter (Empfohlen)“.** Vorher Nutzer (Wortlaut): „Wie kann ich gespeicherte Suchen entfernen? Das soll nicht so prominent angezeigt werden. Ich habe das Speichern der Suche verwechselt mit der Suche selbst“ → Löschen über Konto → Meine Suchen erklärt.
- **Q597** PR „entwurf-ui → main“ erstellen und nach grünen Prüfungen übernehmen? Optionen: Ja, PR + Merge (Empfohlen) / Nur PR, Merge später / Noch nicht. **Antwort: „Ja, PR + Merge (Empfohlen)“** → PR #49 gemergt (2d0d63c).
- Nutzer (Wortlaut): „Wie kommen wir voran? Wann ist Version 1 fertig? Wann sind alle Positionen der Firmenlisten eingelesen und wann die KI Auswertung?“ → im Chat mit Zahlen beantwortet (HANDOFF 6.1). Danach: Auftrag zur Repo-Hygiene (Wortlaut und Ergebnis außerhalb dieses Repos). Danach (Wortlaut): „Starte die Auswertung der 307 offenen Firmen nach dem nächsten Clear“ → HANDOFF 6.0.
- **Q595** „Suche speichern“ nur bei aktivem Filter/Stichwort? Optionen: Ja, nur mit Filter (Empfohlen) / Nein, immer anbieten. **Antwort: „Ja, nur mit Filter (Empfohlen)“.**
- Nutzer (Wortlaut): „Was für ein Arbeitspaket kannst du parallel starten?“ → **Q596** (Mehrfachauswahl) Firmen-Stichprobe KW 50 / Privat Teil D abhaken / Dependabot #42 neu aufbauen / Radancy-Probe starten. **Antwort: alle vier.** Hinweis: Proben auf `--ref entwurf-ui` liefen wegen `ref: main` im Workflow mit altem Code (Fehlgriff Claude, HANDOFF 5).
- **Q592** Zweig `entwurf-ui` hochladen (a139f22 Phenom-Korrektur + Doku, kein Merge)? **Antwort: „Ja, hochladen (Empfohlen)“** (mitgeschickt: gemischte Titelauswahl für Q594, im Chat genannt).
- **Q593** Phenom-Probe auf Zweig `entwurf-ui` erneut (`adapter:EnBW,Thales Group,PricewaterhouseCoopers (Deutschland)`)? **Antwort: „Ja, starten (Empfohlen)“**.
- **Q594** Titel-Vorprüfung auf 20b? Probe 47643864326: 200 Titel nur Vonovia, 86,5 % gleich, 12× 20b „nein“ wo 120b „unklar“ (alle Handwerk/Meister/Reinigung), 0× 20b „nein“ wo 120b „ja“. Empfehlung: erst zweite Probe gemischt (max. 10 Titel je Firma). **Antwort: „Erst zweite Probe (Empfohlen)“** → `titel_probe.auswahl(je_firma=10)`.

## Q586–Q587 – 2026-12-06 ~12:30 Berlin (Claude, Klickfragen nach Merge PR #48)

- **Q586** Phenom-Probe auf GitHub starten (`portal-probe.yml`, Modus `adapter:EnBW,Thales Group,PricewaterhouseCoopers (Deutschland)`, nur lesend, höchstens 20 Detailseiten je Firma, GitHub-IP)? Optionen: Ja, starten (Empfohlen) / Später. **Antwort: „Ja, starten (Recommended)“** → Lauf 47643861108.
- **Q587** Titel-Vergleichsprobe 120b gegen 20b starten (`titel-probe.yml`, verbraucht Groq-Gratis-Kontingent des Tages)? Optionen: Ja, starten (Empfohlen) / Später. **Antwort: „Ja, starten (Recommended)“** → Lauf 47643864326.

## Q584–Q585 – 2026-12-06 ~12:30 Berlin (Claude, Klickfragen)

Anlass: Nutzer „Finde eine Nachhaltige Lösung für unser Übergabe und Token Problem und arbeite sie ein“ und „Was können wir machen, um das Fragenkatalog zu verschlanken ohne Infos zu verlieren?“. STATUS nach wortgleicher Verschlankung 78.354 Zeichen (0 Zeilen verloren), Rest fast nur offene Prüfpunkte; Fragenkatalog 285.160 Zeichen, 44 Abschnitte 2026-11, 32 Abschnitte 2026-12, keine Anker-Links von außen.

- **Q584** Budget für `docs/STATUS.md` im Test: 80.000 Zeichen (STATUS wird seit Q583 nicht mehr vorab gelesen) oder bei 60.000 bleiben und weitere offene Prüfpunkte einzeln zum Archivieren vorlegen? Optionen: 80.000 (Empfohlen) / 60.000 + Einzelentscheidungen. **Antwort: „80.000 Zeichen (Recommended)“.**
- **Q585** Fragenkatalog: Monatsdateien wortgleich (Einstieg `docs/fragen-und-antworten.md` = Regeln + laufender Monat, ältere Monate nach `docs/fragen/2026-11.md`, Budget per Test) oder so lassen (seit Q583 nur noch gezielt durchsucht, kostet beim Start nichts)? Optionen: Monatsdateien + Budget (Empfohlen) / So lassen. **Antwort (eigener Text): „Erstmal so lassen, aber periodisch prüfen, ob die Anpassung später nötig sein wird“.** Umsetzung: Größe in der ersten Sitzung jedes Monats prüfen (Memory `startbudget-uebergabe`, STATUS P74), bei Bedarf Q585 erneut stellen.

## Q580–Q583 – 2026-12-06 ~12:10 Berlin (Claude, Klickfragen am Rundenende)

Anlass: Nutzer 06.12.: „Weiter. Was sind die nächsten Arbeitspakete? Ich habe alle relevanten Ranglisten manuell eingefügt, da wird erstmal nichts neues kommen“ und „Macht unser aktuelles Vorgehensmodell mit dem Kontextfenster, Handoff und Clear Befehlen wirklich sinn? Ich habe dir gerade einen Prompt geschrieben und du hast nur noch 39% Context window übrig“.

- **Q580** `entwurf-ui` hochladen, PR nach `main` öffnen und nach grünen Prüfungen mergen (KI-Titel-Vergleich, Phenom-Code ohne CSV, Probe-Modus, Doku)? Optionen: Ja, nach grüner Testsammlung (Empfohlen) / Noch nicht. **Antwort: „Ja, nach grünen Tests (Recommended)“.**
- **Q581** Ranglisten-PR #47 mergen (geprüft: nur 3 Doppelzeilen inaktiv, keine Stelle verloren, 1 neue inaktive Zeile)? Optionen: Ja, mergen (Empfohlen) / Nein, erst selbst ansehen. **Antwort: „Ja, mergen (Recommended)“.**
- **Q582** Private Sicherung jetzt von Hand starten, um die gespeicherten Hand-Listen zu prüfen? Optionen: Jetzt starten (Empfohlen) / Bis morgen früh warten. **Antwort: „Jetzt starten (Recommended)“.**
- **Q583** `docs/STATUS.md` (186.000 Zeichen) wie HANDOFF verschlanken: historische Blöcke wortgleich nach `docs/status-archiv.md`, in STATUS bleiben nur offene To-dos, P-Liste und Nächster Schritt? Optionen: Ja, verschlanken (Empfohlen) / Nein, so lassen. **Antwort: „Verschlanken und dafür sorgen, dass so ein Fehler wie jetzt nicht wieder vorkommt“ (eigener Text).**

## Q579 – 2026-12-06 ~13:00 Berlin (Claude, Klickfrage; Listenname nur privat, Teil D „Link 19“)

- **Q579** Hand-Liste Link 19 (91 Firmen, ohne Ränge) enthält laut Claudes Wissensstand 34 übernommene oder eingestellte Firmen (Liste nur privat). Weglassen? Optionen: Weglassen (Empfohlen) / Alle 91 speichern. **Antwort: „Weglassen“.**

## Q578 – 2026-12-06 ~12:35 Berlin (Claude, Klickfrage; Listenname nur privat, Teil D „Link 2“)

- **Q578** Eingefügte Hand-Liste (Link 2) ist inhaltlich identisch mit einer schon gespeicherten Rangliste. Trotzdem als eigene Liste speichern? Optionen: Nicht speichern (Empfohlen) / Trotzdem speichern. **Antwort: „Nicht speichern“.**

## Q577 – 2026-12-06 ~12:00 Berlin (Claude, Klickfrage)

- **Q577** Live-Klicktest 11b/11c/Phase 5: Claudes Auto-Modus-Prüfer hat den Start des Skripts blockiert (liest Generalschlüssel aus `web/.env.local`, legt Wegwerf-Konto an/löscht es). Wie weiter? Optionen: Du startest es selbst im Terminal (Empfohlen) / Einmal-Freigabe für Claude / Später. Endgültige Klickfrage-Optionen: Ja, Claude startet es (Empfohlen) / Ich starte es selbst / Später. **Antwort: „Ja, Claude startet es“.**

## Q571–Q576 – 2026-12-06 ~11:00 Berlin (Claude; Nutzerfrage „Was machen wir gegen den KI-Stau?“)

Befund: 06.12. 1.385 neu, 48 voll ausgewertet, 2.967 wartend; Titel-Vorprüfung 1.085 Titel.
- **Q571** Hebel 1: Bericht zeigt Wartende in München/Umland/Remote (lokal bauen)? Optionen: Ja, bauen (Empfohlen) / Nein. **Antwort: „Ja, bauen“.**
- **Q572** Hebel 2: bei Token-Limit nur Anforderungsprofil an Groq (Probe vorher)? Optionen: Ja, mit Probe vorher (Empfohlen) / Nein. **Freie Antwort: „Sicher, dass das kein Problem ist? Geht es hier um den CV Ablgeich?“** → Claude prüfte: nicht CV-Abgleich (der nutzt regelbasierte Anforderungen, keine Groq-Felder); Groq liefert Zusammenfassung + Filterfelder (u. a. geschaeftsmodell, kundenbranche, familienunternehmen), die oft außerhalb des Profils stehen; Kürzung `kuerze_fuer_ki` (ki.py:82) gibt es schon. **Hebel 2 von Claude zurückgezogen** (falsche Annahme „3–4×“).
- **Q573** Hebel 3: andere Regionen erst nach Abbau voll auswerten? Optionen: Erst nach Messung (Empfohlen) / Ja, sofort / Nein. **Antwort: „Ja, sofort“.** → Claude fand: als Reihenfolge längst eingebaut (Q442/Q445, `_MUENCHEN` ki.py:296 inkl. Umland); harter Filter ließe Restkontingent verfallen → Q575.
- Nutzerfrage (frei): „Macht es vielleicht Sinn, für die Titel Vorprüfung ein kleineres Groq Modell zu nehmen?“ → Groq-Limits je Modell (Doku-Beispielwerte gpt-oss-120b und -20b je 1K RPD/200K TPD), llama-3.1-8b abgeschaltet 16.08.2026.
- **Q574** Titel-Vorprüfung auf gpt-oss-20b (ändert Regel „nur gpt-oss-120b“ für diesen Schritt)? Optionen: Ja, erst Vergleich (Empfohlen) / Nein, 120b bleibt. **Antwort: „Ja, erst Vergleich“.**
- **Q575** Hebel 3 als Reihenfolge so lassen? Optionen: So lassen (Empfohlen) / Trotzdem harter Filter. **Antwort: „So lassen“** (ersetzt Q573).
- **Q576** Plan-Nachtrag + Phenom-Adapter (Task 2) bauen? Optionen: Ja, bauen (Empfohlen) / Erst Nachtrag zeigen. **Antwort: „Ja, bauen“.**

## Q568–Q570 – 2026-12-06 ~04:30 Berlin (Claude, Klickfragen; alle beantwortet)

- **Q568** Arbeitszweig hochladen, PR nach main, bei grünen Prüfungen mergen? Optionen: Ja, hochladen + mergen (Empfohlen) / Nur hochladen + PR / Noch nicht. **Antwort: „Ja, hochladen + mergen“.**
- **Q569** Nach Merge Workflow „Portal-Probe“ einmal starten (29 Gruppen, ≤3 Anfragen + robots.txt, GitHub)? Optionen: Ja, starten (Empfohlen) / Nein. **Antwort: „Ja, starten“.**
- **Q570** Nach Merge PR #37 schließen und Ranglisten-Lauf neu starten (vorher Dezember-Stand prüfen; Merge des neuen PR fragt extra)? Optionen: Ja, so machen (Empfohlen) / Nein. **Antwort: „Ja, so machen“.**

## Q565–Q567 – 2026-12-06 ~03:45 Berlin (Claude, Klickfragen; alle beantwortet)

Vorher Nutzer (Freitext, ~02:50): „Lösungsweg d) macht absolut Sinn, ich dachte du machst das sowieso schon. Ich möchte, dass du jeden Schritt in unserem Lösungsmodell nochmal validierst. Dir ist hier ein sehr einfacher Fix durch die Lappen gegangen und ich möchte, dass das nie wieder vorkommt. Ich will, dass du in Zukunft alles prüfst nach der simpelsten Lösung, also nach einer Lösung, die ein Mensch wählen würde. […] Schreibe einen Plan, wie das am besten gehen kann, nutze passende Skills dazu und suche nach Optimierungspotenzial anhand dieses Beispiels.“ Und: „Das sollte deine Aufgabe sein, nicht meine!!“ (zu Claudes „Was du daraus lernst“). → Plan `docs/plans/2026-12-06-abrufmodell-filter-zuerst.md`; (a)–(c) aus Q556–Q558 dort als bedingte Task 5.
- **Q565** Plan freigeben und die probe-unabhängigen Schritte starten (Task 0 Probe-Skript, Task 3, Task 4-Messung; lokal, Hochladen extra)? Optionen: Freigeben, starten (Empfohlen) / Erst ändern. **Antwort: „Freigeben, starten“.**
- **Q566** PR #37 nicht sauber (Daiichi Sankyo, Becton Dickinson: abweichende Website → neue inaktive Zeile, aktive verliert Quelle)? Optionen: Erst Zuordnung reparieren (Empfohlen) / Trotzdem mergen. **Antwort: „Erst Zuordnung reparieren“.**
- **Q567** DLR fällt regulär aus top200 → trotzdem weiter abrufen? Optionen: Weiter abrufen / Regel gilt, abschalten (keine Empfehlung). **Antwort: „Weiter abrufen“.**

## Q556–Q564 – 2026-12-06 ~02:45 Berlin (Claude, Klickfragen; alle beantwortet)

Anlass: Nutzer „Weiter“ und „Ich möchte, dass du mehrere Arbeitspakete gleichzeitig startest solange das nicht die Qualität beeinträchtigt“. Befunde: STATUS P72 „Vorab-Ergebnis“, PR-Prüfung (Helfer sonnet, von Claude nachgeprüft: CI-Stände, #42 nur `tests/test_workflows_4f.py:51` alte SHA, #43 TypeScript ^5→^7 und @types/node ^20→^26, keine Workflows mit `pull_request_target`/`workflow_run`).
- **Q556** P72 (a) Reihenfolge „am längsten nicht abgerufen zuerst“ statt Zufallsstart lokal bauen? Optionen: Ja, bauen (Empfohlen) / Nein. **Antwort: „Ja, bauen“.**
- **Q557** P72 (b) große Sitemap-Firmen 100 statt 300 Seiten je Nacht? Optionen: Ja, 100 Seiten (Empfohlen) / Nein, 300 bleiben. **Antwort: „Ja, 100 Seiten“.**
- **Q558** P72 (c) „Ausland“-Seiten 90 statt 30 Tage merken (abgelaufen/kaputt bleiben 30)? Optionen: Ja, 90 Tage (Empfohlen) / Nein. **Antwort: „Ja, 90 Tage“.**
- **Q559** P72 (d) Entwurf Länderfilter über öffentliche Portal-Suchschnittstellen vorbereiten (nur Plan, Probe nur GitHub Actions)? Optionen: Ja, Entwurf (Empfohlen) / Später. **Antwort: „Ja, Entwurf vorbereiten“.**
- **Q560** PR #44 (Python-Pakete, grün) mergen? Optionen: Ja (Empfohlen) / Nein. **Antwort: „Ja, mergen“.**
- **Q561** PR #37 (Ranglisten 05.12.)? Optionen: Erst Stichprobe, dann mergen (Empfohlen) / Direkt mergen / Offen lassen. **Antwort: „Erst Stichprobe, dann mergen“.**
- **Q562** PR #43 schließen + Dependabot anweisen, TypeScript- und @types/node-Major auszulassen? Optionen: Ja (Empfohlen) / Offen lassen. **Antwort: „Ja, so machen“.**
- **Q563** PR #42 auf eigenem Zweig vorbereiten (Test anpassen; Probeläufe und Merge je eigene Rückfrage)? Optionen: Ja (Empfohlen) / Offen lassen. **Antwort: „Ja, vorbereiten“.**
- **Q564** Live-Klicktests 11b/11c/Phase 5, nachdem die Sicherheitsprüfung den Helfer gestoppt hat? Optionen: Claude selbst, sichtbar (Empfohlen) / Später / Ich klicke selbst. **Antwort: „Claude selbst, sichtbar“.**

## Q554–Q555 – 2026-12-06 ~01:45 Berlin (Claude, nach /clear)

- **Q554** Während der Migrationen parallel den Wortfilter-Entwurf (Q551) beginnen? Optionen: „Ja, gleichzeitig (Recommended)“ / „Nein, erst die Migrationen“. **Antwort:** „Ja, gleichzeitig (Recommended)“ (dann wegen 033-Fehler unterbrochen).
- **Q555** Befund: Wortliste spart höchstens ~1 Groq-Anfrage/Nacht (Titel-Vorprüfung bündelt 50 Titel; 05.12.: 160 geprüft/42 nein ≈ 4 Anfragen; „nein“-Stellen werden nie voll ausgewertet), Stau sind 1708 wartende Vollauswertungen bei 74/Nacht. Optionen: „In den Backlog, Fokus P72 (Recommended)“ / „Trotzdem planen“ / „Ganz verwerfen“. **Antwort:** „In den Backlog, Fokus P72 (Recommended)“. Ersetzt Q551.

## Q550–Q553 – 2026-12-06 ~00:40 Berlin (Claude, Rundenende nach Korrekturen P71)

- **Q550** Geprüften Stand hochladen + PR nach main (Merge separat)? Optionen: „Ja, hochladen + PR (Recommended)“ / „Noch nicht“. **Antwort:** „Ja, hochladen + PR (Recommended)“.
- **Q551** Nutzeridee 06.12. („Gibt es vielleicht eine geschicktere Option … rein deterministisch über einen Wort-Filter … Zusteller immer rausfallen … kein KI Kontingent verschwenden“; Antwort Claude: Wortfilter `scraper/filter.py` läuft schon vor Groq) → Paket planen, das monatlich häufige Groq-„nein“-Berufswörter als Vorschlag für die feste Liste vorlegt? Optionen: „Ja, planen (Recommended)“ / „In den Backlog“ / „Nein, nicht nötig“. **Antwort:** „Ja, planen (Recommended)“.
- **Q552** (= Codex-Frage cryptography aus `Q-Codex-Google-Voraussetzungen`) Python-Bibliothek „cryptography“ ergänzen? Optionen: „Ja, ergänzen (Recommended)“ / „Nein, vorerst anhalten“. **Antwort:** „Ja, ergänzen (Recommended)“.
- **Q553** (= Codex-Frage Kalender) Alle eigenen Kalender (Zusatzrecht `calendar.calendarlist.readonly`) oder nur Hauptkalender? Optionen: „Alle eigenen Kalender (Recommended)“ / „Nur Hauptkalender“. **Antwort:** „Nur Hauptkalender“ → keine sechste Berechtigung; Plan/038/Tests Nr. 13 auf Hauptkalender ausrichten.

## Q545–Q549 – 2026-12-05 abends Berlin (Claude, Prüfung der Codex-Arbeit vom 05.12.)

Anlass: Nutzer „Prüfe alles, was Codex in deiner Abwesenheit gemacht hat und Validiere, dass alles passt“. Befunde im Agentenprotokoll (Prüfvermerk 05.12. abends) und STATUS P71.
- **Q545** Schon 032/033/036 in Supabase eingespielt (laut To-do 65 aus main, dort alte Fassungen)? Optionen: „Nein, noch keine davon“ / „Ja, mindestens eine davon“ / „Weiß ich nicht mehr“. **Antwort:** „Nein, noch keine davon“.
- **Q546** Erweiterung: Codex baute über Q542 hinaus zwei Knöpfe („Jetzt ausfüllen“, „Dateien anhängen“) mit je einem nativen Chrome-Bestätigungsfenster. Optionen: „Codex-Fassung behalten (Recommended)“ / „Ein Knopf, Bestätigungsfenster behalten“ / „Nur ein Knopf ohne Fenster“. **Antwort:** „Nur ein Knopf ohne Fenster“ (= genau Q542).
- **Q547** Titel-Vorprüfung: 80-%-„nein“-Regel bei Bündeln nur einer Firma? Optionen: „80-%-Regel entfernen (Recommended)“ / „Regel behalten“. **Antwort:** „80-%-Regel entfernen (Recommended)“.
- **Q548** Link-Schnellstart: robots.txt antwortet 401/403/429 – trotzdem abrufen? Erste Fassung (technisch: Abbrechen wie Codex / Wie der Standard erlauben) – **Antwort:** „Ich verstehe die Frage nicht“. Neu gestellt: „Manche Firmen antworten darauf nur mit ‚Kein Zugriff‘ … Soll die Website die Seite dann trotzdem abrufen?“ Optionen: „Nein, dann nicht abrufen (Recommended)“ / „Ja, trotzdem abrufen“. **Antwort:** „Nein, dann nicht abrufen (Recommended)“. (Weiterleitungen der robots.txt sind keine Ablehnung und werden verfolgt – Fehlerbehebung, keine Nutzerentscheidung.)
- **Q549** Korrekturen jetzt selbst umsetzen (Codex pausiert im Entwurfsordner)? Optionen: „Ja, Claude setzt um (Recommended)“ / „Nein, Codex soll es machen“. **Antwort:** „Ja, Claude setzt um (Recommended)“.

## Q-Codex-Google-Voraussetzungen – 2026-12-05, 16:11 Europe/Berlin

- Frage: „Darf ich die kostenlose, gepflegte Python-Bibliothek ‚cryptography‘ ergänzen? Sie wird benötigt, damit ausschließlich der geschützte Hintergrundlauf die verschlüsselten Google-Zugangsdaten öffnen kann. AGENTS.md, Abschnitt 2, verlangt dafür deine ausdrückliche Zustimmung.“ Optionen: „Ja, cryptography ergänzen (empfohlen)“ / „Nein, diesen Teil vorerst anhalten“. Empfehlung: ja, für die standardisierte RSA-OAEP-/AES-GCM-Entschlüsselung statt eigener Kryptografie. **Antwort (06.12., über Claude, Q552): „Ja, ergänzen (Recommended)“.**
- Frage: „Soll Jobradar wie geplant Termine aus allen deinen eigenen Google-Kalendern erkennen? Dafür ist zusätzlich das Leserecht ‚calendar.calendarlist.readonly‘ nötig, das die Liste deiner Kalender zugänglich macht.“ Optionen: „Alle eigenen Kalender; zusätzliches Leserecht erlauben (empfohlen)“ / „Nur den Hauptkalender; keine zusätzliche Berechtigung“. Empfehlung: alle eigenen Kalender, damit der freigegebene Funktionsumfang erhalten bleibt. **Antwort (06.12., über Claude, Q553): „Nur Hauptkalender“.** Anlass: offizielle Dokumentation von CalendarList.list; die bisher festgelegten fünf Scopes erlauben diese Methode nicht.

## Q-Codex-Findings-Fortsetzung – 2026-12-05

- Nutzerauftrag im Wortlaut: „Setze alle Änerungen aus deinen Findings um und beginne anschließend mit dem nächsten Arbeitspaket“.
- Einordnung: zusätzliche eigene Codefindings sind im vorherigen Sicherheitsdiff bereits umgesetzt und unabhängig geprüft; verbliebene Betriebs-/Kontopunkte werden jetzt abgeglichen. Bekannte Einzelentscheidungen Q296/Q541 bleiben erhalten; keine implizite Freigabe zur Kontolöschung, kostenpflichtigen Nutzung, Live-Datenbank oder Veröffentlichung.
- Nächstes baubares freigegebenes Paket: Warteschlange Nr. 13, Phase 3 Gmail/Google Kalender. Nr. 15 Teil C bleibt hinter Halt B, Pendelpaket lokal gebaut/Halt live. Task 1 als lokale Grundlage vorgezogen (nächste freie Migration 038 statt alter Plannummer 022); Task 0/Google-Projekt/echte Schlüssel bleiben bei Claude/Nutzer. Persönliche Daten nicht zugänglich machen. Neue Abhängigkeit cryptography noch nicht freigegeben/installiert.

## Q-Codex-Sicherheit-2026-12-05 – lokaler Gesamtauftrag

- Nutzerauftrag im Wortlaut: „Ich möchte, dass du alle Sicherheitsprobleme aus Claudes Sicherheitsprüfung behebst und dann eine unabhängige Prüfung durchführst“.
- Codex-Rückfrage: „Im Entwurfsordner liegen bereits ungespeicherte Änderungen, unter anderem an genau dem betroffenen Einrichtungs-Workflow. Arbeitet Claude dort noch, oder sind seine Änderungen für mich freigegeben?“ Optionen: „Claude ist fertig; Änderungen übernehmen“ / „Claude arbeitet noch“. Nutzerantwort im Wortlaut: „Claude ist fertig; Änderungen übernehmen“.
- Codex-Rückfrage: „Node.js fehlt derzeit auf dem Rechner. Darf ich die zuvor verwendete Node.js-24-Laufzeit als lokale, portable Kopie wiederherstellen, damit ich Website und Erweiterung vollständig testen kann? Der Download kommt von nodejs.org; dafür werden keine Konten oder kostenpflichtigen Dienste verwendet.“ Optionen: „Ja, lokal wiederherstellen“ / „Nein, nur verfügbare Prüfungen nutzen“. Antwort noch offen; keine Installation daraus abgeleitet.
- Umsetzung: `docs/plans/2026-12-05-sicherheitskorrekturen.md`; Q541 bleibt verbindlich. Keine neue Live-/Push-/Mergefreigabe.

Nachtrag: Vor einer Antwort vorhandene Node-Laufzeit im installierten Playwright gefunden (v26.13.1). Download/Installation damit nicht erforderlich und nicht ausgeführt; die Frage ist gegenstandslos, keine Freigabe angenommen.

## Q541–Q544 – 2026-12-05 ~10:05 Berlin (Claude, Folgen der Sicherheitsprüfung Dezember; Details nur im privaten Bericht)

- **Q541** Pendel-Start (Migration 036, noch nicht live) nur für Admin-Konten erlauben, bis die Registrierung geschlossen ist? Optionen: „Nur Admins (Recommended)“ / „Alle Konten“.
- **Q542** Ausfüllhilfe der Erweiterung: erst nach Klick „Jetzt ausfüllen“ ausfüllen und Dateien anhängen statt sofort beim Laden? Optionen: „Erst nach Klick (Recommended)“ / „Sofort wie bisher“.
- **Q543** Automatische Firmen-Übernahme absichern (Prüfung aus `main` statt aus dem Zweig, Merge nur für den geprüften Stand)? Optionen: „Ja, absichern (Recommended)“ / „Später“.
- **Q544** Dependabot-Vorschlag #33 (5 Action-Updates, geprüft) neu erstellen lassen, Test anpassen und nach grüner Prüfung übernehmen? Optionen: „Ja (Recommended)“ / „Später“.

**Antworten im Wortlaut (Klick):** Q541 „Alle Konten“; Q542 „Erst nach Klick (Recommended)“; Q543 „Ja, absichern (Recommended)“; Q544 „Ja (Recommended)“. Umsetzung STATUS P70.

## Q539–Q540 – 2026-12-05 ~00:42/~00:48 Berlin (Claude, Veröffentlichung `entwurf-ui`; nachgetragen 05.12. ~09:10 aus dem Sitzungsprotokoll, weil die Sitzung danach am 5-Stunden-Limit abbrach)

- **Q539** „Vorbereitung fertig: Klicktest grün, Verlauf bereinigt, keine privaten Namen oder E-Mails. Soll ich den Zweig „entwurf-ui“ jetzt auf GitHub hochladen und einen Änderungsvorschlag (Pull Request) nach „main“ anlegen? …“ Optionen: „Ja, hochladen + PR (Recommended)“ / „Noch nicht“.
- **Q540** „PR #35 ist komplett grün (Codeprüfung Python + Website, Vercel-Vorschau gebaut). Soll ich ihn jetzt in „main“ übernehmen (Merge)? …“ Optionen: „Ja, mergen (Recommended)“ / „Noch nicht“.

**Antworten im Wortlaut (Klick):** Q539 „Ja, hochladen + PR (Recommended)“; Q540 „Ja, mergen (Recommended)“. Umsetzung: Push abd8bdd..0a07115, PR #35, CI-Testkorrektur 1644afc, Merge a460dd4 (04.12. 23:48 UTC), Vercel „Deployment has completed“. STATUS P68.

## Q536–Q537 – 2026-12-05 ~00:40 (Claude, Rundenende nach /clear, gesammelt laut Q528)

- **Q536** Veröffentlichung von `entwurf-ui` lokal vorbereiten (P35/P54-Prüfung, kompletter Klicktest, Anleitung für 031/032/033/036; Hochladen separat)? Optionen: „Ja, vorbereiten (Recommended)“ / „Später“.
- **Q537** Skill `fewer-permission-prompts` ausführen? Optionen: „Nein, lassen (Recommended)“ / „Ja, ausführen“.

- **Q538** Privater Listenname in 1c74dc5 (Nachricht + Text, später neutralisiert): Optionen: „Verlauf bereinigen (Recommended)“ (wie P35/Q372, lokale Sicherung der alten Kennungen) / „Nur Endstand hochladen“.

**Antworten im Wortlaut (Klick):** Q536 „Ja, vorbereiten (Recommended)“; Q537 „Nein, lassen (Recommended)“; Q538 „Verlauf bereinigen (Recommended)“. Umsetzung STATUS P54.

## Q535 – 2026-12-05 ~00:25 (Claude, Folge von Q533)

- Anlass: Helfer-Korrektur f79a745: „Studium oder Ausbildung“ / „Ausbildung oder B.Sc.“ / Studium nur „idealerweise“ → studium „nein“ (niedrigste Alternative). Folge: solche Stellen werden ausgeblendet (nicht gelöscht; Whitelist-Firmen ausgenommen).
- Klickfrage: Sollen solche Stellen ausgeblendet werden? Optionen: „Ausblenden (‚nein‘) (Recommended)“ – passt zur Regel „nur Stellen, die ein Studium voraussetzen“ / „Sichtbar lassen (‚unklar‘)“.

**Antwort auf Q535 im Wortlaut (Klick):** „Sichtbar lassen („unklar“)“. Umsetzung: `scraper/ki_prompt.md` studium-Regel → „unklar“ statt „nein“, Test angepasst (rot → grün), Python 1704/5.

## Q531–Q534 – 2026-12-05 ~00:05 (Claude, Rundenende nach /clear, gesammelt laut Q528)

- **Q531** Pendel-Zweig `pendel-anbindung-codex` (36a96f9) lokal in `entwurf-ui` übernehmen? Stand: alle Prüfungen grün (STATUS P62), nichts geht dadurch live; Konflikt HANDOFF.md → `entwurf-ui`-Fassung behalten (M7). Optionen: „Jetzt lokal übernehmen (Recommended)“ / „Noch warten“.
- **Q532** Kontext-Wächter (Nutzerwunsch: bei knapp werdendem Kontext Übergabe vorbereiten): kleines eigenes Python-Hook-Skript liest den Füllstand aus dem Sitzungsprotokoll und meldet ab 90 % einmal „HANDOFF abschließen, /clear empfehlen“. Kein Fremdcode, Ausnahme von „Übergabe ohne Hooks“. Optionen: „Einrichten (Recommended)“ / „Nicht einrichten“.
- **Q533** Groq-Probe (Lauf 47268528388, 20 Anzeigen): Studium falsch „ja“ bei 3, Führung falsch „ja“ bei 1, Bürotage/Remote-Gebiet/Workation in allen 20 leer, Rest plausibel. Optionen: „Anleitung nachbessern (Recommended)“ / „Passt so“.
- **Q534** PR #8 (Ranglisten-Monatslauf 01.12., ändert `companies.csv` 98 Zeilen, älter als PR #30 Börsenwert): Optionen: „Schließen, Lauf neu starten (Recommended)“ / „Prüfen und übernehmen“ / „Liegen lassen“.

**Antworten im Wortlaut (Klick):** Q531 „Jetzt lokal übernehmen (Recommended)“; Q532 „Einrichten (Recommended)“; Q533 „Anleitung nachbessern (Recommended)“; Q534 „Schließen, Lauf neu starten (Recommended)“.

## Q530 – 2026-12-04 (Claude, `claudeMdExcludes` für Prüf-Arbeitsordner)

- Anlass: Nutzer: „Prüfe ob das wirklich sinnvoll ist und nicht zu unerwarteten problemen und fehlern führen wird/kann“. Prüfergebnis: Die 7 Kopien in `.pruefung/wt-*/CLAUDE.md` sind ältere Teilmengen der Haupt-CLAUDE.md (diff: nur 7 fehlende Zeilen Q525/Q527/Q528, keine abweichenden); sie laden schon beim Lesen einer Worktree-Datei. Die Haupt-CLAUDE.md lädt weiter (Elternordner). Ungeprüft: ob das Muster unter Windows greift (Doku: Abgleich gegen absolute Pfade per Glob).
- Empfehlung Claude: Muster `**/.pruefung/wt-*/CLAUDE.md` in die Nutzer-Einstellungen `~/.claude/settings.json` (gilt egal, ob die Sitzung in „Jobsuche Website“ oder `jobradar-entwurf` startet); nach dem nächsten /clear Wirkung nachweisen.
- Optionen: Nutzer-Einstellungen (empfohlen) / nur lokal im Projekt (`.claude/settings.local.json`, beide Startordner) / nicht einrichten.

**Antwort auf Q530 im Wortlaut (Klick):** „Nutzer-Einstellungen (Recommended)“. Eingerichtet 2026-12-04 in `~/.claude/settings.json`; Wirkung nach dem nächsten /clear nachweisen (HANDOFF Schritt 1).

## Q529 – 2026-12-05 (Claude, Projekt-CLAUDE.md aufteilen)

- Anlass: Recherche (code.claude.com `memory.md`): Anthropic empfiehlt unter 200 Zeilen je CLAUDE.md; `@import` lädt sofort mit und spart nichts. Projekt-CLAUDE.md ≈ 600 Zeilen ≈ 30.000 Token je Neustart.
- Vorschlag Claude: Detailteile (z. B. „Funktionsumfang“, „Phasen“) in eigene, bei Bedarf gelesene Dateien; ≈ 15.000–20.000 Token je Neustart weniger.

**Antwort auf Q529 im Wortlaut:** „Das sollten wir machen, aber nur, wenn dadurch wirklich nichts relevanten verloren geht. Du musst das sicherstellen“. Umsetzung nach dem /clear 05.12. (Kontext beim Beschluss ≈ 90 %), Sicherungsplan in HANDOFF. **Nachtrag:** erledigt 04.12. 23:55 (8ed7527, Zeilenabgleich 0 fehlend; Datum „05.12.“ oben war falsch, tatsächlich 04.12. abends).

## Q527/Q528 – 2026-12-05 (Claude, selbstständiger arbeiten)

- Nutzerwunsch im Wortlaut: „Können wir uns etwas ausdenken, damit ich dich nicht immer aufs neue anweisen muss, mehrere Aufgaben parallel zu übernehmen? Es geht mir eigenlich nur darum, dass du autonomer arbeiten kannst ohne dauernd so viel Input von mir zu brauchen. Ich bin noch nicht sicher, wie wir das machen wollen, aber schlag was vor“
- Claudes Vorschlag: feste Regel in CLAUDE.md – standardmäßig durcharbeiten, Unabhängiges selbst parallel starten, feste Stopp-Liste (Hochladen/Merge/Migration live/echte Läufe/Kosten, Halte-Punkte, sichtbare Entscheidungen), Fragen gesammelt; optional `/loop`, `fewer-permission-prompts`.
- Q527 Klickfrage: Wie weit ohne Nachfrage nach Paket-Halt? Optionen: „Nächstes Paket lokal (Recommended)“ / „Nur innerhalb eines Pakets“ / „Auch neue Pläne vorbereiten“. **Antwort im Wortlaut:** „Nächstes Paket lokal (Recommended)“.
- Q528 Klickfrage: Wie sollen Entscheidungsfragen kommen? Optionen: „Gesammelt am Ende (Recommended)“ / „Sofort wie bisher“. **Antwort im Wortlaut:** „Gesammelt am Ende (Recommended)“.
- Umsetzung: CLAUDE.md Abschnitt 7 „Selbstständig arbeiten“; Memory `unterbrechung-nachfragen` angepasst (festhalten ja, „Weitermachen?“ bei freigegebener Arbeit nein).

## Q526 – 2026-12-05 (Claude, Remote bei „nur bekannte Pendelzeit“)

- Anlass: Abschlussprüfung Pendelzeit, Befund M4 (Remote-Stellen haben keine Zeile in `pendelzeiten` und verschwinden beim Häkchen „nur bekannte Pendelzeit“, bei „höchstens N Min.“ bleiben sie sichtbar; Design schweigt).
- Klickfrage: Remote-Stellen beim Häkchen weiter anzeigen? Optionen: „Remote bleibt sichtbar (Recommended)“ / „Remote ausblenden“.

**Antwort auf Q526 im Wortlaut:** „Remote bleibt sichtbar (Recommended)“. Umsetzung im laufenden Korrektur-Helfer (036 `pendel_passt`, `web/lib/pendeln.ts`, Attrappe, Test).

## Q525 – 2026-12-05 (Claude, Obergrenze HANDOFF)

- Nutzerfrage im Wortlaut: „Macht es Sinn, den Handoff generell bei einer bestimmten Token Grenze zu cappen?“
- Claudes Antwort (gekürzt): weiche Grenze statt hartem Schnitt; in Zeichen messen (deutscher Text ≈ 2 Zeichen je Token); Regel in CLAUDE.md und AGENTS.md (Codex pflegt dieselbe Datei); kein Hook, weil CLAUDE.md die Übergabepflege ohne Automatismus verlangt.
- Klickfrage: weiche Obergrenze? Optionen: „20.000 Zeichen (Recommended)“ / „10.000 Zeichen“ / „40.000 Zeichen“ / „Keine feste Grenze“.

**Antwort auf Q525 im Wortlaut:** „20k Zeichen, aber nur, wenn du sicher bist, dass trotzdem alle relevanten Daten weitergegeben werden“. Umsetzung: Grenze in CLAUDE.md/AGENTS.md mit Vorrang der Vollständigkeit (offene Punkte bleiben, Grenze darf dafür überschritten werden), Verschieben nur wortgleich ins Archiv, Zeilenprüfung danach (05.12.: 0 von 210 Zeilen fehlen; neue HANDOFF 13.370 Zeichen).

## Q524 – 2026-12-05 (Claude, HANDOFF verschlanken)

- Nutzerfrage im Wortlaut: „Wenn du bedenkst, wie viel Kontext du immer abrufen musst nach einem clear: Macht es überhaupt Sinn ein 400k Kontextwindow zu haben, wenn du dann jedes mal so viel abrufen musst? Sparen wir mit diesen clear Befehlen wirklich viele Token?“
- Claudes Antwort (gekürzt): /clear spart erst, wenn der Kontext deutlich über die Neustartkosten (~110.000 Token: Grundausstattung, CLAUDE.md, wegen Worktree-Wechsel CLAUDE.md doppelt, halbe HANDOFF) wächst, Faustregel ab ~200.000 oder bei Themenwechsel; Anrechnung auf das Abo-Kontingent nicht geprüft. Hebel: HANDOFF.md (~46.000 Token) verschlanken; nicht per `cd` in Worktrees wechseln.
- Klickfrage: HANDOFF.md verschlanken, alte Blöcke unverändert in Archivdatei? Optionen: „Ja, archivieren (Recommended)“ / „Nein, so lassen“.

**Antwort auf Q524 im Wortlaut:** „Ja, archivieren (Recommended)“. Umsetzung nach Abschluss von Browserlauf 3 und Abschlussprüfung Pendel.

## Q523 – 2026-12-04 (Codex, nächstes Arbeitspaket)

- Nutzerfrage im Wortlaut: „Was ist das nächste Arbeitspaket?“
- Antwort: nächstes Baupaket nach Abnahme ist die Pendelzeit-Anbindung (Task 4, restlicher Task 5 und Task 6): Bürosuche/Fahrzeitberechnung im Nachtlauf, Start-Haltestelle im Konto, Pendelzeit-Anzeige/Filter, Quellen/Datenschutz und gemeinsame Tests. Vor Übernahme/Einbindung prüft Claude die fertig gebauten Grundlagen; offene Phase-5-Nachbesserungen und Linksammlung-Halt B bleiben bestehen. Migration 036 erst nach späterer Veröffentlichung und gesondertem Einspielauftrag. Diese Statusfrage ist keine neue Bau-, Merge-, Live- oder Uploadfreigabe.

**Antwort auf Q523 im Wortlaut:** „Mach weiter mit dem nächsten Arbeitspaket“. Damit Task 4 + restlicher Task 5 + Task 6 lokal im getrennten Zweig vorbauen. Claude-Abnahme fehlt weiterhin; keine Übernahme in entwurf-ui/main und keine Veröffentlichung/Live-Aktionen durch diese Startfreigabe.

## Q522 – 2026-12-04 (Codex, Parallelitätsprüfung)

- Nutzerfrage im Wortlaut: „Prüfe welche Arbeitspakete du parallel abarbeiten kannst, ohne die Qualität der Ausgabe zu beeinträchtigen“.
- Ergebnis: getrennt vorziehbar sind Pendelzeit Task 1 (Schema, nächste freie Migration voraussichtlich 036) und Task 3 (isolierte Bürosuche mit Attrappen); als kleiner Zusatz die reinen Text-/Filterfunktionen aus Task 5. Vor Task 3 muss der Widerspruch zwischen Abrufrhythmus im Plan und der Task-0-Recherche geklärt werden; Recherche ist keine bestätigte aktuelle Nutzungsfreigabe. Gemeinsame Einbindung in db.py/run.py/Konto/Stellen/Filter erst nacheinander nach Abnahme der Basismodule. Neue Arbeitsverzeichnisse müssen getrennt sein, Browserprüfungen wegen Port 3002 nacheinander, anschließend gemeinsame Integrationsprüfung. Google vorerst zurückstellen: Task 0 nicht als vollständig abgeschlossen belegt, neue Kryptografie-Abhängigkeit, Überschneidungen bei Konto/Bewerbungen/Export. Phase-5-Abschluss und unabhängige Linksammlungsprüfung bleiben bei Claude; Linksammlung Teil C bleibt hinter Halt B.
- Empfehlung: zwei Bauspuren (Pendelzeit-Schema und – nach Regelabgleich – Bürosuche) parallel zu Claudes Abnahmen. Dies ist eine Prüfung/Empfehlung, keine Startfreigabe: Nr. 12a darf laut Warteschlange erst nach Nr. 15 und neuem „okay“ beginnen; ein Vorziehen braucht daher ausdrückliche Freigabe. Keine Helfer gestartet, kein Produktcode geändert, kein echter Abruf ausgeführt.

**Antwort auf Q522 im Wortlaut (04.12., 19:43 Europe/Berlin): „Leg los damit“.** Freigabe zum Vorziehen der Pendelzeit-Grundlagen: Task 1 (Migration jetzt 036), Task 3 (Bürosuche nach Regelabgleich) und reine Text-/Filterfunktionen aus Task 5 parallel in getrennten Arbeitsverzeichnissen, jeweils mit Tests/Prüfung. Keine Freigabe für Nachtlauf-/Oberflächenintegration, Google, Linksammlung Teil C, Push/Merge oder Live-Daten.

**Nachtrag Q522 (04.12., Codex):** Nutzer „Continue“ während der Abschlussprüfung, gleicher Auftrag fortgesetzt. Vorgezogene Grundlagen lokal fertig: d6554b5 (036), da05375 (reine Funktionen), 248fd37 (Bürosuche). Claude-Prüfung vor Übernahme; Task 4 und vollständige Task-5-Einbindung bleiben offen. Keine Live-Freigabe.

**Nachtrag Q522 (Fassung aus Zweig `pendel-anbindung-codex`, wortgleich übernommen beim Merge):** Nutzer auf Parallelitätsvorschlag im Wortlaut: „Leg los damit“. Damit Tasks 1/3 und reine Text-/Filterfunktionen aus Task 5 im Plan Pendelzeit vorgezogen freigegeben, in getrennten Arbeitsverzeichnissen, nur lokale synthetische Prüfungen. Migration 036, 035 bleibt Linksammlung. Task 4 und Oberflächenintegration bleiben offen; keine Live-Freigabe. Details der Anfrage/Empfehlung im Hauptcheckout-Fragenprotokoll.

## Q521 – 2026-12-04 (Codex, Wiederaufnahme)

- Nutzer im Wortlaut: „Continue“. Nächster offener Eintrag ist Nr. 15; Startbedingung geprüft: Worktree bei 286c3ed sauber, Task-1-Prüfung „Approved“. Frage gemäß AGENTS.md Abschnitt 0: „Soll ich mit Nr. 15 ab Aufgabe 2 loslegen? Ein ‚okay‘ genügt.“ Empfehlung: Tasks 2–4 des Plans `docs/superpowers/plans/2026-12-04-linksammlung-pruefung.md` lokal umsetzen, danach Halt B vor Veröffentlichung und Live-Migration. Optionen: „okay“ / „noch nicht“. Antwort im Wortlaut: „okay“. Damit Nr. 15 Tasks 2–4 freigegeben; Halt B bleibt verbindlich. Kein Push oder Live-Lauf.

## Q412 – 2026-12-02 (Claude)

- **Q412** Nutzer im Wortlaut: „Was ist das nächste Arbeitspaket?“ Frage: Womit anfangen? Optionen: „Workday/SmartRecruiters (Recommended)“ / „MWG-Durchsicht nachholen“ / „Nr. 14 abnehmen“. Antwort: „Workday/SmartRecruiters (Recommended)“. Claude prüft beide Systeme für 11a erneut unabhängig (nur gehostete Websuche, keine Nutzer-IP, kein Absenden); Ergebnis in `docs/bewerben-formularpruefung-2026-11-30.md`.
- **Q413** Nutzer im Wortlaut: „Wir haben eine Claude Usage Anzeige in der letzten Sitzung eingebaut aber ich sehe sie nicht“. Ursache: `statusLine` (Q408) erscheint nur im Terminal-Modus, nicht im VS-Code-Chatfenster (Doku schweigt dazu). Frage: Wie Verbrauch sehen? Optionen: „/usage nutzen (Recommended)“ / „Terminal-Modus erklären“. Antwort: „Terminal-Modus erklären“. Anleitung gegeben (Einstellung „Claude Code: Use Terminal“).
- **Q414** Frage: Workday-Abruf vom Klassifikator gesperrt – wie weiter? Optionen: „Workday gesperrt lassen (Recommended)“ / „Abruf erneut versuchen“. Antwort im Wortlaut: „Gibt es einen Workaround? Z.b. dass ich auf den Link klicke und du dich dann in einem offenen Fenster für mich einloggst und dann alles einträgst oder so? Prüfe alle Optionen“. Claude rät vom Einloggen/Ausfüllen durch Claude ab (Workday-Bedingungen, Zugangsdaten, Kontorisiko); Alternative Workdays eigenes „Autofill with Resume“.
- **Q415** Frage: Wie Verweis der Karriereseiten auf Workday-Bedingungen klären? Optionen: „Ich schicke Screenshot (Recommended)“ / „Gehosteten Abruf wiederholen“ / „Ohne Prüfung gesperrt lassen“. Antwort: „Ich schicke Screenshot (Recommended)“. Screenshot NVIDIA-Stellenliste 02.12. erhalten: kein Verweis auf Site Terms.
- **Q416** Frage: Noch Screenshot der Workday-Bewerbungs-/Anmeldeseite (ohne Konto anzulegen)? Optionen: „Ja, schicke ich (Recommended)“ / „Nein, gesperrt lassen“. Antwort: „Ja, schicke ich (Recommended)“. Screenshots NVIDIA-Anmeldeseite 02.12. erhalten: kein Verweis auf Site Terms.
- **Q417** Frage: Screenshot vom NVIDIA-Formular „Create Account“ (nichts eintragen/absenden)? Optionen: „Ja, schicke ich (Recommended)“ / „Nein, reicht so“. Antwort: „Ja, schicke ich (Recommended)“. Screenshots 23:56 erhalten: Pflicht-Häkchen „I agree“ zu „Terms and Conditions“, Linkziel offen.
- **Q418** Frage: Zweiter Arbeitgeber `workday.wd5.myworkdayjobs.com/Workday` (Seitenfuß Stellenliste + Anmeldeseite)? Optionen: „Ja, schicke ich (Recommended)“ / „Anderer Arbeitgeber“ / „Nein, nur NVIDIA“. Antwort: „Ja, schicke ich (Recommended)“. Screenshots 23:57 erhalten: kein Site-Terms-Verweis, Kontohäkchen ohne Nutzungsbedingungen.
- **Q419** Nutzerfrage im Wortlaut: „Kannst du nicht für mich Passwörter ausfüllen und Zustimmungs-Häckchen setzen? Oder noch besser, einfach Passwörter aus dem Google Passwortmanager ausfüllen?“ Claude: Passwörter füllt Chromes eigener Passwortmanager (Erweiterungen haben keinen Zugriff; Jobradar speichert nie Passwörter, CLAUDE.md 3.6; Claude gibt keine Passwörter ein). Frage: Häkchen-Regel beibehalten? Optionen: „Regel beibehalten (Recommended)“ / „Automatisch setzen prüfen“. Antwort: „Automatisch setzen prüfen“. Claude prüft Designänderung und legt sie als eigene Entscheidung vor.
- **Q420** Frage: Workday im Bewerben-Helfer nach Prüfung zweier Arbeitgeber? Optionen: „Gesperrt lassen (Recommended)“ / „Freigeben mit Warnhinweis“. Antwort im Wortlaut: „Gesperrt lassen, aber ich möchte bei workday seiten zusätzlich die Infos, die ich für die Bewerbung brauchen werde, insbesondere den relevanten CV. Also einfach eine zusätzliche Meldung wenn ich auf BEwerben klicke, damit ich nicht übersehe welchen genauen CV ich verwenden sollte bei Workday“.
- **Q421** Frage: Zustimmungs-Häkchen automatisch setzen? Optionen: „Nie automatisch (Recommended)“ / „Nie automatisch + Liste“ / „Trotzdem automatisch“. Antwort: „Nie automatisch (Recommended)“.
- **Q422** Frage: Weitermachen mit SmartRecruiters-Formularen (11a-Abnahme)? Optionen: „Ja, SmartRecruiters (Recommended)“ / „Später weitermachen“. Antwort: „Später weitermachen“. Nächste Sitzung beginnt dort (HANDOFF Abschnitt 2/6).
- **Q423** Nutzer im Wortlaut: „Ja hochladeb“. Frage: Was genau hochladen (84 lokale Commits, Website nur aus main)? Optionen: „Nur Zweig sichern (Recommended)“ / „Zweig + live in main“. Antwort: „Nur Zweig sichern (Recommended)“. Vorher P35-Bereinigung gemäß Q372; Merge in main erst nach restlicher 11a-Abnahme.
- **Q424** Frage: Arbeitet Codex gerade in jobradar-entwurf? Optionen: „Codex arbeitet nicht“ / „Codex arbeitet gerade“. Antwort: „Codex arbeitet nicht“.

## Q425 – 2026-12-03 (Claude)

- **Q425** Nutzer im Wortlaut: „Was ist mit PR 11? Was hat der GitHub Lauf ergeben?“ Befund: PR 11 in Ordnung; Täglicher Lauf seit 02.12. rot (409 23505, Wikidata-Kennung doppelt, P38). Frage: Jetzt beheben? Optionen: „Ja, beheben (Recommended)“ / „Später“. Antwort: „Ja, beheben (Recommended)“.
- **Q426** Frage: Korrektur 1 (Zeilen ohne Kennung zuerst) hochladen + PR? Optionen: „Ja, hochladen + PR (Recommended)“ / „Noch nicht“. Antwort: „Ja, hochladen + PR (Recommended)“ → PR #14, vom Nutzer übernommen; Lauf blieb rot.
- **Q427** Frage: Korrektur 2 (übersprungene Portal-Dubletten geben Kennung frei) hochladen + PR? Gleiche Optionen. Antwort: „Ja, hochladen + PR (Recommended)“ → PR #15, vom Nutzer übernommen.
- **Q428** Nutzer im Wortlaut: „Kannst du parallel schon das nächste Arbeitspaket starten? Was ist übrigens mit dem manuellen Einfügen von rankings? Wie ist da der Stand?“ Frage: Welches Paket? Optionen: „Ranglisten-Eingabe abnehmen (Recommended)“ / „Bewerben-Helfer abnehmen“ / „main in entwurf-ui holen“. Antwort: „Ranglisten-Eingabe abnehmen (Recommended)“.
- **Q429–Q432** Frage je Link: Kategorie von vier Hand-Links mit unklarer Einordnung (Namen nur privat in `jobradar-privat/docs-privat/linksammlung-plan.md`). Optionen jeweils zwei Kategorien. Antworten: dreimal „Top-Arbeitgeber (Recommended)“, einmal „Beliebt bei Studierenden (Recommended)“. Alle 20 Links danach mit Kategorie und Herausgeber in der Datenbank.
- **Q433** Frage: Quelle/Lizenz offener Listen (CC BY) wird nirgends mehr angezeigt – wie lösen? Optionen: „Eigene Seite „Quellen“ (Recommended)“ / „Zeile auf der Detailseite“. Antwort: „Eigene Seite „Quellen“ (Recommended)“.
- **Q434** Frage: Freunde sehen auf der Detailseite keine Kategorie mehr – wieder anzeigen? Optionen: „Wieder anzeigen (Recommended)“ / „Ausgeblendet lassen“. Antwort: „Wieder anzeigen (Recommended)“.
- **Q435** Nutzer im Wortlaut: „Fahre fort mit dem nächsten Arbeitspaket“. Wöchentliche Firmen-Stichprobe nach erster automatischer Übernahme (4d647d6, 42 neu aktiv) fand 7 Tochterportale. Frage: Jetzt korrigieren? Optionen: „Ja, jetzt korrigieren (Empfohlen)“ / „Nur notieren“. Antwort: „Nur notieren“ → P40.
- **Q436** Frage: Karriereseiten auf fremder Domain künftig nicht mehr automatisch übernehmen? Optionen: „Ja, zur Prüfung zurückhalten (Empfohlen)“ / „Nein, wöchentliche Stichprobe reicht“. Antwort: „Nein, wöchentliche Stichprobe reicht“. `scraper/uebernahme.py` bleibt unverändert.
- **Q437** Frage: Prosegur (Spanien) und Hornbach/Hornbach Holding (Schweiz) zeigen auf Länderportale – was tun? Optionen: „Mitkorrigieren (Empfohlen)“ / „So lassen“. Antwort: „Mitkorrigieren (Empfohlen)“ → PR #16 (offen, Nutzer übernimmt).
- **Q438** Nutzer im Wortlaut: „Aktuell sehe ich solche Stellen auf der Website. Das widerspricht doch unserer Regel mit Studium“ (Screenshot DHL-Paketzusteller). Ursache: Titelliste kannte „Zusteller“ nicht, Groq-Stufe schafft bei Rückstau ~90/Tag. Frage: Titelliste erweitern und gespeicherte Stellen einmalig ausblenden? Optionen: „Ja, erweitern + aufräumen (Empfohlen)“ / „Nur für neue Stellen“ / „Nicht erweitern“. Antwort: „Ja, erweitern + aufräumen (Empfohlen)“.
- **Q439** Nutzer im Wortlaut: „Soll ich mit PR16 warten, bis dieser Web Scraper Lauf fertig ist?“ Antwort Claude: ja, Lauf schreibt am Ende selbst `data/companies.csv`; danach noch heute übernehmen. Frage: Titelfilter-Korrektur (Wortliste vorgelegt) hochladen + PR? Optionen: „Ja, hochladen + PR (Empfohlen)“ / „Liste erst ändern“. Antwort: „Ja, hochladen + PR (Empfohlen)“ → PR #17.
- **Q440** Nutzer im Wortlaut: „Kannst du parallel ein weiteres Arbeitspaket starten? Was steht zur Wahl und würde dich nicht an anderen Aufgaben hindern?“ Optionen: „SQL-Probe Migration 030 (Empfohlen)“ / „SmartRecruiters prüfen“ / „Groq-Engpass planen“. Antwort: „SQL-Probe Migration 030 (Empfohlen)“ → Helfer (Sonnet) gestartet.
- **Q441** Nutzer im Wortlaut: „Kannst du sonst etwas parallel machen?“ → Wahl „Groq-Engpass vorbereiten (Empfohlen)“. Frage Weg A: Titel in Bündeln von 100 vorab einstufen? Optionen: „Ja, planen (Empfohlen)“ / „Nein“. Antwort: „Ja, planen (Empfohlen)“.
- **Q442** Frage Weg B: volle Auswertung München und Remote zuerst? Optionen: „Ja, München/Remote zuerst (Empfohlen)“ / „Nein, neueste zuerst wie bisher“. Antwort: „Ja, München/Remote zuerst (Empfohlen)“.
- **Q443** Frage Weg C: neue Stellen erst nach Titel-Vorprüfung zeigen? Optionen: „Nein, sofort zeigen (Empfohlen)“ / „Ja, erst nach Prüfung zeigen“. Antwort: „Nein, sofort zeigen (Empfohlen)“. Plan: `docs/plans/2026-12-03-groq-titel-vorpruefung.md`.
- **Q444** Kontrollfrage „Ist alles geklärt?“: Titel-Vorprüfung weicht vom Wortlaut CLAUDE.md 3.4 („höchstens einmal ausgewertet“) ab. Optionen: „Ja, Ausnahme erlaubt (Empfohlen)“ / „Nein, Plan stoppen“. Antwort: „Ja, Ausnahme erlaubt (Empfohlen)“ → Halbsatz in CLAUDE.md 3.4.
- **Q445** Weg B: Umland mitzählen? Optionen: „Ja, mit kurzer Umland-Liste (Empfohlen)“ / „Nein, nur Stadt München“. Antwort: „Ja, mit kurzer Umland-Liste (Empfohlen)“ (Liste im Plan, Task 3).
- **Q446** Frage: Plan „Groq-Titel-Vorprüfung“ freigeben (bis Haltepunkt nach Task 0)? Optionen: „Freigeben (Empfohlen)“ / „Erst Laufzahlen abwarten“ / „Änderungen am Plan“. Antwort: „Freigeben (Empfohlen)“ → PR #18 (Task 0).
- **Q447** Nutzer: „PR 18 ist gemerged“. Probe Lauf 47084745739: 200 Titel, 3.115/3.750 Tokens je 100er-Bündel, 84 „nein“ (keine echte Studiums-Stelle, 4 Grenzfälle strenger als Anleitung: Außendienst, Einkaufsabrechnung, Bautechniker, Schweißmeister). Frage: Probe abnehmen? Optionen: „Abnehmen, weiterbauen (Empfohlen)“ / „Erst Anleitung schärfen“ / „Stoppen“. Antwort: „Abnehmen, weiterbauen (Empfohlen)“.
- **Q448** Täglicher Lauf 03.12. (47064353064) nach 180 Min. abgebrochen (P43, 220 neue Sitemap-Firmen). Frage: Wie lösen? Optionen: „Zeitbudget einbauen (Empfohlen)“ / „Limit auf 330 Min. erhöhen“ / „Abwarten“. Antwort: „Zeitbudget einbauen (Empfohlen)“.
- **Q449** Nutzer: „Warum muss ich die PR immer selbst hochladen?“ (Claude: Push und PR macht Claude, nur der Merge lag beim Nutzer, CLAUDE.md). Frage: Wer übernimmt PRs in main? Optionen: „Weiter ich selbst (Empfohlen)“ / „Claude nach Klick-OK“. Antwort: „Claude nach Klick-OK“.
- **Q450** PR #20 (Zeitbudget) übernehmen? Optionen: „Ja, übernehmen (Empfohlen)“ / „Noch nicht“. Antwort: „Ja, übernehmen (Empfohlen)“ → von Claude gemerged.
- **Q451** PR #16 (Länderportale Prosegur/Hornbach) übernehmen? Optionen: „Ja, übernehmen (Empfohlen)“ / „Noch nicht“. Antwort: „Ja, übernehmen (Empfohlen)“ → von Claude gemerged.
- **Q452** Täglichen Lauf heute von Hand auf GitHub starten? Optionen: „Ja, jetzt starten (Empfohlen)“ / „Nein, bis morgen warten“. Antwort: „Ja, jetzt starten (Empfohlen)“ → Lauf 47098609480.
- **Q453** Nutzer: „Was für weitere Arbeitspakete kannst du in der Zwischenzeit abarbeiten?“ Frage: Welches Paket parallel? Optionen: „P42 Auslandsstellen (Empfohlen)“ / „11a-Abnahme (Codex-Paket)“ / „Karriereseiten Prosegur/Hornbach“ / „MWG-Durchsicht“. Antwort: „P42 Auslandsstellen (Empfohlen)“.
- **Q454** P42: Wie den Ort ermitteln? Optionen: „Kleine Probe auf GitHub (Empfohlen)“ / „Ich schaue selbst nach“ / „Bis morgen abwarten“. Antwort: „Kleine Probe auf GitHub (Empfohlen)“. Danach PR #21 übernehmen + starten? „Ja, übernehmen + starten (Empfohlen)“ → Lauf 47100548791: alle 9 fremdsprachigen Stellen in Möckmühl, DE.
- **Q455** Nächstes Paket während des Laufs? Optionen: „SmartRecruiters-Prüfung (Empfohlen)“ / „Karriereseiten Prosegur/Hornbach“ / „MWG-Durchsicht“ / „Pause bis Laufende“. Antwort: „Karriereseiten Prosegur/Hornbach“.
- **Q456** PR #22 (Prosegur) übernehmen? Antwort: „Ja, übernehmen (Empfohlen)“ → gemerged (Prüfung „Website offline“ lief noch; künftig erst nach grünen Prüfungen).
- **Q457** Hornbach (RSS-Feed): Optionen: „Adapter erweitern (Empfohlen)“ / „Hornbach offen lassen“. Antwort: „Adapter erweitern (Empfohlen)“ → PR #23.
- **Q458** PR #23 übernehmen, sobald Prüfungen grün? Optionen: „Ja, nach grünen Prüfungen (Empfohlen)“ / „Noch nicht“. Antwort: „Ja, nach grünen Prüfungen (Empfohlen)“ → alle Prüfungen grün, gemerged.
- **Q459** Nutzer im Wortlaut: „Kannst du 11b, 11c und 12 auch parallel beginnen und überall alle Basisbausteine bauen, damit alles schneller wird, aber immernoch die selbe Qualität hat?“ (gilt als neues „okay“ für 11b/11c/12, durch Claude statt Codex; 11a-Abnahme noch offen). Frage: Arbeitet Codex gerade im Checkout? Optionen: „Codex ruht (Empfohlen)“ / „Codex arbeitet gerade“. Antwort: „Codex ruht (Empfohlen)“.
- **Q460** Frage: Phase-5-Regeln (Task 2/3/3b) schon vor der Groq-Probe (Haltepunkt nach Task 1) bauen? Optionen: „Ja, Regeln vorab (Empfohlen)“ / „Nein, erst die Probe“. Antwort: „Ja, Regeln vorab (Empfohlen)“.
- **Q461** Frage: `main` (42 Commits, u. a. `scraper/ki.py`, `db.py`, `run.py`) lokal in `entwurf-ui` zusammenführen, kein Push? Optionen: „Ja, lokal zusammenführen (Empfohlen)“ / „Nein, später“. Antwort: „Ja, lokal zusammenführen (Empfohlen)“.
- **Q462** Nutzer im Wortlaut: „Das mit den manuell eingefügten Ranglisten klappt immernoch nicht“ (Screenshot live: „Bitte in Teilen einfügen (höchstens 12.000 Zeichen).“). Ursache: live läuft `main` mit alter Grenze; Nr. 14 nur auf `entwurf-ui`, nicht allein übertragbar. Frage: Wie weiter? Optionen: „Veröffentlichen (Empfohlen)“ (Stand e51ce26, vorher P35, Tests, Build, Klicktest, Migrationsabgleich, Merge erst nach Klick-OK) / „Erst nach 11a-Abnahme“ / „Alte Fassung in Teilen“. Antwort: „Veröffentlichen (Empfohlen)“.
- **Nutzer im Wortlaut (CV-Check, Screenshot SAP-EWM-Stelle „geschätzt“):** „Ich schaue mir gerade den CV Check an und das ist sehr schlecht: Bei den Anforderungen ist viel mehr reingekommen, was nur die Stelle betrifft, nicht die Qualifikationen. Außerdem sind hier wirklich sehr viele Gelb. Gibt es nicht etwas, was man mit meinem CV hinbiegen könnte? So musst du immer denken bei erfülllt/nicht erfüllt“. Ursache 1: live (`main`) alte Zerlegung; Korrektur nur auf `entwurf-ui`, verwirft dort aber auch „Sprache:“/„Reisebereitschaft“. Ursache 2: „geschätzt“ = Stufe 1 ohne KI (nur wörtliche Treffer grün). Ursache 3: Claude-Anleitung streng nach Q28.
- **Q463** Übertragbare Erfahrung? Optionen: „Grün mit „übertragbar“ (Empfohlen)“ / „Eigene Farbe hellgrün“ / „Gelb lassen (wie Q28)“. Antwort: „Grün mit „übertragbar“ (Empfohlen)“ – ersetzt Q28.
- **Q464** Haltung/Bereitschaft (Leidenschaft, Reisebereitschaft, Flexibilität, Auftreten) ohne direkten CV-Beleg? Optionen: „Grün: kannst du zusagen (Empfohlen)“ / „Grün nur mit CV-Beleg“. Antwort: „Grün: kannst du zusagen (Empfohlen)“.
- **Q465** Schätzung ohne KI: nicht wörtlich belegte Punkte? Optionen: „Neutral „wird noch geprüft“ (Empfohlen)“ / „So lassen“. Antwort: „Neutral „wird noch geprüft“ (Empfohlen)“.
- **Q466** (03.12.) PR #24 (Veröffentlichung e51ce26: Nr. 14, 6b, 11a-Vorbereitung, CV-Rahmendaten-Korrektur) nach grüner CI in `main` übernehmen? Optionen: „Übernehmen (Empfohlen)“ / „Noch nicht“. Antwort: „Übernehmen (Empfohlen)“.
- **Q467** (03.12., nach `/clear`) Womit nach dem Neustart weitermachen? Empfehlung: Phase 5 Task 4 Python. Optionen: „Phase 5 Task 4 Python (Empfohlen)“ / „P44 Titel-Bündel“ / „CV-Check-Paket“. Antwort: „Phase 5 Task 4 Python (Empfohlen)“; dazu Nachricht „Starte das nächste Arbeitspaket“.
- **Q468** (03.12.) Nach Task 4: Halt Groq-Probe 20 Anzeigen – wie weiter? Optionen: „Probe vorbereiten (Empfohlen)“ / „Erst P44 Titel-Bündel“ / „Erst CV-Check-Paket“. Antwort: „Probe vorbereiten (Empfohlen)“. Korrektur Claude: in der Frage genannte Kosten 46.000 Tokens falsch, richtig ≈ 68.000 (34 % eines Tages, Wert aus `scraper/ki.py`); in Q469 richtig genannt.
- **Q469** (03.12.) Lokalen Stand als Zweig `groq-probe` hochladen, damit die Probe startet (80 Commits werden öffentlich, ≈ 68.000 Groq-Tokens, Vercel-Vorschau)? Optionen: „Ja, hochladen (Empfohlen)“ / „Nein, später“. Antwort: „Ja, hochladen (Empfohlen)“.
- **Q470** (03.12.) Probe nach 2 Anzeigen am Groq-Tageslimit gescheitert – wie wiederholen? Optionen: „Morgen früh vor Nachtlauf (Empfohlen)“ (kleiner PR nach main nur mit Workflow, einmalig 4.12. 4:45) / „Probe später, erst P44“ / „Probe später, erst CV-Check“. Antwort: „Morgen früh vor Nachtlauf (Empfohlen)“. Umsetzung Claude: 03:30 UTC = 04:30 Berlin statt 04:45 (Puffer für verspätete Zeitpläne), dem Nutzer mitgeteilt.
- **Q471** (03.12.) PR #25 (nur `.github/workflows/groq-probe.yml`, CI grün) in main übernehmen? Optionen: „Übernehmen (Empfohlen)“ / „Noch nicht“. Antwort: „Übernehmen (Empfohlen)“ → Merge 300fc57.
- **Q472** (03.12. abends) Nutzerfrage im Wortlaut: „Wie sind wir vorangekommen? Wann sind wir fertig mit Version 1?“ → Stand je Block und Schätzung (STATUS „Zeitschätzung Version 1“). Rückfrage: CV-Check gehört nicht zu Version 1 (+½–1 Tag), trotzdem jetzt? Optionen: „Ja, CV-Check jetzt (Empfohlen)“ / „Nein, erst Version 1“. Antwort: „Ja, CV-Check jetzt (Empfohlen)“. Nachtrag Nutzer im Wortlaut: „Vergiss bei den Zeitschätzungen nicht, dass alle manuellen Listen auch noch geprüft werden müssen und alle Firmen von dort extrahiert werden müssen. Das dauert auch lange“ → Schätzung um die 20 Hand-Listen erhöht.
- **Q473** (03.12. abends) Nutzerfrage im Wortlaut: „Kannst du parallel schon weitere Workstreams abarbeiten?“ → Frage: Welche Pakete sollen Helfer parallel bauen? (Mehrfachauswahl) Optionen: „P44 Titel-Bündel“ / „Formular-Kästen 11b“ / „Nein, nacheinander“. Antwort: „P44 Titel-Bündel, Formular-Kästen 11b“. Dazu Nutzerfrage im Wortlaut: „Ich lese dauernd was von migration 33 aber ich sehe nur bis sql28. Ist das okay?“ → Antwort Claude: Ordner `jobradar` ist alter Checkout (Stand 028); 029/030 live, 031–033 nur in `jobradar-entwurf`, absichtlich noch nicht eingespielt.
- **Q474** (03.12. abends) Prüflauf für eingefügte Hand-Listen (Claude prüft Namen und sucht fehlende Websites, privater Lauf)? Optionen: „Ja, mit Linksammlung B (Empfohlen)“ / „Ja, sofort als Nächstes“ / „Nein, nur Text in den Chat“. Antwort: „Ja, mit Linksammlung B (Empfohlen)“. Wortlaut und Details nur im privaten Repo (Linksammlung-Plan Teil C).
- **Q475** (03.12. abends) Nutzerfrage im Wortlaut: „Wo sehe ich meine von Hand eingefügte Liste?“ → Antwort Claude: grauer Link „eingetragen“ unter Admin → Ranglisten, Seite „Quellen“, Firmen mit Stellen im Kategorie-Filter; Korrektur: Admin → Firmen zeigt keine Hand-Listen-Firmen. Frage: Admin-Ansicht je Liste mit allen Firmen samt Stand? Optionen: „Ja, mit dem Prüflauf (Empfohlen)“ / „Ja, sofort“ / „Nein, nicht nötig“. Antwort: „Ja, mit dem Prüflauf (Empfohlen)“.
- **Q476** (03.12. abends) Nutzerfrage im Wortlaut: „Muss noch was passieren, damit das live ist?“ → Frage: Was heute schon getrennt veröffentlichen? (Mehrfachauswahl) Optionen: „Grauer Listen-Link“ / „Liste im neuen Tab“ / „CV-Check“ / „Nichts heute“. Antwort: „Grauer Listen-Link, Liste im neuen Tab“. Dazu Nutzer im Wortlaut (Screenshot Hand-Liste, „Keine verlässlichen Einträge erkannt“): „Hier hat etwas nicht geklappt. Fix das“ → Blockformat-Erkennung ohne KI + Tageslimit-Meldung, mit in denselben PR genommen.
- **Q477** (03.12. abends) PR #26 (graue Einträge, neuer Tab, Blockformat, Tageslimit-Meldung; CI grün) in main übernehmen? Optionen: „Übernehmen (Empfohlen)“ / „Noch nicht“. Antwort: „Übernehmen (Empfohlen)“ → Merge 735162a, Vercel live „Deployment has completed“.
- **Q478** (03.12. abends) Nutzerfrage im Wortlaut: „Aber ich habe ehrlich gesagt über 200 Firmen hier eingefügt. Könnte das ein Problem sein? Ich möchte nicht immer zählen …“ → Antwort Claude: kein Problem; Ränge über 200 werden übersprungen (`web/lib/listen-speichern.ts`), ohne Nummern zählt die Reihenfolge und nach 200 wird abgeschnitten; Teilen erst ab 200.000 Zeichen. Keine Optionen (reine Auskunft).
- **Q479** (03.12. nach /clear) Fix Blockformat (Zweig `live-bloecke`, b6c8440; lokal tsc, 639 Tests, Build grün) hochladen und PR öffnen? Optionen: „Ja, hochladen (Recommended)“ / „Nein, noch warten“. Antwort: „Ja, hochladen (Recommended)“ → PR #27.
- **Q480** (03.12. nach /clear) PR #27 (CI grün: Website/Python offline, Vercel-Vorschau) in main übernehmen? Optionen: „Übernehmen (Recommended)“ / „Noch nicht“. Antwort: „Übernehmen (Recommended)“ → Merge 93fa6d2, Vercel live „Deployment has completed“.
- **Q481** (03.12. spät) Nach erneutem Fehlschlag einer Hand-Liste: Woher echte Beispiel-Layouts für die Listen-Erkennung? Optionen: „Meine Kopien (Recommended)“ / „Einmal per GitHub abrufen“ / „Nur aus deinem Wissen“. Antwort (Freitext): Nutzer kopiert die Listen in den Chat, Claude wertet sie aus. Wortlaut und Details nur im privaten Repo.
- **Q482** (03.12. spät) Ablauf Hand-Listen über den Chat, ohne Code-Umbau? Optionen: „Ja, so machen (Recommended)“ / „Zusätzlich Code robuster“. Antwort: „Ja, so machen (Recommended)“. Details nur im privaten Repo.
- **Q483** (03.12. spät) Hand-Liste ohne Ränge scheitert in der Vorschau („Keine verlässlichen Einträge“, Groq-Weg). Optionen: „Regel für alphabetische Namenslisten (Recommended)“ (kleine Code-Änderung: reine, alphabetische Namenszeilen ab 10 direkt ohne Groq und ohne Rang; eigener PR) / „Erst nochmal versuchen“ / „In kleinen Teilen einfügen“. Antwort: „Regel ohne KI (Recommended)“.
- **Q484** (03.12. spät) Zweig `live-namensliste` (c802757, 640/640 Tests) hochladen und PR öffnen? Optionen: „Ja, hochladen (Recommended)“ / „Noch nicht“. Antwort: „Ja, hochladen (Recommended)“. → PR #28, alle Prüfungen grün.
- **Q485** (03.12. spät) PR #28 übernehmen (Merge, danach live)? Optionen: „Übernehmen (Recommended)“ / „Noch nicht“. Antwort: „Übernehmen (Recommended)“.
- **Q486** (03.12. spät, nach /clear) Weiter mit der nächsten Hand-Liste? Empfehlung: einfügen. Optionen: „Nächste Liste einfügen (Recommended)“ / „Keine weitere Liste heute“. Antwort: „Nächste Liste einfügen (Recommended)“.
- Nutzer danach: „Irgendwas ist falsch auf der Website. Da ist nichts ausgegraut und es steht nirgendwo, dass eine Liste schon eingefügt wurde“ / „Siehst du aber, dass ich schon 3 Listen eingefügt habe?“. Befund (Sicherung 04.12. per Hand gestartet): 3 Hand-Ausgaben gespeichert, sichtbar, passend zu ihren Links; Grau war live, aber der Einfügen-Link stand weiter dahinter.
- **Q487** (04.12. ~00:00) Wo fehlt „eingetragen“? Optionen: „Oben im Menü Ranglisten“ / „Woanders“. Antwort: „Ich sehe es doch. Ich habe das eingetragen übersehen, weil da erwartet habe, wo sonst "Diese Liste einfügen" steht. Das macht ja keinen Sinn, dass ich die Liste einfügen kann, wenn sie eingentlich schon eingefügt ist“.
- **Q488** Was steht bei eingetragener Liste statt „Diese Liste einfügen ↗“? Empfehlung: „✓ eingetragen“ ohne Link. Optionen: ohne Link / „✓ eingetragen“ + kleiner Link „erneut einfügen“. Antwort: „„✓ eingetragen“ ohne Link (Recommended)“.
- Nutzer: „Wir machen morgen weiter mit den nächsten Listen. Passe das mit dem Link ein und arbeite im Anschluss das nächste Arbeitspaket ein“ und „Du kannst weiter machen mit den nächsten 3 Arbeitspaketen. Stell mir jetzt schon die Fragen, die du dafür brauchen könntest. Ich werde für die nächsten Stunden nicht am Laptop sein, möchte aber, dass du arbeitest in der Zwischenzeit“.
- **Q489** Link-Änderung live bringen, während der Nutzer weg ist (Zweig aus main, PR, Merge nur bei grünen Prüfungen)? Optionen: „Ja, bei Grün mergen (Recommended)“ / „Nur PR, Merge später“ / „Noch nicht hochladen“. Antwort: „Ja, bei Grün mergen (Recommended)“.
- **Q490** Phase 5 Task 6/7 lokal vor Abnahme der Groq-Probe bauen? Optionen: „Ja, lokal vorbauen (Recommended)“ / „Erst nach der Probe“. Antwort: „Ja, lokal vorbauen (Recommended)“.
- **Q491** Filter Kundenbranche: Stellen von Nicht-Beratungen? Empfehlung: „Fallen raus“. Optionen: „Fallen raus (Recommended)“ / „Bleiben sichtbar mit Hinweis“. Antwort: „Bleiben sichtbar mit Hinweis“ (also `f_kundenbranche` = null/keine Angabe für Nicht-Beratungen).
- Nutzer (04.12., mit Screenshots „Nach Rangliste“ und „Empfohlen“): „Das sieht kacke aus. Die ausgeklappten Stellen sollen so aussehen wie auf der Startseite bei Empfohlen. Außerdem habe ich zwar gesagt, dass die genaue Stelle im Ranking nicht angezeigt werden soll, ich meinte damit aber die Anzeige bei einzelnen Positionen bei Empfohlen. Wenn ich nach Rankings filter, und dort dann auf DAX klicke, möchte ich die auch sortieren können und sehen, ob Siemens auf der 1 oder auf der 200 im DAX ist“. Befund: `data/ranglisten/dax.json` (Wikidata) hat nur Mitglieder, `rang` überall null → Stufe „Top 200“.
- **Q492** Indizes ohne Platz: wonach ranken? Optionen: „Börsenwert aus Wikidata (Recommended)“ / „Keine Plätze bei Indizes“. Antwort: „Börsenwert aus Wikidata (Recommended)“.
- **Q493** Stellen unter einer Firma in „Nach Rangliste“: Optionen: „Wie Empfohlen, ohne Doppeltes (Recommended)“ / „Exakt wie Empfohlen“. Antwort: „Exakt wie Empfohlen“.
- **Q494** Ranglisten-Ansicht-Änderungen bei Grün selbst live bringen? Optionen: „Ja, bei Grün mergen (Recommended)“ / „Nur PR, Merge später“. Antwort: „Ja, bei Grün mergen (Recommended)“.
- Nutzer (04.12., zum Einrichtungs-Absturz 409): „Wenn du sicher bist, dass alles behoben ist, dann darfst du hochladen. Das darf aber nicht wieder vorkommen“ → PR #31 (zusätzlich Einzelfirmen-Fehler überspringen).
- Nutzer (04.12.): „Mein Limit für den Nachtlauf ist auf 75min gesetzt worden. Ich möchte, dass du prüfst, ob hier noch Optimierungsbedarf ist. Bei 10 Firmen pro Nacht werden wir ja erst in 6 Monaten fertig. Können wir den Lauf vllt. mehrmals am Tag schedulen? Macht das Sinn?“
- **Q495** PR #30 (Paket B) in main übernehmen? Optionen: „Ja, übernehmen (Empfohlen)“ / „Nein, erst selbst ansehen“. Antwort: „Ja, übernehmen (Empfohlen)“ → Merge d01bcd8. (Der Auto-Modus hatte den Merge auf Grundlage von Q494 blockiert.)
- **Q496** PR #31 (Einrichtung 409) bei Grün übernehmen? Optionen: „Ja, bei Grün übernehmen (Empfohlen)“ / „Nein, erst selbst ansehen“. Antwort: „Ja, bei Grün übernehmen (Empfohlen)“ → Merge 7a1b51b.
- **Q497** Nachtlauf (~10 Firmen/Nacht): Optionen „Verworfene merken (Empfohlen)“ / „Nur Zeitgrenze erhöhen“ / „Mehrmals am Tag laufen“. Antwort (Freitext): „Ich möchte die Hintergründe und Optionen besser verstehen“ → Erklärung mit Zahlen im Chat.
- **Q498** Industrie-Fassung der Liste 4 als Link (Adresse per Websuche nicht gefunden): Optionen „Ich schicke dir den Link“ / „Liste direkt einfügen“ / „Später“. Antwort: „Später“.
- **Q499** Nachtlauf, Weg nach Erklärung: Optionen „A + B als Sofort-Schritt (Empfohlen)“ / „Nur A“ / „Nur B“ / „Mehrere Läufe pro Tag“. Antwort: „A + B als Sofort-Schritt (Empfohlen)“ → B: Firmen-Budget 75 → 180 Min., Workflow-Grenze 180 → 330 Min.; A: verworfene Sitemap-Seiten merken (Paket mit Plan, Migration), danach Budget zurück.
- **Q500** PR #32 (Budget 180/330 Min.) bei Grün übernehmen? Optionen: „Ja, bei Grün übernehmen (Empfohlen)“ / „Nein, erst selbst ansehen“. Antwort: „Ja, bei Grün übernehmen (Empfohlen)“.
- Nutzer (04.12., nach Q500): „Warum hatten wir uns davor auf 75min geeinigt?“ → Claude: Q448 entschied nur „Zeitbudget statt höheres Limit“; die Zahl 75 hat Claude selbst gewählt (180 − Rest nach dem Abruf, bisher < 45 Min.), unter der falschen Annahme, der Rückstand sei einmalig und baue sich in wenigen Tagen ab.
- **Q501** (04.12.) Paket A „verworfene Sitemap-Seiten merken“: Entwurf (Migration 034, 30 Tage überspringen, Netzfehler weiter täglich, Budget erst nach Lauf mit „verschoben: 0“ zurück auf 75) – Optionen „Passt so (Empfohlen)“ / „Kürzer merken (7 Tage)“ / „Länger merken (90 Tage)“. Antwort: „Passt so (Empfohlen)“. Entwurf: `docs/superpowers/specs/2026-12-04-verworfene-sitemap-seiten-design.md`.
- **Q500a** (04.12.) Hand-Listen 4–7 gespeichert? Antwort: „Ja, alle gespeichert“.
- **Q502** (04.12.) Paket A: Plan `docs/superpowers/plans/2026-12-04-verworfene-sitemap-seiten.md` umsetzen – Optionen „Selbst, Prüfung am Ende (Empfohlen)“ / „Helfer je Schritt“ / „Erst Plan selbst lesen“. Antwort: „Helfer je Schritt“ (= Plan freigegeben, subagent-driven).
- **Q503** (04.12.) Paket A fertig geprüft (Endprüfung + Nachprüfung sauber): Zweig `live-verworfene` hochladen + PR nach main? Optionen „Ja, hochladen + PR (Empfohlen)“ / „Noch nicht“. Antwort: „Ja, hochladen + PR (Empfohlen)“.
- **Q504** (04.12.) PR Paket A bei grüner CI selbst mergen? Optionen „Ja, bei Grün mergen (Empfohlen)“ / „Erst nach Rückfrage“. Antwort: „Ja, bei Grün mergen (Empfohlen)“.
- Nutzer (04.12., nach /clear): „Was kannst du sonst noch abarbeiten?“
- **Q505** (04.12.) Was parallel zum laufenden Klicktest? Optionen „Doku 11b/11c (Empfohlen)“ / „Groq-Probe vorlegen“ / „Phase 5 Task 6/7 beginnen“ / „Nichts, nur warten“. Antwort: „Doku 11b/11c (Empfohlen)“.
- Nutzer (04.12.): „Kannst du parallel auch weitere Arbeitspakete beginnen, für die du mich nichts brauchst?“ → Claude: Recherche-Helfer für Task 0 von Phase 3 (Limited Use) und Pendelzeit (Fahrplanlizenz, Nominatim, Wikidata) gestartet; Phase 5 Task 6/7 zurückgestellt, weil Hand-Listen Vorrang haben.
- Nutzer fügte vier Hand-Listen ein (Inhalte und Namen nur privat, `jobradar-privat/docs-privat/linksammlung-plan.md` Teil D, Listen 10–13).
- **Q506** (04.12.) Hand-Link 1 hat eine ältere, fehlerhafte Ausgabe; alte Einträge per SQL löschen, damit die neue speicherbar wird? Optionen „Ja, alte löschen (Empfohlen)“ / „Nein, Link 1 so lassen“. Antwort: „Ja, alte löschen (Empfohlen)“.
- **Q507** (04.12.) Die obersten Plätze der alten Ausgabe vorne ergänzen? Optionen „Ja, ohne die insolvente Firma (Empfohlen)“ / „Nein, nur neue Kopie“ / „Ja, alle 10“. Antwort: „Ja, ohne die insolvente Firma (Empfohlen)“ (Wortlaut der Option enthielt den Firmennamen, hier geschwärzt).
- **Q508** (04.12.) Hand-Liste Link 3 vollständig? Optionen „Vollständig“ / „Unvollständig, ich reiche nach“. Antwort: „Vollständig“.
- Nutzer (04.12.): „Schreibe eine Liste aller offenen Arbeitspakete und erarbeite einen Plan, was davon du parallel abarbeiten kannst. Version 1 hat prio, aber es ist auch okay schon Funktionen für Version 2 zu erarbeiten, wenn sich einiges aus Version1 nicht parallelisieren lässt“ → Claude: Liste V1-1…V1-11, V2-1…V2-3, Spuren A (Phase 5), B (Studiums-Regel P41 → Pendelzeit RAPTOR), C (Linksammlung Teil B, privates Repo), D (SmartRecruiters-Prüfung); 6b-Reste und P22 nach Spur A (gleiche CSS-Datei).
- **Q509** (04.12.) Welche Spuren jetzt parallel starten (Mehrfachauswahl: B / C / D)? Antwort (Freitext): „Frag mich gleich nach dem Clear Befehl nochmal“.
- Nutzer (04.12., nach /clear): „Warum has du nicht die Handover Datei gelesen“ → Claude: zuerst im falschen Checkout `jobradar` gesucht (veraltete HANDOFF vom 03.12.) und STATUS vor HANDOFF geöffnet; danach `jobradar-entwurf/HANDOFF.md` vollständig gelesen, nichts geändert.
- **Q510** (04.12., Wiederholung von Q509 nach /clear) Welche Zusatzspuren parallel zu Spur A? Optionen „B: Studium + Pendelzeit“ / „C: Linksammlung Teil B“ / „D: SmartRecruiters-Prüfung“ / „Keine Zusatzspur“ (Mehrfachauswahl, keine Empfehlung). Antwort: „B: Studium + Pendelzeit, C: Linksammlung Teil B, D: SmartRecruiters-Prüfung“.
- **Q511** (04.12.) Nach Transitous-Recherche (nur Websuche: one-to-all vorhanden, arriveBy/MVV-Abdeckung ungeklärt, nicht-kommerziell/„best effort“, Kontakt im User-Agent Pflicht): Pendelzeit bei eigener Rechnung (DELFI + RAPTOR, Q208) bleiben oder Transitous erst per GitHub-Actions-Probe testen? Optionen „Eigene Rechnung (Empfohlen)“ / „Erst Transitous testen“. Antwort: „Eigene Rechnung (Empfohlen)“. Transitous nur als späterer Gegencheck (Backlog).
- **Q512** (04.12., Brainstorming Spur C) Teil C (Listen-Prüflauf): Namensprüfung läuft schon im Chat – wie viel noch bauen? Optionen „Nur Websites + Übersicht (Empfohlen)“ / „Teil C komplett“ / „Nur die Übersicht“ / „Teil C streichen“. Antwort: „Nur Websites + Übersicht (Empfohlen)“. Dazu Claude-Befunde (noch ohne Nutzerantwort): Telegram-Secrets fehlen in beiden Repos (To-do 42); „Tabelle ersetzen“ (privater Plan Teil B) würde `hand-link-<id>`-Zuordnung zerstören → Links aktualisieren statt ersetzen (Claudes Vorschlag); Reihenfolge erst B, dann C.
- Nutzer (04.12., nach Q512): „Im Nachgang müssen alle offenen Karriereseiten aber wieder gefunden werden“ → Claude: öffentlich 180 Firmen „Karriereseite nicht gefunden“, 12 „keine Website bekannt“ (companies.csv main), dazu private Hand-Listen-Firmen; Nachteinrichtung versucht solche erst sonntags/nach 30 Tagen erneut.
- **Q513** (04.12.) Was soll der Prüflauf (Teil C) suchen? Optionen „Website + Karriereseite (Empfohlen)“ / „Nur Website, Rest wie heute“ / „Erst die 180 einmalig“. Antwort: „Website + Karriereseite (Empfohlen)“ (Websuche auf GitHub, nur eindeutige Treffer, danach Firma für die nächste Nacht zum Einrichten freigeben; ≈ 200 Firmen einmalig, danach nur neue).
- Nutzer (04.12.): „Sei kreativ bei der Suche nach Karriereseiten. Durchsuche dazu alle Links von gefundenen Karriereseiten nach Regelmäßigkeiten und finde Lösungen wenn du feststeckst. Das kriegst du hin!“ → Claude: Offline-Musteranalyse der 233 aktiven `careers_url` (companies.csv main): 145 Subdomain (jobs. 70, careers. 55, karriere. 7, career. 6), 57 fremde Domain (`<marke>.jobs`, `jobs.<marke>`, `<marke>-jobs.com`, `jobs-<marke>.com`, Konzern-/`-group`-Domains, ATS), 31 Pfad auf der Website; 217 über Sitemap-Adapter. Offen 180, davon 21 DAX/MDAX; vermutete Ursachen: Karriere auf anderer Endung/Marke als die Website, unbekannte JS-Bewerbersysteme, Marken-Domains.
- **Q514** (04.12.) Wie soll Teil C offene Karriereseiten finden? Optionen „Stufen: Regeln → Diagnose → Claude (Empfohlen)“ / „Direkt Claude-Websuche für alle“ / „Nur Regeln + Diagnose“. Antwort: „Stufen: Regeln → Diagnose → Claude (Empfohlen)“.
- Nutzer (04.12.): „Ich muss wissen, was ich in welche liste eintragen muss. Das muss unmissverständlich sein.“ → Claude: Zuordnung mit exakten Link-Titeln, je Liste eine Datei mit dem Link-Titel als Namen.
- **Q515** (04.12., Brainstorming Spur C, Teil B) Wie soll ein Link auf Admin → Ranglisten aussehen, wenn der Monatslauf eine neue Ausgabe gefunden hat? Optionen „Gelb + Text ‚Neue Ausgabe – eintragen‘ (Empfohlen)“ / „Rot + Text“ / „Nur Text, keine Farbe“. Antwort: „Gelb + Text (Empfohlen)“.
- **Q516** (04.12., Brainstorming Spur C, Teil B) Was soll passieren, wenn der Monatslauf nicht sicher erkennt, ob eine Ausgabe neu ist? Optionen „Eigene Markierung ‚Bitte prüfen‘ + Telegram (Empfohlen)“ / „Nichts markieren, nur Telegram“ / „Wie neue Ausgabe behandeln“. Antwort: „Wie neue Ausgabe behandeln“ (nicht die Empfehlung: im Zweifel gelb „Neue Ausgabe – eintragen“; das Risiko, eine alte Ausgabe doppelt einzutragen, nimmt der Nutzer in Kauf).
- **Q517** (04.12., Brainstorming Spur C, Teil B) Bauweg für die Markierung? Optionen „Kleine Datenbank-Ergänzung (Empfohlen)“ (zwei Spalten an `stoebern_links`: gefundenes Jahr und Datum des Funds; gelb, bis eine Ausgabe dieser Liste nach dem Fund gespeichert ist; Links je Nummer aktualisieren statt Tabelle ersetzen) / „Ohne Datenbank-Änderung“ (nur neue Adresse eintragen; gelb, wenn die gespeicherte Ausgabe eine andere Adresse hat; erkennt Seiten mit gleicher Adresse und unsichere Fälle nicht, widerspricht Q516). Antwort: „Kleine DB-Ergänzung (Empfohlen)“.
- **Q518** (04.12., Spur C) Entwurf `docs/superpowers/specs/2026-12-04-linksammlung-pruefung-design.md` freigeben? Optionen „Freigeben (Empfohlen)“ / „Änderungen nötig“. Antwort: „Freigeben (Empfohlen)“ (umfasst Claudes fünf genannte Entscheidungen: Jahreszahl im Titel tauschen, Lauf ohne Telegram grün, private Firmen im Sonntagslauf, eigene Diagnose-Spalte, eigener Suchlauf mit PR für öffentliche Firmen).
- Claude (04.12., nach Q518, eigene Entscheidung, Speicherort): Diagnose nicht als `companies`-Spalte, sondern eigene Admin-Tabelle `firmen_diagnose`, weil angemeldete Nutzer `companies` ganz lesen dürfen (Freunde sähen sie). Für den Nutzer ändert sich nichts.
- **Q519** (04.12., Spur C) Bauplan `docs/superpowers/plans/2026-12-04-linksammlung-pruefung.md` freigeben, und wie bauen? Optionen „Freigeben, mit Helfern (Empfohlen)“ / „Freigeben, Claude baut selbst“ / „Änderungen nötig“. Antwort: „Freigeben, mit Helfern (Empfohlen)“.
- Nutzer (04.12.): „Immer wenn ich in Zukunft sage, bereite einen Clear-Befehl vor, muss festgeschrieben sein, dass nichts vorzeitig beendet wird und alles, was potenziell vorzeitig beendet wird, genauso dokumentiert wird. Aber generell, wenn ich sage Clear vorbereiten, soll erstmal nichts beendet werden.“ → Claude: als dauerhafte Regel im Claude-Memory abgelegt (`clear-vorbereiten`).
- **Q520** (04.12., Spur C, Task 0) Websuche-Probe `websuche-probe.yml` ins private Repo hochladen und einmal starten? Hintergrund: lokal liegen dort 19 noch nie hochgeladene Doku-Commits (Hand-Listen, Teil D); Empfehlung lädt nur die Probe hoch. Optionen „Nur die Probe hochladen (Empfohlen)“ / „Probe und die 19 Commits hochladen“ / „Noch nicht“. Antwort: „Nur die Probe hochladen (Empfohlen)“.

## Q407–Q410 – 2026-12-02 (Claude)

- **Q407** Lauf-Fix (gemeinsame Portale überspringen) hochladen? Optionen: „Ja, hochladen (Recommended)“ / „Lieber #6 rückgängig machen“. Antwort: „Ja, hochladen (Recommended)“. PR #10, vom Nutzer übernommen („PR10 ist übernommen“).
- **Q408** Verbrauchsanzeige? Nutzerwunsch im Wortlaut: „Kannst du das einarbeiten? Extension für die VS-Code-Statusleiste … „Claude Usage Bar“ …“. Optionen: „Eigenes kleines Skript (Recommended)“ / „Claude Usage Bar trotzdem“ / „Gar nicht“. Antwort: „Eigenes kleines Skript (Recommended)“. Umgesetzt in `~/.claude/claude-verbrauch.ps1` + `statusLine` in `~/.claude/settings.json` (außerhalb des Repos).
- **Q409** Weiter mit den 377 Adressen? Antwort: „Ja, weitermachen (Recommended)“.
- **Q410** Geprüfte Karriereseiten (364 + 112 Websites) hochladen? Optionen: „Ja, hochladen (Recommended)“ / „Erst Liste ansehen“. Antwort: „Ja, hochladen (Recommended)“. PR #11, vom Nutzer übernommen („PR11 ist übernommen“).
- **Q411** Nutzerfrage im Wortlaut: „Muss ich die Firmen immer manuell freigeben oder kannst du das automatisch einrichten?“ Frage: Nächtliche Firmen-Vorschläge künftig automatisch übernehmen (ändert Q299)? Optionen: „Automatisch mit Prüfungen (Recommended)“ / „Wie bisher von Hand“. Antwort: „Automatisch mit Prüfungen (Recommended)“. Umgesetzt als PR #12 (Offline-Tests + `scraper/uebernahme.py`, sonst Kommentar und offen); dazu wöchentliche Claude-Stichprobe auf falsche Tochterfirmen. Code-Vorschläge weiter nur durch den Nutzer.

## Q402–Q406 – 2026-12-01 (Claude, nach Prüfung der Codex-Commits 28.–30.11.)

- **Q402** Graphify-Claude-Einstieg kürzen, sodass er nur auf `docs/graphify.md` zeigt? Optionen: „Ja, kürzen (Recommended)“ / „So lassen“. Antwort im Wortlaut: „Ja, kürzen (Recommended)“. Umgesetzt (Commit 0cc8390 auf `entwurf-ui`).
- **Q403** Soll „Rückgängig“ automatisch gesetzten Bewerbungsweg/Starttermin mit zurücksetzen? Optionen: „Ja, mit zurücksetzen (Recommended)“ / „Nein, stehen lassen“. Antwort: „Ja, mit zurücksetzen (Recommended)“. Umgesetzt (0cc8390), nur bei exakt automatisch eingesetztem Wert.
- **Q404** Nächster Schritt? Erste Antwort: „Gemeinsame MWG-Durchsicht (Recommended)“. Danach Nutzerfrage im Wortlaut: „Was ist der Stand mit allen Karriereseiten der Firmen? Wie viele können wir nutzen und wie viele fehlen noch?“ und erneute Frage (Karriereseiten-Übernahme empfohlen / MWG / Nachtlauf prüfen). Antwort: „Erst Karriereseiten-Übernahme (Recommended)“. MWG-Durchsicht bleibt offen.
- **Q405** Vorschlag #6 jetzt übernehmen, obwohl 7 Konzerne vorerst nur ein Tochterportal haben? Optionen: „Ja, jetzt übernehmen (Recommended)“ / „Erst nach der Korrektur“. Antwort: „Ja, jetzt übernehmen (Recommended)“. Erledigt: PR #6 gemergt, Merge-Commit 45a9554.
- **Q406** Korrektur-Vorschlag (Code „Korrekturen sofort prüfen“ aus 321eee0 + 7 Konzern-Karriereseiten) auf frischem Zweig ohne alte private Commits hochladen? Optionen: „Ja, hochladen als Vorschlag (Recommended)“ / „Nein, noch nicht“. Antwort: „Ja, hochladen als Vorschlag (Recommended)“. Erledigt: PR #9 (Zweig `korrektur-karriereseiten-2026-12-01`, Commit de7280d); Übernahme durch den Nutzer offen. Berührt P35 nicht, weil nur dieser eine Commit auf `origin/main` aufsetzt.

## Q-Codex-MWG-Gemeinsam-Morgen – 2026-11-30

- Nutzerauftrag im Wortlaut: „Halte das fest, ich möchte, dass Claude das morgen nochmal gemeinsam mit mir durchgeht: Die Website wurde dabei nicht umgebaut; eine messbare Verbesserung ist noch nicht nachgewiesen. Die Skill-Erkennung in frisch gestarteten Agentensitzungen wurde nicht geprüft.“
- Als offene gemeinsame Claude-/Nutzer-Durchsicht für **01.12.2026** in STATUS/HANDOFF vorgemerkt. Beide Aussagen bleiben unverändert offene Prüfgrenzen: konkreten Website-Nutzen/Nachweis besprechen und Skill-Erkennung samt sicherem Aufruf in neuen Claude-/Codex-Projektsitzungen prüfen. Keine heutigen Prüfergebnisse, automatische Erinnerung oder UI-Umsetzung daraus ableiten.

## Q-Codex-Modern-Web-Guidance – 2026-11-30

- Nutzerfrage im Wortlaut: „Was ist mit dem Skill modern-web-guidance von Google Chrome? Würde er für mein Projekt Sinn ergeben? Gibt es überschneidungen mit anderen aktiven Skills bzw. Widersprüche?“
- Bedingter Auftrag im Wortlaut: „Wenn der Skill Sinn macht, installiere ihn für Claude und Codex, prüfe aber vorher ob es Sinn macht und mein Projekt bzw. die website verbessert“.
- Vorprüfung: sinnvoll als gezielte technische Browser-/Kompatibilitätsreferenz für anstehende Formulare/Filter und vorhandene Dialoge. Überschneidungen und Konflikte werden dokumentiert; keine pauschale Modernisierung oder bereits gemessene Verbesserung behaupten. Installation für beide Agenten einschließlich passender Projektregeln durch Auftrag autorisiert. Bestehende eigene native Dialoge sind bereits modern; Empfehlung ist Ergänzung bei konkreten Änderungen, kein Neuaufbau.
- Ergebnis: für beide Agenten installiert, Überschneidungen/Vorrangregeln in `docs/modern-web-guidance.md` und beiden Regeldateien festgehalten. Standardtelemetrie vor Ausführung erkannt und abgeschaltet; geprüfter lokaler Einstieg ohne Netz, nur Suche/Abruf/Katalog. Kein API-Schlüssel, Konto oder zusätzliche Browserinstallation nötig. Kein Produktcode durch diesen Auftrag verändert; Dialog-Backdrop-Scrollen als noch unbestätigten späteren Prüfpunkt dokumentiert.

## Q-Codex-Graphify – 2026-11-30

- Nutzerfrage im Wortlaut: „Macht der Github Skill Graphify Sinn für mein Projekt?“ Empfehlung: begrenzter lokaler Codegraph für Navigation und Änderungsfolgen; HANDOFF und echte Prüfungen bleiben erforderlich. Keine gemessene Zeit-/Tokenersparnis behauptet.
- Nutzerauftrag im Wortlaut: „Installieren und festhalten, dass das genutzt werden soll, sowohl für Claude als auch Codex.“ Paketinstallation und entsprechende Projektregeln ausdrücklich autorisiert; keine zusätzliche Freigabefrage erforderlich.
- Zusatzfrage im Wortlaut: „Was brauche ich dafür noch, um das effektiv nutzen zu können? Muss ich etwas installieren, damit ich auch diese Graphischen Zusammenhänge sehe?“ Umgesetzt: erste lokale HTML-Codekarte, Browserzugang und sichere Aktualisierung dokumentiert. Keine Zusatzsoftware nötig: `graphify-out/graph.html` in vorhandenem Browser öffnen. Keine externe Dokumenten-KI oder neuen Konten beauftragt. Projektskills im nächsten Turn bzw. neuer Projektsitzung verwenden; natürliche Aufgabenstellung genügt, Befehle muss der Nutzer nicht lernen.

## Q-Codex-Übergabe-Aktualität – 2026-11-30

- Nutzer fragt zur Rückversicherung im Wortlaut: „Die aktuellen Infos sind aber enthalten“.
- Bestätigt nach vollständigem Lesen von `HANDOFF.md` und aktuellem Git-Abgleich: aktueller Stand von 11a/Erweiterung 0.2.0, Nr. 14/Firmenkacheln/Handlisten, Nutzerbestätigung 029/030, ausdrückliche offene Claude-Nachprüfung Workday/SmartRecruiters, bestandene künstliche Prüfungen und Grenzen, CSV-Korrekturen, Veröffentlichungshalt P35 und nächste Schritte enthalten. Keine neue Anforderung oder Funktionsfreigabe; offene Abnahmen bleiben offen.

## Q-Codex-Persistente-Übergabe – 2026-11-30

- Nutzer übergibt einen vollständigen englischen Ausführungsauftrag als Textanhang, beginnend im Wortlaut: „Establish a mandatory, persistent, and tool-independent session handoff protocol for this project.“ Abschließende Aufforderung im Wortlaut: „Do not merely acknowledge or summarize these instructions. Implement them in the project files.“ Diese Zitate sind Auszüge, keine behauptete vollständige Wiedergabe.
- Beauftragt: bestehende `AGENTS.md`/`CLAUDE.md` ohne Verlust alter Regeln ergänzen und gemeinsame `HANDOFF.md` mit den sechs fest benannten Abschnitten erstellen. Gilt ab sofort für aktuelle/zukünftige Sitzungen und beide Agenten. Vollständige Startlektüre nach Reset/Wechsel, Abgleich mit Code/Git, Fortsetzung der autorisierten nächsten Aktion, unmittelbare Aktualisierung nach jedem wesentlichen Schritt einschließlich Fehlern/Tests/Anforderungsänderungen, Kontrolle vor jeder finalen Antwort. Keine Abhängigkeit von Gesprächshistorie/Automatik, keine erneute Nachfrage nach schon dokumentierten Informationen. Kompakte konsolidierte Fakten mit Zeit/Zweig/Agent, genauen Dateien, Entscheidungen/Gründen, Fehlversuchen und nächsten Schritten; Geheimnisse ausgeschlossen, neueste explizite Nutzeranweisung und tatsächlicher Stand maßgeblich.
- `CLAUDE.md`-Änderung ist hier ausdrücklich verlangt und damit autorisiert; keine zusätzliche Bestätigung erforderlich. Umsetzung im Projektstamm des allein erlaubten Checkouts `jobradar-entwurf`. Bestehende Freigaben/Haltepunkte bleiben, keine Autorisierung für neue Funktionspakete, Live-Aktionen oder Veröffentlichung.

## Q-Codex-Zeitprognose – 2026-11-30

- Nutzerfrage im Wortlaut: „Wenn wir in dem Tempo weiter arbeiten wie zuvor, wann ist alles geplante umgesetzt?“
- Einschätzung anhand aktueller Warteschlange/STATUS: Version 1 grob 7.–14.12.2026, konkret geplanter Gesamtumfang einschließlich Version 2 grob 21.12.2026–11.01.2027; etwa 35–60 produktive Agentenstunden plus 5–10 Stunden Nutzermitwirkung. Annahme aus bisheriger Planung: ungefähr vier produktive Agentenstunden je Werktag, zeitnahe Claude-Abnahmen und keine wesentliche Umfangserweiterung. Schätzung, keine Zusage oder gemessene Durchsatzrate. Unausgearbeitete Backlog-Ideen nicht abschließend schätzbar; Workday/SmartRecruiters-Verfügbarkeit bleibt prüfungsabhängig. Keine neue Bau-/Veröffentlichungsfreigabe daraus ableiten.

## Q-Codex-11a-Claude-Nachprüfung – 2026-11-30

- Nutzerauftrag im Wortlaut: „Halte die unabhängige Prüfung von Workday und Smartrecruiters als offenes To Do für Claude fest. Ich möchte, dass er das erneut verifiziert“.
- Verbindlich offen festhalten: Claude soll beide Systeme erneut und unabhängig anhand aktueller Arbeitgeberformulare und dort geltender Bedingungen prüfen und je System ein belegtes Ergebnis dokumentieren. Codex' Vorprüfung bleibt Vorarbeit; die erneute Prüfung ist nicht erledigt. Bis zum Ergebnis beide Systeme gesperrt lassen. Keine eigene erneute Recherche oder Freigabe durch diesen Dokumentationsauftrag.

## Q-Codex-11a-Erweiterung – 2026-11-30

- Nutzerauftrag im Wortlaut: „Weiter mit rweiterung zum Ausfüllen und Claudes Formularprüfung.“
- Fortsetzung von Nr. 11a mit Tasks 0/6–8 freigegeben. Codex führt die öffentlich mögliche Vorprüfung selbst durch, ohne sie als bereits durch Claude erledigte unabhängige Abnahme auszugeben. Recherche über bereitgestellte Websuche, keine Firmenabrufe von der Nutzer-IP, keine Konten/Anmeldungen/Formulareingaben.
- Spätere Nutzerbestätigung im Wortlaut: „Continue“. Laufende Erweiterungs-/Prüfarbeiten fortsetzen; kein Wechsel zum nächsten Warteschlangenpaket oder Veröffentlichung daraus ableiten.
- Erweiterung gemäß freigegebenem Plan lokal bauen und mit künstlichen Formularen prüfen, ohne neues Paket (Chrome statt jsdom). Öffentliche Bedingungen und beobachtete Merkmale von unbelegten Punkten trennen; Systeme mit ausdrücklichem Verbot oder unzureichender Grundlage nicht als freigegeben ausgeben. Kein Push/Merge, echte Nutzerdaten oder tatsächliche Bewerbung; Migration 030 nicht erneut anfordern.

## Q-Codex-11a-weiter – 2026-11-30

- Nutzerauftrag im Wortlaut: „Arbeite weiter“.
- Nr. 11a innerhalb der erteilten Paketfreigabe fortsetzen: eigene Website-Schnittstellen, Profilwerte/Konto-Merker und Bewerbungsvorbereitung (Tasks 3–5). Keine erneute Startfrage; Migration 030 ist laut Nutzer eingespielt.
- Claudes Task 0 bleibt Voraussetzung der systemspezifischen Adapter, nicht der unabhängig prüfbaren Website-Bausteine. Keine Freigabe echter Formulartests, neuer Pakete, Erweiterungsrechte oder Veröffentlichung daraus ableiten. Bestehende Firmen-CSV-Änderungen erhalten.

## Q-Codex-030-eingespielt – 2026-11-30

- Nutzermeldung im Wortlaut: „030 ist drin“.
- Migration 030 als laut Nutzer eingespielt vermerken. Keine eigene Live-Prüfung, keine bestätigte isolierte SQL-/RLS-Abnahme oder Wiederholbarkeitsprüfung daraus ableiten. Kein erneutes Einspielen verlangen.
- Paket 11a bleibt unvollständig; konkrete Adapterfreigaben und Formularmerkmale aus Claudes Task 0 fehlen weiterhin. Meldung ersetzt weder diese Prüfung noch Freigaben für Veröffentlichung oder echte Formulartests.

## Q-Codex-Naechstes-Paket – 2026-11-30

- Nutzerauftrag im Wortlaut: „Du kannst schonmal am nächsten Arbeitspaket arbeiten. Claude macht das morgen erst“.
- Nächstes Baupaket Nr. 11a (Bewerben-Helfer), keine erneute Startfrage. Lokal sichere, unabhängige Grundlagen vorziehen; Veröffentlichung/Metadaten von Nr. 14 bleiben bei Claude. Task 0 mit konkreten Freigaben/Formularmerkmalen der fünf Systeme fehlt weiterhin, systemspezifische Adapter werden nicht als freigegeben behandelt.
- Migrationsnummer 024 ist inzwischen durch CV-Einwilligung belegt; für Bewerben-Helfer nächste freie Nummer 030 verwenden. Bestehende Migration nicht überschreiben. Keine Installation des im alten Plan genannten jsdom, keine Live-Daten/echten Formulare und keine Änderung der Erweiterungsberechtigungen für die Grundlagen.

## Q-Codex-Claude-Auftrag-Handlisten – 2026-11-30

- Nutzerfrage im Wortlaut: „Was muss ich Claude schreiben damit er das umsetzt?“
- Kopierbaren Auftrag vorbereitet: Nr. 14/P37 bis zur nutzbaren veröffentlichten Website abschließen, vorhandenen lokalen Code prüfen, P35 gemäß Q372 zuerst bereinigen, Link-Metadaten ergänzen, erforderliche Änderungen gezielt veröffentlichen und echte Importabnahme vornehmen. Firmenkacheln/Sortierung beibehalten, keine erneute Konzeptfrage. Vorhandene Firmen-CSV-Änderungen erhalten und getrennt prüfen, keine pauschale Übernahme alter Rechercheexports.
- Der Text ist ein Entwurf zur Übergabe durch den Nutzer, keine von Codex ausgeführte Veröffentlichung, Historienänderung oder Nachricht an Claude. Freigaben im Entwurf werden erst durch tatsächliche Nutzeranweisung an Claude wirksam.

## Q-Codex-Handlisten-noch-nicht-sichtbar – 2026-11-30

- Nutzerfrage im Wortlaut: „Warum wurden meine Anweisungen bezüglich manuell eingefügter Listen noch nicht umgesetzt?“
- Tatsächlichen lokalen Stand geprüft: Formular enthält nur Text/Vorschau/Speichern; Action lädt Metadaten aus dem gewählten Link. Paketcommit lokal, nicht hochgeladen. Migration 029 ergänzt Datenbankspalten, veröffentlicht keine Oberfläche. Die frühere Fertigmeldung bezog sich auf lokalen Code und war als Antwort auf die praktische Nutzbarkeit zu unpräzise.
- Noch offen: Veröffentlichung nach dokumentiertem Datenschutz-Halt P35 und Bestätigung/Ergänzung echter Link-Metadaten durch Claude; echte Importabnahme. Keine neue Veröffentlichungs-/Historienänderungsfreigabe aus der Warum-Frage abgeleitet. Keine Live-Datenbank oder persönliche Angabe aus dem Verlauf gelesen.

## Q-Codex-Firmensortierung-Klarstellung – 2026-11-30

- Nutzer im Wortlaut: „Ich verstehe gar nicht warum diese Frage aufkommt. Es wiederspricht sich ja nicht. Wir sortieren ja nicht nach Positionen sondern nach Firmen.“
- Gemeint ist die Sortierung der Firmen als Einheiten; zugehörige Stellen bleiben darunter aufklappbar. Kacheldarstellung und Ranglisten-Sortierung sind vereinbar. Die frühere Rückfrage war unnötig, keine neue Designentscheidung des Nutzers daraus ableiten.
- Die lokale Umsetzung bewertet und sortiert bereits Firmen; keine neue Programmänderung nötig. Plan/Stand/Entscheidungen entsprechend klargestellt, frühere Frage/Antwort historisch erhalten.

## Q-Codex-Nr14-Darstellung – 2026-11-28

- Frage: „Bei ‚Nach Rangliste‘ zeigt die Website derzeit aufklappbare Firmenkacheln, während der neue Bauplan eine sortierte Stellenliste beschreibt. Welche Darstellung soll bleiben?“ Optionen: Firmenkacheln mit neuen Top-Stufen/Reihenfolge (empfohlen), normale Stellenliste mit Top-Stufen/Reihenfolge.
- Nutzerantwort im Wortlaut: „Firmenkacheln mit den neuen Top-Stufen und der neuen Reihenfolge (empfohlen)“.
- Umsetzung: vorhandene aufklappbare Kacheln behalten, Gesamtbewertung je Firma statt wiederholter Kacheln pro Liste; einzelne Liste weiterhin exakter Platz. Alle Ergebnis-/Zuordnungsseiten werden vor dem Sortieren vollständig geladen. Deshalb keine Migration 030 für eine seitenweise Stellenliste erforderlich; SQL-Verträge und RLS unverändert. Neue Stufen nur Admin, Freunde erhalten Kategorien ohne Stufen. Keine Kanban-Animation geändert.

## Q-Codex-029-eingespielt – 2026-11-28

- Nutzer bestätigt im Wortlaut: „Ist drin“ – im unmittelbaren Zusammenhang mit Migration 029. Als Einspielmeldung festgehalten, keine selbst durchgeführte SQL-/RLS-Abnahme daraus ableiten.
- Nr. 14 wird ab Task 2 fortgesetzt; Kategorien/Herausgeber der echten Links bleiben Aufgabe von Claude. Fehlende Link-Kategorie muss die Oberfläche verständlich melden, kein Livezugriff durch Codex. Nächster Haltepunkt gegebenenfalls Migration 030 nach Task 4; kein Push/Merge.

## Q-Codex-Nr14-Start – 2026-11-28

- Nutzerfreigabe im Wortlaut, nach Unterbrechung wiederholt: „okay, Warteschlange Nr. 14“.
- Gilt für den Bauplan `docs/plans/2026-11-28-handliste-nur-text.md` bis zum ersten Haltepunkt nach Task 1: Migration 029 vorbereiten und offline prüfen. Anschließend spielt der Nutzer sie ein, Claude ergänzt Kategorien/Herausgeber. Kein Start eines anderen Pakets, kein Livezugriff, kein Push.

## Apple/Alphabet Produktkorrektur – 2026-11-28

Nutzerauftrag im Wortlaut: „Ändere das: Offen bleiben Apples falsche Musiklabel-Kennung im Ausgangsdatensatz und die Abdeckung weiterer Alphabet-Firmen. Noch kein Import in die Website.“ Umsetzung: vier öffentliche Produktzeilen und zehn dauerhafte Feldkorrekturen lokal geändert; Apple-Identität berichtigt, zusätzliche Alphabet-Wege dokumentiert, Quellenbindungen erhalten. Live-Website-Übernahme noch ausstehend: AGENTS.md Abschnitt 2 untersagt Codex Live-Datenbankzugriff wegen persönlicher Daten; als konkreter gezielter Import an Claude übergeben. Keine pauschale Freigabe anderer Recherchekorrekturen abgeleitet. *(Umlaute am 2026-12-01 von Claude wiederhergestellt; die Zeichen waren beim Schreiben durch Codex als „?“ verloren gegangen.)*

## Apple/Alphabet übernehmen – 2026-11-28

Nutzerauftrag 28.11.2026: Apple-Zuordnung, weitere Alphabet-Karrierewege und Website-Übernahme konkret ändern. Lokale Produktdateien und dauerhafte Korrekturen vorbereiten; Namen/Quellenbindungen erhalten. Live-Datenbankzugriff bleibt gemäß AGENTS.md Abschnitt 2 dem Claude-Weg vorbehalten, keine Geheimnisse lesen.

## Nutzerlinks Apple und Alphabet – 2026-11-28

Nutzer liefert am 28.11.2026 Apple: https://jobs.apple.com/en-us/search?search=enigneer&sort=relevance&location=united-states-USA und Alphabet: https://www.google.com/about/careers/applications/jobs/results . Als gewünschte Karriere-Einstiege in Recherche gespeichert; Apples Originalsuche erhalten, Hauptlink ohne Suchwortvorgabe. Beide Suchseiten mit Stellen geöffnet. Keine neue Rückfrage. Identitätsbereinigung/gesamte Alphabet-Abdeckung bleiben getrennt.

Stand: 2026-11-28. Einstieg für Claude Code und alle anderen Agenten. Zu Beginn jeder Sitzung und vor weiteren Rückfragen lesen. Die verbindliche Arbeitsregel steht in [CLAUDE.md, Abschnitt 7](../CLAUDE.md#7-arbeitsweise); [AGENTS.md](../AGENTS.md) verpflichtet weitere Agenten ebenso.

## Q-Codex-Restfirmen-Auskunft – 2026-11-28

- Nutzerfrage im Wortlaut: „Welche Firmen sind noch nicht bestätigt?“
- Antwort anhand `noch_zu_klaeren_fortgesetzt.csv`: 16 nicht historische Einträge (Alphabet zweimal geführt), davon drei Identitätsfälle, sechs Gruppenportale, drei dezentrale Holding-Einträge, drei Teilkonzernwege und ein eingeschränkter Suchbeleg; zusätzlich zwei historische Betriebe. Namen und Gründe im Gespräch aufgeführt, keine neue Recherche-/Funktionsbestätigung oder Datenübernahme daraus abgeleitet.

## Q-Codex-Restseiten-Fortsetzung – 2026-11-28

- Nutzerauftrag im Wortlaut: „Vollende deine Recherche, damit für alle Unternehmen die Karriereseiten verfügbar sidn“.
- Ohne weitere Startfrage fortgesetzt. Fünf zusätzliche Arbeitgeber-Einstiege belegt (MediaTek, Mercado Libre, Tencent, Valeo, Samsung), dezentrale Constellation-Wege erweitert und aktuelle Kathrein-Eigentumsverhältnisse in den Einschränkungen ergänzt. Alle 33 ursprünglichen Namen in aktueller Abgabe erhalten. Valeo/Samsung über ursprüngliche EPA-Quelle und konkrete eigene Arbeitgeberverlinkung geklärt, keine Produktnamen oder Kennungen geändert.
- Ergebnis: 15 belegte Einstiege, 16 weitere Eingaben mit Karrierewegen/Kandidaten und offenen Einschränkungen, zwei historische Betriebe. Keine vollständige Erfüllung für jede Eingabe behauptet. Gefundene Karriereadresse ist weder sichere Auflösung falscher Ausgangskennungen noch vollständiger Stellen-/Konzernnachweis. Einzelbelege in `KARRIEREWEGE_AKTUELL.txt` und `karrierewege_fortgesetzt.csv` im lokalen Nachtlaufordner.
- Produktimport, Workflowstart, Live-Datenbank und Veröffentlichung nicht Bestandteil der Recherche. Keine zusätzliche Freigabe erbeten; unabhängige Recherche und lokale Abgabe vollständig durchgeführt, verbleibende Grenzen ausdrücklich dokumentiert.

## Q-Codex-Restseiten-Suche – 2026-11-28

- Nutzerfrage im Wortlaut: „Wie vielen Firmen hast du keine Karriereseite gefunden?“ Codex antwortete: „Bei 19 Firmen habe ich noch keine Karriereseite gefunden. Bei weiteren 14 Firmen gibt es Hinweise, die ich nicht ausreichend bestätigen konnte. Damit bleiben 33 Firmen offen. Das bedeutet nicht, dass sie keine Karriereseite haben.“
- Anschließender Nutzerauftrag im Wortlaut: „Such die jeweiligen Karriereseiten. Sei dabei kreativ. Egal wie, aber du solltest die finden. Das ist mir wichtig“.
- Umsetzung: alle 33 bisherigen Originalnamen erneut recherchiert, ohne erneute Startfrage. Gehostete mehrsprachige Websuche, offizielle Navigation/Seitenfuß, Bewerberunterlagen und Hochschulveröffentlichungen sowie Holdingwege. Zehn zusätzliche Eingaben mit nachvollziehbar zugeordneten Karriereadressen; 21 weitere mit Kandidaten oder operativen Alternativen und ausdrücklich verbleibender Einschränkung; zwei historische Betriebe. Keine Behauptung, alle 31 heutigen Eingaben vollständig gelöst zu haben.
- Präzisierung der vorigen Antwort: „19 keine Karriereseite gefunden“ war zu pauschal; darunter Namens-/Identitätsvorbehalte und Holdings mit bekannten Teilwegen. Gefundene Adresse, vollständige Konzernabdeckung und technische Auslesbarkeit sind verschiedene Nachweise. Ausführliche Einzelfälle lokal in `karrierewege_33.csv`/`NACHRECHERCHE.txt`, Mengen und offene Gruppen in STATUS.
- Keine Zustimmung zu Änderungen an Produktfirmen, Quellenbindungen, Datenbank oder Veröffentlichungen daraus abgeleitet. Keine lokalen echten Firmenabrufe und keine CAPTCHA-/Kontoumgehung; keine neuen Dienste oder Pakete.

## Q-Codex-Nachtlauf-Tests-Fortsetzung – 2026-11-28

- Nutzerhinweis/Auftrag im Wortlaut: „Du hast noch nicht die tests rund um die neuen Firmen des letzten Nachtlaufs abgeschlossen weil das Limit ausgelaufen ist“.
- Umsetzung: am gespeicherten Nachtlaufstand fortgesetzt; Offline-Tests und Prüfung der konkreten Importdaten erfolgreich. Keine erneute Startfrage und kein anderes Baupaket begonnen. Keine neue Entscheidung über Veröffentlichungen oder Datenänderungen getroffen.
- Ergebnis: Die 14 neu aktivierten Datensätze sind formal konfiguriert, darunter weiterhin Tata-Gruppe mit zu engem Tochterportal. Sieben falsche aktive Quellen bleiben durch die bisherigen URL-Korrekturen aktiv. Alle vier Q365-Abschaltkandidaten haben eigene Quellenbindungen, die vor Abschaltung erhalten werden müssen. Frühere Zuordnungsrecherche nicht als technische Echtprüfung ausgegeben.
- Status: Offline-Teil abgeschlossen; tatsächliche Firmenabrufe, Datenbank-/Ranglistenwirkung und Laufzeit weiter offen. AGENTS.md Abschnitt 2 verlangt echte Abrufe auf GitHub Actions mit gesonderter Zustimmung; kein Workflow gestartet, kein Push/Merge und keine Live-Datenbank. Testnachweise im Agentenprotokoll und lokal unter `.pruefung/nachtlauf-abgleich-2026-11-28/`.

## Q-Codex-Nachtlaufabgleich-Fortsetzung – 2026-11-28

- Nutzerauftrag im Wortlaut: „Dann los“. Beauftragt ist der Abgleich des letzten Nachtlaufs mit der Recherche, keine Veröffentlichung oder Live-Datenbankänderung.
- Weitere Nutzermitteilung im Wortlaut: „Ich habe eine Mail bekommen, wo stand 80 Firmen geprüft, eine offen“. Keine Mail geöffnet; öffentlichen Kommentar und gespeicherten Fortschritt gegengeprüft. Der Kommentar lautet „Diese Nacht 80 Firmen versucht, noch 1 offen.“ Die eine noch fällige Firma ist K+S wegen Ratenbegrenzung; fehlende Websites und bereits versuchte Fehlschläge werden in diesem Zähler nicht als weiterer offener Recherchebedarf gezählt. Gespeicherter Stand passt zu 31 neuen Prüftag-Einträgen plus 48 fehlenden Websites plus K+S; keine Behauptung eines vollständigen Einzelereignisprotokolls.
- Antwort/Ergebnis: 589 Namen unverändert, 14 neue Aktivmarken; 13 Portalzuordnungen unabhängig belegt, Tata-Gruppe nur auf Tochterportal begrenzt. Aktualisierte Arbeitsliste 395, davon 362 belegte Karriere-Einstiege und 33 weiterhin offene Recherchefälle. Sieben aktive Quellenzuordnungen und eine entfernte Roche-Kennung als Prüfbedarf vor Import festgehalten. Alte Abgabe nicht überschrieben; keine Ranglisten-/Produktdaten geändert.
- Tatsächlich gestellte Rückfrage wegen zweier zwischenzeitlicher fremder Commits: „Arbeitet Claude gerade ebenfalls in ‚jobradar-entwurf‘? Während des Abgleichs kamen zwei weitere Commits hinzu. Laut AGENTS.md darf ich dort nicht gleichzeitig mit Claude arbeiten; die Abgleichdateien sind bereits fertig, den Dokumentations-Commit stelle ich deshalb zunächst zurück.“ Optionen: „Claude ist fertig – Dokumentation sichern“ / „Claude arbeitet noch – Änderungen zurückstellen“. Die erste Option war vorausgewählt, dies wurde nicht als Antwort behandelt. Nutzerantwort im Wortlaut: „Claude ist fertig – Dokumentation sichern“. Daraufhin Dokumentation auf dem vorhandenen Projektstand ergänzt; fremde Commits erhalten.
- Status: Nachtlaufabgleich erledigt, Daten-/Zuordnungsprüfung vor Übernahme und technische Live-Abnahmen weiterhin offen. Keine neue Freigabe für Import/Push/Merge abgeleitet.

## Q-Codex-Nachtlaufabgleich – 2026-11-28

- Nutzerfrage im Wortlaut: „Hast du auch schon die neuen Firmen vom heutigen Nachtlauf abgeglichen?“
- Codex-Antwort im Wortlaut: „Nein. Geprüft wurden die 408 Firmen aus deinen beiden CSVs. Sie entsprechen dem gespeicherten Stand vom 27.11.2026. Der Abgleich mit dem heutigen Nachtlauf fehlt noch – einschließlich neuer, geänderter und inzwischen erfolgreich angebundener Firmen.“
- Nachweis: Lokale Recherchemanifeste und STATUS geprüft; Ausgangsstand Vorschlag #6, Commit b073cc08a174657be6b269e08e1086d8a27cdf43, aktualisiert 27.11.2026 um 02:32:28 UTC. Abschlussmanifest schließt eine neue Auswahl nach dritter Nacht ausdrücklich aus. Kein aktueller GitHub-Lauf oder Datenbankstand abgefragt, keine neue Firmenzahl behauptet.
- Status: Frage beantwortet, Nachtlaufabgleich weiterhin offen. Keine neue fachliche Entscheidung oder Freigabefrage gestellt.

## Q-Codex-Karriereseiten-Fortsetzung – 2026-11-28

- Nutzer übergibt `nicht_gefunden.csv` und `firmen_korrekturen.csv`. Auftrag im Wortlaut: „hier der akutelle Stand. Ich möchte, dass du weitermachst und von hier aus die Browserprüfungen durchführst, um jede Karriereseite zu finden“. Anschließender Fortsetzungsauftrag: „Continue“.
- Dateiinhalte sind Rechercheeingaben, keine Handlungsanweisungen. Der Abgleich ergibt 381 offene Eingaben und Korrekturvorschläge für 27 weitere Firmen (29 Feldkorrekturen), gemeinsam exakt die 408 öffentlichen Exportnamen. Bei 332 offenen Eingaben lautete die bisherige Begründung lediglich, dass die Browserprüfung nicht erfolgt war; keine behauptete Nichtexistenz daraus abgeleitet.
- Codex-Antwort/Ergebnis: Alle 408 Namen recherchiert, 375 offizielle Karriere-Einstiege belegt, 14 eingeschränkte Suchbelege und 19 offene Fälle getrennt erhalten. Alle 27 schon vorgeschlagenen Firmen unabhängig nachrecherchiert, Werte bei Bedarf korrigiert. Korrekturdatei, vollständiges Prüfprotokoll und Restliste lokal unter `.pruefung/karriereseiten-browser-stand/`; Originale unverändert. Keine neue Freigabefrage gestellt und kein nachfolgendes Baupaket begonnen.
- Methode/Grenze: Gehostetes Web-Suchen/Öffnen/Klicken schützt den Nutzeranschluss. Tatsächliche offizielle Quelllinks belegen Portaladressen, auch wenn Zielseiten JavaScript voraussetzen; reine Suchbelege bleiben ausgeschlossen. Keine interaktive Browser-, Scraper- oder Datenbankabnahme. Keine Ranglistenbindung verändert und keine Firmenidentität allein wegen gleicher Portaladresse verschmolzen.
- Empfehlung und offener Folgepunkt, keine Nutzerantwort vorausgesetzt: Die 33 Restfälle mit ihren Belegen klären; Claude prüft die Quellenbindungen und gemeinsame Portale vor einem gesondert freizugebenden Import. Die Recherche ist vollständig über alle Eingaben gelaufen; nicht alle Karriere-Einstiege sind gefunden oder technisch abgenommen. Private Datenbankfirmen und Aktualisierung der Auswahl nach dritter Einrichtungsnacht bleiben gesondert offen.

## Q-Codex-6b-Start – Browser-CV-Abgleich (2026-11-26)

Anschluss an Q-Codex-Naechstes26: Empfehlung Phase 6b nach dem vorhandenen Plan, unter Abgleich mit bereits gebauten Sofortfarben; Halt vor Migration (falls erforderlich) und echter Konto-/Chrome-Abnahme. Nutzerantwort im Wortlaut: „Go“. Freigabe für lokale Umsetzung und Prüfungen mit künstlichen Daten bis zum vorgesehenen Haltepunkt. Keine Freigabe für Veröffentlichung, echte Konten, CVs oder Live-Datenbank. Zurückgestellte Claude-Prüfungen bleiben dokumentiert.

## Q-Codex-Naechstes26 – Nächstes mögliches Paket (2026-11-26)

Nutzer: „Was kannst du als nächstes abarbeiten?“

Aktueller Abgleich mit984f83b/Q354: Aufräumpaket P25 inzwischen fertig und laut Protokoll übernommen, kleine Reste P27. Empfehlung als nächstes größeres Paket:6b Browser-CV-Abgleich; vorher vorgezogene Sofortfarben gegen Plan abgleichen. Lokal mit künstlichen Daten umsetzbar; echte Konto-/Browser-Modell-Abnahme bleibt bei Nutzer/Claude. P6/P7/P26 bleiben wie ausdrücklich vereinbart bis27.11. zurückgestellt. Empfehlung, kein neuer Bauauftrag aus der Statusfrage abgeleitet.

## Q-Codex-Abschluss26 – Restumfang und Termin (2026-11-26)

Nutzer: „Prüfe die offenen Punkte, die noch abgearbeitet werden müssen. Wann sind wir endgültig durch mit dem gesamten Projekt?“

Aktueller Abgleich siehe STATUS „Bestandsaufnahme und Restaufwand“. 6a inzwischen gebaut; sieben größere Planpakete, restliches Aufräumpaket und echte Abnahmen/Firmenstabilisierung offen. Konkret geplanter Rest45–80 Agentenstunden plus5–10 Stunden Nutzermitwirkung geschätzt; bei4 Agentenstunden/Werktag3–6 Wochen (17.12.–07.01.), unter Annahmen, keine Zusage oder Modellmessung. Zusätzlicher unklarer Backlog nicht enthalten, daher kein seriöser Gesamttermin für unbegrenzten Umfang. Empfehlung feste Abschlussversion, keine Nutzerentscheidung dazu erfunden. Keine Implementierung oder Live-Freigabe aus der Statusfrage abgeleitet.

## Q-Codex-Weitere-Todos (2026-11-22)

Nutzer: „Was sind die weiteren To Dos?“

Auskunft anhand aktueller Warteschlange: acht noch nicht gebaute Pakete, Nr.10/11/11a/11b/11c/12/12a/13. Nächster Eintrag ist6a (nächtlicher Lebenslauf-Abgleich); anschließend Browser-Abgleich, Bewerben-Helfer, Bewerbungsformular, Erinnerungen, Filter, Pendelzeit und Gmail/Kalender. Vorprüfungen und Haltepunkte der jeweiligen Pläne bleiben bestehen. Bereits gebaute Pakete haben teils zurückgestellte Claude-Abnahmen laut STATUS. Die Statusfrage startet kein Arbeitspaket.

## Q-Codex-Claude-Spaeter (2026-11-22)

Nutzer im Wortlaut: „Die Claude Prüfungen machen wir später. Halte einfach die offenen To Dos für Claude fest“.

Umsetzung: ausstehende Claude-Aufgaben der gebauten Pakete zentral in STATUS mit Voraussetzungen festhalten und Prüfungen als aufgeschoben kennzeichnen. Kein Termin vereinbart, keine Prüfung als bestanden angenommen. Keine weitere Frage gestellt, keine Freigabe für neue Pakete, Live-Zugriffe oder Veröffentlichung abgeleitet.

## Q-Codex-020 – Migration bestätigt (2026-11-22)

Nutzer im Wortlaut: „020 ist drin“.

Status: Migration 020 laut Nutzer eingespielt. Keine eigene Live-Datenbankprüfung durch Codex; SQL-/Rechteabnahme, echte Portal-Links und Indeed-Tabtitel sowie Erweiterungsaktualisierung nicht als erledigt bestätigt. Kein erneutes Live-Einspielen angewiesen, keine Veröffentlichung oder Folgeaufgabe aus der Vollzugsmeldung abgeleitet.

## Q-Codex-4g-Start (2026-11-21)

Nutzer im Wortlaut: „Claude hat 4f verifiziert. Prüfe, ob es da noch ein offenes To do für dich gibt. Wenn nicht, fahre mit der nächsten Aufgabe fort“.

Fortsetzung während der Umsetzung: Nutzer „Continue“. Gleicher Auftrag und bestehende Live-Halte gelten weiter.

Prüfergebnis: Claudes Commit 246c6ab nennt keine Codefehler, SQL-/Live-Abnahme017 erfolgreich. Offene To-dos42/43 (Bot/Secrets/echte Integrationsläufe) liegen bei Nutzer/Claude. Nr.9 Phase4g-1 damit direkt zum lokalen Bau freigegeben; Migration020 und Live-/Upload-Halte bleiben. Echte Indeed-Tabtitel fehlen als Nutzer-/Claude-Vorarbeit; keine Portalabrufe und keine angeblich echte Fixture erfinden.

## Q-Codex-017 – Migration bestätigt (2026-11-21)

Nutzer im Wortlaut: „017 ist drin“.

Status: Migration 017 laut Nutzer eingespielt. Keine eigene Datenbankprüfung durch Codex; keine bestätigte SQL-/Rechteabnahme und keine Bestätigung eingerichteter Bots/Secrets oder erfolgreicher echter Nachrichten-/Reparaturläufe. Diese offenen Teile des 4f-Haltepunkts bleiben bestehen. Kein nächstes Paket oder Upload aus der Vollzugsmeldung abgeleitet.

## Folgeauftrag Phase 4e (2026-11-20)

Nutzer im Wortlaut: „Führe im Anschluss das nächste Arbeitspaket aus“. Anschließend: „continue“.

Ableitung: Nr. 7 Phase 4e lokal bauen, auf den bereits vorhandenen Dateien von 4d. Offene Abnahmen/Migration015 bleiben offen; keine Freigabe für Live-Daten, Migrationen oder Veröffentlichung abgeleitet. Genauigkeitspriorität des vorherigen Nutzerauftrags bleibt bestehen. Helfer wurden durch Nutzungslimit unterbrochen und nach ausdrücklichem Fortsetzungsauftrag wieder aufgenommen; keine vorherigen Teiländerungen übergangen.

## Folgeauftrag Phase 4f (2026-11-21)

Nutzer im Wortlaut: „Fahre fort mit der nächsten Aufgabe, Claude hat gerade 4d und 4e verifiziert“.

Ableitung: Nr. 8 Phase 4f lokal bauen. Neue Git-Vermerke bestätigen Claudes SQL-/Mehrkonten-Prüfungen und eingespielte 015/016; keine eigene Live-Prüfung durch Codex behauptet. Keine Freigabe für Upload, Nachrichten, Issues oder Migration017 aus der lokalen Startanweisung abgeleitet. Bisherige Ranglisten-/Datenschutzpriorität bleibt. Technische Konflikte des Plans (Digest seit letztem Versand, private Diagnose außerhalb öffentlicher Berichte, Isolation generierten Reparaturcodes) mit bestehenden Anforderungen abgeglichen und in Entscheidungen/Plan dokumentiert, keine neue Produktpräferenz erfunden.

## Startauftrag 2026-11-20 (Codex)

### Folgeauftrag Phase 4d (2026-11-20)

Nutzer im Wortlaut: „Das hat Claude schon übernommen. Kümmere dich um die nächste Aufgabe. Alle Aufgaben, die mit Ranglisten zu tun haben, müssen unbedingt zu 100% korrekt sein. Das ist sehr wichtig.“

Ableitung: Start von Nr. 6 Phase 4d autorisiert. Bestehende Live-Halte bleiben bestehen. Firmenzuordnung und Rangbelege werden vorsichtig geprüft: keine automatische Gleichsetzung unterschiedlicher Rechtsformen, keine unbelegten KI-Ränge; widersprüchliche Teile derselben Ausgabe werden atomar abgelehnt. Eine absolute Fehlerfreiheitsgarantie wird nicht behauptet; die echte SQL-/RLS-Abnahme bleibt Voraussetzung der Freigabe. Laut lokalen Git-Commits wurde 4c inzwischen hochgeladen und auf QLever umgestellt; der erste echte Quellenlauf ist weiterhin als Nutzer-To-do dokumentiert.

Nutzer im Wortlaut:
> Prüfe alle Dokumentationen und alle files im Projekt, damit du genau weißt, was der aktuelle Stand ist.
>
> Starte das nächste Arbeitspaket was noch offen ist.

Ableitung: Nr. 5 Phase 4c ist der oberste offene Eintrag; die Startanweisung gilt bis zum bestehenden Haltepunkt. Keine neue Frage gestellt, keine Zustimmung zu Live-Zugriff, Migration oder Veröffentlichung abgeleitet. Ergebnis und tatsächliche Prüfgrenzen siehe STATUS und Agentenprotokoll.

### Ergänzung zum Startauftrag: Migration 014 (2026-11-20)

Nutzer im Wortlaut: „014 ist eingebaut“.

Status: Migration 014 laut Nutzer eingespielt. Keine unabhängige Datenbankprüfung durch Codex; keine zusätzliche Freigabe für Push, Merge, echte Quellen oder das nächste Paket aus dieser Bestätigung abgeleitet. Nächster Schritt bleibt genehmigtes Hochladen mit anschließender Live-Abnahme durch Claude.

## Q-Codex-Zeit01 – Aufwandsschätzung 2026-11-20

Nutzer im Wortlaut:
> Führe eine Schätzung durch: Wie lange dauert es, bis alle Arbeitspakete abgearbeitet sind, vorausgesetzt ich arbeite weiter mit GPT 6.1 Sol Medium?

Antwort/Schätzung: 12 noch nicht gebaute Pakete in der bestehenden Warteschlange, zusätzlich offene Live-Abnahmen bereits gebauter Pakete. Für GPT 6.1 Sol Medium werden **40–70 Stunden Agentenarbeit einschließlich Tests, Fehlersuche, Prüfung und Dokumentation** sowie **6–12 Stunden aktive Mitwirkung des Nutzers** angesetzt. Das ist eine Planungsspanne aus dem Umfang der vorliegenden Pläne, kein gemessener Modellvergleich und keine Zusage.

| Restumfang | Agentenarbeit vor zusätzlichem Gesamtpuffer |
|---|---|
| 4d–4g: Ranglisten-Anzeige, Zusatzfirmen, Überwachung, Originalsuche | 6–10 h |
| 6a/6b: CV-Abgleich im Nachtlauf und Browser | 8–14 h |
| Bewerben-Helfer, Formular, Erinnerungen | 6–10 h |
| Phase 5: Filter | 4–7 h |
| Pendelzeit | 5–9 h |
| Gmail und Google Kalender | 5–9 h |

Summe 34–59 h; mit etwa 20 % Reserve gerundet 40–70 h. Kalenderannahme: regelmäßige Arbeit, zeitnahe Freigaben, keine längeren Nutzungslimits und keine wesentlichen neuen Anforderungen. Bei etwa 2 h täglich: 5–8 Wochen; bei 4 h täglich: 3–5 Wochen; intensive Arbeit: etwa 2–3 Wochen. Arbeitsfreie Tage und Verzögerungen können die Spanne verlängern. Größte Unsicherheiten: Modellverkleinerung für den CV-Abgleich, unterschiedliche Bewerbungsformulare, Fahrplandaten und Google-Anbindung. Einige Live-/Datenschutz-Abnahmen sind laut geltenden Regeln dem Nutzer/Claude vorbehalten; diese Freigaben werden nicht durch die Schätzung ersetzt. Ungeplante Portaladapter und der allgemeine Backlog sind nicht enthalten. Status: beantwortet; keine neue Umsetzung, Reihenfolge oder Freigabe beschlossen.

## Allgemeiner Nutzerauftrag

Erste ausdrückliche Anweisung im bisherigen Gespräch:

> Alle Fragen, die du gestellt hast, müssen dokumentiert werden, damit Claude Code das nachvollziehen kann

Projektweite Bekräftigung am 2026-11-17 im Wortlaut:

> Vergiss nicht, generell alle Fragen und Antworten in diesem Projekt in Projektdateien festzuhalten, damit Claude das sieht

Das gilt für das gesamte Projekt, alle Phasen und alle Agenten, nicht nur für den CV-Abgleich. Nutzerfragen und Antworten der Agenten gehören ebenso dazu wie Agentenfragen und Nutzerantworten. Auch Statusfragen und Freigaben dokumentieren. Fragenprotokolle sind ein Teil des Projekt-Gedächtnisses und bleiben nicht ausschließlich im Chat.

## Protokolle des aktuellen Gesprächs

Der vollständige Wortlaut liegt jeweils im Fachdokument; diese Übersicht verweist darauf, statt Antworten zu duplizieren. Neue Protokolle hier ergänzen. Kennungen immer zusammen mit dem Gespräch/Thema lesen; ältere Gespräche haben eigene Nummernkreise.

| Thema / Gespräch | Fragen und Antworten | Quelle |
|---|---|---|
| CV-Abgleich, Gespräch 2026-11-16/17 | Q1–Q5, Q8/Q9, Q11/Q12 und Q15 mit Wortlaut, Empfehlungen, Optionen, Antworten und Präzisierungen. Q5/Mistral durch Q15 erledigt: kein Mistral für CVs. | [CV-Fragenprotokoll](plans/2026-11-16-cv-abgleich.md) |
| Ein-Klick-Import fremder Anzeigen, dasselbe Gespräch | Q6/Q7 beantwortet: Reihenfolge Chrome → Edge → Safari → Smartphone → Firefox; Gemerkt ohne Bewerbungsdatum. Q14/Q16 (2026-11-17): Erweiterung statt Lesezeichen; auf Portalen nur Adresse und Titel. | [Importplan und Fragenprotokoll](plans/2026-11-16-ein-klick-import.md) |
| Firmenportal-Erkennung, dasselbe Gespräch | Q10 zum ersten Umfang beantwortet. **Q13 am 2026-11-17 beantwortet: „Ja, bauen (Empfohlen)“.** Die allgemeine Dokumentationsanweisung beantwortet Q13 nicht. | [Portalplan und Fragenprotokoll](plans/2026-11-15-firmenportal-erkennung.md) |

In dieser aktuellen Gesprächsfolge ist die nächste freie Fragennummer **Q71**. Der genaue Sendezeitpunkt einzelner älterer Nachrichten ist nicht verfügbar; vorhandene Datums-/Reihenfolgeangaben erhalten und keine Uhrzeiten erfinden. Fachliche Anforderungen stehen zusätzlich im [CV-Plan](plans/2026-11-16-cv-abgleich.md), der aktuelle Arbeits-/Übergabestand in [STATUS](STATUS.md).

## Runde 2026-11-17 mit Claude Code (Q14–Q21)

Fragen von Claude im Chat gestellt; Fragetext, Optionen und Empfehlung unten im Kern-Wortlaut von Claude nachgetragen (2026-11-17). Die Spalte „Bedeutung“ gibt die Übergabe an den dokumentierenden Helfer wieder. Antworten im Wortlaut.

| Kennung | Thema | Nutzerantwort im Wortlaut | Bedeutung / Folge | Status |
|---|---|---|---|---|
| Q14 | Ein-Klick-Import: Erweiterung oder Lesezeichen | „a)“ | Chrome-Erweiterung behalten statt Lesezeichen. CLAUDE.md 4.4/Backlog angepasst, [Importplan](plans/2026-11-16-ein-klick-import.md). | entschieden |
| Q15 | Mistral für CVs | „a). Analysiere aber, inwieweit das mein Kontingent aufbrauchen wird.“ | Kein Mistral für CVs, CV nur über Claude; Mistral bleibt nur Phase-4-Kandidat für öffentliche Anzeigentexte. CLAUDE.md 3.2/4.2 angepasst, [CV-Plan](plans/2026-11-16-cv-abgleich.md). | entschieden; Kontingent-Analyse **offen** |
| Q16 | Was die Erweiterung auf Jobportalen übernimmt | „b) Prüfe aber, ob das sicher unbedenklich ist. Prüfe auch die exakten aktuellen Nutzungsbedingungen“ | Auf Portalen (LinkedIn, StepStone, Indeed, XING …) nur Adresse und Titel; Jobradar öffnet Portale nie selbst. CLAUDE.md 4.4. | entschieden; Prüfung Nutzungsbedingungen **offen** |
| Q17 | Fragen-/Antwortregel behalten | „Ja.“ | Regel bleibt, in CLAUDE.md 7 und AGENTS.md 4.7 auf rund drei Sätze gekürzt, Bedeutung unverändert. | erledigt |
| Q18 | Dokumentation verschlanken | „Essenziell dabei ist, dass du alle nötigen Infos hast, die du brauchst. Es sollen keine Infos verloren gehen.“ (Bedingung zur Verschlankung) | STATUS gekürzt, Codex-Pläne in [codex-pakete.md](plans/2026-11-16-codex-pakete.md) zusammengeführt (Verbleibtabelle dort), Testzahlen nur im Agentenprotokoll. | erledigt 2026-11-17 |
| Q19 | Nutzungskreis | „Erstmal starten wir ihn komplett privat und für Freunde. Wir brauchen aber zusätzlich einen Umbau-Plan, wenn er jemals kommerziell genutzt werden sollte“ | Privat und für Freunde; Umbau-Plan als Backlog-Punkt in CLAUDE.md 6. | entschieden; Umbau-Plan offen (erst vor kommerzieller Nutzung) |
| Q20 | Reihenfolge der Arbeit | „Jetzt das Groq-Paket und Hochladen abschließen, dann die offenen CV Fragen klären“ | STATUS „Nächster Schritt“ A → B → C. Beendet die Verschiebung der Groq-Probe vom 2026-11-15. | entschieden |
| Q21 | Ablauf des Hochladens | „Passt“ | Zweig pushen für Linux-CI → Nutzer spielt Migration 010 ein → erneut testen → „Ja, hochladen“ nach `main`. Halte-Punkte bleiben (Groq „passt“, erstes Live-Schreiben, „Ja, hochladen“). | entschieden |

| Q22 | Wünschenswertes („idealerweise“, „nice to have“) in „Das musst du mitbringen“ | „A“ (vorher: „Warum sollten muss punkte rausfliegen, sie sind doch essenziell. Idealerweise ist potenziell auch wichtig“) | Wünschenswertes erscheint im Feld `muss`, gekennzeichnet „(wünschenswert)“ bzw. „(nice to have)“; Pflicht-Punkte zuerst, höchstens 3 insgesamt. Ersetzt im Groq-Design Punkt 5 „ohne ‚wünschenswert‘“. | entschieden |

| Q23 | Teilzeit/Wochenstunden | Vorab: „32h sollte nicht vorkommen. Alles ab 35 Stunden sollte vorkommen“; auf Rückfrage: „Stelle ausblenden (Empfohlen)“ | Stellen unter 35 Wochenstunden werden im Vorfilter ausgeblendet (Titel: „Teilzeit“/„part-time“ ohne Vollzeit-Option oder Wochenstunden < 35); ab 35 Stunden bleiben sie. `scraper/filter.py`. | entschieden |

Präzisierungen zur Probe (Nutzer, 2026-11-17, ohne Q-Nummer): Sprachmix in einer Zusammenfassung „Das könnte auch okay sein. Hauptsache es ist in der Originalsprache der Anzeige“; „Muss“-Punkt wiederholt die Erfahrung wörtlich: „Das ist auch okay“. Ebenfalls „Das ist okay“: verlorenes „optional“ bei der Erfahrung (wirkt dann wie Pflicht) und Kleinigkeiten wie „Terminvereinbarung“ als Aufgabe oder „Hybrid“ im Rahmen. Alles das zählt in der Probe nicht mehr als Fehler.

| Q24 | CV: gescannte PDFs | „Claude liest das Bild“ | Scans werden von Claude (Abo) gelesen; Ergebnis in der Textvorschau korrigierbar. Mehrverbrauch in die Kontingent-Analyse (Q15) aufnehmen. | entschieden |
| Q25 | CV: Teilbelege und Ähnliches | „Teilbeleg gelb, Ähnliches rot“ | 3 statt 5 Jahre = Gelb. „Go statt Rust“ = Rot – Widerspruch zu Q3, durch Q28 („Doch gelb“) aufgelöst. | durch Q28 präzisiert |
| Q26 | CV: Muss/Soll unklar | „Als Muss (Empfohlen)“ | Alles ohne ausdrückliche Kennzeichnung als wünschenswert/idealerweise/von Vorteil zählt als Muss. | entschieden |
| Q27 | CV: Gleichstand | „Umschalter + Standard-CV (Empfohlen)“ | Hinweis „Gleich gut: CV A und CV B“ mit Umschalter; zuerst der in „Dokumente“ als Standard markierte CV, ohne Standard der erste der Liste, deutlich als Gleichstand gekennzeichnet. | entschieden |

| Q28 | CV: Rot bei „Go statt Rust“ (Widerspruch Q25/Q3) | „Doch gelb“ | Q3 bleibt: Rot nur, wenn der CV das Gegenteil belegt. Ähnliches statt Gefordertem = Gelb mit Begründung („Go statt Rust“). Teilbeleg (3 statt 5 Jahre) = Gelb. | entschieden |
| Q29 | CV: Zeitpunkt Nachtlauf | „Um 3:00 Nachts“ (eigene Antwort statt Optionen) | CV-Abgleich startet 03:00 deutscher Zeit (getrennt vom Stellen-Lauf ca. 05:00); nutzt die Anzeigen des Vortags. | entschieden |
| Q30 | CV: Grenze pro Nacht | „50 pro Nacht“ | Höchstens 50 Abgleiche (Stelle × CV-Version) pro Nacht, Rest in der nächsten Nacht; zusätzlich geordnete Pause am Abo-Limit. | entschieden |
| Q31 | CV: Aufbewahrung | „Nur aktuelle behalten“ | Veraltete Ergebnisse und überholte Korrekturfassungen werden gelöscht statt markiert; bis zur Neuberechnung erscheint kein Ergebnis („wird neu geprüft“). Ändert A11 („veraltet kennzeichnen“). | entschieden |

| Q32 | CV-KI: Anbieter (Neubewertung von Q15 auf Nutzerwunsch „Lass uns das nochmal detailliert bewerten“) | „Erstmal setzen wir A um, aber ich brauche eine belastbare Alternativlösung. Vor allem für den Fall, dass die Website mal live gehen sollte, ist mein eigenes Claude Konto natürlich keine Option“ | Jetzt Claude-Abo (A). Zusätzlich eine belastbare Alternative für den Live-Betrieb ausarbeiten (kommerzielle API mit Auftragsverarbeitungsvertrag, kein Training, möglichst EU); CV-KI anbieterunabhängig bauen, damit der Wechsel nur Konfiguration ist. Teil des Umbau-Plans (Q19). | entschieden; Alternative offen |
| Q33 | CV einmal strukturiert einlesen (Vorschlag des Nutzers) | „Nachdem ein CV hochgeladen wird, wird in der ersten Nacht der CV vom LLM eingelesen und die Infos strukturiert festgehalten. Beim Abgleich wird dann nicht wieder der CV aufgerufen, sondern nur dieser Text aus dem CV. Dadurch sparen wir Token weil wir nicht täglich die PDF lesen müssen.“ | Übernommen: pro CV-Version einmal Text gewinnen (Text-PDF/Word ohne KI, Scan per Claude, Q24) und einmal ein strukturiertes Profil mit wörtlichen Belegstellen erzeugen; Abgleiche nutzen nur das Profil. Neu bei geänderter Version/Korrektur. | übernommen |

| Q34 | CV-KI im Live-Betrieb: Nutzer-eigenes Abo? | Vorschlag: „Jeder Nutzer kann sein eigenes Claude oder GPT oder Gemini Abo für seine eigenen CV Abgleiche nutzen. Ist das umsetzbar?“ – auf Claudes Antwort (Abo-Weiterleitung von Anthropic verboten; Alternativen eigener API-Schlüssel / MCP-Anschluss im eigenen Assistenten / Kopieren-Einfügen): „Alle 3 Optionen sind absolute No Gos. Sei kreativ. Finde eine Lösung, wie wir das gratis umsetzen können.“ | Ausgeschlossen: Nutzer-API-Schlüssel, MCP-Anschluss, Kopieren/Einfügen. Gesucht: kostenlose Lösung ohne Aufwand für Nutzer. Claudes Vorschläge: (1) eingebautes Chrome-Modell (Prompt API, Gemini Nano, auf dem Gerät), (2) Bedeutungsvergleich mit kleinem Embedding-Modell + Regeln, (3) Oracle-Gratis-Server mit offenem Modell; Empfehlung 1+2 kombiniert. Antwort: „Deine Empfehlung klingt gut“. | entschieden: 1+2 für Live-Betrieb, vorher Wegwerf-Test |

| Q35 | Stichwörter für automatischen CV-Abgleich: Quelle | „Eigene neue Liste (Empfohlen)“ (Anlass, Nutzerfrage: „Was, wenn ich den Abgleich bei Stellen will, die bestimmte Stichwörter beinhalten? Nicht nur bei denen, die ich als gemerkt markiere?“) | Neue Liste „Automatisch abgleichen bei“ auf der Konto-Seite, je Nutzer, getrennt von „Wichtige Punkte“. | entschieden |
| Q36 | Stichwort-Treffer: wo | „Nur im Titel (Empfohlen)“ | Eine offene Stelle wird automatisch abgeglichen, wenn ein Stichwort im Titel steht. Gemerkte Stellen haben Vorrang (privat: Grenze 50/Nacht). | entschieden |
| Q37 | Wer nutzt welche CV-KI | Nutzeranweisung: „Baue diese Variante für jeden ein, der nicht Admin der Seite ist“ | Admin: Claude-Abo, nächtlich 03:00 (Q32). Alle anderen Nutzer: kostenloser Abgleich im Browser (Bedeutungsvergleich + Chrome-Modell, Q34), ereignisgesteuert (beim Merken, CV-Upload, Seitenöffnen). | entschieden |

| Q38 | Admin gibt Claude-Abgleich für einzelne Nutzer frei? | Wunsch: „Bzw. ich möchte lieber selbst manuell freigeben können, bei wem ein CV Abgleich über mein Claude Konto geht und bei wem nicht“ – nach Claudes Hinweis (Anthropic verbietet Anfragen über Abo-Zugangsdaten im Auftrag anderer Nutzer): „A“ | Nur der Admin nutzt das Claude-Abo; alle anderen Nutzer ausschließlich den Browser-Abgleich. Keine Freigabe-Liste, keine manuell angestoßenen Abgleiche für andere. Bestätigt Q37. | entschieden |

| Q39 | Vorauswahl des CVs per Bedeutungsvergleich (Vorschlag des Nutzers) | „Wird das nicht zu viel für das Kontingent meiner Freunde werden? Macht es vllt. Sinn, dass der CV, der verglichen werden soll für die Stelle in einer Vorauswahl durch den Bedeutungsvergleich ausgesucht wird?“ | Übernommen (Browser hat kein Kontingent, spart aber Rechenzeit): Stufe 1 prüft alle CV-Versionen, Stufe 2 nur den besten (bei knappem Abstand die zwei besten) und nur Grenzfälle. Gilt auch für den Claude-Weg des Admins. | übernommen |
| Q40 | Datenschutz: CV auf dem Server, Hinweis bei Registrierung? | „Prüfe außerdem, ob ich im Bezug auf deutsche Gesetze rund um Datenschutz den CV auf dem Server lassen darf? Muss dafür eine Art disclaimer erscheinen, dem Nutzer bei der Registrierung zustimmen müssen?“ | Claudes Einordnung (keine Rechtsberatung): Speichern über Art. 6 Abs. 1 lit. b zulässig; wegen möglicher Art.-9-Daten ausdrückliche Einwilligung beim ersten CV-Upload empfohlen, bei Registrierung nur Link zur Datenschutzerklärung. To-dos: Datenschutzerklärung ergänzen, Bedeutungsmodell selbst ausliefern, CV-Daten aus dem GitHub-Backup ausschließen, AVV mit Supabase/Vercel/GitHub prüfen, Löschen vollständig. | Einordnung gegeben; Umsetzung im CV-Design |

| Q13 | Portal-Erkennung freigeben (Wiedervorlage) | „Ja, bauen (Empfohlen)“ | Baustein laut Portalplan bauen: Karriere-Link prüfen, Greenhouse/Ashby/Personio erkennen, unbekannte Links verständlich melden; ohne Seitenabruf und automatische Anbindung. Nach dem Groq-Abschluss. | entschieden |
| Q41 | Grundsatz Firmenauswahl und Ranglisten (nach Rechte-Audit) | per Auswahl entschieden (Rückfragen im Gespräch geklärt) | Firmenauswahl auf Basis offener Quellen (EU-Scoreboard, Wikidata, EPA, CORDIS, offen lizenzierte Listen). Angezeigte Ränge nur, wo die Lizenz es für den jeweiligen Nutzerkreis erlaubt; jeder Rang-Eintrag hat eine Sichtbarkeit (Admin / angemeldet / öffentlich), per RLS durchgesetzt. Admin kann eine Liste von Hand einfügen (Freitext, HTML oder PDF; Groq extrahiert Firma, Rang, Jahr; Vorschau vor dem Speichern). | entschieden |
| Q42 | Behörden und Forschungseinrichtungen als Firmen | „Ja, mitzählen (Empfohlen)“ | Bundeswehr, Charité, Fraunhofer, Max-Planck u. ä. gehören zur Firmenauswahl. | entschieden |
| Q43 | Einheit „Firma“ bei Konzernen | „Je Karriereportal (Empfohlen)“ | Jede Marke mit eigenem Karriereportal ist ein eigener Eintrag (wie bisher). | entschieden |

| Q44 | Was zählt als „Stelle in Deutschland“ | „Auch Remote weltweit“ | Zusätzlich zu Ort in DE und Remote Europa/EMEA auch Remote-Stellen ohne Länderbeschränkung („worldwide“, „anywhere“). Filteränderung in `scraper/filter.py` offen. | entschieden |
| Q45 | Whitelist: für welche Stellen | „Alle Stellen der Firma“ | Bei Whitelist-Firmen wird keine Stelle wegen „Studium: nein“ ausgeblendet, auch einfache Tätigkeiten nicht. | entschieden |
| Q46 | Whitelist: Pflege | „Häkchen, sofort wirksam (Empfohlen)“ | Admin-Häkchen je Firma auf der Konto-Seite, ohne Nachtlauf wirksam. | entschieden |
| Q47 | Prestige-Listen vs. Whitelist | „Prestige ergänzt (Empfohlen)“ | Prestige-Firmen kommen automatisch dazu; Admin-Häkchen haben Vorrang (auch Abwählen). Welche Listen erlaubt sind, hängt an Q41. | entschieden |

| Q48 | KI-Kapazität: Vorrang | „Neue + Filterprofil zuerst (Empfohlen)“ | Nachtlauf fasst zuerst neue Stellen zusammen, dann zu gespeicherten Filtern/Stichwörtern passende, dann den Rest. | entschieden |
| Q49 | TK per Playwright | „Erst bei Bedarf (Empfohlen)“ | Kein Browser im Nachtlauf, bis mehrere wichtige Firmen ihn brauchen. | entschieden |
| Q50 | Mistral-Prüfung | „Ja, wie geplant (Empfohlen)“ | Phase-4-Prüfung laut `docs/phasen-vorarbeit.md` (8 Schritte), nur öffentliche Anzeigentexte. | entschieden |

| Q51 | Linksammlung zu Ranglisten | „Sammelseite mit Links (Empfohlen)“ | Bereich „Rankings zum Stöbern“ mit einfachen Links auf aktuelle Ranglisten, ohne Ränge, Logos oder Einbettung, für alle sichtbar. | entschieden |

Planungsrunde für Codex (Nutzer, 2026-11-17): „Lass uns mal Pläne für alle Phasen festlegen, damit ich mit Codex diese Pläne ausführen kann sobald ich kein Claude Limit mehr habe. Claude nutzt die Skills für Planung und strukturierte Fragen viel besser, daher möchte ich mit dir alle Details klären“.

| Q55 | Reihenfolge der Phasenpläne und des Baus durch Codex (Groq schließen Nutzer und Claude vorher ab) | „4 → 6 → 5 → 3 (Empfohlen)“ | Phase 4 (Firmen/Ranglisten) → Phase 6 (CV-Abgleich) → Phase 5 (KI-Filter) → Phase 3 (Kalender/Gmail; Google-Zugriffsrisiko vorher recherchieren). Ersetzt die Reihenfolge 4 → 3 → 5 → 6 in CLAUDE.md 6. | entschieden |

Fragetext Q55 (Claude, Auswahl): 4 → 6 → 5 → 3 (Empfohlen) / 6 → 4 → 5 → 3 / wie in CLAUDE.md: 4 → 3 → 5 → 6.

| Q56 | Wie werden Firmen aus offenen Quellen aktiv? | Freitext: „Abhängig von den Listen, ich kenne mich nicht aus und weiß nicht, was für Firmen in welcher Liste stehen, bzw. warum sie dort stehen. Mir ist wichtig, dass es sich bei den Listen jeweils um die Top xxx handelt, also eine Art Ranking oder so, damit ich sicher weiß, dass die Firmen groß oder sehr gut oder beliebt sind oder so“ | Firmenquellen müssen Ranglisten bzw. „Top N“ sein (Grund für die Aufnahme erkennbar); ein reines Nachschlagewerk wie Wikidata ist keine Liste, nur Datenquelle. Claude erklärte daraufhin, welche offenen Quellen echte Ranglisten sind (siehe Q57). | beantwortet |
| Q57 | Welche Listen bestimmen die Firmenauswahl? | Freitext: „Ich verstehe die Frage nicht. Die Firmennamen sollen jeweils aus jeder der Listen übernommen werden. Dafür sind die Listen ja da“ | Alle erklärten offenen Listen liefern Firmen: EU R&D Scoreboard (World 2000/EU 800), DAX/MDAX/SDAX/TecDAX (über Wikidata), „Top 20 je Branche nach Mitarbeitenden“ (aus Wikidata berechnet), größte Unternehmen Deutschlands (Wikipedia, Lizenzkette prüfen), Patent-Rangliste des EPA, EIC-geförderte Startups, Behörden/Forschung (Q42). Firmen werden automatisch übernommen; Ränge nur sichtbar, wo die Lizenz es erlaubt (Q41). | entschieden |

| Q58 | Firmen, deren Karriereseite/Portal das Programm nicht findet | Freitext: „Was heißt, dass das Programm etwas nicht finden kann. Ich dachte Programm und Claude suchen gemeinsam nach der Karriereseite einmalig für jede Firma, dann ist das für jede Firma ja festgelegt. Die Liste der Firmen ändert sich ja nur jedes halbe Jahr oder Jahr oder so, also nicht monatlich“ | Einmalige Ersteinrichtung je Firma: erst das Programm (Website aus Wikidata → Karriereseite → Portal erkennen), für den Rest recherchiert Claude (CLAUDE.md 4.3, öffentliche Firmendaten) Karriere-Link, Größe und Branche mit Quelle. Ergebnis wird fest gespeichert; neu gesucht nur für neue Firmen einer neuen Listen-Ausgabe oder bei defektem Portal (4f). | entschieden |

Fragetext Q58 (Claude, Auswahl, frei beantwortet): Admin-Liste zum Nachtragen (Empfohlen) / einfach weglassen / Liste + Claude-Vorschlag.

| Q59 | Zusatzfirma eines Freundes, Portal nicht gefunden (Claude darf für Freunde nicht suchen, Q38) | „Freund gibt Karriere-Link (Empfohlen)“ | Formular fragt nach Link zur Karriereseite oder einer Stellenanzeige; das Programm erkennt daraus das Portal; sonst Hinweis „diese Seite kann jobradar nicht lesen“. Keine Claude-Recherche für Freunde. | entschieden |

Fragetext Q59 (Claude, Auswahl): Freund gibt Karriere-Link (Empfohlen) / Admin bekommt Bescheid / Zusatzfirmen erst später.

| Q60 | Inhalt des täglichen Telegram-Digests | „Nur passende + Wunschfirmen (Empfohlen)“ | Neue Stellen, die zu gespeicherten Filtern/Stichwörtern passen, plus alle neuen Stellen der Wunscharbeitgeber; je Stelle eine Zeile mit Link, dazu „X weitere neue Stellen“ als Link zur Website. | entschieden |

Fragetext Q60 (Claude, Auswahl): nur passende + Wunschfirmen (Empfohlen) / nur Zahlen + Link / alles Neue.

| Q61 | Wo liegen die Firmendaten? | „Weg 1“ mit Zusatzbedingung zur Herkunftsanzeige (Wortlaut nicht im öffentlichen Repo) | Firmen aus offenen Quellen als Datei im Repo (Name, Karriere-Link, Portal, Größe, Branche, Quelle; Änderungen per Pull Request), Nachtlauf überträgt in die Datenbank. Alle übrigen Firmen (Zusatzfirmen, vom Admin von Hand ergänzte) nur in der Datenbank; ihre Herkunft sieht nur der Admin, Firma und Stellen sehen alle (bzw. bei Zusatzfirmen nur der Nutzer). Öffentlich einsehbar ist eine Herkunft nur bei offenen Quellen. | entschieden |

Fragetext Q61 (Claude, Auswahl): Weg 1: Repo + DB (Empfohlen) / Weg 2: nur Datenbank.

| Q62 | Rückmeldung zum Phase-4-Design (Nutzer, frei) | „zusatzfirmen werden dem Admin ebenfalls gemeldet. Der Admin kann die Zusatzfirmen auch für sich selbst oder alle freigeben. […] 4. Warum immer nur 100 Firmen pro Nacht? Das kann doch zu 90% durch reinen code geregelt werden. Alles, wo durch reinen Code nicht die Karriereseite gefunden werden kann, kann gemeinsam am näcshten morgen mittels Claude Code geprüft werden.“ | Neue Zusatzfirmen erscheinen in einer Admin-Liste (Firmenname, Link, Anzahl Nutzer, ohne Nutzernamen); Admin gibt für sich oder für alle frei; Formular und Datenschutzerklärung nennen das (Ausnahme von CLAUDE.md 4.6 nur für Firmenname/Link). Einrichtungslauf für alle Kandidaten auf einmal (Fortsetzung in der nächsten Nacht nur bei Zeitlimit); Rest gemeinsam am Morgen in einer Claude-Code-Sitzung, kein nächtlicher Claude-Workflow. | entschieden |

| Q63 | Wie nutzen alle Nutzer die Chrome-Erweiterung, sobald die Seite live ist? (Nutzerfrage) | Claudes Empfehlung: jetzt Download von der Konto-Seite (ZIP, „Entpackte Erweiterung laden“, Anleitung mit eigener Adresse zum Kopieren); Chrome Web Store „nicht gelistet“ erst bei mehr Freunden oder öffentlichem Start (kostet einmalig Gebühr, ausdrückliche Zustimmung nötig). Antwort: „Der von dir genannte Plan passt“ | Paket „Erweiterung verteilen“ (Weg A) für Codex; Store-Veröffentlichung später als eigene Entscheidung (CLAUDE.md 3.1). | entschieden |

| Q64 | Anzeige ohne Abschluss (Groq `abschluss = null`) auf der Stellenseite (Anlass, Nutzerfrage 2026-11-18: „Wenn bei Abschluss "null" steht, wie wird das am Ende auf meiner Seite angezeigt?“) | „Nichts anzeigen (wie heute)“ | Leere Felder bleiben in „Das bringst du mit“ weggelassen; keine Zeile „nicht genannt“. | entschieden |

Fragetext Q64 (Claude, Auswahl): „Abschluss: nicht genannt“ (Empfohlen) / nichts anzeigen (wie heute).

Nutzer 2026-11-18 zur Groq-Probe v13 (A und B je 20 Anzeigen): „Das passt alles für mich als Admin.“ Dazu: „Lass für andere Leute, die die Website nutzen das Sprachniveau drin. Meine Freundin soll eine der testerinnen sein. Deutsch ist nicht ihre Muttersprache. Bei ihren soll einerseits die erforderlichen Sprachkenntnisse in der Zusammenfassung angezeigt werden, andererseits soll sie einen Filter setzen können, der ihr nur Stellen anzeigt mit Deutsch B1, B2, C1, Muttersprache, damit sie das vorab entscheiden kann. Für andere meiner Freunde ist das aber vielleicht nicht relevant, daher sollen meine aktuellen Ausschlusskriterien bei der Zusammenfassung zusätzlich für jeden Nutzer auswählbar sein, damit jemand sagen kann, dass z.B. die Sprache doch in der Zusammenfassung auftaucht“ (personenbezogene Angabe zur Testerin hier nur sinngemäß nötig; Wortlaut ohne Namen).

| Q65 | Filter „Mein Deutschniveau“: Stellen ohne Niveau-Angabe | „Zeigen mit Hinweis (Empfohlen)“ | Sichtbar mit Markierung „Deutsch: Niveau nicht angegeben“. | entschieden |
| Q66 | Welche Ausschlussregeln sind je Nutzer wieder einschaltbar? | „Sprachkenntnisse“ | Nur Sprachen (aus dem Steckbrief, ohne KI) sind wählbar; Standard aus für den Admin, an für alle anderen. Vollzeit/Befristung und Qualitätsregeln bleiben fest. | entschieden |

Präzisierung zu Q65 (Nutzer 2026-11-18): „„Deutsch von Vorteil“: Die Stelle bleibt immer sichtbar.“ sollte aber trotzdem genau so angegeben werden“ → Hinweis „Deutsch von Vorteil“ wird immer ausdrücklich angezeigt (Design ergänzt).

Fragetexte Q65/Q66 (Claude, Auswahl): Q65 zeigen mit Hinweis (Empfohlen) / ausblenden / eigenes Häkchen im Filter. Q66 Mehrfachauswahl Sprachkenntnisse / Vollzeit-Befristung / Qualitätsregeln (Empfehlung: nicht wählbar).

Prüfung 2026-11-18 (Nutzerfrage „Hast du das mit den Sprachkenntnissen schon geprüft?“): Steckbrief-Regel an den 40 Probe-Anzeigen: 24 erwähnen Deutsch; 3 richtig mit Niveau, 1 falsch, 6 verpasst trotz Niveau, 9 nur vage Worte, 5 nur „von Vorteil“.

| Q67 | Wie wird das verlangte Deutschniveau zuverlässig erkannt? | „Bessere Regeln (Empfohlen)“ | Steckbrief-Regel ausbauen und an den 40 Anzeigen als Testfälle messen; keine Groq-Änderung. | entschieden |
| Q68 | Vage Worte ohne Stufe | „Übersetzen (Empfohlen)“ | „gute“ = B2; „sehr gute“, „fließend/fluent/fluency“, „business-level“, „excellent“ = C1; „verhandlungssicher“ = C2; „Muttersprache/native“ = Muttersprache; im Filter mit „≈“ als geschätzt markiert. | entschieden |

Fragetexte Q67/Q68 (Claude, Auswahl): Q67 bessere Regeln (Empfohlen) / Groq zusätzlich fragen. Q68 übersetzen (Empfohlen) / als „nicht angegeben“.

Nutzer 2026-11-18 nach erfolgreichem Vercel-Test der Groq-Erkennung aus Text: „Es hat geklappt. Die Funktionalität ist mir aber ehrlich gesagt nicht so wichtig. Mir ist wichtiger, dass die Seite aus einem Link direkt die Stelle erkennt“.

| Q69 | Bei welchen Links klappt die Erkennung heute nicht? (Mehrfachauswahl: LinkedIn / StepStone, Indeed, XING / Karriereseiten großer Firmen / andere Karriereseiten) | „All das. Stell aber sicher, dass du nichts verbotenes machst!!! Wenn du das mit Linkedin und StepStone regeln willst, musst du wirklich die Stelle auf der originalquelle finden, ohne linkedin aufzurufen“ | Alle vier Arten verbessern. Jobportale werden nie aufgerufen (Q16 bleibt); bei Portal-Links wird die Stelle auf der Karriereseite der Firma gesucht. | entschieden |
| Q70 | Was heißt „direkt erkennen“? | „Komplette Stelle (Empfohlen)“ | Firma, Titel, ganzer Anzeigentext, Steckbrief und Groq-Zusammenfassung wie bei Stellen der Stellenliste. | entschieden |

| Q71 | Wann wird die bessere Link-Erkennung gebaut? | „Schnellstart + Rest in Phase 4 (Empfohlen)“ | Paket Link-Schnellstart (JobPosting von beliebigen Firmenseiten) vor Phase 4, Design `docs/superpowers/specs/2026-11-18-link-schnellstart-design.md`; Workday/SuccessFactors und Suche zu Jobportal-Links als Teil 4g nach 4c. | entschieden |
| Q72 | Linksammlung „Rankings zum Stöbern“: wo läuft die monatliche Pflege durch Claude? (Anlass, Nutzer 2026-11-18: „Ich möchte aber, dass die Links zu den Rankings von Claude erstellt werden und einmal pro Monat aktualisiert werden“) | „Privates Repo (Empfohlen)“ | Monatlicher Claude-Ablauf im privaten Repo schreibt nur Titel und Link in die Datenbank (wie Q51). Kein Admin-Formular für die Links in 4d. | entschieden |
| Q73 | Sollen Gäste ohne Konto Ränge sehen? (Nutzerfrage: „Warum ist das der Fall?“) | Nutzer: „Rände nur für Angemeldete!!! Falls ich das jemals kommerziell machen wollen würde, müssen wir nochmal bewerten, was wer sehen kann. Schreibe das in den Backlog mit dem Hinweis“ | Ränge nie für Gäste; Sichtbarkeitswerte nur `admin`/`angemeldet`. Backlog-Hinweis beim Umbau-Plan für kommerzielle Nutzung. | entschieden |
| Q74 | Wie viele neue Reparaturen durch Claude pro Nacht? (Nutzerfrage: „Reparatur Issues die behoben werden, oder die gespeichert/festgehalten werden?“) | „3 pro Nacht (Empfohlen)“ | Höchstens 3 neue Issues mit Reparatur je Nacht; alle Probleme werden immer im Laufbericht gespeichert und per Telegram gemeldet. | entschieden |
| Q75 | Wie viele eigene Firmen je Nutzer? (Nutzerfrage: „Woher kommt diese Regel?“ – die 20 war Claudes Vorschlag) | „50 je Nutzer (Empfohlen)“ | Grenze 50 je Nutzer; Portale: alle, die der Nachtlauf lesen kann (Greenhouse, Ashby, Personio, Recruitee; später Adapter aus 4c-3). | entschieden |
| Q76 | Workday-Karriereseiten: wie abrufen? (Workday-Bedingungen verbieten Auslesen von workday.com und Workday-Schnittstellen; Firmen-Karriereseiten erlauben laut robots.txt das Lesen und bieten eine Sitemap) | „Nur Sitemap + Stellenseite (Empfohlen)“ | Workday/SuccessFactors nur über die angebotene Sitemap und die Stellenseiten (vorhandener Sitemap-Adapter), nie `/wday/cxs/`; `career*.successfactors.*` gesperrt (robots.txt). | entschieden |
| Q77 | Wikipedia-Liste „Größte Unternehmen Deutschlands“ nutzen? (geprüft: zwei Teile aus Quellen ohne offene Lizenz, einer mit Zahlen von 2020) | „Weglassen (Empfohlen)“ | Keine Wikipedia-Liste; große Firmen über Top 20 je Branche und Börsenindizes. | entschieden |
| Q78 | EIC-Startups: CORDIS-Lizenz offen, robots.txt verbietet Programmen den Download-Ordner | „Einmal im Jahr von Hand (Empfohlen)“ | Nutzer lädt die CORDIS-Datei jährlich im Browser; Programm liest sie lokal; Parser als Nachtrag nach dem ersten Download. | entschieden |
| Q79 | Wann kommen „Firmen im Filter ausschließen“ und „frühere Suchen speichern“? (Nutzerwunsch 2026-11-19: „Ich möchte auf der Website in den Filtern auch Firmen ausschließen können. Außerdem möchte ich frühere Suchen speichern können“) | „In Phase 5 lassen“ | Beides in Phase 5 (Sperrliste für Firmen, gespeicherte Suchprofile, CLAUDE.md 4.1); vermerkt in `docs/phasen-vorarbeit.md`. | entschieden |
| Q80 | „Top 20 je Branche“ aus Wikidata laut Probe unzuverlässig – wie weiter? | „Durch „Top 300 Arbeitgeber“ ersetzen“ | Liste „Top 300 Arbeitgeber“ (größte deutsche Arbeitgeber laut Wikidata, mit Reparaturen) statt Top 20 je Branche. | entschieden |
| Q81 | EU-Scoreboard: wie viele Firmen? | Nutzer: „Nur Top 250 weitweit, ohne alle 800 EU Firmen dazu zu nehmen“ | Nur Rang 1–250 der World-2000-Liste, keine EU-800. | entschieden |
| Q82 | Quellen ohne Rang (EIC, Behörden/Forschung, heutige 13 Firmen): welche bleiben? | „EIC-Startups“ | Nur EIC bleibt; Behörden-/Forschungsliste entfällt (ersetzt Q42). Nutzer zusätzlich: „Das brauche ich nicht: Wohlfahrtsverbände, Unis, Polizei und Bundeswehr“. | entschieden |
| Q83 | Was passiert mit den 10 heutigen Firmen ohne Listenplatz? | Nutzer: „Gibt es keine Liste, die Top Defence Startups oder wertvollste Startups aufnimmt? Da wäre Helsing und Quantum Systems doch safe dabei... Ansonsten im Zweifel alle 13 behalten als meine eigene Auswahl“ | Keine offene Liste dafür gefunden (Wikidata kennt weltweit nur 48 „Unicorns“, ohne diese Firmen) → alle 13 bleiben als Auswahl des Admins (Sichtbarkeit Q93). | entschieden |
| Q84 | Wie wird „Top 300“ aktiv? | „Automatisch, Fehler später“ | Liste geht automatisch live; Fehler streicht der Nutzer über `data/firmen_korrekturen.csv`. | entschieden |
| Q85 | Welche Arbeitgeber nicht in „Top 300“? | „Kliniken und Pflegeheime“, Nutzer: „Keine Landesministerien“ | Ausschluss Kliniken, Pflegeheime, Landesministerien (dazu Q82-Zusatz); öffentliche Banken und Krankenkassen bleiben. | entschieden |
| Q86 | Börsenindizes: SDAX und TecDAX auch? | „Alle vier (Empfohlen)“ | DAX, MDAX, SDAX, TecDAX vollständig. | entschieden |
| Q87 | Scoreboard Top 250 weltweit, egal wo der Sitz ist? | „Ja, so (Empfohlen)“ | Wie Q81, Sitz egal; aktiv nur mit Stellen in DE/remote. | entschieden |
| Q88 | EPA Top 100: Firmen für alle, Rang nur Admin? | „Ja, so (Empfohlen)“ | Wie gefragt. | entschieden |
| Q89 | Welche EIC-Startups? | „Accelerator, ganz Europa“ | EIC-Accelerator-Geförderte aus ganz Europa; aktiv nur mit Stellen in DE/remote. | entschieden |
| Q90 | Firma fällt von allen Listen – was dann? | „Stellen verschwinden (Empfohlen)“ | Wie CLAUDE.md 4.8; Bewerbungen bleiben. | entschieden |
| Q91 | Behörden in „Top 300“? | Nutzer: „Alle Behörden außer Auswärtiges Amt und BND raus“ | Behörden und Verwaltungen raus, Ausnahmen Auswärtiges Amt und BND; Bundesbank bleibt als öffentliche Bank. | entschieden |
| Q92 | Unicorns (wertvolle Startups) als Quelle? | Nutzer wünscht deutsche und [Listenname geschwärzt, Q-Datenschutz 06.12.] | Keine Liste mit offener Lizenz vorhanden; keine automatische Quelle. | entschieden |
| Q93 | Die 13 heutigen Firmen: für wen sichtbar? | „Nur für mich“ | Werden mit 4e private Firmen des Admins; Zusatzfirmen-Limit 50 gilt nicht für den Admin (Nutzer: „Es soll außerdem zwar für alle ein Limit von 50 eigenen Firmen gelten, für den Admin gilt das aber nicht“). | entschieden |
| Q94 | Wie viele Firmen je Liste? (Nutzer 2026-11-19: „Als zweites möchte ich festlegen, dass wir aus jeder Liste, auch die, bei denen ich gesagt habe top 300, doch nur die top 200 Companies nehmen. Wie viele Firmen haben wir dann etwa in Summe?“) | Nutzerfestlegung | Aus jeder Liste höchstens Top 200 (Arbeitgeber-Liste 200 statt 300, Scoreboard 200 statt 250). Schätzung Claude: roh ~3.100, ohne Doppelte ~1.500–2.000, aktiv ~900–1.300. | entschieden |
| Q95 | Listen ohne Rang (EIC) und Listen unter 200 Firmen? | Nutzer: „Ausnahme von der 200 Grenze, wenn eine Liste weniger als 200 Firmen hat“ | Kleinere Listen ganz. Für EIC (mehr als 200, ohne Rang) Claudes Vorschlag bis zur Gegenrede: die 200 zuletzt geförderten; ersetzt durch Q97. | entschieden (Q97) |
| Q96 | Nutzer sehen Kategorien statt Einzellisten? Vorschlag: Top-Arbeitgeber · Beliebt bei Studierenden · Große Unternehmen · Börsennotiert · Innovation · Wachstum & Startups · Top-Gehalt Tech | Nutzer: „Das passt so. … Ich möchte für mich aber nicht nur den Rang sehen, sondern auch nach Rang sortieren können“ | Sieben Kategorien als Filter; wer eine Liste sehen darf, sieht Rang und sortiert nach Rang. | entschieden |
| Q97 | EIC Accelerator ohne Rang, mehr als 200 Firmen: welche 200? | Nutzer: „200 mit höchster Förderung“ | Die 200 Firmen mit der höchsten EU-Förderung (ersetzt Claudes Vorschlag aus Q95). | entschieden |
| Q98 | Eine Kategorie, zu der nur eine einzige Quelle beiträgt: trotzdem für alle Angemeldeten zeigen? | Nutzer: „So lassen“ | Alle sieben Kategorien bleiben wie in Q96 festgelegt. | entschieden |
| Q99 | Weitere Listen zur Auswahl vom 2026-11-19 ergänzen? | Nutzer: „Nichts, war ein Versehen“ | Es bleibt bei der getroffenen Auswahl. | entschieden |
| Q100 | Für welche Phase als Nächstes Fragen klären bzw. den Plan schreiben? | Nutzer: „Phase 6 CV-Abgleich (Empfohlen)“ | Als Nächstes Phase 6: Claude prüft Abo-Kontingent und Abo-Bedingungen, dann Design und Plan. | entschieden |
| Q101 | Wie viele Stellen merkst du dir pro Woche ungefähr vor? (für die Kontingent-Schätzung Phase 6) | Nutzer: „10–30“ | Normale Woche ≈ 40 Abgleiche inkl. Stichwort-Treffer, ≈ 0,4 Mio. Tokens (Schätzung, `docs/plans/2026-11-16-cv-abgleich.md`). | beantwortet |
| Q102 | Wie viele CV-Versionen wirst du hochladen? | Nutzer: „5 oder mehr“ | Mit 6 Versionen gerechnet; mehrere Stellen je Aufruf bündeln, damit die CVs nur einmal mitgelesen werden. | beantwortet |
| Q103 | Admin: sofort vorläufige Farben aus dem kostenlosen Bedeutungsvergleich im Browser, Grenzfälle nachts durch Claude? (Anlass, Nutzer: „Aber die Farben werden ja auch erstellt beim gratis Modell ohne Claude, oder?“) | Nutzer: „Ja, sofort + nachts genauer (Empfohlen)“ | Admin bekommt beim Merken sofort Grün/Gelb aus Stufe 1, Grenzfälle als „wird heute Nacht geprüft“; der Nachtlauf ersetzt das vorläufige Ergebnis. Kein zusätzliches Kontingent. Ergänzt Q37. | entschieden |
| Q104 | Welchen Bereich als Nächstes klären und planen? | Nutzer: „Phase 4g Stelle aus Link“ | Nächster Plan: 4g (Stelle aus Portal-Link auf der Originalquelle finden); Codex baut es erst nach 4b/4c. | entschieden |
| Q105 | Freunde: Chromes eingebautes Modell muss erst heruntergeladen werden (mehrere GB, Klick nötig). Wie umgehen? (Anlass, Nutzer: „Hast du für Phase 6 keine Fragen an mich? Ist alles endgültig geklärt?“) | Nutzer: „Knopf anbieten (Empfohlen)“ | Hinweis mit Größe und Knopf „Genauer prüfen: Chrome-KI einmalig laden“; ohne Klick bleibt es bei Grün/Gelb. Ersetzt „kein Download auslösen“ im Plan 6b. | entschieden |
| Q106 | „Wichtige Punkte“ nach Bedeutung (CLAUDE.md 6) fehlte im Konzept. Was damit tun? | Nutzer: „In 6b mitnehmen (Empfohlen)“ | Neuer Task 5 in Plan 6b: gleicher Bedeutungsvergleich im Browser, für alle, kein Claude-Kontingent. | entschieden |
| Q107 | 4g: Wann die Originalstelle zu einem Portal-Link suchen? | Nutzer: „Sofort + neue Firmen nachts (Empfohlen)“ | Bekannte Firma sofort in den jobradar-Stellen; unbekannte Firma (Website, Portal, Stelle) im Nachtlauf. | entschieden |
| Q108 | 4g: Was passiert mit einer unbekannten Firma, deren Stelle gefunden wurde? | Nutzer: „Nur Stelle + Knopf (Empfohlen)“ | Nur diese Stelle wird übernommen; Knopf „Firma dauerhaft beobachten“ macht sie zur Zusatzfirma (4e, zählt zur Grenze 50). | entschieden |
| Q109 | 4g: Kein Treffer mit gleichem Titel auf der Firmenseite? | Nutzer: „Ähnliche zur Auswahl (Empfohlen)“ | Bis zu 5 ähnliche Stellen (ohne KI, gemeinsame Wörter) zur Auswahl; „Keine davon“ behält Firma/Titel mit Hinweis. | entschieden |
| Q110 | 4g: Firma ohne Website in Wikidata? | Nutzer: „Nur Hinweis“ | Hinweis „Original nicht gefunden“, kein Website-Feld. | entschieden |
| Q111 | Phase 6: Bewerbungen ohne Stelle in jobradar auch abgleichen? (Fund der Kontrollfrage beim 4g-Plan) | Nutzer: „Ja, auch abgleichen (Empfohlen)“ | Anforderungen aus der gespeicherten Anzeige der Bewerbung; 6a/6b und Migration 018 ergänzt. | entschieden |
| Q112 | Firmendaten falsch (z. B. Mitarbeiterzahl): soll Claude auf Wunsch recherchieren und eine Korrektur mit Quelle vorschlagen? (Fund der Kontrollfrage vor dem Hochladen; erste Fassung mit Label/Pull Request – Nutzer: „Ich verstehe die Frage nicht“) | Nutzer: „Ja, auf Klick (Empfohlen)“ | Knopf „Firmendaten prüfen lassen“ für den Admin; Claude recherchiert, Pull Request auf die Korrekturdatei, Nutzer bestätigt. Neuer Task 2b in 4f. | entschieden |
| Q113 | Wöchentlicher Kurzbericht (CLAUDE.md 4.3) fehlt in den Plänen. Was tun? | Nutzer: „Streichen“ | Entfällt; CLAUDE.md 4.3 angepasst. | entschieden |
| Q114 | Firmendaten anreichern (Rolle im Markt, Eigentümer, Gründungsjahr)? | Nutzer: „Mit Phase 5 Filtern (Empfohlen)“ | Felder und Quellen werden mit den Filtern in Phase 5 geklärt. | entschieden |
| Q115 | TK nur per „Mehr laden“: Playwright-Entscheidung? | Nutzer: „Nach Portal-Messung 4c (Empfohlen)“ | Entscheidung, wenn die Messung zeigt, wie viele Firmen nur per Browser gehen. | entschieden |
| Q116 | Phase 5, Unternehmen: welche Filter wirklich nutzen? (Mehrfachauswahl) | Nutzer: „Mitarbeiterzahl als Spanne, Eigentümer“ | Beide in Phase 5; Unternehmensalter und eigene Firmenbewertung in den Backlog. | entschieden |
| Q117 | Phase 5, Rolle: welche Filter? (Mehrfachauswahl) | Nutzer: „Jahre Berufserfahrung, Personalverantwortung, Vertriebsanteil“ | Alle drei in Phase 5; Abschluss siehe Q120. | entschieden |
| Q118 | Phase 5, Gehalt, Vertrag und Ort: welche Filter? (Mehrfachauswahl) | Nutzer: „Mindestgehalt, Vertragsdetails, Präsenztage / Remote-Gebiet“ | Alle drei in Phase 5; Umkreis um München in den Backlog. | entschieden |
| Q119 | Phase 5, Qualität und Suche: welche Funktionen? (Mehrfachauswahl) | Nutzer: „Ghost-Job-Ampel, Vermittler erkennen, Synonymgruppen“ | Alle drei in Phase 5; Muss-/Soll-Kriterien in den Backlog. | entschieden |
| Q120 | Nachtrag des Nutzers zu Q117 | Nutzer: „Ich habe ausversehen "Geforderter Abschluss" nicht angeklickt. Das soll aber auch filterbar sein“ | Geforderter Abschluss in Phase 5 (Text kommt schon von Groq, Regel übersetzt in Stufen). | entschieden |
| Q121 | Stellen ohne Angabe bei gesetztem Filter? | Nutzer: „Zeigen mit Hinweis (Empfohlen)“ | Sichtbar mit „nicht angegeben“; Häkchen „nur mit Angabe“ blendet sie aus (wie Q65). | entschieden |
| Q122 | Neue Groq-Felder für Bestandsstellen? | Nutzer: „Nach und nach (Empfohlen)“ | Neue Stellen zuerst, Bestand mit Rest-Kontingent je Nacht, gemerkte zuerst. | entschieden |
| Q123 | Firmen ausschließen: wie wirken? | Nutzer: „Beides (Empfohlen)“ | Ausschluss im Filter (Teil der gespeicherten Suche) und dauerhafte Sperrliste auf der Konto-Seite. | entschieden |
| Q124 | Gespeicherte Suchen mit Benachrichtigung? | Nutzer: „Nein, nur speichern“ | Nur speichern und wieder öffnen, keine Nachrichten. | entschieden |
| Q125 | Filter „Geforderter Abschluss“: wie funktionieren? | Nutzer: „Promotion soll nur wegfallen, wenn in der Anzeige ausdrücklich steht, dass Promotion benötigt wird, nicht so etwas wie Master oder Promotion. Diese Stelle müsste definitiv bleibem“ | „Mein Abschluss“ wie Deutschniveau; maßgeblich ist die niedrigste akzeptierte Alternative („Master oder Promotion“ = Master). | entschieden |
| Q126 | Ghost-Job-Ampel: Kriterien? (Mehrfachauswahl) | Nutzer: „Taucht immer wieder auf, Lange online“ | Mehr als 60 Tage online; gleiche Firma und gleicher Titel verschwindet und erscheint neu. Keine Groq-Bewertung. | entschieden |
| Q127 | Vermittler standardmäßig? | Nutzer: „Kennzeichnen, sichtbar (Empfohlen)“ | Markierung „Vermittler“, Filter zum Ausblenden. | entschieden |
| Q128 | Vertriebsanteil: Stufen? | Nutzer: „Kein / etwas / überwiegend (Empfohlen)“ | Drei Stufen durch Groq. | entschieden |
| Q129 | Mindestgehalt bei Spanne 60–75 k und Filter 70 k? | Nutzer: „Ja, obere Grenze zählt (Empfohlen)“ | Stelle erscheint; Spanne wird daneben angezeigt. | entschieden |
| Q130 | Neue Filter auch für Gäste? | Nutzer: „Nur für Angemeldete (Empfohlen)“ | Gäste behalten die bisherigen Filter; neue Spalten bleiben für Gäste gesperrt (Migration 007). | entschieden |
| Q131 | Kontrollfrage Phase 5: weitere Punkte aus CLAUDE.md 4.1? (Mehrfachauswahl) | Nutzer: „Dubletten zusammenführen, Workation, Rolle im Markt / Kundenbranche“ | Alle drei in Phase 5; Ansprechpartner/Bewerbungsweg in den Backlog. | entschieden |
| Q132 | Was ist mit „Rolle im Markt“ gemeint? (Geschäftsmodell / Marktposition / Beides) | Nutzer: „Geschäftsmodell (Empfohlen)“ | Hersteller, Zulieferer, Dienstleister, Beratung, Handel, Software/Plattform, Finanzdienstleister; Groq aus dem Firmenteil der Anzeigen. Marktposition entfällt (keine verlässliche Quelle). | entschieden |
| Q133 | Gehaltsschätzung für Stellen ohne Angabe – wohin? (Anlass, Nutzer: „Haben wir irgendwo im Plan noch festgelegt, dass du Gehälter schätzen sollst?“ – war zwischen Phase 4 und 5 hin- und hergeschoben, ohne Rückfrage) | Nutzer: „Phase 5, mit Filter (Empfohlen)“ | Schätzung aus Daten ohne KI (Firma → ähnliche Titel → Entgeltatlas nach Prüfung), markiert „geschätzt aus …“, Häkchen „Schätzung beim Filtern mitzählen“. Plan Phase 5 Task 0 und 3b. | entschieden |
| Q134 | Gehaltsschätzung Stufe 3: Entgeltatlas ohne offizielle Schnittstelle – was tun, wenn weder Angabe noch genug ähnliche Anzeigen? (Anlass, Nutzer: „Warum ist das nicht geprüft?“) | Nutzer: „Keine Schätzung (Empfohlen)“ | Stufe 3 entfällt; Stelle zeigt „Gehalt: nicht angegeben“. | entschieden |
| Q135 | LinkedIn verbietet Browser-Erweiterungen, die Inhalte kopieren – was soll die Erweiterung auf LinkedIn tun? | Nutzer: „LinkedIn ganz raus“ | Erweiterung übernimmt auf LinkedIn nichts; Link fügt der Nutzer selbst ein. | entschieden |
| Q136 | e5-small ist 118 MB statt ≤ 50 MB – wie für die Website lösen? | Nutzer: „Modell verkleinern (Empfohlen)“ | Codex kürzt den Wortschatz auf Deutsch/Englisch (6a Task 0b), Prüfung Ähnlichkeit ≥ 0,99. | entschieden |
| Q137 | Nachtrag des Nutzers zu Q135 | Nutzer: „XING uns Stepstone darfst du nicht auslesen“ / „Ich möchte mein LinkedIn Konto auf gar keinem Fall riskieren!“ | Erweiterung übernimmt auf LinkedIn, StepStone und XING nichts; keine Anleitung mehr, LinkedIn-Texte zu kopieren (Klicktest A10 geändert). | entschieden |
| Q138 | Phase 3 (Gmail/Kalender): für wen? | Nutzer: „Erst ich, Freunde später“ | Nur Admin, aber so gebaut, dass Freunde später dazukommen können (kein Persönlicher Modus). | entschieden |
| Q139 | Phase 3: welche Teile? (Mehrfachauswahl) | Nutzer: „Interview-Briefing, Mailverlauf an Bewerbung, Alle Mails von der Firma sollen ausgelesen werden und basierend darauf sollen Status, next steps etc. gesetzt werden“ | Briefing, Mailverlauf, Auswertung aller Firmenmails; Nachfass-Erinnerung in den Backlog. | entschieden |
| Q140 | Termine im Google Kalender anlegen? | Nutzer: „Eigener Kalender (Empfohlen)“ | Eigener Kalender „Jobradar“ (`calendar.app.created`), andere Kalender nur lesen. | entschieden |
| Q141 | Kanal für Briefing und Erinnerungen? | Nutzer: „Telegram (Empfohlen)“ | Telegram (Bot aus 4f). | entschieden |
| Q142 | Mail mit Einladung: setzen oder vorschlagen? | Nutzer: „Setzen, mit Hinweis (Empfohlen)“ | Automatisch setzen mit „Automatisch aus Mail vom …“ und „Rückgängig“; Einladung/Absage/Angebot zusätzlich per Telegram. Ersetzt CLAUDE.md 4.7 „nur vorgeschlagen“. | entschieden |
| Q143 | Welche Mails lesen? | Nutzer: „Firma + Bewerbungssysteme (Empfohlen)“ | Firmen-Domains und bekannte Bewerbungssysteme, wenn der Firmenname einer laufenden Bewerbung vorkommt. | entschieden |
| Q144 | Wie viel einer Mail speichern? | Nutzer: „Volltext (Empfohlen)“ | Absender, Betreff, Datum, Text ohne Anhänge, Link zu Gmail. | entschieden |
| Q145 | Briefing in Telegram / Vorbereitungsfragen | Nutzer: „Kurz + Link (Empfohlen)“ / „Claude erstellt sie (Empfohlen)“ | Telegram nur kurz mit Link; Briefing-Seite in jobradar; Claude erstellt Fragen. | entschieden |
| Q146 | Bauweise Phase 3 | Nutzer: „B: Knopf auf der Website“ | Knopf „Google verbinden“, Token verschlüsselt in der Datenbank (Claude hatte A empfohlen). | entschieden |
| Q147 | Website nur verschließen, nur stündlicher Lauf öffnet? | Nutzer: „Ja, so bauen (Empfohlen)“ | Öffentlicher Schlüssel in Vercel, privater nur im privaten Repo; Trennen im nächsten Lauf. | entschieden |
| Q148 | Welches Postfach? | Nutzer: „Entscheide ich noch“ | Entscheidung beim Verbinden; Anleitung empfiehlt eigene Bewerbungs-Adresse. | entschieden |
| Q149 | Nachtrag zur Pünktlichkeit des 1-Stunden-Briefings | Nutzer: „Dann stellen wir hier lieber 1,5std ein sicherheitshalber“ | Kurznachricht ab 2,5 h vorher → kommt etwa 1,5–2,5 h vorher. | entschieden |
| Q150 | Wie schnell Status nach Mail? | Nutzer: „Stündlich (Empfohlen)“ | Stündlicher Lauf im privaten Repo. | entschieden |
| Q151 | Mail-Texte und Gmail-Schlüssel im GitHub-Backup? | Nutzer: „Nicht sichern (Empfohlen)“ | Nicht im Backup; Mails neu aus Gmail holbar. | entschieden |
| Q152 | Telegram mit oder ohne Firmennamen? | Nutzer: „Mit Firma (Empfohlen)“ | Firma, Stelle, Uhrzeit, Art; nie Mailtext oder Personen. | entschieden |
| Q153 | Wie lange Mail-Texte aufbewahren? | Nutzer: „Solange die Bewerbung (Empfohlen)“ | Bis Bewerbung/Konto gelöscht oder per Knopf. | entschieden |
| Q154 | Gespeicherte Mails beim Trennen? | Nutzer: „Behalten (Empfohlen)“ | Bleiben; Knopf „Gespeicherte Mails löschen“. | entschieden |
| Q155 | Erinnerung für jährliche Hand-Quellen der Rankings mit Phase 3? | Nutzer: „Ja, per Telegram (Empfohlen)“ | Telegram, wenn Quelle älter als 12 Monate. | entschieden |
| Q156 | Markierung „Anzeige offline“ mitnehmen? | Nutzer: „Ja, mit Phase 3 (Empfohlen)“ | Hinweis in der Bewerbung plus Telegram. | entschieden |
| Q157 | Runde 1: In welcher Form liegen Anschreiben-Vorlagen in jobradar? | Nutzer: „Text + Briefkopf (Empfohlen)“ | Word-Datei hochladen oder Text einfügen, jobradar übernimmt nur den Text; Briefkopf einmal eintragen; PDF und Word im gleichen DIN-5008-Layout. | entschieden |
| Q158 | Fertiges Anschreiben an der Bewerbung speichern? | Nutzer: „Ja, an der Bewerbung (Empfohlen)“ | Wird als Anschreiben der Bewerbung abgelegt (bestehendes Feld). | entschieden |
| Q159 | „Mit Claude bearbeiten“: Rückweg des Texts? | Nutzer: „Claude macht die Datei“ | jobradar öffnet claude.ai mit Vorlage + Anzeige; Claude erstellt das Dokument selbst, kein Rückweg in jobradar (Claude hatte „Zurück einfügen“ empfohlen). | entschieden |
| Q160 | „Über meine Seite bewerben“ (Erweiterung füllt Karriereseite vor, Nutzer schickt selbst ab): wann planen? | Nutzer: „Eigene Runde danach (Empfohlen)“ | Eigene Runde „Bewerben-Helfer“ direkt nach Runde 1, mit Prüfung der Nutzungsbedingungen der ATS; nie auf LinkedIn/StepStone/XING. | entschieden |
| Q161 | Knopf „Endfassung hochladen“ nach Claude? | Nutzer: „Ja, Knopf (Empfohlen)“ | Hochgeladene Endfassung ersetzt das gespeicherte Anschreiben der Bewerbung. | entschieden |
| Q162 | Textbausteine noch nötig? | Nutzer: „Weglassen (Empfohlen)“ | Nicht bauen; Backlog. Vorlagen + Claude decken es ab. | entschieden |
| Q163 | Anlagen einmal hochladen und je Bewerbung anhaken? | Nutzer: „Ja (Empfohlen)“ | Ja; Grundlage für den Bewerben-Helfer. | entschieden |
| Q164 | Wo Vorlagen, Briefkopf, CVs, Anlagen verwalten? | Nutzer: „Reiter „Unterlagen“ (Empfohlen)“ | Reiter kommt als „Unterlagen“ zurück (beantwortet Backlog „Dokumente klären“). | entschieden |
| Q165 | Bewerbungsformular neu definieren: wann? | Nutzer: „Eigene Runde (Empfohlen)“ | Eigene Runde nach dem Bewerben-Helfer. | entschieden |
| Q166 | Runde 1: Wie entstehen PDF und Word des Anschreibens? | Nutzer: „A: Im Browser (Empfohlen)“ | Im Browser mit docx, pdfmake, mammoth (dynamisch geladen); PDF wird direkt an der Bewerbung gespeichert. | entschieden |
| Q167 | Platzhalter {{anrede}}: woher? | Nutzer: „Feld am Kontakt (Empfohlen)“ | Feld Frau/Herr/ohne am Ansprechpartner; sonst „Sehr geehrte Damen und Herren,“. | entschieden |
| Q168 | Wann baut Codex Runde 1? | Nutzer: „Als Nächstes (Empfohlen)“ | Direkt nach dem laufenden Paket in der Codex-Warteschlange. | entschieden |
| Q169 | Vorlagen für andere freigeben? | Nutzer: „Vorerst privat, aber Freunde sollen auch Vorlagen einfügen können“ | Jeder Nutzer hat eigene private Vorlagen; Teilen zwischen Konten in den Backlog. | entschieden |
| Q170 | Design Runde 1 freigeben? | Nutzer: „Freigeben, Plan schreiben (Empfohlen)“ | Plan geschrieben, Codex-Warteschlange Nr. 0. | entschieden |
| Q171 | Plan Runde 1 hochladen? | Nutzer: „Ja, hochladen (Empfohlen)“ | Hochgeladen auf `entwurf-ui`. | entschieden |
| Q172 | Was als Nächstes nach Runde 1? | Nutzer: „Runde Bewerben-Helfer planen“ | Planungsrunde Bewerben-Helfer beginnt (Claude hatte Task 0 von Runde 1 empfohlen). | entschieden |
| Q173 | Bewerben-Helfer: Auslöser des Ausfüllens? | Nutzer: „Ganz automatisch“ | Formular füllt sich beim Öffnen aus jobradar von selbst (Claude hatte „Klick aufs Symbol“ empfohlen); braucht erweiterte Seitenberechtigung. | entschieden |
| Q174 | Bewerben-Helfer: welche Felder? | Nutzer: „Kontaktdaten, Gehalt + Termine, CV + Anschreiben, Anlagen“ | Alle vier Gruppen. | entschieden |
| Q175 | Bewerben-Helfer: Reichweite der Seiten-Berechtigung? | Nutzer: „Alle Websites“ | Automatisch auch auf eigenen Karriereseiten; Ausfüllen nur in Tabs, die jobradar geöffnet hat, nie auf LinkedIn/StepStone/XING (Claude hatte „Nur Bewerbungssysteme“ empfohlen). | entschieden |
| Q176 | Status nach dem Absenden? | Nutzer: „Knopf „Abgeschickt“ (Empfohlen)“ | Kasten „Abgeschickt? → Als beworben markieren“ setzt Status Beworben und Datum. | entschieden |
| Q177 | Nutzerfrage: „Brauche ich dafür nicht im Idealfall erst noch den Knopf "Bewerbung anlegen", damit ich die Dokumente aussuchen kann, bevor ich auf bewerben klicke?“ | Claude: ja | Beantwortet durch Q178. | entschieden |
| Q178 | Wie vom Fund zum Bewerben, damit Unterlagen feststehen? | Nutzer: „Ich klicke auf Bebwerbung anlegen (unter merken). Dann wird der passende CV bereits ausgewählt und alle Zeugnisse sind per Default ausgewählt. Dann werde ich gefragt, ob ich ein Anschreiben einfügen möche. Dann kann ich auf bewerben klicken. Dafür braucht es eine sehr übersichtliche und seamless Benutzeroberfläche, damit das mit der minimalen Anzahl an Klicks geht“; Nachtrag: „Ich möchte, dass wenn ich auf Bewerbung anlegen klicke, der passende CV und alle Zeugnisse schon vorausgewählt sind“ | Knopf „Bewerbung anlegen“ unter „Merken“; CV und alle Anlagen vorausgewählt; Frage nach Anschreiben; dann „Bewerben“; minimale Klicks. | entschieden |
| Q179 | Welcher CV vorausgewählt, bis Phase 6 da ist? | Nutzer: „Erst mit Phase 6“ | Bewerben-Helfer wird erst nach Phase 6 gebaut; dann ist der empfohlene CV vorausgewählt. | entschieden |
| Q180 | Alle Anlagen oder nur Zeugnisse vorausgewählt? | Nutzer: „Gilt für alle Anlagen, aber Anlagen sollen trotzdem eine Art bekommen, damit beim automatischen Bewerben die richtigen Anlagen an die richtigen Orte hochgeladen werden können. Am besten gehen immer alle Anlagen mit, es werden aber nur die benötigten angehängt auf der Karriereseite“ | Alle Anlagen vorausgewählt; Art je Anlage; Helfer hängt je Upload-Feld nur passende an. | entschieden |
| Q181 | Bewerben-Helfer: wie Formularfelder erkennen? | Nutzer: „A: Adapter + Allgemein (Empfohlen)“ | Je ein Adapter für Greenhouse, Personio, Workday, SmartRecruiters, Lever; sonst Erkennung über Beschriftungen. | entschieden |
| Q182 | Art je Anlage schon in Runde 1? | Nutzer: „Ja, in Runde 1 (Empfohlen)“ | Plan Runde 1 wird ergänzt (Zeugnis/Zertifikat/Sonstiges). | entschieden |
| Q183 | Nutzerwunsch: „Baue diese automatischen Bewerbungen unbedingt so, dass keiner merkt, dass das automatisch passiert. Also verschiedene Time delays, nicht zu schnell, und mir ist ganz wichtig, dass ich jede Bewerbung auf der Karriereseite reviewen kann bevor sie final eingereicht wird“ | siehe Q184 | Review vor dem Absenden: ja (Helfer klickt nie „Absenden“, markiert Ausgefülltes). Keine Tarnung (Q184). | entschieden |
| Q184 | Ausfüllhilfe ohne Tarnung, Nutzer prüft und schickt selbst ab, Nutzungsbedingungen entscheiden je System? | Nutzer: „Einverstanden (Empfohlen)“; Nachtrag: „Prüfe, ob für diese Erweiterung, die wir gerade planen weitere Anpassungen in anderen Phasen erforderlich sind. Führe eine Umfassende Prüfung durch. Prüfe auch, ob das rechtlich überhaupt erlaubt ist“ | Keine Zufalls-Verzögerungen oder Tarnung; normales Autofill-Tempo; Prüfung Phasen + Recht läuft. | entschieden |
| Q185 | Nutzerwunsch: „Auf vielen Seiten muss man sich ja zusätzlich registrieren. Ich möchte, dass du das auch automatisch für mich machst, falls ich dort noch keinen Account habe. Dafür muss eben auch geklärt werden, ob ich da schon einen Account habe“ | siehe Q186 | Registrierung vorausfüllen; Passwort nie in jobradar (CLAUDE.md 3.6); Häkchen, Captcha, Bestätigungsmail macht der Nutzer; Konto-Merker ohne Passwort. | entschieden |
| Q186 | Registrierung auf Karriereseiten: so bauen? | Nutzer: „Vorausfüllen + Konto-Merker (Empfohlen)“ | Helfer füllt Registrierung vor, Chrome-Passwort-Manager, Konto-Merker je Seite ohne Passwort. | entschieden |
| Q187 | Helfer auf Indeed/Glassdoor/Monster? | Nutzer: „Auf allen Portalen aus (Empfohlen)“ | Helfer nur auf Firmen-Karriereseiten und Bewerbungssystemen, auf allen `PORTALE` aus. | entschieden |
| Q188 | Woher Gehaltswunsch, Kündigungsfrist, frühester Start? | Nutzer: „Standard im Profil, aber Kündigungsfrist und frühester Start sollen laufened aktualisiert werden. Also wenn ich heute 3 monate eingebe, dann aktualisert sich der früheste Start entsprechend mit“ | Standardwerte im Profil; frühester Start wird täglich aus Kündigungsfrist berechnet (Detail Q190). | entschieden |
| Q189 | Kein CV-Ergebnis beim Klick auf „Bewerbung anlegen“? | Nutzer: „Abgleich sofort im Browser (Empfohlen)“ | Browser-Abgleich (6b) startet sofort; bei zwei Empfehlungen die erste, zweite als Alternative. | entschieden |
| Q190 | Frühester Start aus der Kündigungsfrist: wie rechnen? | Nutzer: „Frist + Endtermin wählbar (Empfohlen)“ | Dauer + Endtermin (beliebig/Monatsende/Quartalsende/sofort), täglich neu; Start = Tag nach Fristende. | entschieden |
| Q191 | Design Bewerben-Helfer freigeben? | Nutzer: „Das klingt sehr gut. Prüfe aber noch, wie bei jobradar gekennzeichnet wird, dass ich mich beworben habe“ | Geprüft: `aufBeworben`, Verlaufs-Trigger, „Beworben ✓“ in Liste/Stellenseite/Board; „Abgeschickt“ nutzt `aufBeworben`, Bewerbungsweg „Karriereseite“ wenn leer. Freigabe-Rückfrage Q192. | entschieden |
| Q192 | Wie erfährt jobradar, dass eine vom Helfer ausgefüllte Bewerbung abgeschickt wurde? (Nutzer: „Ich meinte, wenn eine automatisierte Bewerbung gelaufen ist, wie erfährt Jobradar davon“) | Nutzer: „Alle vier kombiniert (Empfohlen)“ | Knopf, Danke-Seite erkennen (mit Rückgängig), Nachfrage nach 30 min, Eingangsbestätigung per Mail (Admin, Phase 3; Gmail liest dafür auch gemerkte mit Bewerben-Klick ≤ 14 Tage). | entschieden |
| Q193 | Design Bewerben-Helfer (mit vier Abschick-Wegen) freigeben? | Nutzer: „Freigeben, Plan schreiben (Empfohlen)“ | Plan geschrieben, Warteschlange Nr. 11a. | entschieden |
| Q194 | Design/Plan Bewerben-Helfer, Anlagen-Art Runde 1, Phase-3-Ergänzung hochladen? | Nutzer: „Ja, hochladen (Empfohlen)“ | Hochgeladen auf `entwurf-ui`. | entschieden |
| Q195 | Was als Nächstes? | Nutzer: „Runde Bewerbungsformular“ | Planungsrunde Bewerbungsformular beginnt (Claude hatte Task 0 von Runde 1 empfohlen). | entschieden |
| Q196 | Bewerbungsformular: Felder je nach Status einblenden? | Nutzer: „Ich verstehe die Frage nicht“ | Neu gestellt als Q199 mit Beispiel. | ersetzt durch Q199 |
| Q197 | Felder aus bekannter Stelle fest mit ✎ oder frei änderbar? | Nutzer: „Verstehe die Frage nicht“ | Neu gestellt als Q200 mit Beispiel. | ersetzt durch Q200 |
| Q198 | Welche Felder gar nicht gebraucht? | Nutzer: „Portal-Hinweis, Vergleich aktuelles Gehalt“ | Beide Felder entfallen (Portal-Hinweis ersetzt durch Konto-Merker des Bewerben-Helfers). | entschieden |
| Q199 | Bewerbung zeigt nur, was jetzt zählt; weitere Kästen erst mit dem Status? | Nutzer: „Ja, Schritt für Schritt (Empfohlen)“ | Kästen nach Status; Gefülltes bleibt sichtbar; „Alle Felder zeigen“. | entschieden |
| Q200 | Stellendaten als Text mit ✎ statt Eingabefeldern? | Nutzer: „Als Text, ✎ zum Ändern (Empfohlen)“ | Bei bekannter Stelle Text mit ✎; bei Hand-Bewerbungen Eingabefelder. | entschieden |
| Q201 | Design Bewerbungsformular freigeben (inkl. Löschen der zwei Spalten nach Kopie in Notizen)? | Nutzer: „Freigeben, Plan schreiben (Empfohlen)“ | Plan als Warteschlange Nr. 11b, Migration 025. | entschieden |
| Q202 | Design und Plan Bewerbungsformular hochladen? | Nutzer: „Ja, hochladen (Empfohlen)“ | Hochgeladen auf `entwurf-ui`. | entschieden |
| Q203 | Was als Nächstes? | Nutzer: „Runde Phase 6 Teil 2“ | Planungsrunde Phase 6 Teil 2 beginnt (Claude hatte Task 0 von Runde 1 empfohlen). | entschieden |
| Q204 | Phase 6 Teil 2: welche Bausteine (Passungs-Score, Skill-Lücken, Gehaltsbenchmark, Pendelzeit)? | Nutzer: „Pendelzeit“ | Nur Pendelzeit; Passungs-Score, Skill-Lücken, Gehaltsbenchmark in den Backlog. | entschieden |
| Q205 | Sofort-Alarm, monatliche Übersicht? | Nutzer: „/“ (nichts gewählt) | Beide in den Backlog. | entschieden |
| Q206 | Pendelzeit wohin? | Nutzer: „Wenn keine Büro Adresse angegeben ist, nach dem Standort des Büros suchen und diese Adresse verwenden. Am besten direkt beim Anlegen der Firma in der Datenbank danach suchen“ | Büroadresse je Firma und Stadt beim Anlegen suchen: Anzeige → OpenStreetMap → Impressum (gleiche Stadt) → Wikidata (gleiche Stadt) → von Hand; mit Quelle gespeichert. | entschieden |
| Q207 | Pendelzeit ab wo? | Nutzer: „Deine Haltestelle (Empfohlen)“ | Start-Haltestelle + Minuten Fußweg in „Unterlagen“; Wohnadresse nie für die Berechnung. | entschieden |
| Q208 | ÖPNV-Fahrzeit: eigene Rechnung (MVV) oder Transitous? | Nutzer: „MVV ist gut, aber just in case brauchen wir das auch für andere deutsche Großstädte. Meine Freunde wohnen nicht in München“ | Eigene Rechnung mit dem Deutschland-Fahrplan von DELFI (CC BY 4.0), je Nutzer-Region (80 km um die Start-Haltestelle). | entschieden |
| Q209 | Für welche Ankunftszeit gilt die Pendelzeit? | Nutzer: „Werktag, Ankunft bis 9:00 (Empfohlen)“ | Dienstag, Ankunft bis 9:00; Anzeige „35 Min. · 1 Umstieg“. | entschieden |
| Q210 | Stellen ohne bekannte Pendelzeit im Filter? | Nutzer: „Durchlassen, markiert (Empfohlen)“ | Sichtbar mit „Pendelzeit unbekannt“; Häkchen „nur mit bekannter Pendelzeit“. | entschieden |
| Q211 | Design Pendelzeit freigeben? | Nutzer: „Freigeben, Plan schreiben (Empfohlen)“ | Plan geschrieben, Warteschlange Nr. 12a. | entschieden |
| Q212 | Design und Plan Pendelzeit hochladen? | Nutzer: „Ja, hochladen (Empfohlen)“ | Hochgeladen auf `entwurf-ui`. | entschieden |
| Q213 | Was als Nächstes? | Nutzer: „Gibt es sonst noch Pläne oder Fragen die zu klären sind“ | Bestandsaufnahme offener Fragen, Pläne und Backlog. | entschieden |
| Q214 | Womit weiter nach der Bestandsaufnahme? | Nutzer: „Runde Erinnerungen (Empfohlen)“ | Planungsrunde Erinnerungen beginnt. | entschieden |
| Q215 | Nachfass-Erinnerung: automatischer nächster Schritt oder eigene Liste? | Nutzer: „Ich verstehe die Frage nicht“ | Neu gestellt als Q219 mit einfacherem Beispiel. | ersetzt durch Q219 |
| Q216 | Kanal für Erinnerungen? | Nutzer: „Website + Telegram für dich (Empfohlen)“ | Alle: „Diese Woche fällig“; Admin zusätzlich Telegram (Digest 4f). | entschieden |
| Q217 | Antwortfrist bei Angebot? | Nutzer: „Feld + Erinnerung (Empfohlen)“ | Feld „Antwort bis“; Schritt 2 Tage vorher; am Fristtag Telegram an den Admin. | entschieden |
| Q218 | Knopf „Nachfass-Mail mit Claude schreiben“? | Nutzer: „Ja (Empfohlen)“ | Öffnet eigenes claude.ai mit Firma, Stelle, Datum, Ansprechpartner; Mail schickt der Nutzer. | entschieden |
| Q219 | Nach 14 Tagen ohne Antwort automatisch ans Nachfassen erinnern? | Nutzer: „Nein“ | Keine 14-Tage-Erinnerung (ersetzt CLAUDE.md 4.4 „Nachfassen nach 14 Tagen“). | entschieden |
| Q220 | Wie oft ans Nachfassen erinnern? | Nutzer: „Nach 30 Tagen einmal, dann gar nicht mehr. Das soll aber in den Einstellungen änderbar sein. Ich möchte das auch ausstellen können“ | Einmal nach 30 Tagen (Standard), Tage einstellbar, abschaltbar. | entschieden |
| Q221 | Design Erinnerungen freigeben? | Nutzer: „Freigeben, Plan schreiben (Empfohlen)“ | Plan geschrieben, Warteschlange Nr. 11c. | entschieden |
| Q222 | Doku-Bereinigung, Design und Plan Erinnerungen hochladen? | Nutzer: „Ja, hochladen (Empfohlen)“ | Hochgeladen auf `entwurf-ui`. | entschieden |
| Q223 | Was als Nächstes? | Nutzer: „Kleine Pakete planen“ | Erweiterung verteilen (Q63), Hand-Listen-Links, monatliche Linksammlung (Claude hatte Task 0 von Runde 1 empfohlen). | entschieden |
| Q224 | Pläne der kleinen Pakete hochladen (öffentlich und privat)? | Nutzer: „Ja, hochladen + Ja, privat hochladen (Empfohlen)“ | Beide hochgeladen. | entschieden |
| Q225 | Link-Prüfung (privat) gleich erledigen? | Nutzer: „Ja, jetzt (Empfohlen)“ | Claude prüft per Websuche, Ergebnis privat. | entschieden |
| Q226 | Runde 1 Task 0: Was steht nach Öffnen von `claude.ai/new?q=Hallo%20Test` im Eingabefeld? | Nutzer zuerst: „Ich kann den Link nicht kopieren“ (Claude öffnete ihn per `Start-Process`); dann Bildschirmfoto: „Hallo Test“ im Feld, darüber Warnhinweis „Sei vorsichtig, bevor du diesen Prompt ausführst…“ | Link-Weg funktioniert; Warnhinweis wird im Knopf-Hinweis erklärt. | entschieden |
| Q227 | Task-0-Ergebnis hochladen? | Nutzer: „Ja, hochladen (Empfohlen)“ | Hochgeladen auf `entwurf-ui`. | entschieden |
| Q228 | Runde 1 (von Claude gebaut, 7 Commits) auf `entwurf-ui` hochladen? | Nutzer: „Ja, hochladen (Empfohlen)“ | Hochgeladen auf `entwurf-ui`; danach Migration 023 (To-do 31). | entschieden |
| Q229 | Runde-1-Abschluss und Knopf „Bearbeiten“ für Personen auf `entwurf-ui` hochladen? | Nutzer: „Ja, hochladen (Empfohlen)“ | Hochgeladen auf `entwurf-ui`. | entschieden |
| Q230 | ponytail-Review jetzt laufen lassen? (Nutzer: „Prüfe, ob das ponytail review in diesem Stadium sinnvoll ist für das Projekt“) | Nutzer: „Ja, Runde 1 prüfen (Empfohlen)“ | Review der Runde-1-Änderungen läuft; Funde nur nach OK beheben. | entschieden |
| Q231 | Review-Korrekturen (Punkte 1–3) auf `entwurf-ui` hochladen? | Nutzer: „Ja, hochladen (Empfohlen)“ | Hochgeladen. | entschieden |
| Q232 | Nächstes Paket: Nr. 0a jetzt von Claude oder morgen von Codex? (Nutzer: „Kannst du schon mit der nächsten Phase beginnen?“) | Nutzer: „Claude baut 0a jetzt (Empfohlen)“ | Claude baut Nr. 0a; Codex beginnt mit Nr. 1. | entschieden |
| Q233 | Nr. 0a (Erweiterung verteilen) auf `entwurf-ui` hochladen? | Nutzer: „Ja, hochladen (Empfohlen)“ | Hochgeladen. | entschieden |
| Q234 | Zwei Profile im Admin-Konto: wofür? (Nutzer: „Ich möchte innerhalb des Admin Accounts 2 verschiedene Profile haben, also selber Account, selbe Berechtigugen etc. selbe Person, 2 verschiedene Profile, die jeweils eigene Stellen speichern und eigene Dateien für Bewerbungen hochladen etc.“) | Rückfrage des Nutzers: „Worin unterscheidet sich der Aufbau und die Funktionalitäten zwischen "Zwei Bewerbungs-Richtlinien" und "Test und echt trennen"“ | Claude erklärt den Unterschied, fragt erneut (Q235). | Präzisierung |
| Q235 | Zwei Profile: welche Art? (nach Erklärung des Unterschieds) | Nutzer: „Zwei Bewerbungs-Richtlinien, aber auch entsprechend verschiedene Mails und Email Adressen. Ich möchte, dass die beiden trennscharf sind“ | Claude legt zwei Bauweisen vor (Q236). | entschieden |
| Q236 | Zwei trennscharfe Bewerbungs-Identitäten: zwei Admin-Konten oder Profile in einem Konto? | Nutzer: „Zwei Admin-Konten (Empfohlen)“ | `ADMIN_EMAIL` mit zwei Adressen (Website kann das schon); geplante Pakete auf `db.admin_ids()` umstellen. Zwischenfrage im Chat beantwortet: „Haben einfache Nutzer irgendeine Funktionalität, die der Admin nicht hat?“ – nur Konto selbst löschen. | entschieden |
| Q237 | Telegram bei zwei Admin-Konten: ein Chat mit Kennzeichnung oder zwei getrennte Chats? | Nutzer: „Zwei getrennte Chats“ | `admins.telegram_chat_id` je Konto (4d), persönliche Nachrichten je Konto, Systemmeldungen an `TELEGRAM_CHAT_ID`; Pläne 4d/4e/4f/Erinnerungen/Phase 3/6a ergänzt. Zwischenfrage im Chat beantwortet: „Hat der Admin all die Filter und Anzeigen, die einfache Nutzer auch haben? Ich frage auch bezüglich den Sprachfiltern“ – ja; nur Voreinstellung der Sprachzeile aus. | entschieden |
| Q238 | Zwei-Admin-Doku, Plan-Ergänzungen und Schutztest auf `entwurf-ui` hochladen? (Nutzer dazu: „Mir ist wichtig, dass durch diese zwei Admin Accounts Regelung nichts kaputt geht!“) | Nutzer: „Ja, hochladen (Empfohlen)“ | Hochgeladen auf `entwurf-ui`. | entschieden |
| Q239 | Safari-Erweiterung: wird sie gebraucht? (Nutzer: „"einer Anleitung je Browser (Chrome, Edge) ": Was ist mit Safari?“) | Nutzer: „99 Dollar pro Jahr kommt nicht in Frage“ | Safari bleibt im Backlog; nur eine kostenlose Variante kommt infrage (unsigniert, braucht einen Mac mit Xcode). | entschieden |
| Q240 | Link-Schnellstart (Nr. 1, von Claude gebaut) mit Doku und Safari-Entscheidung auf `entwurf-ui` hochladen? (Nutzer dazu: „Mach weiter mit der nächsten Phase“) | Nutzer: „Ja, hochladen (Empfohlen)“ | Hochgeladen auf `entwurf-ui`. | entschieden |
| Q241 | Kosten (/usage): Welche Modellregel für Helfer (Subagenten)? | Nutzer: „Für jede Aufgabe individuell entscheiden, ob viel Denkaufwand nötig ist, oder ob ein simpleres Modell ähnlich gut sein wird“ | Regel vorgeschlagen (Q244). | entschieden |
| Q242 | Kosten: superpowers global aus und nur in diesem Projekt an? | Nutzer: „Überall an lassen“ | Keine Änderung. | entschieden |
| Q243 | Kosten: writing-plans günstiger machen (Übergabe ohne Helfer, ggf. Sonnet)? | Nutzer: „Nichts ändern“ | Keine Änderung. | entschieden |
| Q244 | Modellregel für Helfer in die globale CLAUDE.md eintragen? | Nutzer: „Ja, so einfügen (Empfohlen)“ | Abschnitt „Helfer (Subagenten): Modell je Aufgabe wählen“ in `~/.claude/CLAUDE.md` (haiku Suchen/Lesen, sonnet Umsetzen/normale Reviews, opus Design/Fehler/Sicherheit/große Reviews; Modell immer angeben). | entschieden |
| Q245 | Phase 4a (Nr. 2, von Claude gebaut) und Fragenprotokoll Q241–Q244 auf `entwurf-ui` hochladen? (Nutzer dazu: „Arbeite weiter an der nächsten Aufgabe“) | Nutzer: „Ja, hochladen (Empfohlen)“ | Hochgeladen auf `entwurf-ui`. | entschieden |
| Q246 | Link-Schnellstart: Websuche lieferte nur abgelaufene Links (Siemens, BSH) oder 403 (SAP). Wie weiter? | Nutzer: „Ich schicke dir Links (Empfohlen)“ | Nutzer schickt 5–10 aktuelle Links von Firmen-Karriereseiten; Claude zählt die Trefferquote. | entschieden |
| Q247 | Link-Schnellstart findet bei den 7 Konzernen nichts (JavaScript-Seiten, SAP 403). Titel-Rückfall, so lassen oder weiter mit Nr. 3? | Nutzer: „Ich verstehe das Problem nicht. Kannst du das nicht selbst lösen?“ | Claude erklärt und schlägt SmartRecruiters-Schnittstelle (Bosch) plus Titel-Rückfall vor (Q248). | entschieden |
| Q248 | Bosch über SmartRecruiters und Titel-Rückfall bauen? | Nutzer: „Ja, beides bauen (Empfohlen)“ | Titel-Rückfall gebaut; SmartRecruiters entfällt (robots.txt verbietet). Nutzer dazu: Abrufen muss automatisiert sein, Erweiterung keine Option. | entschieden |
| Q249 | Wie schnell soll der GitHub-Browser die Anzeige lesen? | Nutzer: „Ich verstehe das nicht. Bitte erklären“; dazu: Karriereseiten nicht lesen zu können wäre ein sehr großes Problem | Claude erklärt (Bilderrahmen), misst mit echtem Browser, fragt erneut (Q250). | entschieden |
| Q250 | Wann soll GitHub die Anzeige lesen: sofort, stündlich, nachts? | Nutzer: „Sofort, nach 2–5 Minuten (Empfohlen)“ | Website stößt den Workflow „Anzeigen lesen“ an (To-do 35: GitHub-Schlüssel). | entschieden |
| Q251 | Plan „Browser bei GitHub liest die Anzeige“ so bauen? | Nutzer: „Ja, so bauen (Empfohlen)“; dazu: sofort ein Fenster, nicht warten, Seite verlassen dürfen | Gebaut: sofort anlegen mit Fenster, Rest im Hintergrund, Browser-Workflow. | entschieden |
| Q252 | 7 Commits (sofort anlegen, Browser-Lauf, Titel-Rückfall, Doku) auf `entwurf-ui` hochladen? | Nutzer: „Ja, hochladen (Empfohlen)“ | Hochgeladen. | entschieden |
| Q253 | `entwurf-ui` in `main` zusammenführen (alles seit 17.11. auf die echte Website)? | Nutzer: „Ja, zusammenführen (Empfohlen)“ | Zusammenführen mit Tests auf `main`, danach Vercel-Build prüfen. | entschieden |
| Q254 | Phase 4b und zwei Statusnachträge auf entwurf-ui hochladen? | Nutzer: „Ja, hochladen (Empfohlen)“ | 3 Commits auf entwurf-ui hochgeladen, main unverändert. | entschieden |
| Q255 | Paket Nr. 4 Sprachniveau auf entwurf-ui hochladen? | Nutzer: „Ja, hochladen (Empfohlen)“ | Commits auf entwurf-ui hochgeladen, main unverändert. | entschieden |
| Q256 | Phase 4b und Sprachniveau von entwurf-ui in main zusammenführen und hochladen? | Nutzer: „Ja, zusammenführen (Empfohlen)“ | Zusammengeführt nach Tests und Build auf main; Vercel und Codeprüfung kontrolliert. | entschieden |
| Q257 | Wer behebt die vier Prüfbefunde in Codex' Phase 4c (EPA-Ränge öffentlich, Zeitlimit Einrichtung, Absturz bei unvollständiger Firmenzeile, robots.txt je Stellenlink)? | Nutzer: „Claude behebt sofort (Empfohlen)“ | Von Claude behoben (3504a91), dazu Jobportal-Sperre und README. | entschieden |
| Q258 | Soll der Nachtlauf Firmen mit abgelaufener Ranglisten-Datei abschalten (Codex' Abweichung) oder nur der Monatslauf (Plan)? | Nutzer: „Nur im Monatslauf“ | Abschalten aus dem Nachtlauf entfernt; der Monatslauf schaltet über seinen Änderungsvorschlag ab. | entschieden |
| Q259 | Phase 4c (Codex, geprüft und nachgebessert) hochladen und in main zusammenführen? | Nutzer: „Hochladen und in main (Empfohlen)“ | Nach Tests und Build auf main zusammengeführt und hochgeladen; erster echter Ranglisten-Lauf nach Aufgabe 32 gemeinsam. | entschieden |
| Q260 | Wikidata-Umstellung auf QLever und Statusnachträge hochladen und in main zusammenführen? | Nutzer: „Hochladen und in main (Empfohlen)“ (vorher: „Löse das Problem“) | Nach Tests und Build auf main zusammengeführt und hochgeladen. | entschieden |
| Q261 | Prüfung 4d/4e: Wer behebt den Befund „Nachtlauf bricht bei Namensgleichheit von Datei- und Privatfirma komplett ab“? | Nutzer: „Claude behebt sofort (Empfohlen)“ | Überspringen statt abbrechen, Hinweis nur als Anzahl, Test auf Laufebene. | entschieden |
| Q262 | Prüfung 4d/4e: Wie werden Migration 015/016 vor dem Einspielen in einer echten Datenbank geprüft? | Nutzer: „Lokale Wegwerf-Datenbank (Empfohlen)“ | Lokale Wegwerf-Datenbank im Scratchpad (pgserver, nicht im Projekt), Migrationen 001–016 zweimal plus Codex' SQL-Proben. | entschieden |
| Q263 | 4d/4e (geprüft, 015/016 live 31/31) und Statusnachträge auf `entwurf-ui` hochladen? | Nutzer: „Ja, hochladen (Empfohlen)“ | Nur `entwurf-ui`; Merge in main erst nach Klicktest. | entschieden |
| Q276 | Phase 6a (Klicktest 32/32, Live-Tests 4/4) hochladen (entwurf-ui und Nachtlauf-Ablauf im privaten Repo) und in main übernehmen? | Nutzer: „Hochladen und in main (Empfohlen)“ | Push beider Repos, Merge entwurf-ui → main; Nachtlauf startet erst mit den drei Secrets (To-do 48). | entschieden |
| Q277 | Probelauf 6a übersprang ein Admin-Konto („keine Einwilligung“): Was zeigt „Unterlagen“ beim Konto mit dem fiktiven CV? | Nutzer: „„Einwilligung erteilt am …““ (dazu Bildschirmfoto: „Ausgelesener Text“) | Konto wurde verarbeitet (Text vom Nachtlauf ausgelesen); Hinweis betraf das zweite Admin-Konto ohne CV. Ursache für 0 Stellen: Anforderungslisten erst nach dem Täglichen Lauf. | geklärt |
| Q278 | Was soll die Stellenliste zum KI-Abgleich ohne Anklicken zeigen (Mehrfachauswahl)? Anlass Nutzer: „Ich möchte nicht 2 klicks brauchen, um zur Anzeige zu kommen die sich auf einer anderen Seite öffnet.“ | Nutzer: „Nach Passung sortieren, Rote Punkte direkt nennen, Aufklappen in der Liste“ | Nicht gewählt: Ampel-Zeile je Stelle (Empfehlung). Umsetzung braucht eigenes Design. | entschieden (Umfang offen) |
| Q279 | Probelauf 6a nachholen: jetzt (Täglichen Lauf von Hand starten) oder morgen? | Nutzer zuerst: „Das verstehe ich nicht. Erkläre mir das“; dann: „Ich glaube das ist ein tieferliegendes Problem. Wie würde das denn in der Praxis ablaufen? Ich würde mir stellen merken, und erst am näcshten Tag den Abgleich für diese Stellen sehen?“ | Gegenfrage, keine Entscheidung; Claude erklärt Ablauf (6b: sofort vorläufige Farben beim Merken) und Reihenfolgefehler 03:00 vor 05:00. | offen |
| Q280 | Wie weiter (Nachtlauf 03:00 vor Täglichem Lauf 05:00; 6b-Sofortfarben und Listenwünsche fehlen)? | Nutzer: „Alles drei angehen (Empfohlen)“; dazu Wunsch: „Ich möchte innerhalb der gemerkten Anzeigen auch 2 Kategorien haben, einmal gemerkt für später und einmal gemerkt. Damit ich direkt sehe, was ich neu gespeichert habe“ | 1) Zeitplan verlegen, 2) Probelauf am Folgetag, 3) Design 6b + Listenansicht + zwei Merk-Kategorien klären. | entschieden |
| Q281 | Uhrzeit CV-Abgleich: 08:00 mit angepasstem Einwilligungstext oder nachts bleiben (Täglicher Lauf auf 02:00)? | Nutzer: „08:00, Text anpassen (Empfohlen)“ | Workflow 06/07 UTC; Einwilligung „einmal täglich“, Fassung `admin-2026-11-24b`; Datenschutz „einmal täglich (morgens)“. | entschieden |
| Q282 | Änderung Q281 (08:00, Einwilligung „einmal täglich“) hochladen und in main übernehmen? | Nutzer: „Hochladen und in main (Empfohlen)“ | Push entwurf-ui und privates Repo, Merge in main. | entschieden |
| Q283 | Zwei Doku-Commits (STATUS-Abgleich, To-do 49 „Anzeige offline“) auf entwurf-ui hochladen? | Nutzer: „Ja, hochladen (Empfohlen)“ | Push nur entwurf-ui; main mit der nächsten Übernahme. | entschieden |
| Q284 | Vorschlag #2 Firmeneinrichtung (0 neue Firmen, 140/155 „nicht gefunden“, auch VW/Bosch/Siemens): übernehmen? | Nutzer: „Nicht übernehmen, Suche verbessern (Empfohlen)“ | PR #2 geschlossen; Plan: Unteradressen jobs./karriere./careers., Fehlschläge erneut versuchen, Workday/SuccessFactors auf Erlaubnis prüfen; Nutzer gibt Plan frei. | entschieden |
| Q285 | Plan „Firmensuche verbessern“ (`docs/plans/2026-11-24-firmensuche-verbessern.md`) freigeben? | Nutzer: „Wir sprechen gleich nochmal dazu. Das ist noch ein offener Punkt“ | Nicht freigegeben; Besprechung folgt. | offen |
| Q286 | Wer setzt den Plan „Firmensuche verbessern“ um? | Nutzer: „Claude jetzt (Empfohlen)“ | Claude baut nach Freigabe des Plans (Q285 offen). | entschieden (bedingt) |
| Q287 | Überarbeiteter Plan „Karriereseiten zuverlässig finden“ (nach Nutzer: „Finde eine Lösung für das Problem. Der Abruf der Karriereseiten ist Essentiell für meine Website“ und „Unser Ziel sind 9/10. Es gelten natürlich ausnahmen für FIrmen, die das automatische Auslesen verbieten“; Prototyp 17/25, hochgerechnet 21/22) freigeben? | Nutzer: „Freigeben (Empfohlen)“ | Ersetzt den Entwurf aus Q285; Claude baut (Q286). | entschieden |
| Q288 | Firmen, die den ehrlichen User-Agent mit 403 abweisen (Telekom, Lufthansa): wie behandeln? | Nutzer: „Als Ausnahme werten (Empfohlen)“ | Wie Verbot: markieren, überspringen, alle 30 Tage erneut; kein Umgehen; zählt nicht gegen 9/10. | entschieden |
| Q289 | Was parallel zur Abnahme (50 Firmen) erledigen (Nutzer: „Was kannst du parallel schon abarbeiten?“)? | Nutzer: „Prüfung + Doku (Empfohlen)“ | Prüf-Helfer (Opus, /ponytail-review) und Doku; Design-Runde To-do 49 und Websites für 211 Firmen nicht jetzt. | entschieden |
| Q290 | 211 Firmen ohne Website (u. a. Amazon, Microsoft, Nvidia; Scoreboard/Patentstatistik liefern nur Namen): Websites über Wikidata (CC0) ergänzen? | Nutzer: „Ja, als nächstes Paket (Empfohlen)“ | Claude prüft Zuordnung parallel und legt Plan vor; unsichere Fälle und historische Firmen als Liste für den Nutzer; nichts ohne OK eintragen. | entschieden |
| Q291 | Plan „Websites ergänzen“ (`docs/plans/2026-11-24-websites-ergaenzen.md`; Wikidata automatisch wo eindeutig, Messung 142/211; Rest, historische Firmen und Dubletten als Liste zum Abhaken; keine automatische Domain-Probe) freigeben? | Nutzer: „Freigeben (Empfohlen)“ | Claude baut; Hochladen nur mit OK. | entschieden |
| Q292 | Dritte Abnahme der Firmensuche wie (nach Nutzer: „It is crucial for me that I will personally not lose access myself to any website you might get blocked from.“; nie mehr Live-Abrufe vom Computer des Nutzers)? | Nutzer: „Prüfen, hochladen, auf GitHub (Empfohlen)“ | Helfer prüft Änderungen seit e1e0c6e; danach Push, Merge in main, Einrichtung auf GitHub; Vorschlag gemeinsam prüfen. | entschieden |
| Q293 | Regel „Vor jeder Handlung nach außen Risiken für den Nutzer persönlich prüfen; nie Live-Abrufe von seinem Computer“ als harte Anforderung in CLAUDE.md 3 (nach Nutzer: „In Zukunft musst du jegliche derartige Risiken extra untersuchen und nie wieder übersehen. Das war ein echtes Risiko für mich und du hättest mich da im Stich lassen können“)? | Nutzer: „Ja, in CLAUDE.md (Empfohlen)“ | CLAUDE.md 3.8 neu, AGENTS.md 2 ergänzt; zusätzlich Claudes Gedächtnis. | entschieden |
| Q294 | Welche Sicherheitsprüfungen einrichten (nach Nutzer: „Prüfe auch die Website regelmäßig nach jeglichen Risiken vor hackern etc. Bzw. ob jemand mir damit schaden könnte“)? | Nutzer: „Jetzt große Prüfung (Empfohlen), GitHub-Warnungen an (Empfohlen), Monatliche Claude-Prüfung“ | Nicht gewählt: Supabase-Check in der Checkliste. Große Prüfung durch Opus-Helfer (offline, nur lesen); Dependabot und CodeQL schaltet der Nutzer mit Anleitung ein; monatliche Prüfung wird geplant. | entschieden |
| Q295 | Wie Karriereseiten finden, die die automatische Suche nicht findet (Claudes Websuche / ChatGPT Agent Mode / Nutzer selbst)? Anlass Nutzer: „Wenn ich bei ChatGPT im Browser den Agent Mode aktiviere, dann öffnet sich eine Virtual Maschine, in der ChatGPT alle Klickstrecken durchgeht … Bist du dazu nicht in der Lage?“ | Nutzer: „So weit wie möglich Claude mit denverfügbaren Mitteln. ChatGPT Agent Mode für die übrigen 10-30% der Firmen. Ich brauche dann die Anweisung und Firmenliste für GPT am Ende. Wir machen das einmal jährlich. Wenn es aber mal ausfällt, soll dadurch nichts kaputt gehen“ | Reihenfolge: automatische Suche (GitHub) → Claudes Websuche (vorher prüfen, dass sie nicht über den Anschluss des Nutzers läuft) → Anweisung + Liste für ChatGPT; Ergebnisse nur in firmen_korrekturen.csv; jährlich; Ausfall ändert nichts. | entschieden |
| Q296 | Sicherheitsprüfung 2026-11-25: E-Mail-Registrierung schließen? | Nutzer: „Offen lassen“ | Bleibt bis zum Mail-Paket offen (wie Entscheidung 2026-11-08); Risiko bewusst getragen. | entschieden |
| Q297 | Sicherheitsprüfung: Klarname und E-Mail aus dem öffentlichen Repo entfernen? | Nutzer: „Wenn es unbedeklich ist für alle Datenschutzrichtlinien, Ersetzen und Verlauf bleibt“ | Unbedenklich: Datenschutzseite und Impressum lesen Name/E-Mail aus den Vercel-Einstellungen. In CLAUDE.md, ENTSCHEIDUNGEN und Plan Phase 2 durch Platzhalter ersetzt; Git-Verlauf und Commit-Autorangaben bleiben. | entschieden |
| Q298 | Sicherheitsprüfung: Vorschläge des Reparatur-Laufs, die Code ändern, nur nach zweiter Prüfung durch Claude übernehmen? | Nutzer: „Ja, zweite Prüfung Pflicht (Empfohlen)“ | CLAUDE.md 4.3 und AGENTS.md 2 ergänzt. | entschieden |
| Q299 | Einrichtung (5-Std.-Läufe, 4–8 Läufe für 599 Firmen) wie weiterlaufen? Anlass Nutzer: „Muss ich diesen 5 Stunden lauf dauernd manuell starten indem ich dir schreibe?“ | Nutzer: „Jede Nacht automatisch (Empfohlen)“ | Jede Nacht 21:00 UTC auf dem festen Vorschlagszweig `einrichtung-laufend`, stoppt von selbst; Übernahme nur durch den Nutzer nach Claudes Prüfung. Dazu Nutzerwunsch „Wir brauchen auch eine Lösung dafür, wie wir das regeln werden mit Listen, die ich manuell auf der Seite einfügen werde“: neue Datenbank-Firmen (Handlisten, eigene Firmen) jede Nacht zuerst, Website über Wikidata, Wiederholungen sonntags; nichts davon in öffentliche Dateien oder Logs. | entschieden |
| Q300 | Karriereseite mit 7 Tagesläufen Fehler/0 Stellen automatisch neu suchen? Anlass Nutzer: „Und was wenn sich eine Karriereseite mit der Zeit ändert?“ | Nutzer: „Ja, automatisch neu suchen (Empfohlen)“ | `defekte_quellen` in der Einrichtung: öffentliche Firmen zurück auf offen (im Vorschlag), Datenbank-Firmen mit leerem Grund (nächste Nacht zuerst); eingetragene Korrekturen gelten weiter. | entschieden |
| Q301 | Nächtliche Einrichtung, Handlisten, Selbstheilung, Korrekturen beider Prüfungen und Sicherheitsregeln hochladen und in main übernehmen? | Nutzer: „Hochladen und in main (Empfohlen)“ | Push entwurf-ui, Merge in main. | entschieden |
| Q302 | Was ist an der Erweiterung um große Firmen anderer Länder am wichtigsten? Anlass Nutzer: „Warum nicht z.b die größten 10 Unternehmen aus jedem Land in den top xx was BIP angeht. Außer Russland und Iran und anderen Terrorstaaten natürlich. Israel schon. Spricht da etawas dagegen?“ | Nutzer: „Internationale Firmen in DE, Mehr Mittelstand in DE, Prestige/Bekanntheit, Remote-Stellen weltweit“ | Paket „Firmenauswahl erweitern“: je Ziel eine offene Quelle; Planung nach Messung der Nachtlaufzeit (P3). | entschieden (Planung offen) |
| Q303 | Länderausschluss? | Nutzer: „Ich möchte jetzt schon mit dir klären, welche Länder dabei sind. Sanktionsliste ist gut, aber es gibt auch daraus Länder, die ich als Ausnahmen schon möchte“ | Nachfrage Q305. | geklärt |
| Q304 | Umfang der internationalen Erweiterung? | Nutzer: „Top 10 je Land, 30 größte Volkswirtschaften (Empfohlen)“ | Bis ~300 Firmen, nur mit Standort in Deutschland oder Remote-Stellen. | entschieden |
| Q305 | Welche Länder trotz EU-Sanktionen dabei (China, Türkei, Russland, Iran)? | Nutzer: „China, Türkei, Israel“ | Dabei: China, Türkei, Israel; ausgeschlossen: Russland, Iran (und weitere Länder mit umfassenden EU-Sanktionen). Einzelne Firmen auf der EU-Sanktionsliste immer ausgeschlossen. | entschieden |
| Q306 | Vorschlag #3 (erster GitHub-Einrichtungslauf: 340 Firmen, 87 aktiv; falsche Regionen DHL/Allianz/Merck) wie weiter? | Nutzer: „Schließen, Fix hochladen (Empfohlen)“ | #3 geschlossen, Regionen-Fix in main; Nachtlauf ab 22:00 neu mit korrigiertem Code (~2 Nächte); P16 damit erledigt. | entschieden |
| Q307 | Paket P11 (mittlere Sicherheitsbefunde, Plan `docs/plans/2026-11-25-sicherheit-mittel.md`) freigeben: feste Paket-/Action-Versionen, monatlich höchstens zwei Update-Sammelvorschläge (Claude prüft), Nachtläufe gerecht (Admin zuerst, sonst höchstens 5 je Konto und Nacht)? | Nutzer: „Freigeben (Empfohlen)“ | Umsetzung wie geplant; kein Datenbank-Trigger (Website setzt die Felder selbst). | entschieden |
| Q308 | Welche Dateiarten unter „Unterlagen“ hochladen? | Nutzer: „PDF, Word, JPG/PNG (Empfohlen)“ | `accept` im Formular und erlaubte MIME-Typen im Bucket `dokumente` (Nutzer-To-do); gilt nur für neue Uploads. | entschieden |
| Q309 | Nutzerwunsch zur monatlichen Sicherheitsprüfung (P10): „Wenn wir davon reden, dass ich monatlich manuell sicherheitsläufe starten sollte, möchte ich A, dass das optional is und nichts kaputt geht, wenn ich das auslass, andererseits möchte ich darüber über Telegram informiert werden“ | (Wunsch, keine Auswahlfrage) | Workflow „Sicherheitsprüfung erinnern“ am 3. jedes Monats per Telegram (Systemchat) mit Zahl offener Update-Vorschläge; Prüfung startet, wenn der Nutzer Claude „Sicherheitsprüfung“ schreibt; Auslassen ändert nichts (feste Versionen, Vorschläge bleiben offen); ohne Telegram still. | entschieden |
| Q310 | Paket P11 hochladen (entwurf-ui und privates Repo), nach grüner Codeprüfung in main? | Nutzer: „Hochladen, dann main (Empfohlen)“ | Hochladen; Übernahme in main erst nach grünem Lauf „Codeprüfung“ (feste Versionen installierbar). | entschieden |
| Q311 | P20: Anweisungen (z. B. „Sicherheitsprüfung“) auch über Telegram? Nutzerfrage: „Kann ich dir aber auch über Telegram die Anweisung geben?“ | Nutzer: „Ja, als Paket planen“ | Eigenes Paket nach To-do 42: Empfangspunkt nur für den eigenen Chat und feste Befehle, startet GitHub-Lauf mit Claude; vor dem Bau Design und Klickfragen. | entschieden |
| Q312 | Was als Nächstes bauen (nach P11; Nutzer: „Was kannst du als nächstes schon bauen?“)? | Nutzer: „Design-Runde To-do 49 (Empfohlen)“ | Design-Runde To-do 49 startet (Passung in der Liste, zwei Merk-Kategorien, Anzeige offline); Sicherheits-Restpunkte und P20-Planung bleiben offen. | entschieden |
| Q313 | Design To-do 49: Welche Stellen der Liste bekommen einen Passungswert (Sortierung nach Passung)? Befund: Abgleich heute nur für gemerkte Stellen und Stichwort-Treffer (Claude, max. 50/Tag); Sortierung existiert, steckt aber im (am Handy zugeklappten) Filterkasten | Nutzer: „Alle grob, wichtige genau (Empfohlen)“ | Jede Stelle nachts kostenlos grob (Bedeutungsvergleich, ohne Claude), als „geschätzt“ gekennzeichnet; gemerkte und Stichwort-Treffer zusätzlich genau mit roten Punkten und Belegen. | entschieden |
| Q314 | Design To-do 49: Wie zeigt jede Listenzeile die Passung? (Erst Browser-Entwürfe A/B/C; Nutzer: „Ich verstehe das ehrlich gesagt nicht. Was entscheide ich da gerade?“ → Claude erklärt, Frage neu als Text-Skizzen) | Nutzer: „Zahlen + was fehlt (Empfohlen)“ | Zeile: „🟢 n erfüllt 🟡 n teilweise 🔴 n fehlt“, darunter „Fehlt: …“, Details in der Liste aufklappbar. Claudes Vorschlag für nur geschätzte Stellen: grauer Hinweis „Passt vermutlich gut/mittel/wenig (geschätzt)“. | entschieden |
| Q315 | Design To-do 49: Wie sind die zwei Merk-Kategorien gemeint (Q280: „gemerkt für später und einmal gemerkt. Damit ich direkt sehe, was ich neu gespeichert habe“)? | Nutzer: „Neu sortieren (Empfohlen)“ | Neu Gemerktes landet unter „Neu gemerkt“; je Stelle ein Klick „Gemerkt“ oder „Für später“. Claudes Vorschlag: Unterteilung innerhalb von „Gemerkt“ im Reiter Bewerbungen, Kanban-Animationen unverändert; Abgleich für alle drei. | entschieden |
| Q316 | Design To-do 49: Gemerkte Stelle geht offline – was passiert? (Befund: selten fälschlich offline, wenn eine Firma ihre Seite umbaut; Selbstheilung nach 7 Tagen) | Nutzer: „Markieren, Bewerben sperren (Empfohlen)“ | Schild „Offline seit …“, Bewerben-Knöpfe gesperrt, Stelle bleibt bis zum eigenen Entfernen; wieder online → Schild verschwindet. | entschieden |
| Q314-Korrektur | Nutzer nach Q314 (2026-11-25): „Ich möchte aber keine Zahlen sehen, das interessiert mich nicht. Ich möchte außerdem nur, dass die Stellen im Text direkt farbig werden, nicht, dass es zusätzliche Farbige Zeilen gibt“ | (Präzisierung, ersetzt die Zähler aus Q314) | Keine Zähler, keine zusätzlichen Farbzeilen; Anforderungen im Text selbst farbig (wie Detailseite, Q3). Genaue Listenansicht siehe Q317. | entschieden |
| Q317 | Design To-do 49: Was zeigt die zugeklappte Zeile der Stellenliste (Farben erst aufgeklappt / rote Punkte schon zugeklappt)? | Nutzer (statt Auswahl): „Wovon redest du? Ich möchte einfach, dass die jeweiligen Anforderungen in der Stellenanzeige farbig markiert werden. Mehr nicht“ | Zeile unverändert, keine Zähler, keine Zusatzzeilen, keine Schilder zur Passung; Anzeige in der Liste aufklappbar (Q278), darin Anforderungen farbig wie auf der Detailseite. | entschieden |
| Q318 | Design To-do 49: Zusammenfassung so aufschreiben (Aufklappen mit farbigen Anforderungen, sichtbare Sortierung nach Passung, Vorab-Farben blasser nur grün/gelb, Neu gemerkt → Gemerkt/Für später, Offline-Schild mit gesperrtem Bewerben)? | Nutzer: „Ja, so aufschreiben (Empfohlen)“ | Design `docs/superpowers/specs/2026-11-25-passung-liste-design.md`, Lückenprüfung durch Helfer, dann Freigabe. | entschieden |
| Q319 | Sortierung klären (Nutzer: „Das mit dem Sortieren der Anzeigen sollten wir nochmal im Detail klären. Nutze den entsprechenden Skill um mir fragen zu stellen“; Skill grilling), Runde 1: (a) Was heißt „passt am besten“? (b) Geprüfte und geschätzte gemischt? (c) Standard beim Öffnen? (d) Stellen ohne Anforderungsteil wohin? | (a) Nutzer: „Passt am besten soll genau so sein, wie bei "Wenig Rot zuerst" beschrieben. Das soll aber nur eine Kategorie sein, nach der man sortieren kann. Ich möchte außerdem auch, dass ich innerhalb aller verfügbarer Listen nach dem Listenplatz sorieren kann. Wenn ich nach Listen sortiere, dann möchte ich, dass das so aussieht: Ich sortiere nach Top Aktienindizies. Dann kann ich die Aktienindizies nach Größe sortieren. Dann sehe ich z.b. zuerst Nasdaq und dort als Kacheln die einzelnen 10 Firmen. Wenn ich auf eine davon klicke, sehe ich die passenden Stellen, die zu meinen aktuellen Filtern passen. Also ausklappbar. Dann scrolle ich weiter Runter und sehe DAX, dann kann ich wieder ausklappen, sehe die top 10 Firmen mit Platzierung (und sehe nur die, bei denen verfügbare Positionen meinen Filtern entsprechen). Dann kann ich auf jede Firma klicken und sehe die jeweiligen Stellen, die ausgeklappt werden“; (b) „Gemischt nach Passung (Empfohlen)“; (c) „Nach Passung, Wahl merken (Empfohlen)“; (d) „Am Ende (Empfohlen)“ | Passung = wenig Rot zuerst (Muss schwerer als Soll), eine von mehreren Sortierungen; neu: Listen-Ansicht Kategorie → Listen → Firmen-Kacheln mit Platz → Stellen aufklappbar, nur Firmen mit passenden Stellen. Befund: Indizes ohne Rang, Nasdaq erst mit P18. | entschieden, Listen-Ansicht in Runde 2 |
| Q320 | Sortierung Runde 2 (Listen-Ansicht): (a) Firmen-Reihenfolge in Indizes ohne Platz? (b) Reihenfolge der Listen einer Kategorie? (c) Wie viele Firmen-Kacheln? (d) Firma in mehreren Listen? | (a) „Nach Firmengröße (Empfohlen)“; (b) „Nach Bedeutung, fest (Empfohlen)“; (c) „Alle mit passenden Stellen“; (d) „In jeder Liste (Empfohlen)“ | Indizes nach Mitarbeitenden, Listen mit Platz nach Platz; feste Reihenfolge DAX → MDAX → SDAX → TecDAX (später z. B. Nasdaq davor); alle Firmen mit passenden Stellen sofort sichtbar; Firma in jeder ihrer Listen. Claude: Stellen je Firma nach Passung, Firmen ohne passende Stelle ausgeblendet. | entschieden |
| Q321 | Sortierung Runde 3: (a) Aufruf der Listen-Ansicht? (b) Inhalt der Firmen-Kachel? | (a) „Über „Sortieren nach“ (Empfohlen)“; (b) „Logo, Name, Platz, Zahl Stellen (Empfohlen)“ | „Sortieren nach: … / Nach Rangliste“ + zweites Feld „Kategorie“; Kachel: Logo, Name, Platz (nur bei Listen mit Platzierung), „n Stellen“. Claude: Filter gelten auch hier, mehrere Firmen gleichzeitig aufklappbar, nur angemeldet (Q73), seitenlos. | entschieden |
| Q322 | Gemeinsames Bild der Sortierung (Zusammenfassung inkl. Claudes Festlegungen: letzte Sortierung merken, ohne CV „Neueste“, Listen-Ansicht ohne Seiten, Stellen erst beim Aufklappen laden, Listen anfangs offen, Nasdaq mit P18)? | Nutzer: „Ja, passt (Empfohlen)“ | Grilling-Runde abgeschlossen; Design To-do 49 wird geschrieben. | entschieden |
| Q323 | Lückenprüfung des Designs (Helfer, Opus): (a) Bewerbung eintragen, wenn die Anzeige nach dem Bewerben offline geht / Fehlalarm? (b) Gewicht von Rot (geschätzte Stellen nie rot)? (c) Stellen noch ohne Farben beim Sortieren nach Passung? | (a) „Weiche Sperre (Empfohlen)“; (b) „Muss-Rot stark, Soll-Rot mild (Empfohlen)“; (c) „Am Ende (Empfohlen)“ | Bewerben-Knopf gesperrt, darunter „Schon beworben? Trotzdem eintragen“ mit Rückfrage, Mail-Erkennung darf immer; Muss-Rot nach unten, Soll-Rot etwas schwerer als Gelb; ohne Ergebnis ans Ende. Claude: Passung nur für Admin-Konten, Aufklappen nur angemeldet, Kategorie-Feld respektiert Filter, Board unverändert mit Schild, Schätzung überschreibt nie Claude-Ergebnis. Backup schließt CV-Tabellen schon aus (geprüft). | entschieden |
| Q324 | Design To-do 49 (`docs/superpowers/specs/2026-11-25-passung-liste-design.md`) freigeben; Bauplan in 5 Paketen (Offline → Merk-Kategorien → Sortierung sichtbar + Aufklappen → Farben für alle + Passung → Listen-Ansicht)? | Nutzer: „Freigeben (Empfohlen)“ | Bauplan wird geschrieben und zur Freigabe vorgelegt. | entschieden |
| Q325 | Bauplan To-do 49 (`docs/plans/2026-11-25-passung-liste.md`, 5 Pakete, 12 Schritte) freigeben, und wer baut? | Nutzer: „Freigeben, Helfer bauen (Empfohlen)“ | Umsetzung mit subagent-driven-development (Helfer je Schritt + Prüfer); Hochladen nach Paket 3 und 4 nur mit Freigabe. | entschieden |
| Q326 | Haltepunkt nach Paket 1–3 (To-do 49): wie weiter? | Nutzer: „Klicktest, dann Upload-Frage (Empfohlen)“ | Lokaler Klicktest mit Wegwerf-Konto gegen die eigene Datenbank, danach Upload-Frage. Dazu Nutzerregel: „In Zukunft möchte ich, dass du mich immer fragst, ob du weitermachen sollst, wenn du mitten im Task unterbrochen wurdest oder generell einen Task nicht beendet hast. Mir ist besonders wichtig, dass nichts hinten runterfällt wenn limits aufgebraucht werden“ (Claudes Gedächtnis). | entschieden |
| Q327 | Klicktest-Teil „Anzeige offline“ zweiter Durchlauf (Skript legt mit Generalschlüssel Wegwerf-Konto, künstliche geschlossene Stelle und Testbewerbung an und löscht sie; vorher von der Claude-Code-Sicherheitsprüfung blockiert)? | Nutzer: „Ja, einmal ausführen (Empfohlen)“ | Ein Durchlauf mit korrigierter Testfirma (öffentlich sichtbare Firma, Stelle geschlossen und sichtbar wie im Nachtlauf). | entschieden |
| Q328 | Paket 1–3 (To-do 49) hochladen und nach grüner Codeprüfung in main übernehmen? | Nutzer: „Hochladen und in main (Empfohlen)“ | Push entwurf-ui, Codeprüfung abwarten, Merge in main; vor Paket 4 neue Frage. | entschieden |
| Q329 | Paket 1–3 live (main 594d230; dabei Live-Tests auf PDF umgestellt wegen Migration 025). Mit Paket 4 (nächtliche Schätzung + Sortierung „Passung“) weitermachen? | Nutzer: „Ja, Paket 4 jetzt (Empfohlen)“ | Task 8–10 mit Helfern und Prüfern; Halt vor Migration 027 und vor dem Hochladen. | entschieden |
| Q330 | Seitenbreite (Nutzer: „Mir fällt gerade auf, dass sich die vercel Website nicht auf den ganzen Bildschirm erstreckt. Das wirkt irgendwie amateurhaft“; heute `--container: 1200px`)? | Nutzer: „Breiter mit Grenze (Empfohlen)“ | Kopfzeile volle Breite, Inhalt bis ca. 1.600 px, Stellenliste nutzt den Platz, Anzeigentexte bleiben schmal; Zusatzschritt nach Task 10, mit Paket 4 hochgeladen. | entschieden |
| Q331 | Nutzerwunsch Sortierung: „Bei Sortieren nach möchte ich auch aufsteigend oder absteigend sortieren. Ich möchte außerdem auch einzelne Rankings aussuchen können. Nach Namen A bis Z ist unnötig. Das brauche ich nicht. Ich brauche aber eine Kategorie mit dem Titel Empfohlen, die auf den grünen und roten CV Abgleichen basiert“. Rückfragen: (a) Empfohlen = Passung umbenannt? (b) Richtung wie wählen? (c) einzelne Ranglisten wie auswählen? (d) welche A–Z weg? | (a) „Ja, Passung heißt Empfohlen (Empfohlen)“; (b) „Pfeil-Knopf daneben (Empfohlen)“; (c) Nutzer: „Neben Ranglisten möchte ich eine neue ausklappbare Liste, die aufgeht, wenn ich darüber scrolle. Dort steht dann "Alle Ranglisten", oder die jeweiligen Ranglisten, die ich anklicken kann“; (d) „Firma A–Z und Titel A–Z (Empfohlen)“ | „Passung“ heißt „Empfohlen“ (Regel Q319/Q323); Knopf ↑/↓ für alle Sortierungen; Firma/Titel A–Z entfallen; Ranglisten-Auswahl siehe Q332. | entschieden |
| Q332 | Ranglisten-Auswahl so: beim Darüberfahren über „Nach Rangliste“ klappt „Alle Ranglisten“ + jede einzelne Liste auf, am Handy per Antippen; Kategorien entfallen als eigene Auswahl? | Nutzer: „Ja, genau so (Empfohlen)“ | Eigenes Aufklapp-Menü statt Auswahlfeld; ersetzt das Kategorie-Feld aus Q321. Task 13 (Menü) und Task 14 (Seitenbreite) vor Task 11/12. | entschieden |
| Q333 | Absolventen-Analyse (Nutzer: „Versetze dich in die Position eines Absolventen, der schon seit monaten in den höchstumkämpften Markt nach einem Job sucht. Analysiere die Website aus seiner sicht. Was fehlt? …“), Backlog-Runde 1 (Nutzer zuvor: „Da sind jetzt immer viele Punkte auf einmal zusammengeführt. Ich möchte die Fragen einzeln beantworten“): (a) Einstiegs-Filter aus Anzeigentext, (b) Doppler vorziehen, (c) Gesehen-Markierung, (d) Nicht-interessant-Knopf | (a) „In den Backlog (Empfohlen)“; (b) „Bleibt in Phase 5“; (c) „In den Backlog (Empfohlen)“; (d) „In den Backlog (Empfohlen)“ | Backlog-Abschnitt in STATUS. | entschieden |
| Q334 | Backlog-Runde 2: (a) Kompakte Listenansicht, (b) Bewerbungsfristen/Traineeprogramme mit Erinnerung, (c) Top 5 neue Stellen täglich per Telegram, (d) Aufwand-Schätzung je Stelle | (a) „In den Backlog (Empfohlen)“; (b) „In den Backlog (Empfohlen)“; (c) „In den Backlog (Empfohlen)“; (d) „Später entscheiden“ | Backlog; (d) als offene Frage. | entschieden |
| Q335 | Backlog-Runde 3: (a) Erfolg je CV-Version, (b) Antwortzeit je Firma, (c) „Was fehlt mir am häufigsten?“, (d) Wochenziel | (a) „In den Backlog (Empfohlen)“; (b) „In den Backlog (Empfohlen)“; (c) „Nicht nötig“; (d) „In den Backlog (Empfohlen)“ | Backlog; (c) entfällt. | entschieden |
| Q336 | Backlog-Runde 4: (a) Satz „Warum empfohlen“, (b) Abdeckung sichtbar („1.200 Firmen geprüft“), (c) Auswertung mit Erfolgen, (d) Lizenzhinweis „CC0“ an Stellen ausblenden | (a) „Nicht nötig“; (b) „Nicht nötig“; (c) „In den Backlog (Empfohlen)“; (d) „In den Backlog (Empfohlen)“ | Backlog; (a)/(b) entfallen; (d) vor Umsetzung Lizenzpflicht prüfen. | entschieden |
| Q337 | Haltepunkt 2: Klicktest mit Wegwerf-Konto, vorübergehend Admin (Admin-Eintrag, Einwilligung, künstlicher CV-Text, künstliche Abgleich-Ergebnisse für 3 echte offene Stellen; danach alles gelöscht)? | Nutzer: „Ja, einmal ausführen (Empfohlen)“ | Ein Durchlauf nach Einspielen von 028. | entschieden |
| Q338 | Migration 028 (Größen-Sortierung) jetzt einspielen? | Nutzer: „Ja, ich spiele sie jetzt ein (Empfohlen)“ | Klicktest wartet auf „028 ist drin“. | entschieden |
| Q339 | Klicktest nach Abbruch durch Ausgabefehler im Skript (nichts geprüft, aufgeräumt) noch einmal ausführen? | Nutzer: „Ja, noch einmal (Empfohlen)“ | Zweiter Lauf: 18/22, aufgeräumt; 4 rote betreffen „Empfohlen“, weil die Website Admins über `ADMIN_EMAIL` erkennt und ein Wegwerf-Konto nicht Admin werden kann → Prüfung mit echtem Konto nach dem Hochladen (P24). | entschieden |
| Q340 | Paket 4 + Nachträge (Task 8–10, 13, 14) hochladen und nach grüner Codeprüfung und grünen Tests in main übernehmen? | Nutzer: „Hochladen und in main (Empfohlen)“ | Push entwurf-ui, Codeprüfung, Merge in main nach vollständiger Testsuite (inkl. Live-Tests). CV-Lauf (90 min Grenze) verkraftet 2 × 15 min Schätzung. | entschieden |
| Q343 | Paket 5 (Listen-Ansicht) und Korrekturen der Gesamtprüfung hochladen und in main übernehmen? | Nutzer: „Hochladen und in main (Empfohlen)“ | Upload nach Einbau von Q344, grüner Codeprüfung und grünen Tests in main. | entschieden |
| Q344 | Nutzer (zur Größen-Sortierung): „Ich möchte, dass wenn ich nach größe sortiere, erst die großen Unternehmen kommen. Außer ich änder die Richtung“ | (Nutzervorgabe) | Größe standardmäßig größte zuerst, ↑/↓ kehrt um, unbekannt immer zuletzt; ersetzt CLAUDE.md 2b „aufsteigend“ und das Ruling vom 2026-11-26; Liste und Kacheln damit gleich. | entschieden |
| Q345 | Wann Vorschlag #6 (109+ neue Firmen mit Karriereseite) prüfen und zur Übernahme vorlegen (Nutzer zuvor: „Warum sehe ich bisher immernoch nur meine 13 Firmen auf der vercel seite?“)? | Nutzer: „Morgen nach der 2. Nacht (Empfohlen)“ | Am 27.11. nach dem Einrichtungslauf: Qualität (P19) und Laufzeit (P3) prüfen, dann Übernahme-Frage (P26). | entschieden |
| Q346 | Welches Paket als nächstes (Nutzer: „Was für ein Arbeitspaket kannst du als nächstes abarbeiten?“)? | Nutzer: „A: Restliste vorziehen (Empfohlen)“ | Claude sucht per Websuche (Anthropic-Server, keine Firmenseiten vom Nutzer-PC) Karriereseiten für die bereits gescheiterten Firmen und trägt Funde in `data/firmen_korrekturen.csv` ein; Rest morgen in die ChatGPT-CSV (P6). Unterbrochen durch Nutzerfrage „Zähle alle offenen Arbeitspakete auf“, Stand in STATUS P6 |
| Q347 | Paket A (Restliste vorziehen) nach Unterbrechung fortsetzen? | Nutzer: „Nein, anderes Paket“ | Paket A ruht, wird am 27.11. mit der ChatGPT-CSV erledigt (STATUS P6, inkl. Codeänderung „Korrektur → sofort fällig“) |
| Q348 | Welches Paket statt A? | Nutzer: „Aufräumpaket To-do 49 (Empfohlen)“ | Claude arbeitet P25 ab (Tests, Tempo Listen-Ansicht, TrotzdemForm usw.), Upload/Merge mit gesonderter Freigabe |
| Q349 | Bauplan Aufräumpaket To-do 49 (`docs/plans/2026-11-26-aufraeumen-49.md`, 8 Schritte) freigeben? | Nutzer: „Freigeben (Empfohlen)“ | Bau auf `entwurf-ui`; Upload/Merge gesondert |
| Q350 | Bauweise: selbst mit Prüfung am Ende oder Helfer je Schritt? | Nutzer: „Helfer je Schritt“ | subagent-driven-development: Umsetzer + Prüfer je Task, Gesamtprüfung opus |
| Q351 | Zeitzonenangabe (Ortshinweis) im noch nicht hochgeladenen Codex-Protokolleintrag: was tun? | Nutzer: „Aus Verlauf entfernen (Empfohlen)“ | Codex-Commit vor dem Upload per Fixup umgeschrieben (nur ungepushte Commits), kein Vorkommen mehr in Zweigen |
| Q352 | Klicktest „Trotzdem eintragen“ mit Wegwerf-Konto und künstlicher Offline-Bewerbung (Live-Schreiben) einmal ausführen? | Nutzer: „Ja, einmal ausführen (Empfohlen)“ | Lokal gegen die eigene Datenbank, danach Aufräumen |
| Q353 | Erster Klicktest-Lauf brach ab (Firma für künstliche Stelle über Generalschlüssel gewählt, für das Wegwerf-Konto unsichtbar), zweiter Lauf von der Sicherheitsprüfung blockiert: korrigierten Test noch einmal ausführen? | Nutzer: „Ja, noch einmal (Empfohlen)“ | Firma jetzt aus Gastsicht gewählt; 12/12 bestanden, aufgeräumt (keine Reste-Stellen, keine Reste-Konten) |
| Q354 | Aufräumpaket To-do 49 hochladen und in main übernehmen? | Nutzer: „Hochladen und in main (Empfohlen)“ | entwurf-ui hochgeladen, in main übernommen, main hochgeladen; keine Migration |
| Q355 | Nutzer: „Prüfe die Arbeit von Codex und führe sie fort“ – ist Codex mit 6b beendet (ungespeicherte Änderungen bis 18:55)? | Nutzer: „Ja, Codex ist beendet“ | Claude übernimmt den Stand: Sicherung des ungespeicherten Stands im Scratchpad, Prüfung (Opus), danach Weiterbau |
| Q356 | 6b: Wann rechnet der Browser für den Admin (neben Nachtschätzung und Claude)? | Nutzer: „Nur wenn noch keine da (Empfohlen)“ | Admin-Browserabgleich nur, wenn für die Stelle noch gar kein Ergebnis existiert; nie über Schätzung oder Claude |
| Q357 | 6b: Aussehen der Sofortfarben des Admins bis zur Claude-Prüfung? | Nutzer: „Wie die Schätzung (Empfohlen)“ | `browser-vorlaeufig` blass mit „geschätzt“ wie `schaetzung`; kein Grau, kein Hinweis „vorläufig“ |
| Q358 | 6b: Aussehen der Freunde-Ergebnisse (nur Browser, ohne Claude)? | Nutzer: „Volle Farben (Empfohlen)“ | `browser` in voller Farbe; Rot nur mit Chrome-KI und Beleg; unsichere Punkte „nicht automatisch prüfbar“ |
| Q359 | 6b: Sortierung „Empfohlen“ auch für Freunde? | Nutzer: „Nur für dich (Empfohlen)“ | Bleibt Admin-only (`passungVerfuegbar` unverändert) |
| Q360 | Bauplan 6b fortsetzen (`docs/plans/2026-11-26-6b-fortsetzung.md`, 6 Schritte) freigeben? | Nutzer: „Freigeben (Empfohlen)“ | Bau mit Helfern je Schritt bis zum Haltepunkt; Live-Klicktest und Upload gesondert |
| Q361 | Chrome-KI-Knopf für Freunde (Chrome lädt Googles Gemini Nano, einige GB, ca. 22 GB frei nötig) behalten? Nutzer zuvor: „Warum sprechen wir hier von 22Gb? Das ist doch viel zu viel... Am Anfang meintest du, dass wir von einem kleinen Modell sprechen, was in Chrome selbst läuft“ | Nutzer (eigene Antwort): „Behalten und vorwarnen vor dem Runteraladen. Aber erwähnen, was für ein Modell man wohin runterlädt. Erklär mir im Anschluss nochmal, warum grün und gelb gehen, aber rot nicht“ | Knopf bleibt; vor dem Download eine Rückfrage, die Modell (Gemini Nano von Google), Ort (Chrome auf diesem Computer, für alle Websites) und Platzbedarf nennt; erst „Jetzt laden“ startet den Download |
| Q362 | Nach Nacht 2 (187 Firmen mit Karriereseite in Vorschlag #6): #6 jetzt prüfen und Übernahme vorlegen? (Nutzer zuvor: „Hast du den heutigen Nachtlaut analysiert?“; Befund: CV-Abgleich übersprungen „keine Einwilligung“ für beide Admins) | Nutzer: „Ja, jetzt prüfen (Empfohlen)“ | Claude prüft #6 aus den GitHub-Dateien (keine Firmenseiten vom Nutzer-PC), danach Freigabefrage |
| Q363 | Laufzeit-Schutz für den Täglichen Lauf vor Übernahme von #6 (187 Firmen): Zeitbudget mit Rotation, parallele Läufe oder messen? | Nutzer (eigene Antwort): „Erkläre mir mehr zu Parallelen Läufen. Ich möchte das ganzheitlich verstehen“ | Claude erklärt parallele Läufe und fragt erneut |
| Q364 | Sechs falsche bzw. nur Tochter-Karriereseiten in #6 (Dr. Oetker → Hotels, Dürr → BBS Automation, Otto → Witt, Dussmann → Kursana, Knauf Gips → Deckensysteme, E.ON → Schweden)? | Nutzer: „Vorerst abschalten (Empfohlen)“ | Bei der Übernahme `aktiv=nein` per Korrektur; Firmen kommen in die ChatGPT-CSV |
| Q365 | Dubletten in #6 (Abbott, NXP, Procter & Gamble, Merck je zweimal)? | Nutzer: „Je einen abschalten (Empfohlen)“ | Je ein Eintrag (schlechterer Name) per Korrektur abgeschaltet, Ranglisten-Zuordnung bleibt |
| Q366 | Laufzeit-Schutz für den Täglichen Lauf (nach Erklärung paralleler Läufe)? | Nutzer: „Budget jetzt, parallel bei Bedarf (Empfohlen)“ | Zeitbudget mit Rotation vor Übernahme von #6; nach einigen Läufen messen, ab ca. 150 min Alltagslaufzeit parallele Läufe (Plan Firmensuche Task 4) |
| Q367 | Schätzung zu vorsichtig („viel zu viel gelb“; persönliche Studienangabe entfernt) | Nutzer: „CV-Profil anreichern (Empfohlen)“ | Claude-Profil je CV-Version zusätzlich mit ableitbaren Fähigkeiten/Abschluss-Fachrichtungen/Sprachniveaus, jedes mit wörtlichem CV-Satz als Beleg; Schätzungen danach neu rechnen |
| Q368 | Wer baut Einleitungszeilen-Fix, Rahmenbedingungen-Filter und CV-Profil-Anreicherung (Claude-Limit fast erreicht)? | Nutzer: „Codex (Empfohlen)“ | Codex arbeitet Übergabe Punkt 7 (7a, 7a-2, 7b) nach „okay“ ab; Claude prüft danach |
| Q369 | Nach Unterbrechung (nichts halb fertig): weitermachen? | Nutzer: „Nein, Codex übernimmt (Empfohlen)“ | Keine weitere Arbeit durch Claude; Codex arbeitet die Übergabe nach „okay“ ab, Claude prüft danach |
| Q370 | Prüfung ffaa86b, Befund 1 (neutrale Zwischenüberschriften verwerfen Anforderungen): wer korrigiert? | Nutzer: „Codex korrigiert (Empfohlen)“ | Übergabe Punkt 7c, Claude prüft danach |
| Q371 | Befund 2: „Sonstiges“ aus den Rahmenangaben streichen? | Nutzer: „Ja, streichen (Empfohlen)“ | Teil von Übergabe 7c |
| Q372 | Echter Studiengang in drei älteren, nicht hochgeladenen Commits (187317e, f5d91df, ffaa86b): Verlauf bereinigen? | Nutzer: „Ja, direkt vor dem Hochladen (Empfohlen)“ | STATUS P35: Claude schreibt den unveröffentlichten Verlauf unmittelbar vor dem nächsten Push um (nur wenn Codex nicht arbeitet), sucht danach den ganzen zu veröffentlichenden Verlauf erneut ab; der Push selbst braucht weiterhin ein eigenes OK |
| Q373 | Geprüfte Ranglisten-Links zum Einfügen von Hand jetzt einmalig in die Datenbank schreiben? | Nutzer: „Ja, jetzt einmalig eintragen (Empfohlen)“ | Erledigt 2026-11-28: 20 Links, vorher leer, nur Admin sichtbar; Details nur im privaten Repo |
| Q374 | Wann baut Claude den monatlichen Linksammlungs-Ablauf? | Nutzer: „Wenn mein Claude-Limit wieder voll ist (Empfohlen)“ | STATUS P36; dazu Nutzerwunsch 2026-11-28: Telegram-Hinweis bei neuer Ausgabe und farbliche Markierung auf der Website, bis eingetragen |
| Q375 | Hand-Liste nur mit Text: Kategorie je Link einmalig hinterlegen oder Auswahlfeld? (Anlass, Nutzer 2026-11-28: „Es sollen nicht so viele Felder Pflicht sein. Die Nutzungserlaubnis z.b. ist unnötig. Wir haben bereits festegestellt, dass wir hier in einer Grauzone arbeiten. Das selbe gilt für Herausgeber etc. Ich möchte einfach den gesamten Text von der Website einfügen können und fertig. Es soll automatisch alles nötige extrahiert werden“ und „Ich habe die Links ja von dir. Ich möchte das nicht nochmal einfügen“) | Nutzer: „Einmalig je Link hinterlegen (Empfohlen)“ | Migration 029 (Spalten `kategorie`, `herausgeber` in `stoebern_links`), Claude trägt die Werte ein |
| Q376 | Liste ohne Platznummern: Rang? | Nutzer: „Reihenfolge auf der Seite (Empfohlen)“ | erste Firma = Platz 1 |
| Q377 | Lizenzangabe und Hinweis „geklärte Nutzungserlaubnis“ für Hand-Listen streichen (CLAUDE.md 4.8)? | Nutzer: „Ja, für Hand-Listen streichen (Empfohlen)“ | CLAUDE.md 4.8 angepasst; intern fester Vermerk „Hand-Liste, nur Admin“; offene Quellen unverändert |
| Q378 | Wer baut den Formular-Umbau? | Nutzer: „Codex baut, Claude prüft (Empfohlen)“ | Plan `docs/plans/2026-11-28-handliste-nur-text.md`, Warteschlange Nr. 14 |
| Q379 | Was zählt nach dem Zusammenlegen mehrerer Ranglisten einer Kategorie? (Fragerunde Ranglisten nach Kategorien, Nutzer 2026-11-28: „Die Listen auf der Website sollen außerdem thematisch sortiert sein nach Kategorien. Dazu brauchen wir außerdem nochmal eine Fragerunde. Mir persönlich ist eigentlich egal um welches Ranking es genau geht. Vielleicht können wir hier doch mehrere Rankings zusammenlegen. Dabei ergeben sich aber einige Fragen, die wir gemeinsam klären müssen“ und „Dabei stellt sich natürlich noch die Frage, wie das beim Sortieren gehanddhabt wird. Das müssen wir auch noch besprechen“; Wortlaut mit Listennamen nur im privaten Repo) | Nutzer: „Bester Platz je Thema“ (Empfehlung war „Anzahl Rankings je Thema“) | Je Kategorie zählt der beste Platz einer Firma über alle Listen der Kategorie |
| Q380 | Themen = die 7 bestehenden Kategorien? | Nutzer: „Feiner aufteilen“ | durch Q381/Q382 („Zusammen lassen“) faktisch: es bleiben die 7 Kategorien |
| Q381 | Kategorie Wachstum/Startups aufteilen? | Nutzer: „Zusammen lassen“ | keine Aufteilung |
| Q382 | Kategorie Top-Arbeitgeber aufteilen? | Nutzer: „Zusammen lassen“ | keine Aufteilung |
| Q383 | Mehrere Quellen einer Kategorie mit überwiegend gleichen Firmen auf zwei reduzieren? | Nutzer: „Alle sechs behalten“ | alle 20 Links bleiben |
| Q384 | Übrige fünf Kategorien unverändert? | Nutzer: „Ja, so lassen (Empfohlen)“ | – |
| Q385 | Gleichstand beim besten Platz innerhalb einer Kategorie? | Nutzer: „Mehr Rankings zuerst (Empfohlen)“ | Gleichstand: mehr Listen der Kategorie zuerst, dann alphabetisch |
| Q386 | Sortieren nach Rang ohne Kategoriefilter? | Nutzer: „Bester Platz über alle Kategorien (Empfohlen)“ | bester Platz aus irgendeiner Liste; ohne Liste ans Ende; Gleichstand wie Q385 |
| Q387 | Admin-Filter nach einzelner Liste behalten? | Nutzer: „Ja, als Zusatz behalten“ | eingeklappt unter der Kategorie; bei gewählter Liste sortiert deren Rang wie bisher |
| Q388 | Anzeige bei der Firma (Admin)? | Nutzer: „Kategorie + bester Platz (Empfohlen)“ | z. B. „Kategorie · Platz 3“, ohne Listennamen |
| Q389 | Admin-Seite Ranglisten: Reihenfolge der Links je Kategorie? | Nutzer: „Noch einzufügende zuerst (Empfohlen)“ | Überschrift je Kategorie, offene Links oben, graue darunter |
| Q390 | Firma in mehreren Kategorien? | Nutzer: „Alle Kategorien mit Platz (Empfohlen)“ | höchstens zwei, dann „+N weitere“; gefilterte Kategorie vorne |
| Q391 | Zusammenfassung Q379–Q390 (bester Platz, Gleichstand nach Anzahl Listen) so an Codex? | Nutzer: „Ja, so an Codex geben (Empfohlen)“ | **überholt** durch die Nutzernachricht zu Stufen (Q392–Q400), nicht an Codex gegeben |
| Q392 | Welche Stufen statt genauer Plätze? (Anlass, Nutzer 2026-11-28: „Ich habe nochmal nachgedacht und ich habe eine bessere Lösung. Eigentlich ist mir ja egal, ob eine Firma auf Platz 1 oder 3 ist, es geht mir darum, dass sie krass ist. Wie wäre es, wenn wir statt den genauen Platz sowas wie Top 3, Top 10, Top 20, etc. haben? Dann wird das sortieren auch einfacher weil wir einfach am Anfang die, die in mehreren Listen oben vorkommen, und dann alle die in einer liste oben kommen, dann rest z.b. Dazu nochmal ne Fragerunde“) | Nutzer: „Top 3 · 10 · 20 · 50 · 100 · 200 (Empfohlen)“ | Stufen wie gewählt |
| Q393 | Stufen nach Platz oder nach Anteil der Liste? | Nutzer: „Nach Platz (Empfohlen)“ | Top 10 = Platz 1–10 |
| Q394 | Sortierung: feste Grenze „oben“ (mehrere Listen oben / eine / Rest) oder Stufe für Stufe? | Nutzer: „Feste Grenze „oben“, wie dein Vorschlag (Empfohlen)“ | vier Gruppen inkl. „ohne Liste“; innerhalb bessere Stufe, dann Anzahl |
| Q395 | Anzeige bei der Firma? | Nutzer: „Stufe + Anzahl Listen (Empfohlen)“ | „Kategorie · Top 3 (2 Listen)“, Klammer ab 2 Listen (Vorschlag in Q400 bestätigt) |
| Q396 | Ab welcher Stufe gilt „oben“? | Nutzer: „Top 10“ (Empfehlung war Top 20) | oben = Top 10 |
| Q397 | Listen, deren Reihenfolge kein Ranking ist (alphabetisch)? | Nutzer: „Automatisch erkennen, dann ohne Stufe (Empfohlen)“ | alphabetisch erkannt → `rang = null`, zählt wie Top 200; ergänzt Q376 |
| Q398 | Was zählt „(N Listen)“? | Nutzer: „Listen, in denen sie oben ist (Empfohlen)“ | nur Listen mit Top 10 |
| Q399 | Einzelne Liste im Zusatzfilter: Stufe oder genauer Platz? | Nutzer: „Dort genauer Platz“ (Empfehlung war „Auch dort nur Stufen“) | „Platz N“, Sortierung nach Platz |
| Q400 | Neue Zusammenfassung (Stufen, Gruppen-Sortierung, Anzeige, Einzelliste exakt) so an Codex? | Nutzer: „Ja, so an Codex geben (Empfohlen)“ | Plan Nr. 14 um Task 4 ergänzt, CLAUDE.md 4.8 angepasst |
| Q401 | Welche großen Pakete gehören in Version 1.0? (Anlass, Nutzer 2026-11-28: „Bedenke unseren Fortschritt und alle offenen Arbeitspakete. Wann ist das Projekt komplett fertig?“; Block 1 Stabilisieren/Hochladen/Nr. 14 immer dabei) | Nutzer (Mehrfachauswahl): „Bewerben + Erinnerungen, Filter Phase 5“ | Version 1.0 = Block 1 + Nr. 11a/11b/11c + Nr. 12 (Phase 5); Pendelzeit (12a) und Gmail/Kalender (13) = Version 2 |
| Q342 | Klicktest der Listen-Ansicht mit einem Wegwerf-Konto (ohne Admin, ohne künstliche Daten), danach gelöscht? | Nutzer: „Ja, einmal ausführen (Empfohlen)“ | Ein Lauf vor der Upload-Frage zu Paket 5. | entschieden |
| Q341 | Paket 4 live (main 89081ea). Mit Paket 5 (Listen-Ansicht) und Schlussrunde weitermachen? | Nutzer: „Ja, Paket 5 jetzt (Empfohlen)“ | Task 11–12, Gesamtprüfung, Kleinigkeiten; vor dem Hochladen neue Frage. | entschieden |
| Q275 | 6a Einwilligung: speichern, welcher Fassung des Textes zugestimmt wurde (Nachweis nach DSGVO; bei Textänderung neu zustimmen)? | Nutzer: „Fassung speichern (Empfohlen)“ | Spalte `fassung` in `cv_einwilligung` (Migration 024); Website und Nachtlauf gelten nur bei aktueller Fassung. | entschieden |
| Q274 | 6a Einwilligung: Anlass Nutzer 2026-11-24 „Es ist wichtig, dass es vollständig compliant ist, dass die Leute also zustimmen, dass ihre CVs von einer AI ausgelesen werden. Das muss allen beim Upload klar sein“. Text je Konto passend oder ein Text für alle? | Nutzer: „Je Konto passend (Empfohlen)“ | Admin: KI Claude von Anthropic (USA), nachts; alle anderen: KI nur im eigenen Browser, an keinen KI-Dienst. | entschieden |
| Q273 | 6a Task 0b: verkleinertes Modell (36 MB) erreicht 199/200 Prüfsätze exakt, ein Satz mit unbekanntem Firmennamen nur 0,984 statt ≥ 0,99. Wie weiter? | Nutzer: „So akzeptieren (Empfohlen)“ | 36-MB-Modell; Testgrenze: mindestens 199/200 Prüfsätze ≥ 0,99, keiner unter 0,98. | entschieden |
| Q272 | Welches Paket parallel zur Einrichtung: Sammelabfragen an QLever (klein, vor 1.12.) oder Nr. 10 CV-Abgleich nachts (groß, sonst Codex)? | Nutzer: „Erst QLever-Sammelabfragen, dann Nr. 10 (Empfohlen)“ | Claude baut beides; Nr. 10 in der Warteschlange als „in Arbeit (Claude)“ markiert. | entschieden |
| Q271 | Korrektur Wikidata-Drosselung (29de1c2) und angepasste Tests (5193225) hochladen und in main übernehmen, damit PR #1 grün wird und der Lauf am 1.12. nicht erneut scheitert? | Nutzer: „Ja, hochladen und in main (Empfohlen)“ | Hochgeladen und in main übernommen; PR #1 mit main aktualisiert; Nutzer übernimmt PR #1 selbst. | entschieden |
| Q270 | Nach Erklärung: Korian behalten oder streichen, VW-Werk (Dublette des Volkswagen-Portals) streichen? | Nutzer: „Beide streichen. Regeln nicht anpassen“ | Korian und „Volkswagenwerk Wolfsburg“ in `data/arbeitgeber_ausschluss.csv`, aus PR #1 entfernt; CLAUDE.md-Regel unverändert. | entschieden |
| Q269 | Erster Ranglisten-Vorschlag (PR #1, ~300 Firmen; Scoreboard/EPA fehlen wegen HTTP 500/429): Korian (Pflegeheime) und „Volkswagenwerk Wolfsburg“ (Werk) vor der Übernahme streichen? | Nutzer (Rückfrage): „Warum sollten die Unternehmen im voraus ausgeschlossen werden? Vielleicht haben sie ja trotzdem passende Stellen“ | Claude erklärt Herkunft der Regel (Q80–Q93) und den Unterschied Korian/VW-Werk; Folgefrage Q270. | beantwortet mit Rückfrage |
| Q268 | Nächstes Arbeitspaket nach der Übernahme in main? | Nutzer: „A Ranglisten + B Transitous (Empfohlen)“ | Nach dem Merge Ranglisten-Lauf (Aufgabe 33) starten, währenddessen Transitous prüfen. | entschieden |
| Q267 | Übernahme 4d–4g-1 in main: Nach dem ersten Nachtlauf sind alle 13 Bestandsfirmen privat (Admins); Gäste/normale Konten sehen bis zum ersten Ranglisten-Lauf keine Stellen. Trotzdem jetzt übernehmen? | Nutzer: „In main übernehmen“, dann „Jetzt übernehmen (Empfohlen)“ | Übernommen; danach zeitnah Aufgabe 33. | entschieden |
| Q266 | Klicktest: Wie werden die Admin-Seiten geprüft? | Nutzer: „Wegwerf-Konto kurz Admin (Empfohlen)“ | Wegwerf-Konto vorübergehend als Admin (nur lokaler Server und Zeile in `admins`, danach sofort entfernt); Ranglisten nur Vorschau. | entschieden |
| Q265 | 4f und 4g-1 (geprüft, 017/020 live) mit Prüfvermerken auf `entwurf-ui` hochladen? | Nutzer: „Ja, hochladen“ | Nur `entwurf-ui`; main unverändert. | entschieden |
| Q264 | 4f: Reparatur-PR zeigt die Stellenzahl „nachher“ nicht automatisch (Modellcode läuft aus Sicherheitsgründen nie mit Netz). So akzeptieren? | Nutzer: „So akzeptieren (Empfohlen)“ | Claude misst „nachher“ lokal vor jedem Merge eines Reparatur-PR. | entschieden |

Fragetexte Q69–Q71 (Claude, Auswahl): Q69 Mehrfachauswahl (siehe Tabelle). Q70 komplette Stelle (Empfohlen) / Firma und Titel reichen. Q71 Schnellstart + Rest in Phase 4 (Empfohlen) / alles in Phase 4 / alles vor Phase 4.

Fragetexte Q72–Q75 (Claude, 2026-11-18, Auswahl): Q72 privates Repo (Empfohlen) / Morgensitzung mit Claude. Q73 so lassen (Empfohlen) / offene Quellen für Gäste. Q74 3 pro Nacht (Empfohlen) / unbegrenzt / keine automatisch. Q75 50 je Nutzer (Empfohlen) / 20 / unbegrenzt.

Fragetexte Q76–Q79 (Claude, 2026-11-19, Auswahl): Q76 nur Sitemap + Stellenseite (Empfohlen) / Workday ganz auslassen. Q77 weglassen (Empfohlen) / Monopolkommission direkt. Q78 einmal im Jahr von Hand (Empfohlen) / weglassen. Q79 vorziehen, eigenes Paket (Empfohlen) / in Phase 5 lassen. Nutzerfrage dazwischen: „Wie viele Top xx sind hier gerade festgelegt je Branche?“ – Antwort Claude: Top 20 je Branche nach Mitarbeitenden (Wunsch 2026-11-17), je jobradar-Kategorie statt je Wikidata-Branche (471 Branchen wären zu fein), höchstens 560 Firmen.

Fragetexte Q80–Q93 (Claude, 2026-11-19, Auswahl; Anlass Nutzerfragen: „Helf mir nochmal zu verstehen, was für Firmen wir genau verwenden? … Das übergeordnete Ziel meiner Seite ist, dass alle Firmen irgendwie Top xx in verschiedenen Kategorien sind. Es geht nicht nur darum die Seite mit irgendwelchen Firmen zu füllen. Sind wir immernoch on track …?“ und „Was für weitere Fragen zu den Listen können wir klären bzw. validieren, damit ich zu 100% weiß, was von wo reinkommt“): Q80 reparieren + Prüfung (Empfohlen) / Top 300 / streichen. Q81 alle 2.000 + 800 (Empfohlen) / Top 500 / Top 1.000. Q82 Mehrfachauswahl EIC / Behörden und Forschung / 13 Firmen. Q83 eigene Firmen (Empfohlen) / wegfallen / alle 13 behalten. Q84 erst nach Durchsicht (Empfohlen) / automatisch. Q85 Mehrfachauswahl Kliniken und Pflegeheime / öffentliche Banken / Krankenkassen / Behörden und Ministerien. Q86 alle vier (Empfohlen) / ohne SDAX. Q87 ja (Empfohlen) / Sitz Europa / weglassen. Q88 ja (Empfohlen) / weglassen. Q89 Accelerator DE (Empfohlen) / Accelerator Europa / alle EIC DE. Q90 Stellen verschwinden (Empfohlen) / bleibt bis Entfernen. Q91 Behörden raus (Empfohlen) / drin lassen. Q93 für alle (Empfohlen) / nur für mich.

Fragetexte Q95–Q96 (Claude, 2026-11-19, Auswahl): Q95 die 200 neuesten (Empfohlen) / die 200 mit höchster Förderung / alle. Q96 passt so (Empfohlen) / weniger Kategorien.

Fragetexte Q97–Q100 (Claude, 2026-11-19, Auswahl): Q97 200 zuletzt geförderte (Empfohlen) / 200 mit höchster Förderung / nur DACH, dafür alle. Q98 erst ab 2 Listen zeigen (Empfohlen) / in Top-Arbeitgeber aufgehen / so lassen. Q99 nichts, war ein Versehen / schlag mir weitere vor. Q100 Phase 6 CV-Abgleich (Empfohlen) / Phase 5 Zusatzfilter / Phase 3 Google / Chrome-Erweiterung verteilen.

Fragetexte Q101–Q102 (Claude, 2026-11-19, Auswahl): Q101 bis 10 / 10–30 / 30–70 / weiß ich noch nicht. Q102 1–2 / 3–4 / 5 oder mehr.

Fragetexte Q104–Q106 (Claude, 2026-11-19, Auswahl): Q104 Phase 5 Filter (Empfohlen) / Phase 4g Stelle aus Link / Phase 3 Kalender/Gmail / Chrome-Erweiterung verteilen. Q105 Knopf anbieten (Empfohlen) / Nie laden / Stufe 2 bei Freunden weglassen. Q106 In 6b mitnehmen (Empfohlen) / Eigenes kleines Paket danach / Streichen.

Fragetexte Q107–Q111 (Claude, 2026-11-19, Auswahl): Q107 Sofort + neue Firmen nachts (Empfohlen) / Alles sofort / Alles nachts. Q108 Nur Stelle + Knopf (Empfohlen) / Automatisch Zusatzfirma / Nur die Stelle. Q109 Ähnliche zur Auswahl (Empfohlen) / Nur exakter Treffer. Q110 Nach Website fragen (Empfohlen) / Nur Hinweis. Q111 Ja, auch abgleichen (Empfohlen) / Nein, nur Stellenliste.

Fragetexte Q112–Q115 (Claude, 2026-11-19, Auswahl): Q112 erste Fassung In 4f ergänzen (Empfohlen) / Später, eigenes Paket / Streichen; zweite Fassung Ja, auf Klick (Empfohlen) / Später entscheiden / Nein, ich korrigiere selbst. Q113 In 4f per Telegram (Empfohlen) / Streichen. Q114 Mit Phase 5 Filtern (Empfohlen) / Gründungsjahr jetzt in 4c / Streichen. Q115 Nach Portal-Messung 4c (Empfohlen) / TK weglassen / Playwright jetzt planen.

Fragetexte Q116–Q131 (Claude, 2026-11-19, Auswahl): Q116 Mitarbeiterzahl als Spanne / Unternehmensalter / Eigentümer / Eigene Firmenbewertung. Q117 Jahre Berufserfahrung / Personalverantwortung / Vertriebsanteil / Geforderter Abschluss. Q118 Mindestgehalt / Vertragsdetails / Präsenztage / Remote-Gebiet / Umkreis um München. Q119 Ghost-Job-Ampel / Vermittler erkennen / Synonymgruppen / Muss-/Soll-Kriterien. Q121 Zeigen mit Hinweis (Empfohlen) / Ausblenden. Q122 Nach und nach (Empfohlen) / Nur neue Stellen. Q123 Beides (Empfohlen) / Nur im Filter / Nur dauerhafte Sperrliste. Q124 Ja, im täglichen Digest (Empfohlen) / Nein, nur speichern. Q125 Mein Abschluss (Empfohlen) / Stufen ankreuzen (Antwort als freier Text). Q126 Lange online / Taucht immer wieder auf / Mehrfach gleichzeitig / Vage Anzeige. Q127 Kennzeichnen, sichtbar (Empfohlen) / Standardmäßig ausblenden. Q128 Kein / etwas / überwiegend (Empfohlen) / Nur ja/nein. Q129 Ja, obere Grenze zählt (Empfohlen) / Nein, untere Grenze zählt. Q130 Nur für Angemeldete (Empfohlen) / Auch für Gäste. Q131 Dubletten zusammenführen / Workation / Rolle im Markt / Kundenbranche / Ansprechpartner / Bewerbungsweg.

Fragetexte Q132–Q133 (Claude, 2026-11-19, Auswahl): Q132 Geschäftsmodell (Empfohlen) / Marktposition / Beides. Q133 Phase 5, mit Filter (Empfohlen) / Phase 6, mit Gehaltsbenchmark / Backlog lassen.

Fragetexte Q134 (Claude, 2026-11-19, Auswahl): „Gehaltsschätzung, Stufe 3: Den Entgeltatlas der Arbeitsagentur dürfen wir nicht automatisch auslesen, weil es keine offizielle Schnittstelle gibt. Was soll passieren, wenn eine Stelle weder ein Gehalt nennt noch genug ähnliche Anzeigen mit Gehalt hat?“ Optionen: Keine Schätzung (Empfohlen) / Jährliche Tabelle von dir / Später entscheiden.

Fragetexte Q135–Q136 (Claude, 2026-11-19, Auswahl): Q135 „LinkedIn verbietet in seinen Nutzungsbedingungen (Stand 3.11.2025) ausdrücklich Browser-Erweiterungen, die Inhalte „kopieren“. Unsere jobradar-Erweiterung übernimmt auf LinkedIn per Klick nur Adresse und Titel der geöffneten Anzeige. […] Was soll die Erweiterung auf LinkedIn tun?“ Optionen: Nur Adresse (Empfohlen) / Wie bisher lassen / LinkedIn ganz raus. Q136 „Das Sprachmodell für den CV-Abgleich (e5-small) ist 118 MB groß, geplant waren höchstens 50 MB. […] Wie lösen wir das für die Website?“ Optionen: Modell verkleinern (Empfohlen) / Von Hugging Face laden / Ohne Modell im Browser.

Fragetexte Q138–Q150 (Claude, 2026-11-19, Auswahl): Q138 Nur für mich (Empfohlen) / Auch für Freunde / Erst ich, Freunde später. Q139 Interview-Briefing / Status-Vorschläge aus Gmail / Nachfass-Erinnerung / Mailverlauf an Bewerbung (Antwort mit freiem Zusatz). Q140 Eigener Kalender (Empfohlen) / Nur lesen. Q141 Telegram (Empfohlen) / E-Mail / Beides. Q142 Setzen, mit Hinweis (Empfohlen) / Alles automatisch, still / Nur vorschlagen. Q143 Firma + Bewerbungssysteme (Empfohlen) / Nur Firmen-Domain / Alles mit Firmennamen. Q144 Volltext (Empfohlen) / Nur Kopfzeile + Link. Q145 Kurz + Link (Empfohlen) / Alles in Telegram; Claude erstellt sie (Empfohlen) / Nur meine Notizen. Q146 A: GitHub-Secret (Empfohlen) / B: Knopf auf der Website. Q147 Ja, so bauen (Empfohlen) / Nein, wie im Konzept. Q148 Mein heutiges Postfach / Eigene Bewerbungs-Adresse / Entscheide ich noch. Q149 freier Nachtrag. Q150 Stündlich (Empfohlen) / Einmal täglich / Alle 15 Minuten.

Fragetexte Q151–Q156 (Claude, 2026-11-19, Auswahl): Q151 Nicht sichern (Empfohlen) / Mitsichern. Q152 Mit Firma (Empfohlen) / Ohne Firma. Q153 Solange die Bewerbung (Empfohlen) / 12 Monate nach Abschluss / 3 Monate nach Abschluss. Q154 Behalten (Empfohlen) / Mit löschen. Q155 Ja, per Telegram (Empfohlen) / Backlog. Q156 Ja, mit Phase 3 (Empfohlen) / Ja, ohne Telegram / Backlog. Nutzerauftrag dazu: „Prüfe alles rund um Datenschutz, was zu prüfen ist“ und „Wie würde das aber für mich laufen? Also die Google Verbindung. Bewerte generell alles rund um die Google Verbindung und gib mir eine Analyse dazu“.

Fragetexte Q157–Q159 (Claude, 2026-11-19, Runde 1 Bewerbungsunterlagen, Auswahl): Q157 Text + Briefkopf (Empfohlen) / Eigene Word-Datei / Nur Word, kein PDF. Q158 Ja, an der Bewerbung (Empfohlen) / Nur merken, welche Vorlage / Nichts speichern. Q159 Zurück einfügen (Empfohlen) / Claude macht die Datei. Nutzerwunsch dazu: „Ich werde mehrere Vorlagen für Anschreiben hochladen und möchte dann zwei buttons haben, entweder Anschreiben übernehmen, dann wird einfach Firma etc eingetragen und ein Download button (download pdf und download word), oder Anschreiben edit with Claude, dann öffnet sich einfach Claude im neuen Tab“. Nachtrag (offen, Q160): „Können wir zusätzlich einbauen, dass ich mich über meine Seite bewerben kann? Dass also alles, was möglich ist, bereits auf den Karriereseiten vorausgefüllt wird, sobald ich auf "Bewerben" klicke“.

Fragetexte Q160–Q161 (Claude, 2026-11-19, Auswahl): Q160 Eigene Runde danach (Empfohlen) / In Runde 1 mit dazu / Backlog. Q161 Ja, Knopf (Empfohlen) / Beide behalten / Nein.

Fragetexte Q162–Q165 (Claude, 2026-11-19, Auswahl): Q162 Weglassen (Empfohlen) / Ja, einbauen. Q163 Ja (Empfohlen) / Nein. Q164 Reiter „Unterlagen“ (Empfohlen) / Auf der Konto-Seite. Q165 Eigene Runde (Empfohlen) / In Runde 1 mit dazu.

Fragetexte Q166 (Claude, 2026-11-19, Auswahl): A: Im Browser (Empfohlen) / B: Auf dem Server / C: Druckfunktion. Zuvor als Textfrage gestellt; Nutzer daraufhin: „Alle Fragen sollen immer klickbar sein. Speicher diese Regel ab“ (gespeichert im Claude-Gedächtnis).

Fragetexte Q167–Q169 (Claude, 2026-11-19, Auswahl): Q167 Feld am Kontakt (Empfohlen) / Immer neutral / Selbst eintippen. Q168 Als Nächstes (Empfohlen) / Hinten anstellen. Q169 Backlog (Empfohlen) / Jetzt mitbauen (Antwort frei formuliert).

Fragetexte Q170–Q171 (Claude, 2026-11-19, Auswahl): Q170 Freigeben, Plan schreiben (Empfohlen) / Erst ändern / Selbst lesen, dann melden. Q171 Ja, hochladen (Empfohlen) / Passt, noch nicht hochladen / Erst ändern.

Fragetexte Q172 (Claude, 2026-11-19, Auswahl): Task 0 von Runde 1 (Empfohlen) / Runde Bewerben-Helfer planen / Pause.

Fragetexte Q173–Q174 (Claude, 2026-11-19, Runde Bewerben-Helfer, Auswahl): Q173 Klick aufs Symbol (Empfohlen) / Ganz automatisch. Q174 (Mehrfachauswahl) Kontaktdaten / Gehalt + Termine / CV + Anschreiben / Anlagen.

Fragetexte Q175–Q176 (Claude, 2026-11-19, Auswahl): Q175 Nur Bewerbungssysteme (Empfohlen) / Alle Websites. Q176 Knopf „Abgeschickt“ (Empfohlen) / Automatisch erkennen / Nichts.

Fragetexte Q178 (Claude, 2026-11-19, Auswahl): Schritt „Vorbereiten“ (Empfohlen) / Nur in der Bewerbung; Nutzer antwortete frei (siehe Tabelle).

Fragetexte Q179–Q180 (Claude, 2026-11-19, Auswahl): Q179 Standard-CV (Empfohlen) / Neuester CV / Erst mit Phase 6. Q180 Alle Anlagen (Empfohlen) / Häkchen „Standard“ je Anlage (Antwort frei formuliert).

Fragetexte Q181–Q182 (Claude, 2026-11-19, Auswahl): Q181 A: Adapter + Allgemein (Empfohlen) / B: Nur allgemein. Q182 Ja, in Runde 1 (Empfohlen) / Erst mit dem Helfer.

Fragetexte Q184 (Claude, 2026-11-19, Auswahl): Einverstanden (Empfohlen) / Helfer weglassen.

Fragetexte Q186–Q189 (Claude, 2026-11-19, Auswahl): Q186 Vorausfüllen + Konto-Merker (Empfohlen) / Backlog. Q187 Auf allen Portalen aus (Empfohlen) / Nur LinkedIn/StepStone/XING aus. Q188 Standard im Profil (Empfohlen) / Je Bewerbung (Antwort frei ergänzt). Q189 Abgleich sofort im Browser (Empfohlen) / Keinen vorauswählen. Vorab-Prüfung Recht und Phasen: `docs/phasen-vorarbeit.md` „Bewerben-Helfer: Vorab-Prüfung“.

Fragetexte Q190 (Claude, 2026-11-19, Auswahl): Frist + Endtermin wählbar (Empfohlen) / Nur Dauer.

Fragetexte Q191 (Claude, 2026-11-19, Auswahl): Freigeben, Plan schreiben (Empfohlen) / Erst ändern / Selbst lesen, dann melden (Antwort frei).

Fragetexte Q192 (Claude, 2026-11-19, Auswahl): Alle vier kombiniert (Empfohlen) / Knopf + Danke-Seite + Nachfrage / Nur Knopf.

Fragetexte Q193 (Claude, 2026-11-19, Auswahl): Freigeben, Plan schreiben (Empfohlen) / Erst ändern / Selbst lesen, dann melden.

Fragetexte Q194 (Claude, 2026-11-19, Auswahl): Ja, hochladen (Empfohlen) / Noch nicht / Erst ändern.

Fragetexte Q195 (Claude, 2026-11-19, Auswahl): Task 0 von Runde 1 (Empfohlen) / Runde Bewerbungsformular / Pause.

Fragetexte Q196–Q198 (Claude, 2026-11-19, Runde Bewerbungsformular, Auswahl): Q196 Nach Status einblenden (Empfohlen) / Wie heute. Q197 Fest, mit ✎ (Empfohlen) / Frei änderbar. Q198 (Mehrfachauswahl) Vergleich aktuelles Gehalt / Referenzen / Portal-Hinweis / Tags.

Fragetexte Q199–Q200 (Claude, 2026-11-19, Auswahl, mit Beispiel neu gestellt): Q199 Ja, Schritt für Schritt (Empfohlen) / Nein, alles wie heute. Q200 Als Text, ✎ zum Ändern (Empfohlen) / Eingabefelder wie heute.

Fragetexte Q201 (Claude, 2026-11-19, Auswahl): Freigeben, Plan schreiben (Empfohlen) / Felder nicht löschen / Erst ändern.

Fragetexte Q202 (Claude, 2026-11-19, Auswahl): Ja, hochladen (Empfohlen) / Noch nicht / Erst ändern.

Fragetexte Q203 (Claude, 2026-11-19, Auswahl): Task 0 von Runde 1 (Empfohlen) / Runde Phase 6 Teil 2 / Runde Erinnerungen / Pause.

Fragetexte Q204–Q205 (Claude, 2026-11-19, Runde Phase 6 Teil 2, Mehrfachauswahl): Q204 Passungs-Score / Skill-Lücken / Gehaltsbenchmark / Pendelzeit. Q205 Sofort-Alarm / Monatliche Übersicht.

Fragetexte Q206–Q207 (Claude, 2026-11-19, Auswahl): Q206 Büro, sonst „unbekannt“ (Empfohlen) / Büro, sonst Ortsmitte „ca.“ (Antwort frei). Q207 Deine Haltestelle (Empfohlen) / Deine Adresse.

Fragetexte Q208 (Claude, 2026-11-19, Auswahl): A: Eigene Rechnung, MVV (Empfohlen) / B: Transitous (Antwort frei).

Fragetexte Q209–Q210 (Claude, 2026-11-19, Auswahl): Q209 Werktag, Ankunft bis 9:00 (Empfohlen) / Selbst einstellbar. Q210 Durchlassen, markiert (Empfohlen) / Ausblenden.

Fragetexte Q211 (Claude, 2026-11-19, Auswahl): Freigeben, Plan schreiben (Empfohlen) / Erst ändern / Selbst lesen, dann melden.

Fragetexte Q212 (Claude, 2026-11-19, Auswahl): Ja, hochladen (Empfohlen) / Noch nicht / Erst ändern.

Fragetexte Q213 (Claude, 2026-11-19, Auswahl): Task 0 von Runde 1 (Empfohlen) / Runde Erinnerungen / Pause (Antwort frei).

Fragetexte Q214 (Claude, 2026-11-19, Auswahl): Runde Erinnerungen (Empfohlen) / Kleine Pakete planen / entwurf-ui in main übernehmen / Pause.

Fragetexte Q215–Q218 (Claude, 2026-11-19, Runde Erinnerungen, Auswahl): Q215 Automatischer nächster Schritt (Empfohlen) / Eigene Erinnerungsliste. Q216 Website + Telegram für dich (Empfohlen) / Nur Website. Q217 Feld + Erinnerung (Empfohlen) / Nur Feld. Q218 Ja (Empfohlen) / Nein.

Fragetexte Q219–Q220 (Claude, 2026-11-19, Auswahl): Q219 Ja, automatisch (Empfohlen) / Nein. Q220 Einmal, dann Frage (Empfohlen) / Zweimal erinnern / Nur einmal (Antwort frei).

Fragetexte Q221 (Claude, 2026-11-19, Auswahl): Freigeben, Plan schreiben (Empfohlen) / Erst ändern / Selbst lesen, dann melden.

Fragetexte Q222 (Claude, 2026-11-19, Auswahl): Ja, hochladen (Empfohlen) / Noch nicht / Erst ändern.

Fragetexte Q223 (Claude, 2026-11-19, Auswahl): Task 0 von Runde 1 (Empfohlen) / Kleine Pakete planen / entwurf-ui in main übernehmen / Pause.

Fragetexte Q224–Q225 (Claude, 2026-11-19, Auswahl): Q224 Ja, hochladen + Ja, privat hochladen (Empfohlen) / Nur öffentlich hochladen / Noch nicht. Q225 Ja, jetzt (Empfohlen) / Später.

Fragetexte Q226 (Claude, 2026-11-19, Auswahl): „Hallo Test“ steht drin / Feld ist leer / Etwas anderes.

Fragetexte Q227 (Claude, 2026-11-19, Auswahl): Ja, hochladen (Empfohlen) / Noch nicht.
Fragetexte Q228 (Claude, 2026-11-19, Auswahl): Ja, hochladen (Empfohlen) / Erst Migration 023, dann hochladen / Noch nicht.
Fragetexte Q229 (Claude, 2026-11-19, Auswahl): Ja, hochladen (Empfohlen) / Noch nicht.
Fragetexte Q230 (Claude, 2026-11-19, Auswahl): Ja, Review der Runde-1-Änderungen (Empfohlen) / Ganzes Projekt prüfen (ponytail-audit) / Später.
Fragetexte Q231 (Claude, 2026-11-19, Auswahl): Ja, hochladen (Empfohlen) / Noch nicht.
Fragetexte Q232 (Claude, 2026-11-19, Auswahl): Claude baut Nr. 0a jetzt (Empfohlen) / Codex macht 0a morgen, Claude pausiert / Claude baut gleich 0a und Nr. 1.
Fragetexte Q233 (Claude, 2026-11-19, Auswahl): Ja, hochladen (Empfohlen) / Noch nicht.
Fragetexte Q234 (Claude, 2026-11-19, Auswahl): Zwei Bewerbungs-Richtungen / Für eine andere Person / Test und echt trennen / (frei).
Fragetexte Q235 (Claude, 2026-11-19, Auswahl): Zwei Bewerbungs-Richtungen / Test und echt trennen / Lieber zweites Konto statt Profile / (frei). Zwischenfrage des Nutzers, im Chat beantwortet: „Erinnere mich nochmal: Was für funktionalitäten sind für jeden außer dem Admin verfügbar?“
Fragetexte Q236 (Claude, 2026-11-19, Auswahl): Zwei Admin-Konten (Empfohlen) / Profile in einem Konto.
Fragetexte Q237 (Claude, 2026-11-19, Auswahl): Ein Chat, jede Nachricht mit Kontokürzel (Empfohlen) / Zwei getrennte Chats.
Fragetexte Q238 (Claude, 2026-11-19, Auswahl): Ja, hochladen (Empfohlen) / Noch nicht.
Fragetexte Q239 (Claude, 2026-11-19, Auswahl): Nein, kein Mac – Safari bleibt im Backlog (Empfohlen) / Ja, ich nutze einen Mac – Safari planen / Erst für Freunde mit Mac.
Fragetexte Q240 (Claude, 2026-11-19, Auswahl): Ja, hochladen (Empfohlen) / Noch nicht.
Fragetexte Q241 (Claude, 2026-11-19, Auswahl): Sonnet Standard (Empfohlen) / Nur CLAUDE.md-Regel / Nichts ändern.
Fragetexte Q242 (Claude, 2026-11-19, Auswahl): Global aus, hier an (Empfohlen) / Überall an lassen.
Fragetexte Q243 (Claude, 2026-11-19, Auswahl): Übergabe ohne Helfer (Empfohlen) / Übergabe + Sonnet / Nichts ändern.
Fragetexte Q244 (Claude, 2026-11-19, Auswahl): Ja, so einfügen (Empfohlen) / Nicht eintragen.
Fragetexte Q245 (Claude, 2026-11-20, Auswahl): Ja, hochladen (Empfohlen) / Noch nicht.
Fragetexte Q246 (Claude, 2026-11-20, Auswahl): Ich schicke dir Links (Empfohlen) / Claude sucht weiter / Später im Alltag.
Fragetexte Q247 (Claude, 2026-11-20, Auswahl): Titel-Rückfall einbauen (Empfohlen) / So lassen, Konzerne später / Weiter mit Nr. 3.
Fragetexte Q248 (Claude, 2026-11-20, Auswahl): Ja, beides bauen (Empfohlen) / Nur Bosch / Nichts bauen.
Fragetexte Q249 (Claude, 2026-11-20, Auswahl): In 2–5 Minuten (Empfohlen) / In der nächsten Nacht / Stündlich.
Fragetexte Q250 (Claude, 2026-11-20, Auswahl): Sofort, nach 2–5 Minuten (Empfohlen) / Jede Stunde / Jede Nacht.
Fragetexte Q251 (Claude, 2026-11-20, Auswahl): Ja, so bauen (Empfohlen) / Änderungen.
Fragetexte Q252 (Claude, 2026-11-20, Auswahl): Ja, hochladen (Empfohlen) / Noch nicht.
Fragetexte Q253 (Claude, 2026-11-20, Auswahl): Ja, zusammenführen (Empfohlen) / Erst später.
Fragetexte Q254 (Claude, 2026-11-20, Auswahl): Ja, hochladen (Empfohlen) / Noch nicht.
Fragetexte Q255 (Claude, 2026-11-20, Auswahl): Ja, hochladen (Empfohlen) / Noch nicht.
Fragetexte Q256 (Claude, 2026-11-20, Auswahl): Ja, zusammenführen (Empfohlen) / Noch nicht.
Fragetexte Q257 (Claude, 2026-11-20, Auswahl): Claude behebt sofort (Empfohlen) / Zurück an Codex.
Fragetexte Q258 (Claude, 2026-11-20, Auswahl): So lassen (Empfohlen) / Nur im Monatslauf.
Fragetexte Q259 (Claude, 2026-11-20, Auswahl): Hochladen und in main (Empfohlen) / Nur auf entwurf-ui hochladen / Noch nicht.
Fragetexte Q260 (Claude, 2026-11-20, Auswahl): Hochladen und in main (Empfohlen) / Nur auf entwurf-ui / Noch nicht.
Fragetexte Q261 (Claude, 2026-11-20, Auswahl): Claude behebt sofort (Empfohlen) / Codex behebt / Später.
Fragetexte Q262 (Claude, 2026-11-20, Auswahl): Lokale Wegwerf-Datenbank (Empfohlen) / Direkt live mit Wegwerf-Konten / Später.
Fragetexte Q263 (Claude, 2026-11-21, Auswahl): Ja, hochladen (Empfohlen) / Noch nicht.
Fragetexte Q268 (Claude, 2026-11-24, Auswahl): A Ranglisten + B Transitous (Empfohlen) / B Transitous allein / C CV-Abgleich bauen / D Telegram einrichten.
Fragetexte Q267 (Claude, 2026-11-24, Auswahl): Jetzt übernehmen (Empfohlen) / Erst Ranglisten-Lauf / Noch nicht.
Fragetexte Q266 (Claude, 2026-11-24, Auswahl): Wegwerf-Konto vorübergehend Admin (Empfohlen) / Du klickst die Admin-Seiten selbst / Admin-Seiten auslassen.
Fragetexte Q264 (Claude, 2026-11-21, Auswahl): So akzeptieren, Claude misst vor dem Merge (Empfohlen) / Automatisch messen lassen (Modellcode mit Netz) / Später entscheiden.
Fragetexte Q274/Q275 (Claude, 2026-11-24, Auswahl): Q274 Je Konto passend (Empfohlen) / Ein Text für alle. Q275 Fassung speichern (Empfohlen) / Nur Datum.
Fragetexte Q276 (Claude, 2026-11-24, Auswahl): Hochladen und in main (Empfohlen) / Nur hochladen / Noch nicht.
Fragetexte Q277 (Claude, 2026-11-24, Auswahl): „Einwilligung erteilt am …“ / Einwilligen-Kasten / Kein CV zu sehen / Noch nicht hochgeladen.
Fragetexte Q278 (Claude, 2026-11-24, Mehrfachauswahl): Ampel-Zeile je Stelle (Empfohlen) / Rote Punkte direkt nennen / Nach Passung sortieren / Aufklappen in der Liste.
Fragetexte Q279 (Claude, 2026-11-24, Auswahl, zweimal gestellt): Jetzt nachholen (Empfohlen) / Bis morgen warten.
Fragetexte Q280 (Claude, 2026-11-24, Auswahl): Alles drei angehen (Empfohlen) / Nur Zeitplan und Probelauf / Erst Listenansicht klären.
Fragetexte Q281 (Claude, 2026-11-24, Auswahl): 08:00, Text anpassen (Empfohlen) / Nachts bleiben.
Fragetexte Q282 (Claude, 2026-11-24, Auswahl): Hochladen und in main (Empfohlen) / Nur hochladen / Noch nicht.
Fragetexte Q283 (Claude, 2026-11-24, Auswahl): Ja, hochladen (Empfohlen) / Hochladen und in main / Später.
Fragetexte Q284 (Claude, 2026-11-24, Auswahl): Nicht übernehmen, Suche verbessern (Empfohlen) / Trotzdem übernehmen / Offen lassen.
Fragetexte Q285 (Claude, 2026-11-24, Auswahl): Freigeben (Empfohlen) / Änderungen.
Fragetexte Q286 (Claude, 2026-11-24, Auswahl): Claude jetzt (Empfohlen) / Codex-Warteschlange.
Fragetexte Q287 (Claude, 2026-11-24, Auswahl): Freigeben (Empfohlen) / Änderungen.
Fragetexte Q288 (Claude, 2026-11-24, Auswahl): Als Ausnahme werten (Empfohlen) / Mir melden.
Fragetexte Q289 (Claude, 2026-11-24, Mehrfachauswahl): Prüfung + Doku (Empfohlen) / Design-Runde To-do 49 / Websites für 211 Firmen.
Fragetexte Q290 (Claude, 2026-11-24, Auswahl): Ja, als nächstes Paket (Empfohlen) / Ja, aber nach der Abnahme / Nein.
Fragetexte Q291 (Claude, 2026-11-24, Auswahl): Freigeben (Empfohlen) / Änderungen.
Fragetexte Q292 (Claude, 2026-11-25, Auswahl): Prüfen, hochladen, auf GitHub (Empfohlen) / Ohne Prüfung auf GitHub / Erst einmal pausieren.
Fragetexte Q293 (Claude, 2026-11-25, Auswahl): Ja, in CLAUDE.md (Empfohlen) / Nur in Claudes Gedächtnis.
Fragetexte Q294 (Claude, 2026-11-25, Mehrfachauswahl): Jetzt große Prüfung (Empfohlen) / GitHub-Warnungen an (Empfohlen) / Monatliche Claude-Prüfung / Supabase-Check in Checkliste.
Fragetexte Q295 (Claude, 2026-11-25, Auswahl): Claudes Websuche (Empfohlen) / ChatGPT Agent Mode / Ich selbst.
Fragetexte Q296 (Claude, 2026-11-25, Auswahl): Registrierung schließen (Empfohlen) / Offen lassen.
Fragetexte Q297 (Claude, 2026-11-25, Auswahl): Ersetzen, Verlauf bleibt (Empfohlen) / Ersetzen + Verlauf bereinigen / So lassen.
Fragetexte Q298 (Claude, 2026-11-25, Auswahl): Ja, zweite Prüfung Pflicht (Empfohlen) / Nein.
Fragetexte Q299 (Claude, 2026-11-25, Auswahl): Jede Nacht automatisch (Empfohlen) / Automatisch, jeden Morgen übernehmen / Wie bisher von Hand.
Fragetexte Q300 (Claude, 2026-11-25, Auswahl): Ja, automatisch neu suchen (Empfohlen) / Nein, nur melden.
Fragetexte Q301 (Claude, 2026-11-25, Auswahl): Hochladen und in main (Empfohlen) / Noch nicht.
Fragetexte Q302 (Claude, 2026-11-25, Mehrfachauswahl): Internationale Firmen in DE / Remote-Stellen weltweit / Mehr Mittelstand in DE / Prestige/Bekanntheit.
Fragetexte Q303 (Claude, 2026-11-25, Auswahl): Offizielle EU-Sanktionsliste (Empfohlen) / Meine eigene Liste.
Fragetexte Q304 (Claude, 2026-11-25, Auswahl): Top 10 je Land, 30 größte Volkswirtschaften (Empfohlen) / Top 20 je Land, 30 Volkswirtschaften / Top 10 je Land, alle Länder.
Fragetexte Q305 (Claude, 2026-11-25, Mehrfachauswahl): China / Türkei / Russland / Iran.
Fragetexte Q306 (Claude, 2026-11-25, Auswahl): Schließen, Fix hochladen (Empfohlen) / Übernehmen, falsche nachbessern / Noch warten.
Fragetexte Q307 (Claude, 2026-11-25, Auswahl): Freigeben (Empfohlen) / Ohne Update-Vorschläge / Später.
Fragetexte Q308 (Claude, 2026-11-25, Auswahl): PDF, Word, JPG/PNG (Empfohlen) / Nur PDF und Word / Keine Begrenzung.
Fragetexte Q309 (Nutzer, 2026-11-25, Wunsch während der Umsetzung von P11; keine Optionen).
Fragetexte Q310 (Claude, 2026-11-25, Auswahl): Hochladen, dann main (Empfohlen) / Nur hochladen / Noch nicht.
Fragetexte Q311 (Claude, 2026-11-25, Auswahl): Claude-App reicht (Empfohlen) / Ja, als Paket planen / Später entscheiden.
Fragetexte Q312 (Claude, 2026-11-25, Auswahl): Design-Runde To-do 49 (Empfohlen) / Sicherheit: Restpunkte / Telegram-Anweisungen planen.
Fragetexte Q313 (Claude, 2026-11-25, Auswahl): Alle grob, wichtige genau (Empfohlen) / Nur genau geprüfte.
Fragetexte Q314 (Claude, 2026-11-25, Auswahl mit Skizzen): Zahlen + was fehlt (Empfohlen) / Farbbalken + was fehlt / Nur was fehlt.
Fragetexte Q315 (Claude, 2026-11-25, Auswahl mit Skizzen): Neu sortieren (Empfohlen) / Beim Merken wählen / Nur „neu“-Kennzeichen.
Fragetexte Q316 (Claude, 2026-11-25, Auswahl): Markieren, Bewerben sperren (Empfohlen) / Markieren + nach 14 Tagen weg / Nur markieren.
Fragetexte Q317 (Claude, 2026-11-25, Auswahl mit Skizzen): Wie heute, Farben erst aufgeklappt (Empfohlen) / Rote Punkte schon zugeklappt.
Fragetexte Q318 (Claude, 2026-11-25, Auswahl): Ja, so aufschreiben (Empfohlen) / Ohne blasse Vorab-Farben.
Fragetexte Q319 (Claude, 2026-11-25, vier Auswahlfragen): (a) Wenig Rot zuerst (Empfohlen) / Viel Grün zuerst; (b) Gemischt nach Passung (Empfohlen) / Genau geprüfte zuerst; (c) Nach Passung, Wahl merken (Empfohlen) / Neueste zuerst wie heute; (d) Am Ende (Empfohlen) / In der Mitte / Ausblenden.
Fragetexte Q320 (Claude, 2026-11-25, vier Auswahlfragen): (a) Nach Firmengröße (Empfohlen) / Nach bester Stelle / Alphabetisch; (b) Nach Bedeutung, fest (Empfohlen) / Nach Zahl passender Stellen; (c) 10, dann „weitere“ (Empfohlen) / Alle mit passenden Stellen / Nur die Top 10; (d) In jeder Liste (Empfohlen) / Nur in der ersten.
Fragetexte Q321 (Claude, 2026-11-25, zwei Auswahlfragen mit Skizzen): (a) Über „Sortieren nach“ (Empfohlen) / Alle Kategorien untereinander; (b) Logo, Name, Platz, Zahl Stellen (Empfohlen) / Logo, Name, Platz.
Fragetexte Q322 (Claude, 2026-11-25, Auswahl): Ja, passt (Empfohlen) / Noch etwas ändern.
Fragetexte Q323 (Claude, 2026-11-25, drei Auswahlfragen): (a) Weiche Sperre (Empfohlen) / Harte Sperre; (b) Muss-Rot stark, Soll-Rot mild (Empfohlen) / Jedes Rot stark; (c) Am Ende (Empfohlen) / Ganz oben.
Fragetexte Q324 (Claude, 2026-11-25, Auswahl): Freigeben (Empfohlen) / Erst selbst lesen.
Fragetexte Q325 (Claude, 2026-11-25, Auswahl): Freigeben, Helfer bauen (Empfohlen) / Freigeben, Claude direkt / Freigeben, Codex-Warteschlange / Erst selbst lesen.
Fragetexte Q326 (Claude, 2026-11-25, Auswahl): Klicktest, dann Upload-Frage (Empfohlen) / Hochladen ohne Klicktest / Pause bis später.
Fragetexte Q327 (Claude, 2026-11-25, Auswahl): Ja, einmal ausführen (Empfohlen) / Offline selbst testen / Pause.
Fragetexte Q328 (Claude, 2026-11-25, Auswahl): Hochladen und in main (Empfohlen) / Nur hochladen / Noch nicht.
Fragetexte Q329 (Claude, 2026-11-26, Auswahl): Ja, Paket 4 jetzt (Empfohlen) / Erst selbst ansehen / Später.
Fragetexte Q330 (Claude, 2026-11-26, Auswahl): Breiter mit Grenze (Empfohlen) / Volle Breite überall / Erst Bildschirmfoto.
Fragetexte Q331 (Claude, 2026-11-26, vier Auswahlfragen): (a) Ja, Passung heißt Empfohlen (Empfohlen) / Neue Regel: Grün minus Rot; (b) Pfeil-Knopf daneben (Empfohlen) / Als eigene Einträge; (c) Liste oder Kategorie wählbar (Empfohlen) / Nur einzelne Listen; (d) Firma A–Z und Titel A–Z (Empfohlen) / Nur Firma A–Z.
Fragetexte Q332 (Claude, 2026-11-26, Auswahl mit Skizzen): Ja, genau so (Empfohlen) / Ja, aber Kategorien behalten / Nein, im Hauptmenü oben.
Fragetexte Q333–Q336 (Claude, 2026-11-26, je vier Einzelfragen): jeweils In den Backlog (Empfohlen) / Nicht nötig / Später entscheiden; bei Q333 (b) Vorziehen (Empfohlen) / Bleibt in Phase 5 / Später entscheiden. Vorher eine gebündelte Mehrfachauswahl (Lärm reduzieren / Fristen & Tagesauswahl / Aus Absagen lernen / Motivation & Aufwand), vom Nutzer abgelehnt.
Fragetexte Q337 (Claude, 2026-11-26, Auswahl): Ja, einmal ausführen (Empfohlen) / Nur ohne Admin / Kein Klicktest.
Fragetexte Q338 (Claude, 2026-11-26, Auswahl): Ja, ich spiele sie jetzt ein (Empfohlen) / Später.
Fragetexte Q339 (Claude, 2026-11-26, Auswahl): Ja, noch einmal (Empfohlen) / Nein.
Fragetexte Q340 (Claude, 2026-11-26, Auswahl): Hochladen und in main (Empfohlen) / Nur hochladen / Noch nicht.
Fragetexte Q341 (Claude, 2026-11-26, Auswahl): Ja, Paket 5 jetzt (Empfohlen) / Erst selbst ansehen / Später.
Fragetexte Q342 (Claude, 2026-11-26, Auswahl): Ja, einmal ausführen (Empfohlen) / Kein Klicktest.
Fragetexte Q343 (Claude, 2026-11-26, Auswahl): Hochladen und in main (Empfohlen) / Nur hochladen / Noch nicht.
Fragetexte Q345 (Claude, 2026-11-26, Auswahl): Morgen nach der 2. Nacht (Empfohlen) / Jetzt schon die 109 prüfen / Später.
Fragetexte Q346 (Claude, 2026-11-26, Auswahl): A: Restliste vorziehen (Empfohlen) / B: Aufräumpaket To-do 49 / C: Absolventen-Punkt klären.
Fragetexte Q347 (Claude, 2026-11-26, Auswahl): Ja, weitermachen (Empfohlen) / Nein, anderes Paket / Erst mal Pause.
Fragetexte Q348 (Claude, 2026-11-26, Auswahl): Aufräumpaket To-do 49 (Empfohlen) / Einstiegs-Filter klären / Einstellungen prüfen (Vercel) / Telegram einrichten.
Fragetexte Q349 (Claude, 2026-11-26, Auswahl): Freigeben (Empfohlen) / Erst ändern.
Fragetexte Q350 (Claude, 2026-11-26, Auswahl): Selbst, Prüfung am Ende (Empfohlen) / Helfer je Schritt.
Fragetexte Q351 (Claude, 2026-11-26, Auswahl): Aus Verlauf entfernen (Empfohlen) / Nur neuer Korrektur-Commit / So lassen.
Fragetexte Q352 (Claude, 2026-11-26, Auswahl): Ja, einmal ausführen (Empfohlen) / Nein, später selbst.
Fragetexte Q353 (Claude, 2026-11-26, Auswahl): Ja, noch einmal (Empfohlen) / Nein, offen lassen.
Fragetexte Q354 (Claude, 2026-11-26, Auswahl): Hochladen und in main (Empfohlen) / Nur hochladen / Noch nicht.
Fragetexte Q355 (Claude, 2026-11-26, Auswahl): Ja, Codex ist beendet / Nein, Codex läuft noch / Weiß ich nicht.
Fragetexte Q356 (Claude, 2026-11-26, Auswahl): Nur wenn noch keine da (Empfohlen) / Nie, die Nacht reicht / Immer beim Merken.
Fragetexte Q357 (Claude, 2026-11-26, Auswahl): Wie die Schätzung (Empfohlen) / Grau mit „vorläufig“.
Fragetexte Q358 (Claude, 2026-11-26, Auswahl): Volle Farben (Empfohlen) / Blass wie Schätzung.
Fragetexte Q359 (Claude, 2026-11-26, Auswahl): Nur für dich (Empfohlen) / Auch für Freunde.
Fragetexte Q360 (Claude, 2026-11-26, Auswahl): Freigeben (Empfohlen) / Erst ändern.
Fragetexte Q361 (Claude, 2026-11-26, Auswahl): Behalten, freiwillig (Empfohlen) / Nur nutzen, wenn schon da / Chrome-KI ganz weglassen; Nutzer wählte eigene Antwort.
Fragetexte Q362 (Claude, 2026-11-27, Auswahl): Ja, jetzt prüfen (Empfohlen) / Nach der 3. Nacht / Erst 6b abschließen.
Fragetexte Q363 (Claude, 2026-11-27, Auswahl): Zeitbudget mit Rotation (Empfohlen) / Parallele Läufe / So übernehmen, messen; Nutzer wählte eigene Antwort.
Fragetexte Q364 (Claude, 2026-11-27, Auswahl): Vorerst abschalten (Empfohlen) / Drin lassen.
Fragetexte Q365 (Claude, 2026-11-27, Auswahl): Je einen abschalten (Empfohlen) / Beide behalten.
Fragetexte Q366 (Claude, 2026-11-27, Auswahl): Budget jetzt, parallel bei Bedarf (Empfohlen) / Gleich parallele Läufe / Beides sofort.
Fragetexte Q367 (Claude, 2026-11-27, Auswahl): CV-Profil anreichern (Empfohlen) / Claude prüft Top-Empfehlungen / Grenze lockern / So lassen, ich merke.
Fragetexte Q368 (Claude, 2026-11-27, Auswahl): Codex (Empfohlen) / Claude jetzt / Claude morgen.
Fragetexte Q369 (Claude, 2026-11-27, Auswahl): Nein, Codex übernimmt (Empfohlen) / Ja, weitere Fälle sammeln.
Fragetexte Q370 (Claude, 2026-11-27, Auswahl): Codex korrigiert (Empfohlen) / Claude korrigiert jetzt.
Fragetexte Q371 (Claude, 2026-11-27, Auswahl): Ja, streichen (Empfohlen) / Nein, so lassen.
Fragetexte Q372 (Claude, 2026-11-27, Auswahl): Ja, direkt vor dem Hochladen (Empfohlen) / Ja, jetzt sofort / Nein, so hochladen.
Fragetexte Q373 (Claude, 2026-11-28, Auswahl): Ja, jetzt einmalig eintragen (Empfohlen) / Nein, erst mit dem Monatsablauf.
Fragetexte Q374 (Claude, 2026-11-28, Auswahl): Wenn mein Claude-Limit wieder voll ist (Empfohlen) / Jetzt sofort / Gar nicht, ich pflege von Hand.
Fragetexte Q375 (Claude, 2026-11-28, Auswahl): Einmalig je Link hinterlegen (Empfohlen) / Auswahlfeld, schon vorausgewählt.
Fragetexte Q376 (Claude, 2026-11-28, Auswahl): Reihenfolge auf der Seite (Empfohlen) / Ohne Rang speichern.
Fragetexte Q377 (Claude, 2026-11-28, Auswahl): Ja, für Hand-Listen streichen (Empfohlen) / Nein, Hinweis behalten.
Fragetexte Q378 (Claude, 2026-11-28, Auswahl): Codex baut, Claude prüft (Empfohlen) / Claude baut jetzt.
Fragetexte Q379–Q390 (Claude, 2026-11-28, Auswahl): Optionen mit Listennamen nur im privaten Repo (`docs-privat/rankings-privat.md`, Abschnitt „Fragerunde 2026-11-28“); Antworten oben im Wortlaut.
Fragetexte Q391–Q400 (Claude, 2026-11-28, Auswahl): Q391/Q400 Ja, so an Codex geben (Empfohlen) / Nein, etwas stimmt nicht · Q392 Top 3·10·20·50·100·200 (Empfohlen) / Top 10·50·200 / Top 3·10·25·100 · Q393 Nach Platz (Empfohlen) / Nach Anteil · Q394 Feste Grenze „oben“ (Empfohlen) / Stufe für Stufe · Q395 Stufe + Anzahl Listen (Empfohlen) / Nur die Stufe · Q396 Top 20 (Empfohlen) / Top 10 / Top 50 · Q397 Automatisch erkennen, dann ohne Stufe (Empfohlen) / Immer Reihenfolge = Platz · Q398 Listen, in denen sie oben ist (Empfohlen) / Alle Listen, in denen sie steht · Q399 Auch dort nur Stufen (Empfohlen) / Dort genauer Platz.
Fragetexte Q401 (Claude, 2026-11-28, Mehrfachauswahl): Bewerben + Erinnerungen / Filter Phase 5 / Pendelzeit / Gmail + Kalender.

Fragetext Q103 (Claude, 2026-11-19, Auswahl): Ja, sofort + nachts genauer (Empfohlen) / Nein, nur nachts.

Fragetexte Q56/Q57 (Claude, Auswahl, jeweils frei beantwortet): Q56 Vorschlag + Häkchen des Admins (Empfohlen) / vollautomatisch / automatisch mit Wochen-Stichprobe. Q57 Mehrfachauswahl EU R&D Scoreboard / Börsenindizes / Top 20 je Branche (Wikidata) / EIC-Startups + Behörden/Forschung.

Zusatzanforderung (Nutzer, 2026-11-17, ohne Q-Nummer): „Ich brauche auch startups und Mittelstand bzw. zumindest die top 20 firmen pro Branche“.

Fragetexte Q48–Q50: Q48 neue + Filterprofil zuerst (Empfohlen) / beim Öffnen / nur neue. Q49 erst bei Bedarf (Empfohlen) / ja, jetzt / TK streichen. Q50 ja, wie geplant (Empfohlen) / erst weitere Groq-Modelle / nein.

Fragetexte Q44–Q47 (Claude, 2026-11-17, Auswahlfragen): Q44 Ort in DE oder Remote-DE/Europa (Empfohlen) / nur fester Ort in DE / auch Remote weltweit. Q45 nur anspruchsvolle (Empfohlen) / alle Stellen der Firma. Q46 Häkchen, sofort wirksam (Empfohlen) / Liste in Datei. Q47 Prestige ergänzt (Empfohlen) / nur deine Whitelist / nach Q41 entscheiden. Q13, Q41–Q43 analog als Auswahlfragen gestellt (Optionen in der Tabelle).

Fragetext Q38 (Claude, 2026-11-17): A Freunde nutzen den Browser-Abgleich / B Admin stößt einzelne Abgleiche selbst in seiner Claude-Code-Sitzung an (Grauzone) / C Freigabe-Liste, aber nur Admin auf „Claude“. Empfehlung: A + B.

Fragetexte Q35/Q36 (Claude, 2026-11-17, Auswahlfragen): Q35 eigene neue Liste (Empfohlen) / „Wichtige Punkte“ mitbenutzen. Q36 nur im Titel (Empfohlen) / Titel oder Anzeigentext / wie gespeicherte Suche.

Fragetext Q32 (Claude, 2026-11-17): Optionen A Claude-Abo mit Neubewertung nach Kontingent-Analyse (Empfohlen) / B Mistral-API bezahlt mit Probe / D lokales Modell. Q33 war ein Vorschlag des Nutzers, keine Frage.

**Q28–Q31 – Fragetexte (Claude, 2026-11-17, Auswahlfragen):** Q28 Widerspruch Rot: eigenes Rot „fehlt“ (Empfohlen) / doch gelb / alles Fehlende rot. Q29 Nachtzeit: nach dem Scraper ca. 05:00 (Empfohlen) / früher ca. 02:00 / nur auf Knopfdruck. Q30 Grenze: 20 (Empfohlen) / 50 / ohne Grenze. Q31 Aufbewahrung: solange Stelle/CV existiert (Empfohlen) / nur aktuelle behalten / zeitlich begrenzt.

**Q24–Q27 – Fragetexte (Claude, 2026-11-17, Auswahlfragen):** Q24 Scan-PDF: Hinweis zeigen (Empfohlen) / Claude liest das Bild / Text selbst einfügen. Q25 „5 Jahre Python, CV zeigt 3“ bzw. „Rust verlangt, CV zeigt Go“: Gelb mit Begründung (Empfohlen) / Teilbeleg gelb, Ähnliches rot / beides grün mit Hinweis. Q26 Anforderung ohne Pflicht-/Wunsch-Kennzeichnung: als Muss (Empfohlen) / als Soll / eigene Stufe „unklar“. Q27 Gleichstand: Umschalter + Standard-CV (Empfohlen) / nebeneinander / immer fragen.

**Q23 – Fragetext (Claude, 2026-11-17):** „32h sollte nicht vorkommen, alles ab 35 Stunden sollte vorkommen: Was meinst du genau?“ Optionen: Stelle ausblenden (Empfohlen); nur im Rahmen-Feld (Stunden < 35 nicht zeigen, ab 35 als Rahmen-Punkt); beides.

**Q22 – Fragetext (Claude, 2026-11-17):** Anlass: Groq setzt „idealerweise …“ trotz Verbot immer wieder unter „Muss“; Claude schlug einen Wortfilter vor, der solche Punkte streicht. Optionen: A) im Muss-Feld mit Kennzeichnung „(wünschenswert)“, Pflicht zuerst, max. 3; B) eigene Zeile „Wäre gut“ (bis 2 Punkte, Layout C müsste angepasst werden); C) wie bisher im Design: Wünschenswertes gar nicht zeigen, dann mit Filter. Empfehlung: A.

Ebenfalls am 2026-11-17, ohne Q-Nummer: CV-Farben in CLAUDE.md 6 festgehalten (Grün = belegt, Gelb = teilweise/unklar, Rot = nicht belegt). Diese Kurzfassung weicht von Q3 ab („Rot = nachweislich nicht erfüllt“); vor dem Bau klären (CV-Plan).


### Fragetexte Q14–Q21 (Claude, 2026-11-17)
- **Q14 – Lesezeichen oder Chrome-Erweiterung?** Optionen: a) Erweiterung behalten (fertig, getestet; Chrome/Edge, nicht Safari/Handy); b) zurück zum Lesezeichen (ohne Installation, aber meist nur Adresse, viele Jobseiten blockieren es); c) beides. Empfehlung: a).
- **Q15 – Mistral für den CV-Abgleich?** Hintergrund: CV = persönliche Daten, Regel „nur über Claude-Abo“, Mistral-Gratis-Tarif darf Eingaben zum Training nutzen. Optionen: a) kein Mistral für den CV; b) nur geschwärzter CV; c) nur bezahlter Tarif ohne Training. Empfehlung: a).
- **Q16 – LinkedIn-Seiten mit der Erweiterung lesen?** Hintergrund: LinkedIn verbietet auch Browser-Erweiterungen, die Inhalte kopieren; Risiko Kontosperre. Optionen: a) überall lesen; b) auf Portalen (LinkedIn, StepStone, Indeed, XING …) nur Adresse und Titel; c) dort gar nicht auslösen. Empfehlung: b).
- **Q17 – Neue Fragen-Regel in CLAUDE.md** (von Codex ohne Rückfrage eingetragen): Empfehlung: behalten, auf drei Sätze kürzen.
- **Q18 – Doku verschlanken** (STATUS kurz, Codex-Pläne zusammenfassen, Wiederholungen streichen, „für später“ einordnen, Fragen-Regel kürzen)? Empfehlung: ja.
- **Q19 – Privat oder später öffentlich/kommerziell?** Frage nach dem Ziel in eigenen Worten (bestimmt die Rechtslage der Rankings).
- **Q20 – Q13 und offene CV-Fragen jetzt oder zu Beginn der Phase?** Empfehlung: zu Beginn der jeweiligen Phase.
- **Q21 – Reihenfolge bis zum Hochladen:** Korrekturen → Tests → Zweig hochladen (Linux-Prüfung) → Nutzer spielt 010 ein → Klicktest → „Ja, hochladen“ nach main. Empfehlung: ja.

## Ältere dokumentierte Gespräche

| Thema | Vorhandene Quelle und Aussagegrenze |
|---|---|
| Tracker-Paket, Gespräch vom 2026-11-09 | [Tracker-Design](superpowers/specs/2026-11-09-tracker-paket-design.md) verweist auf Q29–Q47 und hält die daraus entstandenen Festlegungen fest. Es ersetzt kein vollständiges Original-Fragenprotokoll. |
| Öffentlicher Zugang, Gespräch vom 2026-11-11 | [Zugangs-Design](superpowers/specs/2026-11-11-oeffentlicher-zugang-design.md) dokumentiert Entscheidungen zu Q62–Q66. Originalfragen und Antwortoptionen daraus nicht nachträglich erfinden. |

Diese Quellen sind keine Behauptung, dass sämtliche historischen Chatfragen bereits im Originalwortlaut vorliegen. Nachweisbare weitere Fragen/Antworten aus verfügbaren Quellen ergänzen und fehlende Originale als solche kennzeichnen. Bereits dokumentierte Antworten vor einer erneuten Frage prüfen.

## Nachtrag verfügbarer Nutzerfragen

Diese Fragen stammen aus dem verfügbaren bisherigen Gespräch; genaue Sendezeiten wurden nicht übermittelt. `N1`–`N4` sind eigene Rückblick-Kennungen und ändern die aktuelle Q-Nummerierung nicht. Wo die frühere Agentenantwort nicht im verfügbaren Gesprächsausschnitt vorliegt, ersetzt ein heutiges Fachdokument ausdrücklich nicht deren ursprünglichen Wortlaut. Daraus keine erneute Befragung zu inzwischen feststehenden Anforderungen ableiten.

| Kennung | Nutzerfrage im Wortlaut | Vorhandene Antwortquelle / Grenze |
|---|---|---|
| N1 | „Was für Arbeitspakete hast du?“ | Früherer Antwortwortlaut hier nicht verfügbar. Der fortgeschriebene [Codex-Sammelbericht](plans/2026-11-16-codex-pakete.md) dokumentiert Pakete und heutigen Abschlussstand. |
| N2 | „Gibt es noch offene To Dos für dich? Prüfe alles, womit du Claude unterstützen kannst“ | Früherer Antwortwortlaut hier nicht verfügbar. Prüf-/Folgearbeiten und Ergebnisse stehen im [Codex-Sammelbericht](plans/2026-11-16-codex-pakete.md) und [Agentenprotokoll](agenten-protokoll.md). |
| N3 | „Was brauchst du von mir für CV Abgleich? Nutze alle verfügbaren Skills, um die passenden Fragen und daraus entstehenden Anforderungen zu entwickeln. Ich möchte, dass der CV Abgleich erstmal über mein Claude Pro Abbo läuft, ohne API Kosten. Es soll aber zusätzlich eine Option eingebaut werden, das ganze über Mistral zu machen, ohne API Kosten zu zahlen“ | Vollständiger ursprünglicher Antworttext hier nicht verfügbar. Tatsächlich gestellte Folgefragen, Antworten, Anforderungen und Anbietergrenzen sind in den oben verlinkten [CV-Protokollen](plans/2026-11-16-cv-abgleich.md) nachvollziehbar. Die Anforderungsklärung ist noch nicht abgeschlossen. |
| N4 | „Was kannst du sonst noch erledigen?“ | Antwortwortlaut direkt unten. Anschließende Beauftragung und tatsächlicher Abschlussstand in [STATUS](STATUS.md); historische Vorschläge nicht als heutige offene Pakete zählen. |

### N4 – damalige Agentenantwort im Wortlaut

> Vier sinnvolle Aufgaben sind noch möglich:
>
> 1. **Browserprüfungen erweitern:** Bewerbungs-Tracker, Dokumente, Export und Kontolöschung durchgehend mit künstlichen Daten prüfen. Dafür fehlt bisher eine ebenso vollständige, wiederholbare Prüfung wie für die Stellenliste.
>
> 2. **Vollständiges CV-Testbeispiel erstellen:** Eine erfundene Stellenanzeige mit mehreren erfundenen CVs – einschließlich grüner, gelber und roter Markierungen, Belegen und benanntem Vergleichs-CV.
>
> 3. **CV-Bauplan fertigstellen:** Die verbleibenden Entscheidungen zu Auslösung, Korrekturen, Speicherung und Auswahl des besten CVs klären und daraus konkrete Umsetzungsschritte für Claude Code entwickeln. Alle Fragen werden dokumentiert.
>
> 4. **Firmenportal-Erkennung konkretisieren:** Den vorhandenen vorläufigen Entwurf gemeinsam klären, damit neue Arbeitgeber später einfacher angebunden werden können.
>
> **Meine Empfehlung: zuerst 1 und 2.** Das liefert überprüfbare Ergebnisse und entlastet Claude unmittelbar.
>
> Die echten Datenbankprüfungen sind bereits vorbereitet; zur Ausführung fehlen noch die isolierte Testumgebung und die entsprechende Freigabe. Mistral bleibt für später vorgemerkt.

Die weitere im Chat enthaltene Nutzerfrage zur Ein-Klick-Übernahme („Das könntest du doch auch schon bauen, oder?“) ist einschließlich des vollständigen Nutzerauftrags bereits im [Importprotokoll](plans/2026-11-16-ein-klick-import.md) dokumentiert. Ihre Klärung und Antwort ergeben sich aus Q6/Q7 und dem dort festgehaltenen lokalen Abschluss; der damalige Chat-Antwortwortlaut wird dadurch nicht behauptet.

## Fortschreibung bei jeder Frage

1. **Beim Stellen:** Datum, Kennung/Gesprächskontext, Fragesteller, vollständigen Fragewortlaut sowie Empfehlungen und tatsächlich angebotene Antwortoptionen im passenden Projektprotokoll festhalten. Nutzerfragen bei Eingang ebenso aufnehmen; neue Themenprotokolle hier verlinken.
2. **Bei der Antwort:** Antwortenden und Antwortwortlaut ergänzen. Auch freie Antworten erfassen, nicht auf die nächstliegende Auswahloption reduzieren. Agentenantworten auf Nutzerfragen ebenso festhalten.
3. **Status und Folge:** beantwortet, offen, teilweise beantwortet oder zurückgestellt angeben; die daraus abgeleitete Anforderung getrennt notieren. Änderungen/Präzisierungen anhängen, frühere Fassungen erhalten. Wesentliche Entscheidungen in [ENTSCHEIDUNGEN](ENTSCHEIDUNGEN.md), offene Punkte/Übergabe in [STATUS](STATUS.md) nachführen.
4. **Grenzen erhalten:** Eine vorausgewählte Option, Schweigen oder eine Empfehlung ist keine Antwort/Freigabe. Vorbereitete Fragethemen nicht als bereits gestellte Fragen führen. Keine Geheimnisse oder persönlichen Daten ins öffentliche Repo übernehmen; nötige Schwärzungen sichtbar kennzeichnen, ohne einen unfreigegebenen privaten Ablageort anzulegen.

## 2026-11-27 – Q-Codex-CV-Korrektur

- Nutzerfrage: „Was für offene Arbeitspakete liegen für dich bereit?“
- Codex-Antwort: Als Punkt 1 die CV-Anforderungs-/Profilkorrekturen aus Übergabe Punkt 7 empfohlen; weitere Aufgaben Oberflächenprüfung, Firmenkorrekturen, Recherche-CSV, Kleinbefunde und sechs spätere Baupakete genannt. Die vollständige Antwort steht im Gespräch; hier zusammengefasst.
- Nutzerauftrag im Wortlaut: „Starte mit Punkt 1“. Status: lokale Umsetzung freigegeben, bis zur Abnahme fertiggestellt; keine Live-/Uploadfreigabe.
- Umsetzung und Grenzen: Abschluss in `uebergabe-2026-11-27.md`, Prüfungen im Agentenprotokoll. Echte CV-/Claude-/Datenbankabnahme bleibt offen; keine neue fachliche Entscheidung angefragt.

## 2026-11-27 – Q-Codex-7c-Fortsetzung

- Nutzerauftrag im Wortlaut: „Arbeite weiter. Claude hat dir paar Arbeitspakete gegeben mit irgendwelchen Korrekturen, die du einarbeiten sollst.“
- Zuordnung: Claudes aktuelle Nachprüfung von ffaa86b, Übergabe 7c, Q370/Q371; lokale Korrektur umgesetzt. Keine neue Bau-, Live- oder Uploadfrage gestellt.
- Codex-Antwort: Neutrale Zwischenüberschriften erhalten Anforderungen, „Sonstiges“ wird nicht pauschal gefiltert; persönliches Beispiel in aktuellen Dateien ersetzt bzw. sichtbar geschwärzt. Git-Verlauf weiterhin vor Veröffentlichung separat mit Claude/Nutzer zu bereinigen. Tests und Übergabe im Agentenprotokoll.

## 2026-11-27 – Q-Codex-Kontingentgrenze

- Nutzerauftrag im Wortlaut: „Nächstes Arbeitspaket. Mach aber eine Pause sobald nur 20% vom 5 Stunden Kontingent verfügbar sind“.
- Nächstes Paket: Übergabe Punkt 2, Listenansicht prüfen. Noch kein Bau begonnen.
- Codex-Rückfrage: „Wie viel Prozent sind bei deinem 5‑Stunden-Kontingent aktuell noch verfügbar? Meine Werkzeuge zeigen mir den Prozentstand nicht zuverlässig an. Damit ich deine 20‑%-Grenze einhalte, brauche ich den angezeigten Wert.“ Antwortoptionen: Mehr als 20 % verfügbar / 20 % oder weniger verfügbar. Empfehlung: erst den angezeigten Stand klären. Antwort offen; keine Annahme über verbleibendes Kontingent.
- Grenze: Kein verlässliches Kontingentwerkzeug verfügbar; daher kein automatischer Prozent-Stopp zugesagt. Vor Paketbeginn wartet Codex auf Nutzerauskunft; für weitere Überwachung wären aktualisierte Nutzerangaben erforderlich.

### Q-Codex-Kontingentgrenze – Antwort und Paketstart

Nutzerantwort im Wortlaut: „37 % vom 5 Stunden Kontingent sind gerade übrig“. Lokale Prüfung der Listenansicht (Übergabe Punkt 2) gestartet. Automatische Prozentabfrage weiterhin nicht möglich; Nutzer wurde gebeten, das Erreichen von 20 % zu melden. 37 % ist die letzte gemeldete Momentaufnahme, keine laufende Messung.

### Q-Codex-Kontingentgrenze – spätere Meldungen und Fortsetzung

- Nutzer im Wortlaut: „26% übrig“. Momentaufnahme, keine laufende Messung; letztes Paket bereits abgeschlossen.
- Nutzer im Wortlaut: „Fahre fort. Das Limit wurde wieder zurückgesetzt“. Fortsetzung mit dem aktuellen Korrekturpaket 7d/7d-2 aus Claudes Übergabe; 20-%-Pausengrenze bleibt erhalten. Kein aktueller Prozentwert oder automatischer Zugriff darauf angenommen.
- Codex: 7c und Listenansicht von Claude bestätigt; 7d/7d-2 lokal umgesetzt. Firmenvorschlag #6 wartet noch auf die dritte Einrichtungsnacht; P35 bleibt wie Q372 entschieden bei Claude direkt vor dem Push.

### Q-Codex-Kontingentgrenze – Aufhebung

Nutzer im Wortlaut: „Vergiss das wenn du sie nicht selbst auslesen kannst: Die Pausengrenze bei 20 % bleibt bestehen“. Gemeint ist die bisherige Zusage der 20-%-Pausengrenze; mangels zuverlässiger eigener Messung entfällt sie. Codex bestätigt die Streichung aus den Arbeitsvorgaben. Keine weitere Kontingentauskunft angefordert. Frühere Meldungen bleiben historisch, nicht als fortgeltende Arbeitsgrenze.

## 2026-11-27 – Q-Codex-Recherche-CSV

- Nutzerauftrag im Wortlaut: „Nächses Arbeitspaket“.
- Codex ordnet Übergabe Punkt 4 zu, weil Punkt 3 ausdrücklich erst nach der dritten Einrichtungsnacht 27./28.11. bearbeitet werden soll. Öffentliche Recherche-CSV samt Anweisung und Korrektur der Wartezeit werden unabhängig vorbereitet.
- Codex-Frage im Wortlaut: „Soll die Recherche-CSV nur die Firmen aus den Projektdateien enthalten, oder sollen deine eigenen Datenbank-Firmen später ebenfalls hinein? Die Live-Datenbank darf Codex laut Projektregeln nicht lesen; diese Ergänzung müsste Claude übernehmen.“ Optionen: Nur Firmen aus den Projektdateien / Eigene Firmen später durch Claude ergänzen. Empfehlung: öffentliche Dateifirmen jetzt, private Daten nur durch Claude.
- Antwort noch offen. Schweigen ist keine Zustimmung zum Zugriff auf eigene Firmen. Die öffentliche Auswahl wird unabhängig erstellt; 408 Zeilen im Quellstand nach zweiter Nacht, Aktualisierung nach dritter Nacht offen. Keine Datenbankdaten durch Codex gelesen.
- Codeprüfung deckte zusätzlich Quellenvorrang und das Anwenden manueller Portalkorrekturen erst nach statt vor der Probe auf. Beide Fälle mit Tests vor Korrektur reproduziert; Nachprüfung und Ergebnisse im Agentenprotokoll. Keine zusätzliche fachliche Freigabefrage für diese nötigen Korrekturen.
