# Regelwerk gegen fehlgeschlagene Läufe – Entwurf

Stand 2026-12-09, Claude. Status: **freigegeben (Q756, 09.12.).** Grundlage: Q751, Q752 (`docs/fragen-und-antworten.md`), Bestandsaufnahme aller 21 Workflows (Helfer-Inventar 09.12., Stand origin/main 11bb451) und aller roten Läufe seit 06.12.

## 1. Anlass und Ziel

Nutzer 09.12. (/goal, wörtlich): „ich möchte, dass du einen Wasserdichten Plan erstellst, wie wir das Problem mit den fehlgeschlagengen Läufen beheben. Ich möchte, dass wir vorher planen und sicherstellen, dass kein Lauf schief gehen wird, statt einfach nur zu testen und zu sehen, wie der Lauf schief geht und dann irgendwie ein Pflaster draufkleben zu wollen. Ich möchte, dass wir das zugrunde liegende Problem lösen, statt die Symptome zu bekämpfen.“

Seit 06.12.: 13 rote und 6 abgebrochene Läufe bei ~200 grünen, dazu grüne Läufe ohne Ergebnis (Pendelzeiten: 5.151 von 5.151 „unbekannt“) und ein still ausgebliebener Täglicher Lauf. Jeder Fehler wurde einzeln geflickt, der nächste kam an anderer Stelle.

**Gemeinsame Ursachen (belegt an den Läufen):**

| Muster | Belege |
|---|---|
| M1 Fremde Dienste gelten als zuverlässig; ein Aussetzer bricht den ganzen Lauf ab | Common Crawl 504 (48185785318, 48249903752, 48300963075), CC robots auf `collinfo.json` (48129751724), Nominatim `Disallow: /search` (Pendeln), Wikidata 149 min (P94), Haiku antwortet als Objekt statt Liste (48300968967) |
| M2 Grenzen werden erst beim Reißen bemerkt | Backup 120,98 MB > 100 MB (48284523304), Einrichtung 330-min-Grenze (48099876705), Actions-Minuten (P95), Repo-Historie Backup wächst bis ~100 MB/Tag |
| M3 Tests nutzen ausgedachte Daten; erster Kontakt mit der Wirklichkeit ist der echte Lauf | CC-Attrappe lieferte ` ` maskiert, der Index roh → Tests grün, Lauf rot (48290934936); Linksammlung-Test kannte nur Listen-Antworten |
| M4 Rot/Grün sagt nicht, ob der Lauf seine Aufgabe erfüllt hat; Ausbleiben fällt niemandem auf | absichtlich rote Schritte bei Teilergebnis (KI-Suche 48046235294), grün ohne Ergebnis (Pendelzeiten, `anzeige-lesen` N=0, `ranglisten` stempelt Fehlversuche als erledigt), Täglicher Lauf 09.12. nie erzeugt; nur `gesundheit.py` prüft nachträglich und nur den eigenen Lauf |

**Ziel:** Kein Lauf scheitert mehr an unserem Code oder an einer Grenze, die vorher erkennbar war. Ausfälle fremder Dienste sind eingeplant und führen nie zu Datenverlust oder Rot. Jeder rote Lauf bedeutet: Hier muss jemand etwas tun. Ein Lauf, der ausbleibt oder nichts bringt, wird bemerkt.

**Was „wasserdicht“ hier ehrlich heißt:** Dass fremde Server nie ausfallen, kann niemand zusichern. Zugesichert wird: Jeder *bekannte* Ausfall jedes Dienstes hat vor dem ersten Lauf eine geplante, getestete Reaktion; jede Grenze wird vor dem Reißen gemeldet; jeder unbekannte Ausfall wird nach dem ersten Auftreten in den Steckbrief aufgenommen (Lernschleife), statt nur geflickt.

## 2. Begriffe

- **Lauf:** ein GitHub-Actions-Workflow (21: 15 öffentlich, 6 privat).
- **Fremder Ausfall:** ein Dienst außerhalb unseres Codes antwortet vorübergehend nicht wie erwartet (5xx, 429, Zeitüberschreitung, Verbindungsfehler, Kontingent erschöpft: Groq TPD/RPD, Claude-Abo-Limit, Cloudflare).
- **Handlungsbedarf:** unser Fehler (Ausnahme im Code, ungültige Daten, die wir erzeugt haben), eine gerissene oder fast gerissene Grenze, eine dauerhafte Sperre (robots-Verbot, 401/403 auf Dauer), ein fehlendes Mindestergebnis, ein ausgebliebener Lauf.
- **Mindestergebnis:** die Zahl, an der man erkennt, dass der Lauf seine Aufgabe erfüllt hat (z. B. „Pendelzeiten gerechnet > 0“).
- **Fortsetzungspunkt:** gespeicherter Stand, ab dem der nächste Lauf weitermacht.

## 3. Ziele, Nicht-Ziele, Anti-Ziele

**Ziele**
- Z1 Ergebnisregel Q751 in allen 21 Läufen gleich umgesetzt.
- Z2 Steckbrief je Lauf, vor jedem neuen oder geänderten Lauf vollständig; ein Test erzwingt das.
- Z3 Jeder im Steckbrief genannte Ausfall hat einen Test mit realistischen Daten (aus echten Aufnahmen abgeleitet).
- Z4 Grenzen-Wächter: Zeit, Dateigröße, Repo-Größe, Kontingente; Warnung ab 80 %.
- Z5 Täglicher Kontrolllauf: Ist jeder geplante Lauf gelaufen? Hat er sein Mindestergebnis gebracht?
- Z6 Prozessregel: Claude stellt keine Klickfrage „Lauf starten?“, bevor Z2–Z3 für diesen Lauf erfüllt sind, und nennt das in der Frage.

**Nicht-Ziele**
- Fremde Dienste selbst zuverlässiger machen oder ersetzen (z. B. Ersatz für Nominatim, P96, bleibt eigene Entscheidung).
- Neue Funktionen der Läufe; die inhaltliche Arbeit (welche Firmen, welche Quellen) bleibt unverändert.
- Probeläufe ohne Wirkung vor jedem echten Lauf (Weg C, verworfen: verhindert nichts, doppelte Minuten).

**Anti-Ziele (wäre ein Fehlschlag, auch wenn es technisch läuft)**
- Rot wird durch Grün ersetzt, indem Fehler verschluckt werden. Unsere eigenen Fehler bleiben immer rot.
- Neue Grenzen werden gerissen: zusätzliche Actions-Minuten im privaten Repo über ~2.000/Monat (P95), neue kostenpflichtige Dienste, neue Konten.
- Abrufe vom Nutzer-PC (CLAUDE.md 3.8). Aufnahmen entstehen nur auf GitHub Actions.
- Private Daten (Firmen-/Listennamen, Adressen, CV) in öffentlichen Logs, Aufnahmen oder Steckbriefen.
- Ein Regelwerk, das so aufwendig ist, dass es beim nächsten neuen Lauf übersprungen wird.

## 4. Rahmenbedingungen

- Kostenlos (CLAUDE.md 3.1); öffentliche Repos haben unbegrenzte Actions-Minuten, das private ~2.000/Monat (Gratis-Tarif; P95: schon knapp).
- `robots.txt` und 1 Anfrage/s je Domain bleiben (CLAUDE.md 3.5); robots-Verbot ist nie ein „vorübergehender“ Ausfall.
- Bestehende Helfer werden genutzt, nicht ersetzt: `scraper/fehler.py` (`kurzfehler`, `DatenbankFehler`), `scraper/http.py` (`frist`, `FristAbgelaufen`, Robots-Ausnahmen), `scraper/ki.py` (`Erschoepft`, `GroqWeg`, Wiederholungen, Groq→Cloudflare), `scraper/claude_cli.py` (`AboLimit`, `ClaudeFehler`, `UngueltigeAntwort`), `scraper/telegram.py` (`sende`, wirft nie), `scraper/gesundheit.py`.
- Push/Merge/echte Läufe nur per Klick-OK (Q449).

## 5. Ansätze (Q752)

- **A – Gemeinsames Regelwerk, vorab belegt (gewählt, Q752).** Ein Satz Regeln und kleiner gemeinsamer Bausteine für alle Läufe; schützt auch künftige Läufe.
- B – Jeden Lauf einzeln härten. Schneller erster Effekt, aber die Muster kehren beim nächsten Lauf wieder (Symptombekämpfung). Verworfen.
- C – Probelauf ohne Wirkung vor jedem echten Lauf. Findet früher, verhindert nicht; verdoppelt Minuten (P95). Verworfen.

## 6. Entwurf

### 6.1 Ergebnisregel (Q751)

Jeder Lauf endet in genau einem von drei Ausgängen:

| Ausgang | Wann | Sichtbar als |
|---|---|---|
| vollständig | Aufgabe erledigt, Mindestergebnis erreicht | grün |
| teilweise (fremd) | fremder Ausfall; bisheriges Ergebnis gesichert, Fortsetzungspunkt gespeichert | grün + Notiz in der Job-Zusammenfassung (`$GITHUB_STEP_SUMMARY`): Dienst, Fehlerart, wie weit, „nächster Lauf macht weiter“ |
| Handlungsbedarf | siehe Begriffe | rot + eine Telegram-Nachricht (über den Kontrolllauf, 6.5) |

Folgen für heutige Läufe (Beispiele, vollständige Liste im Plan): absichtlich rote Schritte wie „Unvollständigen Suchlauf kenntlich machen“ entfallen zugunsten der Notiz; Claude-Abo-Limit in der privaten Karriere-Suche wird „teilweise“ statt rot; Pendelzeiten mit 0 gerechneten Zeiten, `anzeige-lesen` mit 0 bei vorhandener Arbeit und `ranglisten` mit fehlgeschlagenen Listen werden rot. Ein fremder Ausfall, der über mehrere Läufe anhält (Schwelle im Steckbrief, Vorschlag: 3 Läufe in Folge ohne Fortschritt), wird Handlungsbedarf.

**Ebene (meine Wahl, Builder-Check Frage 1):** Die Ergebnisregel gilt für den Lauf als Ganzes, nicht für jede Firma. Fehler einzelner Firmen (403, robots-Verbot einer Karriereseite, Adapter defekt) bleiben wie heute bei `gesundheit.py` → Issue `scraper-defekt` → Workflow `reparatur`; sie machen den Lauf nicht rot, weil dafür schon ein Ablauf existiert. Laufebene sind nur Ausfälle, die den Lauf als Ganzes treffen (Datenbank, KI-Kontingent, ein Dienst wie Common Crawl/Wikidata/Nominatim als Ganzes) und das Mindestergebnis. Schwelle für „zu viele Firmen fehlgeschlagen“ übernimmt die bestehende Regel aus `gesundheit.pruefe` (Einbruch > 50 %), statt eine zweite einzuführen.

**Baustein (meine Wahl):** ein kleines Modul `scraper/lauf.py` mit (a) Einteilung einer Ausnahme in fremd-vorübergehend / Handlungsbedarf, aufbauend auf `kurzfehler` und den bestehenden Ausnahmetypen, (b) einer Funktion, die die Notiz in `$GITHUB_STEP_SUMMARY` schreibt und den Exit-Code setzt, (c) der Ausgabe einer festen Ergebniszeile `ERGEBNIS <lauf> <ausgang> <zahl>` für den Kontrolllauf. Kein Rahmenwerk: jeder Lauf ruft am Ende eine Funktion auf.

### 6.2 Steckbrief je Lauf

**Eine** maschinenlesbare Datei für alle 21 Läufe: `docs/laeufe.yml` im öffentlichen Repo (meine Wahl, Builder-Check Frage 2). Begründung: Die privaten Workflows checken das öffentliche Repo aus und führen dessen `scraper/` aus (Inventar); Code, Tests und Steckbrief-Prüfung liegen damit an einer Stelle und kosten keine privaten Minuten. Workflow-Namen, Dienste (Supabase, Claude, Nominatim, GTFS, Telegram, pg_dump) und Grenzen sind nicht privat; Firmen-, Listennamen und Adressen kommen nicht hinein (Sperrprüfung `scan_pr.py` wie bei jedem PR). Die Prüfung „jeder Workflow hat einen Steckbrief“ deckt für die 6 privaten Läufe nur die Richtung Steckbrief → Workflow-Name ab; die Gegenrichtung prüft der private Kontrolllauf (6.5). Je Lauf:

- `zeitplan`: erwartete Läufe (Cron oder „nur von Hand“) und Zeitfenster, in dem er fertig sein muss.
- `dienste`: jeder fremde Dienst mit seinen bekannten Ausfällen und je Ausfall die Reaktion (`wiederholen n×/Pause`, `teilweise+fortsetzen`, `handlungsbedarf`).
- `grenzen`: Job-Zeitgrenze, Programm-Zeitbudget, Dateigrößen, Kontingente, mit Herkunft der Zahl.
- `mindestergebnis`: Ergebniszeile und Mindestwert.
- `fortsetzung`: wo der Fortsetzungspunkt liegt, oder „nicht nötig“ mit Grund.

**Prüfung per Test (offline, läuft in „Codeprüfung“):**
- jeder Workflow hat einen Steckbrief und umgekehrt;
- Programm-Zeitbudget + Puffer (Vorschlag 15 min für Installation und Speichern) ≤ Job-Zeitgrenze; Zahlen werden aus Workflow-YAML und Code gelesen, nicht doppelt gepflegt, wo das einfach geht;
- jeder genannte Ausfall hat mindestens einen Test, der auf ihn verweist (Marker im Test, z. B. `@pytest.mark.ausfall("commoncrawl", "504")`);
- jeder Schritt, der Ergebnisse speichert (Commit, Push, Bericht), läuft auch nach Fehlern (`if: always()`), sofern der Steckbrief nichts anderes begründet.

### 6.3 Realistische Testdaten (Aufnahmen)

- Für jeden fremden Dienst eine kleine Aufnahme echter Antworten im Repo (`tests/aufnahmen/<dienst>/`), erstellt durch einen Aufnahme-Workflow auf GitHub (nie lokal), nur aus öffentlichen Quellen und ohne private Daten. Private Dienste/Antworten (Claude-Antworten auf private Eingaben) werden mit synthetischen Eingaben aufgenommen.
- Ausfälle, die man nicht auf Bestellung bekommt (504, Verbindungsabbruch), werden aus der echten Antwortform abgeleitet: echter Kopf, echtes Format, nur Status/Abbruch gesetzt.
- Testattrappen liefern Bytes so, wie der Dienst sie liefert (z. B. UTF-8 roh, nicht maskiert).
- KI-Antworten (Haiku, Groq, Cloudflare): Tests decken alle bisher gesehenen Formen ab (Liste, Objekt mit Listen, Codeblock, Text drumherum); Prüfung bleibt streng je Eintrag. Neue Form im Betrieb → Aufnahme + Test ergänzen (Lernschleife).
- Aufnahmen werden nicht laufend erneuert; der Aufnahme-Workflow läuft nur bei neuem Dienst oder neuer Form (Klick-OK, wenige Anfragen).

### 6.4 Grenzen-Wächter

- **Im Lauf:** jedes Programm-Zeitbudget leitet sich aus der Job-Zeitgrenze ab (eine Quelle der Zahl) und gilt für den ganzen Schritt einschließlich Vorlauf (Einrichtung 48099876705 lief trotz 285-min-Budget in die 330-min-Grenze). Der Speicherschritt hat immer eigene reservierte Zeit.
- **Vor dem Lauf** (erster Schritt, Sekunden): Hochrechnung aus den letzten Läufen (Dauer, Dateigröße) gegen die Grenzen; ab 80 % Notiz, ab 100 % Handlungsbedarf, bevor Arbeit beginnt. Robots-Vorabprüfung für feste Dienste (Common Crawl, Nominatim): Verbot = Handlungsbedarf, der Lauf startet die Arbeit nicht.
- **Langsame Grenzen** prüft der Kontrolllauf (6.5): Repo-Größe privat (Backup-Historie), Dateigrößen vor 100 MB, Actions-Minuten privat im Monat, Kontingente aus den Ergebniszeilen.

### 6.5 Kontrolllauf (Wächter)

- Ein kleiner geplanter Workflow je Repo (öffentlich: Minuten unbegrenzt; privat: ~1 min/Tag ≈ 30 min/Monat), täglich nach dem letzten geplanten Lauf.
- Liest über die GitHub-API die Läufe der letzten 24 h, vergleicht mit den Steckbriefen: ausgeblieben, rot, Ergebniszeile fehlt, Mindestergebnis verfehlt, fremder Ausfall 3× in Folge, Grenze ≥ 80 %.
- **Meldewege (meine Wahl, Builder-Check Frage 3):** Ein Lauf, der selbst Handlungsbedarf feststellt, meldet sofort selbst per Telegram (über `lauf.py`; bestehende Sofortmeldungen wie `gesundheit.py` bleiben). Der Kontrolllauf meldet nur, was ein Lauf über sich selbst nicht melden kann: ausgeblieben, von GitHub abgebrochen/Zeitgrenze, Mindestergebnis verfehlt ohne eigene Meldung, Grenzen-Trends. Keine doppelten Meldungen; bei Datensicherheit (Backup) keine 24-h-Verzögerung.
- **Actions-Minuten (meine Wahl, Builder-Check Frage 4):** ohne neuen Schlüssel. GitHub rechnet je Job auf volle Minuten auf (Ubuntu, Faktor 1); der private Kontrolllauf summiert die Job-Dauern des laufenden Monats aus der Lauf-API (mit dem eingebauten `GITHUB_TOKEN` lesbar) mit derselben Aufrundung. Abweichungen zur Abrechnung prüft der Nutzer einmal per Screenshot, dann nicht mehr.
- Bei Handlungsbedarf **eine** gebündelte Telegram-Nachricht (bestehendes `telegram.sende`), sonst nichts. Ausgebliebener geplanter Lauf wird **einmal automatisch nachgestartet** und gemeldet (Q754); bleibt er wieder aus oder wird rot, nur noch Meldung.
- Der Wächter selbst (Q755): **kein neuer Schlüssel.** Der private Wächter prüft zusätzlich, ob der öffentliche Wächter gelaufen ist (öffentliche Läufe sind ohne Zugang lesbar). Der private Wächter schickt sonntags eine kurze Telegram-Wochenzusammenfassung („N von 7 Tagen kontrolliert, …“); bleibt sie aus, ist er ausgefallen. Restlücke bewusst: Ausfall des privaten Wächters fällt erst am Sonntag auf.

### 6.6 Prozessregel für Claude/Codex

Vor jeder Klickfrage, die einen echten Lauf startet oder einen geänderten Lauf veröffentlicht: Steckbrief vollständig, Ausfalltests vorhanden, Test aus 6.2 grün; in der Frage steht „Steckbrief geprüft: Dienste …, Ausfälle …, Grenzen …“. Nach jedem unerwarteten Ausgang: erst Steckbrief + Test ergänzen, dann Code ändern (Lernschleife). Eintrag in `CLAUDE.md` Abschnitt 7 und `AGENTS.md` nur nach Rückfrage (CLAUDE.md-Regel).

### 6.7 Reihenfolge

1. Bausteine 6.1–6.2 (Modul, Steckbrief-Format, Steckbrief-Test) und Kontrolllauf 6.5.
2. Die 7 Problem-Läufe, je Lauf: Steckbrief, Aufnahmen/Ausfalltests, Umbau auf Ergebnisregel, Grenzen. Reihenfolge nach Schaden: Backup (Datensicherheit, Repo-Größe), Täglicher Lauf (Kern; 330 min ohne Schutz, Bericht geht bei Abbruch verloren, Ausbleiben unbemerkt), Einrichtung, private Karriere-Suche, Mandantenliste/Common Crawl, Linksammlung (zurückgehaltener Zweig `linksammlung-objekt` 34d259d wird hier geprüft und einbezogen), Pendelzeiten (bleibt aus, bis P96 gelöst; Vorabprüfung verhindert Lauf ohne Ergebnis).
3. Die übrigen 14 Läufe (bekannte Lücken aus der Bestandsaufnahme: `ranglisten` stempelt Fehlversuche als erledigt, `anzeige-lesen` immer grün, `cv-abgleich` immer 0, `titel-probe` 0 bei Tageslimit, `google` ohne öffentlichen Code, Probe-Workflows).
4. Bis Schritt 2 für einen Lauf fertig ist, wird er nicht von Hand gestartet; geplante Läufe laufen weiter wie bisher (sonst Datenstau). Gilt sofort (Q753).
5. **Zweig (meine Wahl, Builder-Check Frage 6):** wie bei PR #90/#91 je Schritt ein Worktree von `origin/main` unter `.pruefung/wt-*`, ein PR je Schritt (kleine, einzeln prüfbare Änderungen). `entwurf-ui` bleibt Doku-Zweig; Codex-Änderungen dort werden nicht berührt.

### 6.8 Erfolgsmessung

14 Tage nach Abschluss von Schritt 2: jeder rote Lauf hatte echten Handlungsbedarf; kein Lauf ist unbemerkt ausgeblieben; keine Grenze ohne vorherige 80-%-Notiz gerissen; jeder unerwartete Ausgang hat einen Steckbrief-Eintrag + Test bekommen. Messung durch den Kontrolllauf, Bericht an den Nutzer.

## 7. Dem Bauenden überlassen

Name und genaue Form von `scraper/lauf.py` und des Steckbrief-Formats; wie Zahlen aus Workflow-YAML gelesen werden; Pufferwerte; Aufbau des Aufnahme-Workflows; ob Steckbrief-Prüfung ein eigener Test oder Teil von `pruefe_offline` ist; Telegram-Text.

## 8. Entscheidungen des Nutzers

- 8.1 (Q754) Ausgebliebener geplanter Lauf: **„Einmal automatisch nachstarten“.**
- 8.2 (Q755) Überwachung der Wächter: **„Ohne Schlüssel + Wochen-Nachricht“** (nach Erläuterung der Gefahren eines Schlüssels im öffentlichen Repo).
- 8.3 (Q753) Handstart-Pause: **„Sofort pausieren“** – ab 09.12. keine Handstarts der 7 Problem-Läufe bis zu ihrem Umbau; geplante Läufe laufen weiter.

## 9. Entscheidungen von Claude aus dem Builder-Check (zur Prüfung durch den Nutzer)

Ergebnisregel auf Laufebene, Firmenfehler bleiben bei `gesundheit`/`reparatur` (6.1); ein öffentlicher Steckbrief für alle 21 Läufe (6.2); Sofortmeldung durch den Lauf selbst, Kontrolllauf nur für das, was ein Lauf nicht selbst melden kann (6.5); Actions-Minuten aus Job-Dauern ohne neuen Schlüssel (6.5); Worktree von `main` je Schritt (6.7).
