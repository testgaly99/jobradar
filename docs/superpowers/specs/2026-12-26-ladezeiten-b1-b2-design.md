# Ladezeiten B1 + B2 (Entwurf, 26.12.2026)

Status: Entwurf, nichts gebaut. Grundlage: `.pruefung/nachmessung-ladezeiten-2026-12-25.md` (Hauptcheckout, unten „NM“).

Begriffe: **VACUUM** ist das Aufräumen einer Postgres-Tabelle; es führt auch die Sichtbarkeitskarte nach (Merkzettel, welche Tabellenseiten für alle gültig sind). Nur damit kann Postgres allein aus dem Index zählen; sonst muss es jede Zeile in der Tabelle nachlesen („Heap Fetches“). **Sicht** ist eine gespeicherte Abfrage, hier `stellen_passung` = Stellen plus Passungswert des Kontos. **pg_cron** ist der Zeitplaner in der Datenbank (Zeiten in UTC).

## 1. Problem

Gemessen am 25.12. während des Täglichen Laufs:

| Befund | Messwert | Quelle |
|---|---|---|
| Berlin-Zählung | 6,3 s im Lauf; am 24.12. warm 15,8 ms, kalt 0,81 s | NM:12 |
| Heap Fetches dabei | 23.891 (24.12.: 0), 4.438 Seiten gelesen | NM:12 |
| Titelsuche `manager`, Zählung über die Sicht | 8,3 s = Zeitgrenze, 23.492 Heap Fetches | NM:13 |
| Passungs-Join beim reinen Zählen | 2.846 Zugriffe auf `cv_ergebnisse` | NM:13 |
| Abbruch 57014 (Zeitüberschreitung) 12:13 Berlin | Zeilenabfrage und Zählung gekappt, kein Workflow aktiv, kalter Cache | NM:9 |

- **B1:** Der Lauf beschreibt `jobs`, die Sichtbarkeitskarte veraltet. Der VACUUM-Job `jobs-sichtbarkeit` läuft nur stündlich zur Minute 20 (`supabase/migrations/061_zaehl_index.sql`, letzter Block). Der Lauf startet seit 22.12. um 11:39–11:49 UTC statt 04:23 (STATUS P100), also tagsüber.
- **B2:** Bei Sortierung „Passung“ zählt `web/lib/stellen-laden.ts:65` (`basis({ nurZaehlung: true })`) über die Sicht, weil `web/lib/stellen.ts:58` bei `sort=passung` `stellen_passung` wählt. Der Join ändert die Zahl nicht, wird aber mit ausgeführt. Alle anderen Sortierungen zählen schon auf `jobs`.

## 2. Ziel und Nicht-Ziele

Ziel: Zählungen bleiben auch während des Laufs deutlich unter der Zeitgrenze (angemeldet 8 s, Gast 3 s), angestrebt unter 1 s warm; die angezeigte Zahl bleibt exakt.

Nicht-Ziele:
- B3 (Trigramm-Index für die Titelsuche, 15–40 MB): erst nach der Datenbank-Verkleinerung.
- Die Verspätung der GitHub-Zeitpläne selbst (P100, Vercel-Wecker, Nutzer-To-do 69).
- Datenbank-Verkleinerung (591 MB bei 500 MB Gratisgrenze).
- Die Zeilenabfragen der Passungs-Sortierung (brauchen die Sicht; kalt ein `cv_ergebnisse`-Zugriff je Kandidat).
- Ranglisten- und Pendelfilter (Datenbankfunktionen, Zählung unverändert).

## 3. B1: Sichtbarkeitskarte während des Laufs

| Option | Nutzen | Kosten / Nachteil |
|---|---|---|
| a) alle 15 min, nur 11:00–15:30 UTC | zielt aufs heutige Lauffenster | zwei Cron-Jobs (außerhalb weiter stündlich). Fenster ist wackelig: Starts um 17:43 UTC gab es schon (P100), der Lauf darf bis 300 min dauern, mit Vercel-Wecker liegt er wieder früh |
| **b) alle 15 min ganztägig** | wirkt, egal wann der Lauf startet, auch bei Handstarts; eine Zeile Änderung, 0 MB | 96 statt 24 Durchgänge am Tag. Ohne Änderungen überspringt VACUUM markierte Seiten und ist billig (nicht gemessen) |
| c) Lauf setzt Marker, Cron prüft | nur bei Bedarf | VACUUM geht nicht in Funktion oder `DO`-Block, „wenn Marker, dann VACUUM“ ist also nicht direkt möglich. Umweg: RPC schaltet den Cron-Job an/aus (neue Funktion mit erhöhten Rechten, Scraper-Code, Abbruchfälle). Zu viel Technik |
| d) nichts, bis der Vercel-Wecker den Lauf auf 04:23 UTC legt | kein Aufwand | hängt an To-do 69 ohne Termin; bis dahin jeden Nachmittag 6–8 s; Handstarts bleiben langsam |

**Empfehlung: b).** Migration `062_vacuum_takt.sql` nach dem Muster von 061 (Job gleichen Namens ersetzen, Ersatzzweig ohne pg_cron):

```sql
perform cron.schedule('jobs-sichtbarkeit', '5,20,35,50 * * * *', 'vacuum public.jobs');
```

Minuten 5/20/35/50 statt `*/15`: :20 bleibt wie gewohnt, kein Zusammentreffen mit dem Vorrat um :07, das Einspielfenster :11–:17 bleibt frei.

Grenze von b): Zwischen zwei Durchgängen schreibt der Lauf weiter. Die Heap Fetches sinken, gehen aber nicht auf 0. Wie weit, ist geschätzt, nicht gemessen; reicht es nicht (Ziel aus Abschnitt 2 verfehlt), wäre der nächste Schritt `*/5`.

Dazu: kurzer SQL-Test wie `tests/sql/zaehl_index.sql` (Migration läuft lokal ohne pg_cron fehlerfrei) und Eintrag in `tests/sql/README.md`. 061 ist „mehrfach ausführbar“: wer sie nach 062 erneut einspielt, stellt wieder auf stündlich. Das im Kopf von 062 und in der README vermerken.

## 4. B2: Zählung ohne Passungs-Join

| Option | Nutzen | Kosten / Nachteil |
|---|---|---|
| **a) Gesamtzählung auf `jobs`, gleiche Filter** | exakt gleiche Zahl, Join und `cv_ergebnisse`-Zugriffe entfallen | eine Zeile plus ein Test |
| b) `count: "planned"` oder `"estimated"` mit Schwelle | schnell | Schätzung war live falsch (#162 und `stellen-rueckfall.ts`: ~1.100 bzw. 1.254 statt ~22.400). Bei Textsuche besonders ungenau |
| c) Zählung weglassen / „mehr als 1.000“ | keine teure Zählung | Anzeige und Seitenzahl ändern sich; Supabase-JS kann nicht „zählen bis N“, bräuchte eigene Abfrage oder Funktion |

**Empfehlung: a).**

**Änderung:** nicht in `stellen.ts`, sondern am Aufrufer, `web/lib/stellen-laden.ts:65`:

```ts
vorab === null ? (geschaetzt ? schaetzung(sb, f, opt)
  : stellenFilter(sb, { ...f, sort: "neu" }, { nurZaehlung: true }, opt)) : null,
```

Damit wählt `web/lib/stellen.ts:58` die Tabelle `jobs`; die Zeile selbst bleibt. Eine Weiche dort (`nurZaehlung` → immer `jobs`) wäre falsch: Die zweite Zählung in `stellen-laden.ts` (bewertete Stellen, Filter `passung_sortwert not null`, nur beim Blättern hinter den bewerteten Teil) braucht die Spalte aus der Sicht und bleibt unverändert.

Warum die Zahl gleich bleibt:
- Gleiche Funktion `stellenFilter`, also gleiche Filter, `companies.aktiv`, Sperrliste und Dubletten-Regel.
- Die Sicht ist `security_invoker` (Rechte des Aufrufers): auf `jobs` greift dieselbe Zeilenregel (RLS).
- Der Left Join verdoppelt keine Zeile: `cv_ergebnisse_job` ist eindeutig je Konto und Stelle (018).
- Die Volltext-Funktion `volltext` gibt es für `jobs` und für die Sicht (052/060); bei Volltext wird ohnehin nur geschätzt.
- Ranglisten- und Pendelfilter gehen über Funktionen; `sort` ändert dort die Quelle nicht.

**Tests:**
- `web/tests/stellen-laden.test.ts`: neuer Test „Passung mit Filter: Gesamtzählung geht an `from:jobs`, die Zeilenabfragen an `from:stellen_passung`, beide mit denselben Filteraufrufen“. Die vorhandenen Passungs-Tests prüfen die Quelle der Kopf-Abfrage nicht und sollten unverändert grün bleiben.
- `web/tests/stellen.test.ts:106` (`sort=passung` liest die Sicht) bleibt gültig.
- Danach tsc, alle Web-Tests.

**Ehrliche Grenze:** B2 beschleunigt nur die Zählung. Der Abbruch von 12:13 traf auch die Zeilenabfrage (kalter Cache); die bleibt. Die 8,3 s der Titelsuche stammen aus Heap Fetches (B1) und Join (B2) zusammen; die Anteile sind nicht getrennt gemessen.

## 5. Messplan (vor und nach, nur lesend)

Zeitpunkte: jeweils **während** eines Laufs und **außerhalb**; „vorher“ kurz vor Einspielen/Deploy, „nachher“ am ersten vollen Lauftag danach.

1. `pg_stat_statements`, Rollen `authenticated` und `anon`: Aufrufe, Mittel und Maximum der Abfragen mit `pgrst_source_count` bzw. Zählung auf `jobs` und Sicht. Reset nur nach Klick-Freigabe.
2. Postgres-Log: Anzahl 57014 je Rolle seit dem Deploy.
3. `EXPLAIN (ANALYZE, BUFFERS)`, je einmal direkt nacheinander (erster Lauf „kalt“, zweiter „warm“):
   - Berlin-Zählung (Klickliste A2). Vergleich: 6,3 s im Lauf, 15,8 ms warm, 0,81 s kalt.
   - Titelsuche `manager` als Zählung über die Sicht und über `jobs`. Vergleich: 8,3 s.
   - Festhalten: Dauer, Heap Fetches, gelesene Seiten, ob `cv_ergebnisse` im Plan steht.
4. Anteil „alles sichtbar“ von `jobs` (`relallvisible` / `relpages` aus `pg_class`) kurz vor einem VACUUM-Termin im Lauf.
5. VACUUM-Dauer und Fehlschläge aus `cron.job_run_details` (Job `jobs-sichtbarkeit`).
6. Nutzer-Browserprobe: Sortierung Passung mit Titelsuche, Trefferzahl vor und nach dem Deploy (außerhalb des Laufs gleich).

Einschränkung: Die lesende Messrolle hat keine Nutzer-ID (`auth.uid()` leer). Werte mit echtem Konto liefert nur `pg_stat_statements` aus echten Besuchen.

## 6. Risiken

- **Kontingent:** 0 MB Index. Mehr Einträge in `cron.job_run_details`; 048 räumt sie nach 7 Tagen weg (Bestand dieses Jobs rund 670 statt 170 Zeilen).
- **Last:** Die Instanz ist klein; VACUUM im Lauf teilt sich Platten-Zugriffe mit dem Scraper. Bei längerer Laufzeit oder mehr 57014 zurück auf stündlich (ein `cron.schedule`-Aufruf).
- **Sperre:** Normales VACUUM blockiert weder Lesen noch Schreiben, nur Strukturänderungen an `jobs`; diese warten ein paar Sekunden. Kein `vacuum full`.
- **Überlappung:** pg_cron startet denselben Job nicht doppelt; ein langer Durchgang verschiebt den nächsten.
- **Einspielzeiten:** Mit dem neuen Takt für Strukturänderungen an `jobs` die Minuten :05, :20, :35, :50 meiden: frei sind :11–:17, :38–:48, :53–:59.
- **RLS:** B2 liest über `jobs` mit denselben Regeln; keine Änderung an Rechten.
- **Falsche Zahl:** Nur möglich, wenn Sicht und Tabelle auseinanderlaufen (z. B. eine spätere Sicht mit eigenem WHERE). Der neue Test hält die Filtergleichheit fest, nicht die Sichtdefinition.
- **Reihenfolge:** B1 (SQL) und B2 (Web) sind unabhängig und einzeln zurücknehmbar.

## 7. Klickfragen (einzeln stellen, Empfehlung zuerst)

1. **B1-Variante.** „Während des Täglichen Laufs dauern Zählungen 6–8 s, weil nur stündlich aufgeräumt wird. Wie oft soll die Datenbank aufräumen?“ – Alle 15 Minuten ganztägig (Empfohlen) / Alle 15 Minuten nur 11:00–15:30 UTC / Nichts ändern, auf den Vercel-Wecker warten.
2. **B2-Variante.** „Bei Sortierung Passung zieht die Trefferzählung unnötig den CV-Vergleich mit. Wie zählen wir?“ – Direkt auf der Stellen-Tabelle, Zahl bleibt exakt (Empfohlen) / Geschätzte Zahl / Nur „mehr als 1.000“.
3. **Zeitpunkt der Migration 062** (erst nach dem Bau). „Du spielst sie selbst im SQL-Editor ein. Wann?“ – Vormittags vor 12:00 Berlin, also vor dem Lauf, so ist er gleich der erste Messtag (Empfohlen) / Abends nach dem Lauf.
4. **PR für B2** (nach grünen Prüfungen). „PR öffnen und mergen?“ – Ja (Empfohlen) / Erst ansehen.

## 8. Offen / nicht geprüft

- Keine Datenbank und kein Netz benutzt; alle Messwerte stammen aus der Nachmessung vom 25.12.
- Dauer und Plattenlast eines VACUUM im Lauf; wie viele Heap Fetches bei 15-Minuten-Takt übrig bleiben.
- Wie viele Zeilen der Lauf tatsächlich beschreibt und ob sich das senken lässt (z. B. unveränderte Stellen nicht anfassen): wäre die Ursache statt des Symptoms, eigener Schritt.
- Anteile von Join und Heap Fetches an den 8,3 s.
- Ob Rolle `anon` im Lauf-Fenster an 3 s scheitert (25.12.: kein Fall im Messfenster).
- Werte nach Lauf-Ende und Zeilenabfragen mit echter Nutzer-ID (NM:22).
