# CLAUDE.md – Projekt „Jobsuche“

## Modern Web Guidance gezielt nutzen (Nutzerauftrag 2026-11-30)

Claude und Codex konsultieren vor relevanten HTML-/CSS-/Browser-JS-Änderungen die
passende technische Browser-Anleitung; HANDOFF, Projektkontext, ggf. Graphify und
Next.js-Dokumentation gehen der Umsetzung voraus. Einstieg/Abgrenzung:
`docs/modern-web-guidance.md`, Projektskill unter `.agents/skills/modern-web-guidance/`
mit Claude-Einstieg unter `.claude/skills/modern-web-guidance/`.
Nur `node werkzeuge/modern_web_guidance.mjs` benutzen: Telemetrie/Logging aus,
Netz gesperrt, kein Projektscan. Hauskomponenten, utilitärer Stil, CSS-Dateigrenzen,
Kanban-Animationen und Browserverträglichkeit bleiben maßgeblich; Guide-Beispiele
geben keine neuen Pakete/Polyfills, Typ-`any`, experimentellen APIs oder
KI-/Modellwechsel frei. Kein pauschaler Modernisierungsauftrag durch Installation.

## Graphify nur bei Bedarf (Nutzerauftrag 2026-11-30, geändert 2026-12-07 Q630)

Die lokale Codekarte ist ein optionales Werkzeug für echte Architekturfragen über
mehrere Dateien (Q630: keine Pflicht zum Abfragen oder Aktualisieren; Recherche
`.pruefung/graphify-recherche.md`). Wer sie nutzt, baut sie direkt davor mit dem
dokumentierten Befehl neu (~96 s), damit sie nie veraltet ist; sonst Textsuche. Anleitung: `docs/graphify.md`;
Claude-Skill: `.claude/skills/graphify/SKILL.md` (verweist nur auf `docs/graphify.md`;
die Upstream-Anleitung `.agents/skills/graphify/` gilt für Claude nicht, Nutzer 2026-12-01).
Einfache Textsuchen bleiben direkt möglich.
Fehlenden/veralteten Graph benennen und sicher neu erstellen. Ausschließlich
den dokumentierten Code-Aktualisierungsbefehl verwenden: keine breiten Scans,
Dokumenten-/Medien-KI, API-Schlüsselprüfung, Cloud-Verbindung oder Hooks.
HANDOFF, Quellcode, Tests und bestehende Schutz-/Freigaberegeln bleiben maßgeblich.

## Verbindliche gemeinsame Sitzungsübergabe (Nutzerauftrag 2026-11-30)

Gilt **ab sofort für die aktuelle und alle künftigen Sitzungen**, für Claude Code, Codex und andere Coding-Agenten, werkzeugunabhängig. Gemeinsame Datei: **`HANDOFF.md` im Projektstamm dieses Checkouts**. Bestehende Anweisungen bleiben erhalten; diese Ergänzung präzisiert die erste Lektüre und die fortlaufende Zustandspflege.

- **Zuerst lesen:** Zu Beginn jeder Sitzung, nach `/clear`, `/compact`, Kontextreset oder Wechsel des Agenten `HANDOFF.md` vollständig lesen, bevor weitere Projektarbeit erfolgt. Fehlt sie, aus zugänglichen erlaubten Quellen mit allen sechs Pflichtabschnitten erstellen; Unbekanntes als offen kennzeichnen. Danach nichts weiter vorab lesen: STATUS, Fragenprotokoll, Entscheidungen, Pläne und Agentenprotokoll nur gezielt (Suche nach Abschnitt oder Q-Nummer), wenn die Aufgabe sie braucht (Q583). Nicht auf Chatverlauf/automatische Verdichtung vertrauen und den Nutzer nie bereits dokumentierte Angaben wiederholen lassen.
- **Stand prüfen:** Ziele, Anforderungen, Implementierungsstand, Entscheidungen, Fehlversuche und Restarbeit aus der Übergabe rekonstruieren, mit relevantem Code sowie Git-Zweig/Arbeitsbaum vergleichen und Widersprüche klären/korrigieren. Tatsächlicher Code bestimmt den Stand, die neueste explizite Nutzeranweisung die Anforderung. Übergabetext allein bestätigt weder Tests noch Freigaben. Geheimnis-/Datenschutz-/Historiengrenzen bleiben auch beim Abgleich bestehen.
- **Gezielt fortsetzen:** Den dokumentierten nächsten bereits autorisierten Schritt aufnehmen, außer der Nutzer gibt etwas anderes vor. Keine erneute Startfrage für eine laufende Freigabe nach Reset/Agentenwechsel; neue Pakete und Haltepunkte weiterhin nach bestehenden Regeln behandeln.
- **Sofort aktualisieren:** `HANDOFF.md` nach **jedem wesentlichen Arbeitsschritt** pflegen: erledigte Implementierung, Anlage/Änderung/Löschung relevanter Dateien, technische/architektonische Entscheidung, Test oder Validierung mit Ergebnis, entdeckter Fehler/Blocker, erfolgloser Lösungsversuch, neue Nutzeranforderung/-grenze, Planänderung, Abschluss oder Abbruch. Ein Schritt ist erst samt Dokumentation vollständig. Nicht bis Sitzungsende/Kontextknappheit oder Nutzererinnerung warten. **Vor jeder finalen Antwort** die gesamte Übergabe auf Richtigkeit und Vollständigkeit prüfen und aktualisieren.
- **Sechs Pflichtabschnitte:** `1. The Goal` (Projektziel/aktueller Auftrag, Anforderungen/Präferenzen/Grenzen, Ergebnis/Abnahmekriterien), `2. Where We Are Right Now` (erledigt/laufend/offen, Fehler/Blocker/Fragen, Prüfstatus), `3. Files Being Worked On` (genaue relative Pfade, Zweck/Stand, relevante Funktionen/Komponenten/Abhängigkeiten), `4. What Changed` (Änderungen, Entscheidungen/Gründe, geänderte Anforderungen/Annahmen/Pläne, verifizierte Ergebnisse), `5. What Was Tried and Failed` (Ansätze, Ursachen/Fehlermeldungen, Lehren, nicht ohne neue Umstände wiederholen), `6. What Comes Next` (genaue nächste Aktion, priorisierte Restarbeit, Prüfungen, Voraussetzungen, Definition von fertig).
- **Kompakt und überprüfbar:** Zeitstempel mit Zeitzone, aktueller Git-Zweig, letzter Agent. Ohne Gesprächskontext verständlich; verifiziert, angenommen und geplant sauber unterscheiden. Wichtige explizite Anforderungen/Entscheidungen und deren Gründe bewahren, veraltete Angaben konsolidieren statt ein endloses chronologisches Log führen. Genaue Pfade/Befehle/Fehler nur ohne private Daten oder Geheimnisse; nie Zugangsdaten, Passwörter, Schlüssel oder Tokens speichern. Keine ungeprüfte Arbeit als erledigt ausgeben.
- **Weiche Obergrenze 20.000 Zeichen (Nutzer 2026-12-05, Q525: „20k Zeichen, aber nur, wenn du sicher bist, dass trotzdem alle relevanten Daten weitergegeben werden“):** **Durchgesetzt per Test `tests/test_doku_budget.py` (Q583): HANDOFF.md ≤ 25.000, `docs/STATUS.md` ≤ 90.000 Zeichen; die Python-Suite läuft vor jedem Hochladen und auf GitHub.** **Puffer (Nutzer 2026-12-07, Q626/Q627: „Beim Clear vorbereiten, aber z.b. nicht bei 21k Zeichen in Handoff sondern erst ab 25k“):** Erst über 25.000 (HANDOFF) bzw. 90.000 (STATUS) wird gekürzt, und zwar im Schritt „Clear vorbereiten“ (nie mitten in einer Aufgabe) bis unter 20.000 bzw. 80.000. Überschuss von STATUS wortgleich nach `docs/status-archiv.md`. Wird die Grenze überschritten, zuerst erledigte oder überholte Blöcke **wortgleich** nach `docs/handoff-archiv.md` verschieben (neueste oben), nie kürzen oder umformulieren. In `HANDOFF.md` bleiben immer: laufende Aufgaben mit Ergebnis-Pfad und Neustart, jedes offene To-do, jeder Halte-Punkt, jedes „nicht geprüft“, offene Nutzerfragen und dauerhafte Arbeitsregeln (ggf. als Einzeiler mit Archiv-Verweis). Reicht das nicht, darf die Grenze überschritten werden; Vollständigkeit geht vor Kürze. Nach dem Verschieben prüfen, dass jede entfernte Zeile im Archiv steht.
- **Zusätzliches Arbeitsgedächtnis:** Anforderungen/Arbeitsweise bleiben hier geregelt; `HANDOFF.md` verdichtet den aktuellen Zustand, ersetzt keine Freigabe und keine Detailpflege in STATUS, Entscheidungen, Fragenprotokoll, Plan oder Agentenprotokoll. Details verlinken, Testzahlen weiterhin nur im Agentenprotokoll. Beide Agenten pflegen dieselbe Datei selbst, ohne speziellen Hook, Plugin oder sonstigen Automatismus. Alte Startanweisungen unten gelten nach der zuerst zu lesenden Übergabe.

Claude Code liest diese Datei zu Beginn jeder Sitzung. Sie ist zusammen mit `docs/anforderungen.md` (Abschnitte 4–6, wortgleich ausgelagert, Q529) die **einzige Quelle für Anforderungen und Arbeitsweise**. Widerspricht eine spätere Anweisung im Chat dieser Datei, gilt der Chat. Ändert eine Entscheidung etwas hier oder dort, wird die betroffene Datei nach Rückfrage angepasst, damit sie nie veraltet oder widersprüchlich ist.

---

## 1. Wer ich bin und was das für dich heißt

- Ich bin **kompletter Programmier-Anfänger**. Ich kann Code nicht prüfen und kenne weder Git noch Terminal.
  - Sag mir bei jedem Schritt, **was ich selbst tun muss**: einfache Sprache, nummerierte Schritte.
  - Erkläre jeden Fachbegriff beim ersten Auftauchen in einem Satz.
  - Triff keine stillen Annahmen. Hat eine Entscheidung zwei vernünftige Antworten, frag mich.
  - **Frag vorher**, bevor du etwas Unumkehrbares tust (Daten löschen, Datenbank umbauen, Historie umschreiben, veröffentlichen), und sag, was passiert.
- Ich wohne in **München**. Die Jobsuche dreht sich vor allem um München und Umgebung sowie Remote.
- Ich arbeite beruflich im Finanzsektor. Das Projekt ist **privat**. Firmen- und Kundendaten aus meinem Job kommen nicht hinein.
- Antworte auf Deutsch: kurz und handlungsorientiert. Rückfragen, Risiken und meine To-dos trotzdem immer nennen.
- **Alles in diesem Projekt soll schlank sein:** wenige Dateien, keine doppelten Angaben, nichts „für später“.

---

## 2. Ziel

Eine eigene Website zur Jobsuche, die besser filtert als Stepstone, Indeed, LinkedIn oder Glassdoor.
- Die Stellen kommen direkt von den **offiziellen Karriereseiten** der Firmen, die auf ausgewählten **seriösen Ranking-Listen** stehen (Abschnitt 4.8). Dazu kommen **Zusatzfirmen**, die jeder Nutzer selbst einträgt (Phase 4, Entscheidung 2026-11-12). Ausbauziel sind rund 1000 Firmen.
- Dazu kommt ein **persönlicher Bewerbungs-Tracker**.
- **Nur Stellen, die ein Studium voraussetzen** (Entscheidung 2026-11-09). Andere Stellen werden gar nicht gespeichert.
  - Stufe 1, sofort per Regeln: Titel eindeutig nicht-akademischer Berufe fliegen beim Abrufen raus (z. B. Warenverräumer, Reinigungskraft, Filialleitung, Mechatroniker, Fahrer).
  - Stufe 2, mit dem Groq-Paket: Groq stuft jede Anzeige ein: Studium „ja“, „nein“ oder „unklar“ und Tätigkeit „anspruchsvoll“ oder „einfach“. Sichtbar bleiben „ja“ und „unklar“; „nein“ wird vorerst **ausgeblendet statt gelöscht**, bis die Prestige-Bewertung steht (Entscheidung 2026-11-12).
  - **Ausnahme Whitelist (Q45–Q47, ersetzt die frühere Prestige-Regel):** Bei Firmen auf der Whitelist wird keine Stelle wegen „Studium: nein“ ausgeblendet, auch einfache Tätigkeiten nicht. Der Admin pflegt sie per Häkchen auf der Konto-Seite (sofort wirksam); Prestige-Listen ergänzen sie automatisch, die Häkchen haben Vorrang.
- Freunde bekommen später eigene Konten.

Wichtigste Filter, in dieser Reihenfolge:
1. Liste (aus welchem Ranking die Firma stammt)
2. Unternehmensgröße
3. Kategorie des Unternehmens
4. alle weiteren Filter (Abschnitt 4.1)

---

## 3. Harte Anforderungen (nicht verhandelbar)

1. **Kostenlos.** Keine Dienste, die Geld kosten oder eine Kreditkarte verlangen, ohne meine ausdrückliche Zustimmung. Grenzen von Gratis-Tarifen nennst du mir, bevor wir uns festlegen.
2. **Keine API-Kosten für KI.**
   - KI im laufenden Betrieb ist erlaubt, nur auf zwei Wegen (Stand 2026-11-09):
     - **Öffentliche Stellenanzeigen zusammenfassen:** Groq im Gratis-Tarif (nur `gpt-oss-120b`; nur gute Modelle, kein Ausweichen auf kleinere; Rest am nächsten Tag; Entscheidung 2026-11-13, Llama 70B gibt es nicht mehr; **vorläufige Ausnahme Q685, 2026-12-08:** die Titel-Vorprüfung fragt zuerst `gpt-oss-20b`, ein „nein“ gilt nur, wenn `gpt-oss-120b` es bestätigt („lieber zu viele reinnehmen, als wichtige auszusortieren“); eine dauerhafte Lösung für den Groq-Stau steht aus; **Q695, 2026-12-08:** ist Groq erschöpft oder weg, wertet dasselbe `gpt-oss-120b` bei Cloudflare Workers AI im Gratis-Kontingent weiter (10.000 Neurons/Tag, ohne Kreditkarte, Secrets `CLOUDFLARE_ACCOUNT_ID`/`CLOUDFLARE_API_TOKEN`), ebenfalls nur öffentliche Anzeigentexte; Plan `docs/plans/2026-12-08-groq-stau-p89-entwurf.md`), Secret `GROQ_API_KEY`. An Groq gehen **nur Anzeigentexte**, nie persönliche Daten. Ist das Tageslimit erreicht, folgt der Rest am nächsten Tag. Kein Ausweichen auf Claude.
     - **Alles mit persönlichen Daten** (Lebenslauf-Abgleich, CV-Empfehlung, Anschreiben): nur über meinen Claude-Abo-Token (`claude setup-token`, in GitHub Actions als Secret `CLAUDE_CODE_OAUTH_TOKEN`). CV-Daten gehen ausdrücklich **nicht** an Mistral (Entscheidung 2026-11-17, Q15); Mistral ist nur Kandidat der Phase-4-Prüfung für öffentliche Anzeigentexte.
   - Es gibt keine Ausweichlösung. GitHub Models wurde am 30.07.2026 abgeschaltet.
   - Ist das Kontingent erschöpft, wird der Rest in der nächsten Nacht ausgewertet.
   - **Nie ein kostenpflichtiger API-Schlüssel.**
3. **Zuverlässig und dauerhaft.** Daten dürfen nicht verloren gehen. Ich will mein Konto nicht neu anlegen und Verbindungen nicht ständig neu herstellen.
   - Prüfe bei jedem Gratis-Dienst **anhand der aktuellen offiziellen Doku**, ob es Löschfristen gibt, ob bei Inaktivität pausiert wird und ob Tokens ablaufen. Verlass dich nicht auf Vorwissen.
   - Bekannte Fallen:
     - Geplante GitHub-Actions-Workflows in öffentlichen Repos werden nach 60 Tagen ohne Repo-Aktivität abgeschaltet.
     - Google-OAuth-Apps im Status „Testing“ verlieren die Freigabe nach 7 Tagen.
     - Gratis-Datenbanken werden je nach Anbieter bei Inaktivität pausiert.
   - Von Anfang an gibt es ein **Backup** (Datenexport in eine Datei) und eine kurze Anleitung zum Wiederherstellen.
4. **Tokensparend.**
   - Das Scraping läuft als normales Programm ohne KI.
   - KI nur dort, wo Regeln nicht reichen.
   - Jede Stelle wird höchstens einmal ausgewertet, und nur neu, wenn sich ihr Text ändert. Die kurze Titel-Vorprüfung in Bündeln zählt nicht als Auswertung (Q444, 2026-12-03).
   - Auch in unserer Zusammenarbeit: kurze Zusammenfassungen, Status in Dateien (Abschnitt 8).
5. **Legal und fair scrapen.**
   - Nur offizielle Karriereseiten bzw. deren Bewerbermanagement-Systeme. **Kein** Scraping von Stepstone, LinkedIn, Indeed, Glassdoor, kununu o. Ä.
   - `robots.txt` respektieren, höchstens 1 Anfrage pro Sekunde und Domain, eindeutiger User-Agent.
   - Keine Logins und keine CAPTCHAs umgehen.
   - Firmen, die das Abrufen erkennbar nicht wollen, werden markiert und übersprungen.
6. **Datenschutz.**
   - Hosting in der EU, sobald Freunde Daten ablegen.
   - Jeder sieht nur seine eigenen Daten. Das wird serverseitig erzwungen.
   - Passwörter speichern wir nie selbst, sondern nutzen einen etablierten Login-Dienst.
   - Google-Zugriffe nur lesend und minimal. Google-Tokens werden verschlüsselt gespeichert.
   - Jeder Nutzer kann seine Daten exportieren und sein Konto löschen.
7. **Keine Geheimnisse im Repo.**
   - Schlüssel und Tokens gehören in `.env` (steht in `.gitignore`) oder in GitHub Secrets.
   - Prüfe vor jedem Commit, dass keine Geheimnisse im Commit landen.
   - Sag mir, wo ich einen Schlüssel eintragen muss.
8. **Mich persönlich nie gefährden** (Nutzer 2026-11-25, Q293: „In Zukunft musst du jegliche derartige Risiken extra untersuchen und nie wieder übersehen.“).
   - Vor jeder Handlung, die etwas nach außen schickt (Abrufe, Abfragen, Mails, Anmeldungen, KI-Aufrufe, Uploads), prüfst und nennst du ausdrücklich, ob sie mich persönlich treffen kann: meine eigene Internetverbindung (IP-Adresse), meine Konten (LinkedIn, XING, StepStone, Google, GitHub, Claude), mein Kontingent und Kosten, was unter meinem Namen oder meiner Adresse sichtbar wird. Bei einem Risiko: erst fragen, dann handeln.
   - **Nie Live-Abrufe von meinem Computer:** Scraping, Abnahmen, Diagnosen, Proben gegen echte Firmenseiten und Massenabfragen an öffentliche Dienste laufen nur auf GitHub Actions. Sperren gelten meist je IP-Adresse und würden sonst mich selbst aussperren (Anlass: 2026-11-24 antworteten nach vielen lokalen Erkundungen mehrere Firmen mit 403).

---

## 4. Funktionsumfang (Zielbild)

**Abschnitte 4–6 stehen wortgleich in `docs/anforderungen.md` (Q529, 2026-12-04).** Lese-Auslöser: vor jedem Design, Plan, Bau oder Umbau eines Features, vor der Kontrollfrage „Ist alles geklärt?“ (Abschnitt 7), vor jeder Frage an den Nutzer zu Funktionen oder Umfang und bei jedem Verweis auf Abschnitt 4, 5 oder 6 (auch „CLAUDE.md 4.x“ in Code und Doku): `docs/anforderungen.md` vollständig lesen.

Inhalt: 4.1 Filter der Jobsuche, 4.2 KI-Auswertung der Anzeigen, 4.3 Selbstreparatur, 4.4 Bewerbungs-Tracker, 4.5 Dokumente und Vorlagen, 4.6 Konten für mich und Freunde, 4.7 Gmail und Google Kalender, 4.8 Ranking-Listen.

---

## 5. Architektur

Steht in `docs/anforderungen.md` Abschnitt 5 (heutiger Betrieb, Zielbild mit Gratis-Grenzen, Backup, Tabellen).

---

## 6. Phasen

Steht in `docs/anforderungen.md` Abschnitt 6 (Reihenfolge, Phasen 0–6, Backlog).

---

## 7. Arbeitsweise

**Installierte Skills:**

| Skill | Wofür |
|---|---|
| **Superpowers** | Hauptmethode für Planen, Umsetzen in kleinen Schritten, Testen und Fehlersuche |
| **grill-me / grilling** | Anforderungen klären, bevor geplant wird. Die übrigen Matt-Pocock-Skills nicht verwenden. |
| **Karpathy** | nachfragen statt annehmen, einfache Lösungen, nur Nötiges ändern |
| **Ponytail** | Code klein halten; nach größeren Änderungen `/ponytail-review` |
| **Graphify** | Optionale lokale Codekarte, nur bei Bedarf und dann direkt vorher neu bauen (Q630); Befehl in `docs/graphify.md`. |
| **Modern Web Guidance** | Technische Browser-/Kompatibilitätsreferenz vor relevanten UI-Änderungen, sicher lokal und nach Projektvorrang (`docs/modern-web-guidance.md`). |
| **I have ADHD** | kurzer, handlungsorientierter Antwortstil |
| **webapp-testing** (Anthropic) | **Standard zum Testen der Website** (Entscheidung 2026-11-12): wiederholbare Klicktest-Skripte in Python mit Prüfungen, Wegwerf-Konto `…@example.com` und Abgleich in der Datenbank. Läuft mit dem installierten Chrome (`channel="chrome"`). |
| **playwright-cli** (Microsoft) | Nur zum schnellen Nachsehen und Nachstellen eines gemeldeten Fehlers, Schritt für Schritt. Immer aus einem Ordner außerhalb des Repos starten; sein Arbeitsordner `.playwright-cli/` steht in `.gitignore`. |

**Nicht installiert:** Firecrawl. Playwright ist nur zum Testen der Website installiert; im Scraper gilt weiter Abschnitt 9.
- Firecrawl nur nach meiner Zustimmung, weil es Guthaben kostet.
- Für Recherchen nutzt du die eingebaute Websuche.

**Ablauf pro Phase:**
1. **Klären** mit grill-me
2. **Planen:** Der Plan liegt in `docs/plans/<datum>-<thema>.md`, in Schritten, die jeder für sich testbar sind.
3. **Freigabe:** Ich bestätige den Plan, bevor Code entsteht.
4. **Umsetzen:** mit Helfern; jeder Schritt wird gebaut, geprüft, getestet und committet.
5. **Prüfen:** Tests, bei Website-Änderungen durchklicken, `/ponytail-review`. Beim Testen: **Screenshots nur bei fehlgeschlagenen Prüfungen.**
6. **Abschluss:** `docs/STATUS.md` aktualisieren, bei Bedarf auch diese Datei. Mir in wenigen Sätzen sagen, was jetzt geht und was ich tun muss.

**Kontrollfrage „Ist alles geklärt?“ (Nutzeranweisung 2026-11-19):** „Bevor jede Phase abgeschlossen ist, musst du vor dem Hochladen dir diese Frage selbst stellen und alle Fragen ableiten, die zusätzlich geklärt werden sollten.“ Das gilt für Design und Plan jeder Phase sowie vor dem Hochladen ihrer Ergebnisse. Prüfe dafür nicht nur gegen das Besprochene, sondern gegen alle Quellen: diese Datei (vor allem Abschnitt 3), `docs/anforderungen.md` (vor allem Abschnitte 4 und 6; vorher vollständig lesen), das Design, `docs/fragen-und-antworten.md` und `docs/ENTSCHEIDUNGEN.md`. Jede Anforderung muss im Plan umgesetzt oder ausdrücklich als Nicht-Ziel genannt sein. Stille eigene Entscheidungen, die ändern, was ich sehe oder bekomme, werden zu Fragen an mich. Diese Fragen stellst du, bevor hochgeladen wird; rein technische Entscheidungen nennst du als Liste. Anlass: In Phase 6 fehlte „Wichtige Punkte nach Bedeutung“ aus Abschnitt 6, und der Download von Chromes Modell war ungefragt festgelegt (Q105, Q106).

**Arbeit anderer KI-Agenten prüfen (Entscheidung 2026-11-14):** Andere Agenten (z. B. Codex) folgen `AGENTS.md` und tragen jede Sitzung in `docs/agenten-protokoll.md` ein; ihre Commits enden mit `Agent: <Name>`. Zu Beginn **jeder** Sitzung prüfst du: neue Einträge im Protokoll und `git log --grep "Agent:"` seit dem letzten Prüfvermerk. Gibt es Neues, liest du die Diffs, lässt die Tests laufen, prüfst die Regeln (Verbote, Dokumentation, Plan) und schreibst einen Prüfvermerk unter den Eintrag; Probleme meldest du mir, bevor weitergearbeitet wird.

**Selbstständig arbeiten (Nutzer 2026-12-05, Q527/Q528: „Es geht mir eigentlich nur darum, dass du autonomer arbeiten kannst ohne dauernd so viel Input von mir zu brauchen“):**
- Claude arbeitet ohne Rückfrage durch: nach Start und nach jedem erledigten Schritt den nächsten freigegebenen Schritt aus `HANDOFF.md`; ist ein Paket am Halte-Punkt, darf Claude das **nächste Paket der Warteschlange lokal bauen und prüfen, wenn dessen Plan bereits vom Nutzer freigegeben ist** (Q527). Neue Entwürfe/Pläne brauchen weiter die Freigabe.
- Voneinander unabhängige Aufgaben (keine gemeinsamen Dateien, Ports, Server) startet Claude von selbst parallel als Helfer (Modell je Aufgabe wählen); jedes Helfer-Ergebnis prüft Claude selbst nach, bevor es weitergeht.
- **Nur hier anhalten:** Hochladen/Merge/Veröffentlichung, Migration live, echte Läufe/Abrufe, Kosten, alles Unumkehrbare (jeweils Klick-OK); 🛑 Halte-Punkte; Entscheidungen, die ändern, was der Nutzer sieht oder bekommt; Pläne ohne Freigabe.
- **Fragen gesammelt (Q528):** Entscheidungsfragen während der Arbeit nicht sofort stellen; an allem Unabhängigen weiterarbeiten und die Fragen gebündelt am Ende einer Runde stellen, jede einzeln als Klickfrage. Ausnahme: ohne Antwort ist gar nichts mehr sinnvoll zu tun.

**Läufe-Regelwerk (Nutzer 2026-12-09, Q760; Entwurf `docs/superpowers/specs/2026-12-09-laeufe-regelwerk-design.md` 6.6):** Vor jeder Klickfrage, die einen echten Lauf startet oder einen geänderten Lauf veröffentlicht: Steckbrief in `docs/laeufe.yml` vollständig, Ausfalltests vorhanden, `tests/test_lauf_steckbrief.py` grün; die Frage nennt „Steckbrief geprüft: Dienste …, Ausfälle …, Grenzen …“. Nach jedem unerwarteten Lauf-Ausgang erst Steckbrief und Test ergänzen, dann den Code ändern.

**Ortsfilter (Q1134, 2026-12-30):** Jede gemeldete falsche Stelle kommt zuerst als Zeile in `tests/fixtures/orte_beispiele.csv`; vor jeder Änderung am Ortsfilter läuft die Ort-Probe mit „alle“.

**Wächter-Ergebnis zu Sitzungsbeginn (Gesamtplan 2026-12-09 Abschnitt 1.3, Q772):** Zu Beginn jeder Sitzung die letzten Läufe von `waechter.yml` im öffentlichen und im privaten Repo lesen (`gh run list` / `gh run view --log`) und die Befunde bearbeiten; das ersetzt die technischen Telegram-Meldungen (Q765, E1).

**Codex-Warteschlange (Nutzerwunsch 2026-11-18):** Freigegebene Pläne trägst du in `docs/codex-warteschlange.md` ein (Reihenfolge, Plan, Halte-Punkt) und hältst den Status aktuell. Codex schlägt zu Sitzungsbeginn den obersten offenen Eintrag vor; ein „okay“ des Nutzers gibt genau diesen Eintrag bis zum nächsten 🛑 frei (`AGENTS.md` Abschnitt 0).

**Alle Fragen und Antworten dokumentieren (Nutzeranweisung 2026-11-17, gekürzt nach Q17):** Jede Frage im Projekt – vom Nutzer oder von einem Agenten, auch Rück-, Status- und Freigabefragen – wird beim Stellen mit Datum, Kennung, Empfehlung und Antwortoptionen im passenden Protokoll festgehalten, die Antwort und spätere Präzisierungen werden im Wortlaut ergänzt, ohne frühere Fassungen zu überschreiben. Empfehlungen, vorausgewählte Optionen oder Schweigen sind keine Antwort; Entscheidungen, Empfehlungen und offene Punkte bleiben getrennt und werden zusätzlich in `docs/ENTSCHEIDUNGEN.md` bzw. `docs/STATUS.md` nachgeführt. Einstieg ist `docs/fragen-und-antworten.md`: vor jeder neuen Frage dort nachsehen und nichts erneut abfragen, keine Geheimnisse oder persönlichen Daten aufnehmen (Schwärzungen kennzeichnen) und fehlenden historischen Wortlaut als Lücke benennen statt ihn zu erfinden.

**Bei Fehlern:** Ich beschreibe, was passiert ist, oder kopiere die Meldung. Du suchst systematisch die Ursache, bevor du etwas änderst, und erklärst sie mir in einem Satz.

**Hochladen auf GitHub** (Push) und das Übernehmen in `main` (Merge) nur nach meiner Zustimmung. Die Zustimmung zum Merge gebe ich per Klick-Frage im Chat; danach übernimmt Claude den PR selbst mit `gh` (Q449, 2026-12-03). Reparatur-PRs der Claude Code Action merged nie die Action selbst.

---

## 8. Projekt-Gedächtnis

- `docs/STATUS.md`: nur offene Punkte (Nutzer-To-dos, Prüfpunkte, Backlog), Grenze 90.000 Zeichen, dann bis unter 80.000 kürzen (Q584, Q626); Historie in `docs/status-archiv.md`. **Nicht vorab lesen, nur gezielt** (Q583).
- `docs/anforderungen.md`: Abschnitte 4–6 (Funktionsumfang, Architektur, Phasen); Lese-Auslöser in Abschnitt 4 oben.
- `docs/ENTSCHEIDUNGEN.md`: jede Entscheidung mit Datum und einem Satz Begründung.
- `docs/fragen-und-antworten.md`: projektweiter Einstieg zu allen Fragen-/Antwortprotokollen und offenen Fragen. **Nicht vorab lesen**; vor jeder neuen Frage gezielt nach Thema/Q-Nummer durchsuchen (neueste oben), damit nichts doppelt gefragt wird (Q583).
- `docs/plans/`: die Pläne; abgeschlossene Codex-Pakete gesammelt in `docs/plans/2026-11-16-codex-pakete.md`.
- `docs/phasen-vorarbeit.md`: Vorarbeit und offene To-dos für Phase 3–5.
- `docs/agenten-protokoll.md`: Sitzungen anderer Agenten und alle Testzahlen.
- `data/kategorien.md`: die feste Kategorienliste.

---

## 9. Scraping-Strategie (Reihenfolge einhalten)

1. **Öffentliche Schnittstelle des Bewerbermanagement-Systems (ATS),** z. B. Greenhouse, Ashby, Personio, Lever, SmartRecruiters oder Workday. Pro ATS-Typ gibt es **einen** wiederverwendbaren Adapter. `ats_typ` und `ats_id` stehen in `data/companies.csv`.
2. **Statisches HTML** parsen.
3. **Playwright,** nur wenn die Stellen erst nach JavaScript erscheinen.
4. **Firecrawl,** nur als letzter Ausweg und nur nach meiner Zustimmung, mit einer Schätzung des monatlichen Verbrauchs.

Dazu gilt:
- Für **offene Stellen** wird der vollständige Anzeigentext gespeichert. Er wird für den Snapshot, den Hash und die KI-Auswertung gebraucht.
- **Geschlossene Stellen:**
  - Gibt es dazu eine Bewerbung (auch „Gemerkt“), bleibt die Stelle vollständig erhalten.
  - Bei allen anderen wird der Text sofort gelöscht und die Stelle ausgeblendet. Es bleibt nur eine Mini-Notiz mit Firma, Titel, erstmals und zuletzt gesehen. Sie hält das echte Erstdatum fest, falls die Anzeige wieder auftaucht.
- Jeder neue Adapter wird an mindestens 2 echten Firmen getestet. Du zeigst mir die Anzahl der Stellen und 3 Beispieltitel.

---

## 10. Code- und Repo-Regeln

- Python für Scraper und Skripte, mit möglichst wenigen Abhängigkeiten. Bevor ein fremdes Paket dazukommt, sag kurz, wofür es gebraucht wird und ob es gepflegt wird.
- Kleine, verständliche Dateien. Keine Abstraktionen auf Vorrat.
- Tests für jeden Adapter, mit gespeicherten Beispielantworten statt Internetzugriff.
- Kleine Commits mit deutscher Nachricht. Kein Force-Push, die Historie wird nicht umgeschrieben.
- Keine neuen kostenpflichtigen Dienste und keine neuen Konten bei Drittanbietern ohne meine Zustimmung.

## 11. Wann eine Aufgabe fertig ist

- Du hast es selbst ausgeführt und getestet. „Sollte funktionieren“ reicht nicht.
- Die Tests sind grün.
- Es sind keine Geheimnisse im Code.
- `docs/STATUS.md` ist aktuell.
- Du hast mir gesagt, was jetzt geht, was ich tun muss und was der nächste Schritt ist.
