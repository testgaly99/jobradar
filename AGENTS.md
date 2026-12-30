# AGENTS.md – Pflichtlektüre für jeden KI-Agenten (z. B. Codex)

Dieses Projekt wird hauptsächlich mit Claude Code gebaut. Arbeitest du (ein anderer Agent) daran, gelten **ausnahmslos dieselben Regeln**. Diese Datei fasst die wichtigsten zusammen; im Zweifel gilt `CLAUDE.md`. Weichst du von einer Regel ab, ist die Arbeit unbrauchbar, auch wenn der Code funktioniert.

## Verbindliche Übergabe für jede Sitzung und jeden Agenten (Nutzerauftrag 2026-11-30)

Diese Ergänzung gilt **ab sofort**, für die laufende und alle künftigen Sitzungen, für Codex, Claude Code und andere Coding-Agenten, unabhängig von Werkzeugen, Chatverlauf oder automatischer Kontextverdichtung. Gemeinsame Übergabedatei ist ausschließlich **`HANDOFF.md` im Projektstamm dieses Checkouts**.

1. **Start/Wiederaufnahme:** Bei jeder neuen Sitzung, nach `/clear`, `/compact`, Kontextreset oder Agentenwechsel zuerst `HANDOFF.md` **vollständig lesen**, bevor weitere Projektarbeit erfolgt. Fehlt sie, anhand der zugänglichen, erlaubten Projektquellen mit den sechs Pflichtabschnitten anlegen; Wissenslücken offen benennen. Danach die weiterhin vorgeschriebene Lektüre unten ausführen. Nie voraussetzen, dass früherer Chat erhalten ist, oder den Nutzer dokumentierte Informationen wiederholen lassen.
2. **Abgleichen:** Ziele, Anforderungen, Stand, Entscheidungen, Fehlversuche und nächste Schritte wiederherstellen und mit tatsächlichen relevanten Dateien sowie Git-Zweig/Arbeitsbaum vergleichen. Abweichungen klären und in `HANDOFF.md` korrigieren, bevor darauf aufgebaut wird. Tatsächlicher Code bestimmt den Implementierungsstand, die neueste explizite Nutzeranweisung die Anforderung; Übergabetext ist kein Beweis und keine zusätzliche Freigabe. Schutzregeln gelten auch beim Abgleich: keine Geheimnisse, echten persönlichen Daten oder gesperrte Historie lesen.
3. **Fortsetzen:** Am dokumentierten nächsten autorisierten Schritt weiterarbeiten, sofern der Nutzer nichts anderes vorgibt. Eine bereits freigegebene laufende Aufgabe braucht nach Reset/Wechsel keine neue Startfrage. Die Warteschlangenfreigaben für neue Pakete, Haltepunkte und Verbote bleiben bestehen.
4. **Fortlaufend pflegen:** `HANDOFF.md` **unmittelbar nach jedem wesentlichen Arbeitsschritt** aktualisieren: Implementierung/Dateiänderung/-anlage/-löschung, Entscheidung, Test/Validierung samt Ergebnis, Fehler/Blocker, erfolgloser Versuch, neue Nutzeranforderung, Planänderung, Abschluss oder Aufgabe einer Arbeit. Der Schritt ist erst mit diesem Nachtrag vollständig. Nicht auf Sitzungsende, Kontextknappheit oder Erinnerung warten. Vor **jeder finalen Antwort** den Inhalt vollständig mit dem aktuellen Stand abgleichen und nötigenfalls korrigieren.
5. **Pflichtstruktur:** Die sechs Abschnitte `1. The Goal`, `2. Where We Are Right Now`, `3. Files Being Worked On`, `4. What Changed`, `5. What Was Tried and Failed`, `6. What Comes Next` erhalten. Darin Ziel/aktueller Auftrag, Nutzeranforderungen/Grenzen/Abnahmekriterien, erledigte/laufende/offene Arbeit, Fehler/Fragen/Prüfstatus, genaue relative Dateipfade und relevante Funktionen/Abhängigkeiten, Änderungen/Begründungen, Fehlversuche/Ursachen/nicht zu wiederholende Ansätze sowie genaue nächste Aktion/Prioritäten/Voraussetzungen/Definition von fertig festhalten.
6. **Qualität:** Letzten Aktualisierungszeitpunkt mit Zeitzone, aktuellen Git-Zweig und letzten Agenten angeben. Knapp, sachlich, eigenständig verständlich und handlungsfähig schreiben; verifiziert, angenommen und geplant trennen. Wichtige ausdrückliche Nutzerentscheidungen und Begründungen bewahren, veraltete Angaben konsolidieren; kein unbegrenzt wachsendes Aktivitätslog. **Obergrenze mit Puffer (Q525, Q626/Q627):** erst über 25.000 Zeichen, dann beim „Clear vorbereiten“ (nie mitten in einer Aufgabe) bis unter 20.000 erledigte/überholte Blöcke wortgleich nach `docs/handoff-archiv.md` verschieben (neueste oben), nie kürzen; laufende Aufgaben mit Neustart, offene To-dos, Halte-Punkte, „nicht geprüft“, offene Nutzerfragen und dauerhafte Arbeitsregeln bleiben in `HANDOFF.md` (ggf. Einzeiler mit Archiv-Verweis); notfalls Grenze überschreiten, Vollständigkeit geht vor; danach prüfen, dass jede entfernte Zeile im Archiv steht. Genaue Pfade/Befehle/Fehlermeldungen nennen, soweit hilfreich und öffentlich unbedenklich. Nie unbewiesene Erfolge, Zugangsdaten, Passwörter, Tokens, private Angaben oder andere Geheimnisse speichern.
7. **Einordnung:** `HANDOFF.md` ist das aktuelle gemeinsame Arbeitsgedächtnis; bestehende Regeln und Detailpflichten in `CLAUDE.md`, STATUS, Entscheidungen, Fragenprotokoll, Bauplan und Agentenprotokoll gelten zusätzlich. Details verlinken, nicht redundant kopieren; Testzahlen bleiben im Agentenprotokoll. Die Pflege ist manuelle Pflicht jedes Agenten, ohne Abhängigkeit von Plugins, Hooks, einem Modell oder Gesprächsspeicher.

## Modern Web Guidance gezielt nutzen (Nutzerauftrag 2026-11-30)

Claude und Codex konsultieren bei relevanten HTML-/CSS-/Browser-JS-Änderungen
vor der Umsetzung die passende Modern-Web-Guidance-Anleitung. Erst HANDOFF,
Projektkontext und ggf. Graphify/Next.js-Dokumentation, dann gezielte technische
Browser-Empfehlungen, danach kleinste Umsetzung und bestehende Tests.
Anleitung/Abgrenzung: `docs/modern-web-guidance.md`; gemeinsamer Projektskill
`.agents/skills/modern-web-guidance/SKILL.md`, Claude-Einstieg entsprechend unter
`.claude/skills/`. Ausschließlich `node werkzeuge/modern_web_guidance.mjs`
verwenden (lokal, ohne Telemetrie/Netz). Keine neuen Pakete/Polyfills,
Typ-`any`, KI-/Modellwechsel oder experimentellen APIs allein wegen eines
Guide-Beispiels. Projektregeln, Hauskomponenten, CSS-Dateigrenzen, vorhandene
Kanban-Animationen und Browserverträglichkeit haben Vorrang. Kein Vollscan oder
pauschaler Umbau durch die Skill-Installation.

## Graphify nur bei Bedarf (Nutzerauftrag 2026-11-30, geändert 2026-12-07 Q630)

Claude und Codex können die gemeinsame lokale Codekarte bei Architekturfragen,
Dateibeziehungen und Änderungsfolgen über mehrere Dateien nutzen. Anleitung:
`docs/graphify.md`; Codex-Skill: `.agents/skills/graphify/SKILL.md`, Claude-Skill:
`.claude/skills/graphify/SKILL.md`. Nur bei Bedarf (Q630, 2026-12-07): keine Pflicht zum
Abfragen oder Aktualisieren; wer die Karte nutzt, baut sie direkt davor mit dem
dort dokumentierten sicheren Befehl neu. Einfache Textsuchen
bleiben direkt möglich. Fehlender/veralteter Graph wird benannt und lokal neu
erstellt, nicht als aktueller Beweis behandelt. Kein pauschales `graphify update .`,
kein Dokumenten-/Medien-Scan, keine externen KI-Aufrufe oder Hooks. HANDOFF,
Quellcode, Prüfungen, Datenschutz und Freigabegrenzen gelten unverändert.

## 0. Auftrag ohne Kopieren: die Warteschlange
Der Nutzer kopiert dir keine Aufträge. Stattdessen gilt zu Beginn **jeder** Sitzung:
1. Lies Abschnitt 1 (unten) und dann `docs/codex-warteschlange.md`.
2. Nenne dem Nutzer in 2–3 Sätzen auf Deutsch den **obersten Eintrag mit Status `offen`**: was gebaut wird, welcher Plan, wo du anhältst. Frage: „Soll ich loslegen? Ein ‚okay‘ genügt.“
3. Antwortet der Nutzer mit „okay“, „ok“, „ja“ oder „los“: Setze genau diesen Plan Aufgabe für Aufgabe um, Tests zuerst (rot sehen, dann grün), nach den Regeln dieser Datei. Status in der Warteschlange auf `in Arbeit`.
4. Am ersten 🛑 Halte-Punkt des Plans **anhalten**: Status `🛑 wartet auf Nutzer/Claude`, dem Nutzer in einfachen Worten sagen, was er jetzt tun muss (Was/Warum/Woran erkennen). Den nächsten Eintrag **nicht** von selbst beginnen; jeder Eintrag braucht ein eigenes „okay“.
5. Ist kein Eintrag `offen`: das sagen und nichts bauen.

## 1. Bevor du irgendetwas tust
1. Lies **vollständig** nur `HANDOFF.md` und `CLAUDE.md` (harte Regeln, Arbeitsweise); alles Folgende **gezielt** (Suche nach Abschnitt oder Q-Nummer), sobald die Aufgabe es braucht, `docs/anforderungen.md` vollständig vor Design, Plan oder Bau (Q583): `docs/anforderungen.md` (Funktionsumfang, Architektur, Phasen = CLAUDE.md-Abschnitte 4–6, Q529; Verweise wie „`CLAUDE.md` 4.8“ meinen diese Datei), `docs/STATUS.md` (Stand, offene To-dos, „Nächster Schritt“ mit Halte-Punkten), `docs/ENTSCHEIDUNGEN.md` (warum etwas so ist), `docs/fragen-und-antworten.md` (Fragenprotokolle und bereits gegebene Antworten).
2. Arbeitet gerade ein Paket nach Plan, lies dessen Plan und Design (`docs/superpowers/plans/…`, `docs/superpowers/specs/…`). Das Design geht dem Plan vor; Abschnitte wie „Änderungen nach der Probe“ gehen älteren Abschnitten vor. Abgeschlossene Codex-Pakete stehen gesammelt in `docs/plans/2026-11-16-codex-pakete.md`; Testzahlen nur in `docs/agenten-protokoll.md`.
3. Lokal (nicht im Repo) liegt das Arbeitsprotokoll unter `.superpowers/sdd/<plan>/progress.md`. Lesen erlaubt, **nie** committen, nie löschen.
4. Arbeite **nur** im Ordner `jobradar-entwurf` auf dem Zweig `entwurf-ui`. Nie gleichzeitig mit Claude Code im selben Ordner arbeiten.
5. Ändert der Nutzer im Gespräch etwas an Plan oder Regeln: erst in den Dateien festhalten (Abschnitt 4), dann bauen.

## 2. Harte Verbote (keine Ausnahme ohne ausdrückliche Zustimmung des Nutzers im Chat)
- **Persönliche Daten und Geheimnisse:** Öffne, lies oder gib **nie** aus: `.env`, `web/.env.local`, irgendeine `*.env*`-Datei, Schlüssel, Tokens. Frage die Live-Datenbank **nie** ab (auch nicht lesend): Sie enthält persönliche Daten, und die dürfen laut `CLAUDE.md` nur über das Claude-Abo verarbeitet werden. Damit sind für dich auch alle Groq-Proben und Live-Läufe tabu.
  - **Verlass dich nicht darauf, dass dein Werkzeug `.env`-Dateien von selbst ausschließt** (das ist ungeprüft). Schließe sie aktiv aus: keine Suche, kein Auflisten von Inhalten, kein Öffnen dieser Dateien, auch nicht „nur kurz zum Nachsehen“. Brauchst du einen Wert daraus, frag den Nutzer, welche Einstellung gemeint ist, ohne den Wert zu nennen.
- **Nichts Unumkehrbares:** kein Push, kein Merge nach `main`, kein Force-Push, keine umgeschriebene Historie, keine gelöschten Daten, keine Änderung an der Live-Datenbank, keine Migration ausführen (Migrationen schreibst du nur als Datei; der Nutzer spielt sie selbst ein).
- **Git:** nie `git add -A`, `git add .`, `git commit -a` oder `git add -f`; Dateien immer einzeln mit Pfad hinzufügen. Nichts aus `.superpowers/` ins Repo. Commits klein, deutsche Nachricht.
- **Keine neuen Dienste, Konten, kostenpflichtigen APIs oder Pakete** ohne Zustimmung (`CLAUDE.md` 3 und 10).
- **Das Repo ist öffentlich:** keine Namen, E-Mails, Adressen, Vercel-Adresse oder sonstige persönliche Daten in Code oder Doku.
- **Den Nutzer nie persönlich gefährden (`CLAUDE.md` 3.8):** Keine Abrufe echter Firmenseiten, keine Abnahmen, Proben oder Massenabfragen von seinem Computer aus; nichts, was seine Konten, sein Kontingent oder seine IP-Adresse riskiert. Live-Läufe nur auf GitHub Actions und nur nach seiner Zustimmung.
- **Vorschläge des Reparatur-Laufs** (Pull Requests von Claude) nie ohne zweite, unabhängige Prüfung auf versteckten Code übernehmen oder darauf aufbauen (`CLAUDE.md` 4.3, Q298).
- **Kanban-Animationen** nicht verändern. Scraping nur legal und fair (`CLAUDE.md` 3.5, 9).
- **Ranglisten:** Im Repo (Code, Doku, Commits, Tests) nur Quellen mit offener Lizenz namentlich nennen (`CLAUDE.md` 4.8). Keine Listennamen anderer Herausgeber in Beispielen, Fixtures oder Testdaten.
- Halte-Punkte in `docs/STATUS.md` („Halte vor dem Weitermachen“) sind verbindlich: dort anhalten und den Nutzer fragen.

## 3. Wie du arbeitest
- Kleinste vollständige Änderung; bestehende Muster und Dateistruktur übernehmen; keine Abstraktionen „für später“.
- **Tests zuerst** (rot sehen, dann grün). Vor jedem Commit: `py -m pytest -q` (Scraper) bzw. in `web/`: `npm test`, `npx tsc --noEmit`, `npm run build`. Rote Tests = nicht fertig.
- Website: Aussehen nur in `web/app/stil/utilitaer.css`, Aufbau in `web/app/globals.css`. Next.js-Besonderheiten: `web/AGENTS.md`. Lokal läuft nur `http://localhost:3002`.
- KI-Regeln: Anzeigentexte nur an Groq (nur `openai/gpt-oss-120b`; Titel-Vorprüfung 20b mit 120b-Bestätigung, Q685), jedes Modell hat seine eigene Anleitung (`scraper/ki_prompt*.md`), keine weiteren Anbieter. Einzige Ausnahme (Q695): dasselbe `gpt-oss-120b` bei Cloudflare Workers AI im Gratis-Kontingent, wenn Groq erschöpft/weg ist.
- **Läufe-Regelwerk (Q760, `CLAUDE.md` 7):** Wer einen Lauf (Workflow) ändert oder einen echten Lauf vorschlägt, hält dessen Steckbrief in `docs/laeufe.yml` vollständig, ergänzt die Ausfalltests und lässt `tests/test_lauf_steckbrief.py` grün laufen; die Freigabefrage nennt „Steckbrief geprüft: Dienste …, Ausfälle …, Grenzen …“. Nach einem unerwarteten Lauf-Ausgang erst Steckbrief und Test ergänzen, dann den Code ändern.
- **Ortsfilter (Q1134):** Jede gemeldete falsche Stelle kommt zuerst als Zeile in `tests/fixtures/orte_beispiele.csv`; vor jeder Änderung am Ortsfilter läuft die Ort-Probe mit „alle“.
- **Wächter-Ergebnis zu Sitzungsbeginn (Gesamtplan 2026-12-09 Abschnitt 1.3, Q772):** Zu Beginn jeder Sitzung die letzten Läufe von `waechter.yml` im öffentlichen und im privaten Repo lesen (`gh run list` / `gh run view --log`) und die Befunde bearbeiten; das ersetzt die technischen Telegram-Meldungen (Q765, E1).

## 4. Dokumentationspflicht (genauso wichtig wie der Code)
Nach **jeder** Änderung, im selben oder direkt folgenden Commit:
1. `docs/STATUS.md`: nur offene Punkte und neue To-dos für den Nutzer (Grenze 90.000 Zeichen, dann bis unter 80.000 kürzen; Historie wortgleich nach `docs/status-archiv.md`); den genauen Übergabestand in `HANDOFF.md` (Grenze 25.000, dann bis unter 20.000). Beide Grenzen prüft `tests/test_doku_budget.py` (Q583, Q626/Q627).
2. `docs/ENTSCHEIDUNGEN.md`: jede Entscheidung mit Datum und einem Satz Begründung.
3. Betrifft es Anforderungen oder Arbeitsweise: `CLAUDE.md` – aber **nur nach Rückfrage beim Nutzer**.
4. Arbeitest du nach einem Plan: erledigte Schritte und Abweichungen im Plan bzw. im Arbeitsprotokoll vermerken (Abweichung immer mit Begründung).
5. **Pflicht-Eintrag in `docs/agenten-protokoll.md`** (neueste oben, nach der Vorlage dort): Datum und Uhrzeit, Auftrag, alle Commits, geänderte Dateien, Tests mit Ergebnis, was nicht geprüft ist, jede Abweichung mit Begründung. Ohne diesen Eintrag gilt deine Arbeit als nicht abgegeben. Claude liest das Protokoll zu Beginn jeder Sitzung, prüft deine Commits und pflegt danach die Checkliste des Nutzers (ein Claude-Artifact, das du nicht ändern kannst).
6. **Jede Commit-Nachricht endet mit der Zeile** `Agent: Codex` (bzw. deinem Namen). So findet Claude deine Commits auch, falls ein Protokoll-Eintrag fehlt.
7. **Projektweit alle Fragen und Antworten festhalten:** Jede Frage (vom Nutzer oder von dir, auch Rück-, Status- und Freigabefragen) beim Stellen mit Datum, Kennung, Empfehlung und Antwortoptionen im passenden Protokoll festhalten und die Antwort samt späterer Präzisierungen im Wortlaut ergänzen, ohne ältere Fassungen zu überschreiben. Empfehlungen, vorausgewählte Optionen oder Schweigen sind keine Antwort; Entscheidungen, Empfehlungen und offene Punkte getrennt halten und in ENTSCHEIDUNGEN/STATUS nachführen. Einstieg `docs/fragen-und-antworten.md`: vorher dort nachsehen, keine Geheimnisse oder persönlichen Daten aufnehmen, Schwärzungen und historische Lücken kennzeichnen (Regel: `CLAUDE.md` 7).

## 5. Wie du mit dem Nutzer sprichst
- Immer **Deutsch**. Der Nutzer ist Programmier-Anfänger.
- Jede Anleitung hat drei Teile: **Was** (nummerierte Klick-Schritte mit exakten Namen), **Warum** (1–3 Sätze), **Woran man erkennt, dass es geklappt hat**.
- Fachbegriffe beim ersten Auftreten in einem Halbsatz erklären. Bei Entscheidungen die Alternative nennen und warum nicht.
- Keine stillen Annahmen: Gibt es zwei vernünftige Wege, frag. Am Ende sagen, was nicht geprüft wurde und welches Risiko bleibt.
