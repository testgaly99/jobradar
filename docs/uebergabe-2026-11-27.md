# Übergabe Claude → Codex (2026-11-27)

Claude-Limit fast erreicht. Diese Datei sagt Codex, was fertig ist, was offen ist und in welcher Reihenfolge. Regeln wie immer aus `AGENTS.md` (u. a. kein Push/Merge/Live-Schreiben ohne ausdrückliche Nutzerfreigabe, Dateien einzeln adden, keine `.env`-Dateien öffnen, öffentliches Repo ohne persönliche Daten). Jeder Punkt startet erst nach „okay“ des Nutzers (Warteschlangen-Regel).

## Stand auf `entwurf-ui` (lokal, NICHT hochgeladen; ca. 27 Commits über `origin/entwurf-ui`)

| Paket | Commits | Stand |
|---|---|---|
| 6b CV-Abgleich im Browser (Codex begonnen, Claude fortgesetzt) | 57e153a, aeb3ff6 … c1d38a8 | gebaut, je Schritt + gesamt (Opus) geprüft, Korrekturrunde geprüft „Clean“. **🛑 Haltepunkt P28**: Live-Klicktest `tests/klick/cv_browser.py` nur mit Nutzerfreigabe (legt Wegwerf-Konto und künstliche Stelle in der echten DB an; Skript nie ohne Freigabe ausführen). Plan: `docs/plans/2026-11-26-6b-fortsetzung.md`, Entscheidungen Q355–Q361. |
| Konto: Whitelist als ausklappbare Liste mit Suche | 7608bf8 | gebaut, geprüft (approved); Kleinbefunde siehe unten |
| Täglicher Lauf: Zeitbudget mit Rotation (Q366) | ddc058f | gebaut, Tests grün (1318). **Unabhängige Prüfung lief bei Übergabe noch** (Ergebnis evtl. verloren) → Punkt 1 |
| Listen-Ansicht: eine Firma je Zeile über die ganze Breite | 0abbb08 | gebaut (nur CSS in `web/app/stil/utilitaer.css`, unter `.listen-block`), **noch nicht geprüft** → Punkt 2 |

Laufende Details (nicht im Repo, lokal lesbar): `.superpowers/sdd/2026-11-26-6b-fortsetzung/progress.md` (Ledger mit allen Festlegungen und zurückgestellten Kleinbefunden) und die Berichte `*-report.md` im selben Ordner.

## Offene Arbeit für Codex, in dieser Reihenfolge

1. ~~Prüfung Zeitbudget (ddc058f)~~ **von Claude (Opus) geprüft 2026-11-27: Approved**, keine Critical/Important. Optional (nach „okay“, Test zuerst): (a) `db.letzte_laeufe`: Sortierung `datum.desc,id.desc` (zwei Läufe am selben Tag lesen sonst ggf. den älteren Zeiger); (b) Kommentar zu `LAUF_ZIEL_MIN` präzisieren (Nachrüsten/Original-Suche nach der KI haben keine Frist) und Assert, dass ohne Budgetdruck die KI-Frist 3600 s bleibt; (c) `db.db_firmen()` in try/except mit festem Hinweis (Abbruch vor allen Dateifirmen vermeiden); (d) öffentlicher Zähler „übersprungen“ ggf. nur Dateifirmen; (e) Restrisiko: eine einzelne neue Großfirma ohne `MAX_NEU`-Grenze (nicht-Sitemap-Adapter) kann beim ersten Abruf das 180-min-Limit reißen – nach den ersten Läufen messen (P3). Ganzzahl-Zeiger bleibt (Datenschutz: keine Namen in `laeufe`).
2. **Prüfung Listen-Ansicht (0abbb08)**: andere Seiten mit `.kacheln` unverändert? 390 px ohne seitliches Scrollen? Kleinbefund des Umsetzers: bei geöffneter Anzeige rutscht „Anzeige lesen“ nach links. Nur CSS; keine Anmeldung/keine Konten anlegen.
3. **Vorschlag #6 (Zweig `einrichtung-laufend`, 187 aktive Firmen nach Nacht 2) übernahmefertig vorbereiten – NICHT mergen, NICHT pushen.** Nach der dritten Nacht (27./28.11., letzte ~35 Firmen) und erst wenn Punkt 1 geprüft ist. Nutzerentscheidungen:
   - Q364 – vorerst abschalten (`aktiv=nein`, Grund „Karriereseite falsch, Korrektur nötig“), per `data/firmen_korrekturen.csv` damit es die Einrichtung nicht zurückdreht: **Dr. August Oetker KG** (careers.oetkerhotels.com, nur Hotels), **Dürr AG** (bbsautomation.com, nur Tochter), **Otto Group** (karriere.witt-gruppe.eu, nur Witt), **Dussmann** (karriere.kursana.de, nur Kursana), **Knauf Gips** (knaufceilingsolutions.com, nur Deckensysteme), **E.ON SE** (jobs.eon.se, Schweden).
   - Q365 – Dubletten, je einen abschalten (besser lesbarer Name bleibt): **THE PROCTER & GAMBLE COMPANY** aus (bleibt: Procter & Gamble), **NXP SEMICONDUCTORS N.V** aus (bleibt: NXP Semiconductors), **MERCK KGAA** aus (bleibt: Merck), **ABBOTT** aus (bleibt: ABBOTT LABORATORIES). Vorher prüfen, ob die abgeschaltete Schreibweise Ranglisten-Zuordnungen hat; die dürfen nicht verloren gehen (ggf. Hinweis an Nutzer statt Abschalten).
   - Ergebnis: Diff und kurze Zusammenfassung für den Nutzer; Übernahme in `main` fragt Claude bzw. der Nutzer frei.
4. **CSV für ChatGPT Agent Mode (STATUS P6/P7)** vorbereiten, nicht ins öffentliche Repo: alle nicht aktiven Firmen jeden Grundes (inkl. der 6 aus Q364) mit Spalten Name, bekannte Website, Grund; Anweisung für ChatGPT: je Firma die offizielle deutsche bzw. globale Karriereseite der **Mutterfirma** finden (keine Jobportale wie LinkedIn/StepStone/XING/Indeed), Antwort als CSV im Format von `data/firmen_korrekturen.csv` (`name,feld,wert,quelle`, `feld=careers_url` bzw. `website`, `quelle` = Fundstelle). Ablage: privates Repo `jobradar-privat` (z. B. `docs-privat/`) oder dem Nutzer direkt geben. Eigene Datenbank-Firmen des Nutzers nur nach seiner Zustimmung aufnehmen (noch nicht gefragt). Bekannte Lücke: Korrekturen für schon gescheiterte Firmen werden erst nach 30 Tagen neu versucht (`faellig()` in `scraper/einrichtung.py`) – Codeänderung „Korrektur neuer als letzter Versuch ⇒ fällig“ mit Test vorschlagen/bauen.
5. **Kleinbefunde** (P29–P33 in STATUS, Ledger „minor (deferred)“): nur nach „okay“ und gesammelt.

## Für den Nutzer (nicht Codex)
- ~~CV-Einwilligung erteilen~~ **erledigt laut Nutzer 2026-11-27** (nicht von Claude in der DB nachgesehen). CV-Abgleich von Hand gestartet (Nutzer, 27.11. 10:02, Lauf 45970434540, grün, 3 min): „3 Stellen, 0 Aufrufe, 0 ungültige Antworten, 322 geschätzt; übersprungen: keine Einwilligung“ → ein Admin-Konto rechnet, das zweite Admin-Konto hat noch keine Einwilligung. Offen: P24 („Empfohlen“ ansehen) durch den Nutzer; zweites Konto einwilligen lassen.
- Freigaben, die nur der Nutzer geben kann: Klicktest P28 (6b), Hochladen von `entwurf-ui`, Übernahme in `main`, Übernahme Vorschlag #6.
- Whitelist-Liste kurz ansehen (Konto): sind die engen Zeilen gut klickbar?

## Nicht geprüft (Stand Übergabe)
Echte Browser-Läufe von 6b (Modell laden, Speichern mit Login, Gemini Nano), Optik von Whitelist und Listen-Ansicht, echte Laufzeit des Täglichen Laufs mit 187 Firmen und Zeitbudget, Dauer des Rückstaus.
