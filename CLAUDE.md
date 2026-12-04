# CLAUDE.md – Projekt „Jobsuche“

## Modern Web Guidance gezielt nutzen (Nutzerauftrag 2026-11-30)

Claude und Codex konsultieren vor relevanten HTML-/CSS-/Browser-JS-Änderungen die
passende technische Browser-Anleitung; HANDOFF, Projektkontext, Graphify und
Next.js-Dokumentation gehen der Umsetzung voraus. Einstieg/Abgrenzung:
`docs/modern-web-guidance.md`, Projektskill unter `.agents/skills/modern-web-guidance/`
mit Claude-Einstieg unter `.claude/skills/modern-web-guidance/`.
Nur `node werkzeuge/modern_web_guidance.mjs` benutzen: Telemetrie/Logging aus,
Netz gesperrt, kein Projektscan. Hauskomponenten, utilitärer Stil, CSS-Dateigrenzen,
Kanban-Animationen und Browserverträglichkeit bleiben maßgeblich; Guide-Beispiele
geben keine neuen Pakete/Polyfills, Typ-`any`, experimentellen APIs oder
KI-/Modellwechsel frei. Kein pauschaler Modernisierungsauftrag durch Installation.

## Graphify verbindlich nutzen (Nutzerauftrag 2026-11-30)

Claude und Codex nutzen dieselbe lokale Codekarte für Architekturfragen,
Dateibeziehungen und Änderungsfolgen über mehrere Dateien. Vor größeren
Codeänderungen den Graph gezielt abfragen, betroffene Quellen lesen und nach
relevanten Änderungen sicher aktualisieren. Anleitung: `docs/graphify.md`;
Claude-Skill: `.claude/skills/graphify/SKILL.md` (verweist nur auf `docs/graphify.md`;
die Upstream-Anleitung `.agents/skills/graphify/` gilt für Claude nicht, Nutzer 2026-12-01).
Einfache Textsuchen bleiben direkt möglich.
Fehlenden/veralteten Graph benennen und sicher neu erstellen. Ausschließlich
den dokumentierten Code-Aktualisierungsbefehl verwenden: keine breiten Scans,
Dokumenten-/Medien-KI, API-Schlüsselprüfung, Cloud-Verbindung oder Hooks.
HANDOFF, Quellcode, Tests und bestehende Schutz-/Freigaberegeln bleiben maßgeblich.

## Verbindliche gemeinsame Sitzungsübergabe (Nutzerauftrag 2026-11-30)

Gilt **ab sofort für die aktuelle und alle künftigen Sitzungen**, für Claude Code, Codex und andere Coding-Agenten, werkzeugunabhängig. Gemeinsame Datei: **`HANDOFF.md` im Projektstamm dieses Checkouts**. Bestehende Anweisungen bleiben erhalten; diese Ergänzung präzisiert die erste Lektüre und die fortlaufende Zustandspflege.

- **Zuerst lesen:** Zu Beginn jeder Sitzung, nach `/clear`, `/compact`, Kontextreset oder Wechsel des Agenten `HANDOFF.md` vollständig lesen, bevor weitere Projektarbeit erfolgt. Fehlt sie, aus zugänglichen erlaubten Quellen mit allen sechs Pflichtabschnitten erstellen; Unbekanntes als offen kennzeichnen. Danach diese Datei und die übrigen vorgeschriebenen Detaildokumente lesen. Nicht auf Chatverlauf/automatische Verdichtung vertrauen und den Nutzer nie bereits dokumentierte Angaben wiederholen lassen.
- **Stand prüfen:** Ziele, Anforderungen, Implementierungsstand, Entscheidungen, Fehlversuche und Restarbeit aus der Übergabe rekonstruieren, mit relevantem Code sowie Git-Zweig/Arbeitsbaum vergleichen und Widersprüche klären/korrigieren. Tatsächlicher Code bestimmt den Stand, die neueste explizite Nutzeranweisung die Anforderung. Übergabetext allein bestätigt weder Tests noch Freigaben. Geheimnis-/Datenschutz-/Historiengrenzen bleiben auch beim Abgleich bestehen.
- **Gezielt fortsetzen:** Den dokumentierten nächsten bereits autorisierten Schritt aufnehmen, außer der Nutzer gibt etwas anderes vor. Keine erneute Startfrage für eine laufende Freigabe nach Reset/Agentenwechsel; neue Pakete und Haltepunkte weiterhin nach bestehenden Regeln behandeln.
- **Sofort aktualisieren:** `HANDOFF.md` nach **jedem wesentlichen Arbeitsschritt** pflegen: erledigte Implementierung, Anlage/Änderung/Löschung relevanter Dateien, technische/architektonische Entscheidung, Test oder Validierung mit Ergebnis, entdeckter Fehler/Blocker, erfolgloser Lösungsversuch, neue Nutzeranforderung/-grenze, Planänderung, Abschluss oder Abbruch. Ein Schritt ist erst samt Dokumentation vollständig. Nicht bis Sitzungsende/Kontextknappheit oder Nutzererinnerung warten. **Vor jeder finalen Antwort** die gesamte Übergabe auf Richtigkeit und Vollständigkeit prüfen und aktualisieren.
- **Sechs Pflichtabschnitte:** `1. The Goal` (Projektziel/aktueller Auftrag, Anforderungen/Präferenzen/Grenzen, Ergebnis/Abnahmekriterien), `2. Where We Are Right Now` (erledigt/laufend/offen, Fehler/Blocker/Fragen, Prüfstatus), `3. Files Being Worked On` (genaue relative Pfade, Zweck/Stand, relevante Funktionen/Komponenten/Abhängigkeiten), `4. What Changed` (Änderungen, Entscheidungen/Gründe, geänderte Anforderungen/Annahmen/Pläne, verifizierte Ergebnisse), `5. What Was Tried and Failed` (Ansätze, Ursachen/Fehlermeldungen, Lehren, nicht ohne neue Umstände wiederholen), `6. What Comes Next` (genaue nächste Aktion, priorisierte Restarbeit, Prüfungen, Voraussetzungen, Definition von fertig).
- **Kompakt und überprüfbar:** Zeitstempel mit Zeitzone, aktueller Git-Zweig, letzter Agent. Ohne Gesprächskontext verständlich; verifiziert, angenommen und geplant sauber unterscheiden. Wichtige explizite Anforderungen/Entscheidungen und deren Gründe bewahren, veraltete Angaben konsolidieren statt ein endloses chronologisches Log führen. Genaue Pfade/Befehle/Fehler nur ohne private Daten oder Geheimnisse; nie Zugangsdaten, Passwörter, Schlüssel oder Tokens speichern. Keine ungeprüfte Arbeit als erledigt ausgeben.
- **Weiche Obergrenze 20.000 Zeichen (Nutzer 2026-12-05, Q525: „20k Zeichen, aber nur, wenn du sicher bist, dass trotzdem alle relevanten Daten weitergegeben werden“):** Wird sie überschritten, zuerst erledigte oder überholte Blöcke **wortgleich** nach `docs/handoff-archiv.md` verschieben (neueste oben), nie kürzen oder umformulieren. In `HANDOFF.md` bleiben immer: laufende Aufgaben mit Ergebnis-Pfad und Neustart, jedes offene To-do, jeder Halte-Punkt, jedes „nicht geprüft“, offene Nutzerfragen und dauerhafte Arbeitsregeln (ggf. als Einzeiler mit Archiv-Verweis). Reicht das nicht, darf die Grenze überschritten werden; Vollständigkeit geht vor Kürze. Nach dem Verschieben prüfen, dass jede entfernte Zeile im Archiv steht.
- **Zusätzliches Arbeitsgedächtnis:** Anforderungen/Arbeitsweise bleiben hier geregelt; `HANDOFF.md` verdichtet den aktuellen Zustand, ersetzt keine Freigabe und keine Detailpflege in STATUS, Entscheidungen, Fragenprotokoll, Plan oder Agentenprotokoll. Details verlinken, Testzahlen weiterhin nur im Agentenprotokoll. Beide Agenten pflegen dieselbe Datei selbst, ohne speziellen Hook, Plugin oder sonstigen Automatismus. Alte Startanweisungen unten gelten nach der zuerst zu lesenden Übergabe.

Claude Code liest diese Datei zu Beginn jeder Sitzung. Sie ist die **einzige Quelle für Anforderungen und Arbeitsweise**. Widerspricht eine spätere Anweisung im Chat dieser Datei, gilt der Chat. Ändert eine Entscheidung etwas hier, wird diese Datei nach Rückfrage angepasst, damit sie nie veraltet oder widersprüchlich ist.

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
     - **Öffentliche Stellenanzeigen zusammenfassen:** Groq im Gratis-Tarif (nur `gpt-oss-120b`; nur gute Modelle, kein Ausweichen auf kleinere; Rest am nächsten Tag; Entscheidung 2026-11-13, Llama 70B gibt es nicht mehr), Secret `GROQ_API_KEY`. An Groq gehen **nur Anzeigentexte**, nie persönliche Daten. Ist das Tageslimit erreicht, folgt der Rest am nächsten Tag. Kein Ausweichen auf Claude.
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

### 4.1 Filter der Jobsuche
- **Unternehmen**
  - Mitarbeiterzahl als frei wählbare Spanne
  - Branche (in der Oberfläche „Branche“, intern `kategorie`)
  - Rolle im Markt
  - Kundenbranche (bei Beratungen)
  - Eigentümerstruktur
  - Unternehmensalter
  - Mindestwert der Arbeitgeberbewertung. Diesen Wert pflege ich selbst pro Firma, weil kununu und Glassdoor das Auslesen verbieten.
  - Liste: das Ranking, aus dem die Firma stammt (erster Filter)
  - Später: Gesellschaft vs. Gruppe, feinere Finanzbranche
- **Rolle**
  - Seniority, abgeleitet aus den Anforderungen der Anzeige
  - Jahre Berufserfahrung
  - Personalverantwortung
  - Funktion (in der Oberfläche „Funktion“, intern `abteilung`/Bereich)
  - geforderter Abschluss (harte Regel, siehe Abschnitt 2)
  - Vertriebsanteil
  - Ausschlusswörter in Titel und Text
  - Später: fachliche Tags
- **Ort und Arbeitsmodell**
  - Umkreis um München
  - Pendelzeit mit ÖPNV ab eigener Haltestelle (Phase 6 Teil 2, DELFI-Fahrplan, Q208)
  - Präsenztage
  - Remote-Gebiet
  - Workation
- **Gehalt und Vertrag**
  - nur Stellen mit Gehaltsangabe
  - Mindestgehalt, normalisiert auf Jahresbrutto
  - Gehaltsschätzung, wenn keine Angabe gemacht ist
  - variable Vergütung
  - Befristung
  - Urlaubstage
- **Qualität der Anzeige**
  - echtes Erstveröffentlichungsdatum (= erstmals gesehen)
  - Ghost-Job-Ampel
  - Abgleich mit der Karriereseite
  - Dubletten zusammenführen
  - Vermittler bzw. Personaldienstleister entschlüsseln
  - Ansprechpartner genannt
  - Bewerbungsweg
- **Suche**
  - exakter Titel-Match
  - eigene Synonymgruppen
  - gespeicherte Suchprofile
  - Sortierung
  - Facetten mit Trefferzahlen
  - Muss- und Soll-Kriterien
  - Passungs-Score aus meinem CV, mit Begründung
  - Skill-Lücken
  - Gehaltsbenchmark
- **Workflow**
  - Sperrliste für Firmen
  - Merkliste: Das sind Bewerbungen im Status „Gemerkt“. Eine eigene Liste gibt es nicht.
  - Notizen
  - Kontakte
  - Nachfass-Erinnerung
  - Später: „gesehen“-Markierung
- **Benachrichtigungen**
  - täglicher Digest mit allem, was seit dem letzten Versand neu ist
  - Sofort-Alarm bei einem Top-Treffer
  - Beobachtung von Wunscharbeitgebern
  - Kanal: Telegram (kein Teams)

### 4.2 KI-Auswertung der Anzeigen
- **Per Regex, ohne KI:** Befristung, Urlaubstage, Gehaltszahlen, Schlagwörter wie „Remote“.
- **Per KI:** Seniority, Präsenztage, normalisiertes Gehalt, Vermittler, Personalverantwortung, Abschluss, Vertriebsanteil, Remote-Gebiet, Workation, variable Vergütung, Ghost-Job-Ampel.
- **Ablauf:** ein nächtlicher Batch-Lauf, nur für neue oder geänderte Stellen. Das Ergebnis ist JSON pro Stelle, gespeichert unter einem Hash des Anzeigentexts.
- **Modell:** Groq im Gratis-Tarif (nur öffentliche Anzeigentexte, Entscheidung 2026-11-09).
- **Passungs-Score und Skill-Lücken** laufen nur über Claude, damit mein CV nicht bei weiteren Anbietern landet (auch nicht bei Mistral, Q15).

### 4.3 Selbstreparatur
- **Erkennen:** Nach jedem Lauf gibt es einen Gesundheitscheck ohne KI. Ein Problem liegt vor, wenn:
  - eine Firma 0 Stellen liefert, obwohl sie in den letzten 7 Tagen welche hatte,
  - die Zahl der Stellen um mehr als 50 % fällt,
  - ein HTTP-, Timeout- oder Parser-Fehler auftritt,
  - Stellen ohne Titel oder Link auftauchen,
  - Firmendaten fehlen oder sich widersprechen.
- **Melden:** Pro Problem entsteht ein GitHub-Issue mit Log, HTML-Schnappschuss und den Trefferzahlen der letzten Tage. Zusätzlich bekomme ich eine Telegram-Nachricht mit Link.
- **Reparieren:**
  - Das Label `scraper-defekt` startet die Claude Code Action mit dem Abo-Token. Claude passt den Adapter an, testet gegen die echte Seite und öffnet einen Pull Request mit der Trefferzahl vorher und nachher.
  - **Ich merge selbst.** Kein Auto-Merge.
  - **Zweite Prüfung Pflicht (Q298, 2026-11-25):** Ein Vorschlag, der Code ändert (`scraper/`, `.github/`, `web/`, `requirements.txt`, `package.json`), wird erst übernommen, nachdem Claude ihn in einer eigenen Prüfung gezielt auf versteckten oder fremden Code untersucht hat (eine präparierte Karriereseite könnte den Reparatur-Lauf sonst zu schädlichem Code verleiten, der danach mit dem Datenbank-Generalschlüssel läuft).
- **Firmendaten:**
  - Das Label `firmendaten-pruefen` startet eine Recherche durch Claude. Der Admin setzt es per Knopf „Firmendaten prüfen lassen“ auf der Stellenseite (Q112, kommt mit 4f; nur Firmen aus der öffentlichen Firmenliste). Das Ergebnis ist ein Wert mit Quelle (Impressum, Geschäftsbericht oder Handelsregister).
  - Der Vorschlag kommt als Pull Request auf `firmen_korrekturen.csv`. Diese Datei hat **immer Vorrang** vor automatischen Werten. Ich kann dort auch selbst Werte eintragen.
- **Protokoll:** Es gibt ein Laufprotokoll pro Lauf und Firma. (Wöchentlicher Kurzbericht gestrichen, Q113, 2026-11-19.)

### 4.4 Bewerbungs-Tracker
Eine Bewerbung entsteht auf einem dieser Wege:
- **Ein Klick aus einem Treffer** der Stellenliste.
- **Link einfügen** in der Bewerbungstabelle. Firma, Titel usw. werden **ohne KI** per Code ermittelt:
  - Bei Links auf Karriereseiten bzw. das ATS fragt der Code die offizielle Schnittstelle ab.
  - Bei Links von LinkedIn, Stepstone o. Ä. liest der Code nur Titel und Firma aus dem Link selbst. Die Seite wird **nicht** geöffnet. Danach sucht er die Stelle in der eigenen Stellenliste und in den gängigen ATS der Firma.
  - Ist nichts erkennbar, gibt es zwei Felder für Firma und Titel.
  - LinkedIn-Links aus Sammlung oder Suche (`currentJobId`) werden zu `linkedin.com/jobs/view/<nummer>/` vereinheitlicht, damit die Dublettenprüfung greift.
  - Optional lässt sich der Anzeigentext einfügen (z. B. am Handy); er landet in `snapshot_text`, falls es keinen Text aus Stellenliste oder ATS gibt.
- **Ein Klick per Browser-Erweiterung** (Ein-Klick-Import, Entscheidungen 2026-11-16/17, Q6/Q7/Q14/Q16): übernimmt die gerade geöffnete Anzeige als „Gemerkt“ ohne Bewerbungsdatum. Reihenfolge Chrome → Edge → Safari → Smartphone → Firefox. **Jobradar öffnet Jobportale (LinkedIn, StepStone, Indeed, XING …) nie selbst; die Erweiterung übernimmt dort nur Adresse und Titel, auf LinkedIn, StepStone und XING gar nichts (Q135/Q137). Nutzer 2026-11-19: „XING und Stepstone darfst du nicht auslesen“ und „Ich möchte mein LinkedIn Konto auf gar keinem Fall riskieren!“ – deshalb auch keine Anleitung, LinkedIn-Anzeigentexte zu kopieren.** Plan `docs/plans/2026-11-16-ein-klick-import.md`.
- **Manuell**, z. B. bei Empfehlung, Headhunter oder nachgetragenen Bewerbungen.
- **Stelle:**
  - Firma, verknüpft mit den Firmendaten
  - Titel, Link, Quelle, Standort, Präsenzmodell
  - Snapshot der Anzeige als Text und PDF
  - Auszug aus Anforderungen und Aufgaben
- **Bewerbung:**
  - Datum, Weg, Referenznummer
  - CV-Version, Anschreiben, Anlagen
- **Gehalt:**
  - Spanne laut Anzeige
  - eigener Wunsch
  - Angebot: fix, variabel, Urlaub, Benefits
  - Vergleich zum aktuellen Gehalt
- **Personen:**
  - Ansprechpartner mit Rolle, E-Mail, Telefon, LinkedIn
  - eigene Kontakte in der Firma
  - Empfehlungsgeber
- **Prozess:**
  - Status mit Verlauf
  - nächster Schritt mit Fälligkeit
  - Interviews: Datum, Format, Teilnehmer, Fragen, Eindruck
  - Case- und Testaufgaben mit Frist
- **Rahmen:** Starttermin, Kündigungsfrist, Referenzen
- **Ergebnis:**
  - Absagegrund, Feedback
  - Grund für ein Zurückziehen
  - Angebot angenommen oder abgelehnt
- **Einschätzung:** Interesse 1–5, Tags, Notizen
- **Status:** Gemerkt → Beworben → Im Gespräch → Angebot → Abgeschlossen (Zusage, Absage, zurückgezogen)
- **Erinnerungen:**
  - Nachfassen: einmal nach 30 Tagen ohne Antwort (einstellbar 7–90, abschaltbar; Q219/Q220), mit Knopf „Mail mit Claude“ (Q218)
  - Antwortfrist bei einem Angebot: Feld „Antwort bis“, Erinnerung 2 Tage vorher, Telegram am Fristtag an den Admin (Q217)
  - Plan: `docs/superpowers/plans/2026-11-19-erinnerungen.md` (Warteschlange Nr. 11c)
  - Markierung „Anzeige offline“, wenn die Stelle einer laufenden Bewerbung verschwindet
- **Ansichten:**
  - Kanban nach Status
  - Liste mit Filtern
  - Archiv mit Volltextsuche
  - Auswertung: Antwortquote, Zeit bis zur Antwort, Quote nach Bewerbungsweg und nach Firmentyp

### 4.5 Dokumente und Vorlagen
- **CV-Versionen** (PDF und Word) mit Name und Datum. Eine Version bleibt erhalten, solange eine Bewerbung auf sie verweist.
- **Reiter „Unterlagen“** (Runde 1, Design `docs/superpowers/specs/2026-11-19-runde1-bewerbungsunterlagen-design.md`, Q157–Q169): Briefkopf, Anschreiben-Vorlagen, CV-Versionen, Anlagen.
- **Anschreiben-Vorlagen** (mehrere, je Nutzer privat; Text einfügen oder Word-Datei hochladen, nur der Text wird übernommen) mit den Platzhaltern `{{firma}}`, `{{stelle}}`, `{{ansprechpartner}}`, `{{anrede}}`, `{{quelle}}` und `{{datum}}`. In der Bewerbung: „PDF herunterladen“ / „Word herunterladen“ (im Browser erzeugt, gleiches Brief-Layout; das PDF wird als Anschreiben der Bewerbung gespeichert), „Mit Claude bearbeiten“ (öffnet das eigene claude.ai mit Vorlage und Anzeige; Claude erstellt die Datei) und „Endfassung hochladen“ (ersetzt das gespeicherte Anschreiben).
- **Anlagen** werden einmal hochgeladen und pro Bewerbung angehakt. Anrede Frau/Herr/ohne am Ansprechpartner.
- **Backlog:** Textbausteine (Q162), Vorlagen zwischen Konten teilen (Q169), KI-Entwurf innerhalb von jobradar (ersetzt durch den Claude-Knopf, Q159).
- Dateien liegen in einem Speicher pro Nutzer. Zugriff gibt es nur über kurzlebige signierte Links.

### 4.6 Konten für mich und Freunde
- **Anmeldung:**
  - Freunde melden sich **nur mit Google** an (Supabase Auth).
  - Ich habe zusätzlich mein bestehendes Konto mit E-Mail und Passwort.
  - Wer sich mit E-Mail anmeldet, bekommt keine Gmail- und Kalender-Anbindung. Ausnahme: der Admin verbindet Google getrennt von der Anmeldung (Phase 3).
- **Zugang:**
  - Ich teile den Link zur Website. Wer sich mit Google anmeldet, ist sofort drin. Es gibt keine Einladungsliste.
  - **Ohne Konto (Entscheidung 2026-11-11, Paket „Öffentlicher Zugang“):** Stellenliste und Stellenseiten sind ohne Anmeldung lesbar, aber nur Liste, Filter und Steckbrief; Anzeigentext, Logos, Ranglisten und alles Persönliche nur angemeldet. Die Datenbank erzwingt das (Migration 007). Nicht auffindbar (noindex), Impressum aus Umgebungsvariablen.
  - Solange die Google-App im Testmodus ist, kommen nur Google-Konten hinein, die ich in der Google Cloud Console als Testnutzer eingetragen habe (höchstens 100).
  - Erst mit eigener Domain wird die App veröffentlicht. Dann kann sich jeder mit dem Link anmelden (siehe Backlog).
- **Größe:** zuerst 1–5 Freunde, perspektivisch bis 20.
- **Datentrennung** auf Datenbankebene (Row Level Security). Getestet wird, dass Person A die Daten von Person B nicht sieht. Das gilt auch für mich als Admin.
- **Gemeinsam genutzt** werden Firmendaten und gescrapte Stellen. Freunde sehen die Stellenliste und ihren eigenen Tracker.
- **Rollen:**
  - Ich bin Admin, mit **zwei Admin-Konten** für zwei trennscharfe Bewerbungs-Identitäten (je eigene E-Mail, eigenes Gmail, eigener Telegram-Chat; Q234–Q237, 2026-11-19). `ADMIN_EMAIL` enthält beide Adressen, mit Komma getrennt. Hintergrundläufe arbeiten je Admin-Konto (`db.admin_ids()`), nie gemischt.
  - Auf der Seite „Nutzer“ sehe ich alle angemeldeten Nutzer mit Name, E-Mail und „dabei seit“.
  - „Entfernen“ löscht nach Bestätigung Konto und Daten. Vorher erscheint der Hinweis, die Person solle zuerst exportieren.
  - Später verwalte ich als Admin auch Scraper-Quellen und Firmendaten. Alle anderen sind normale Nutzer.
- **Export und Löschen:**
  - Bewerbungen lassen sich als eine CSV-Tabelle mit klickbaren Links exportieren (Dokumente nur mit Namen).
  - **Konto löschen** kann jeder selbst, außer dem Admin: Mein Konto lässt sich nie löschen. Es endet erst, wenn Website und Datenbank entfernt werden. Die Seite empfiehlt dabei ausdrücklich den Export und bietet ihn direkt daneben an.
  - Zum Bestätigen wird „LÖSCHEN“ eingetippt. Danach sind alle Daten und Dateien sofort und endgültig entfernt.
- **Datenschutzerklärung:** eine kurze Seite. Kontakt: [Name und E-Mail stehen nur in den Vercel-Einstellungen IMPRESSUM_NAME/IMPRESSUM_EMAIL, entfernt 2026-11-25, Q297].
- **Domain-Wechsel:** Die Adresse der Website steht nie im Code, nur in den Einstellungen von Vercel, Supabase und Google.

### 4.7 Gmail und Google Kalender
- Der Zugriff ist **nur lesend**. Termine ändert die Website nur, wenn sie sie selbst angelegt hat.
- Die Google-App wird veröffentlicht, ohne dass Google sie prüft. Folgen: beim Verbinden erscheint die Warnung „App nicht überprüft“, und es sind höchstens 100 Nutzer möglich. **Vor der Umsetzung prüfen**, ob das mit den Gmail-Rechten dauerhaft funktioniert.
- **Interview-Briefing** 24 Stunden und 1 Stunde vor dem Termin, per Mail oder Telegram. Es enthält:
  - Firma
  - Stelle
  - Gesprächspartner
  - meine Unterlagen
  - bisherigen Verlauf
  - Vorbereitungsfragen
- **Zuordnung eines Termins zu einer Bewerbung**, wenn eine dieser Bedingungen gilt:
  - ein Teilnehmer hat die Firmendomain,
  - der Firmenname steht im Titel,
  - der Termin wurde aus der Bewerbung angelegt.
- **Status aus Gmail:**
  - Gelesen werden nur Mails von Domains mit laufender Bewerbung (dazu gemerkte, bei denen in den letzten 14 Tagen über den Bewerben-Helfer auf „Bewerben“ geklickt wurde, Q192) und von bekannten Bewerbungssystemen, wenn der Firmenname darin steht (Q143); Gmail sucht selbst, fremde Mails werden nicht geöffnet.
  - Erkannt werden Eingangsbestätigung, Einladung, Absage und Angebot.
  - Status, Interview und nächster Schritt werden **automatisch gesetzt**, mit Hinweis „Automatisch aus Mail vom …“ und „Rückgängig“; Einladung, Absage und Angebot zusätzlich per Telegram (Q142, ersetzt „nur vorschlagen“).
  - Der Mailverlauf wird an die Bewerbung gehängt.

### 4.8 Ranking-Listen (Herzstück der Firmenauswahl, Entscheidung 2026-11-09)
- **Welche Listen:** echte, seriöse Rankings deutscher oder internationaler Herausgeber (Magazine wie WirtschaftsWoche, Institute), etwa Top-Arbeitgeber, Mitarbeiterzufriedenheit, beliebteste Arbeitgeber, Top-Startups, vielversprechendste Startups, Gehalt oder Prestige. Das sind nur Ideen: Die Listen werden in einem eigenen Recherche-Schritt anhand **realer** Rankings festgelegt (Name, Herausgeber, Rhythmus, Umfang, frei lesbar?). Der Katalog liegt dann in `docs/`.
- **Alle 4 Wochen** prüft ein Lauf, ob es neue Ausgaben gibt. Firmen auf einer Liste werden **automatisch** aufgenommen und angebunden. Fällt eine Firma von allen Listen, verschwinden ihre Stellen beim nächsten Check; Bewerbungen bleiben immer erhalten.
- **Listen-Firmen plus Zusatzfirmen.** Aktiv ist, wer auf einer Liste steht, dazu die Zusatzfirmen der Nutzer. Die 13 heutigen Firmen aus `data/companies.csv` werden mit Phase 4e private Firmen des Admins (Q83/Q93: „Nur für mich“). Zusatzfirmen: höchstens 50 je Nutzer, für den Admin unbegrenzt (Q75, 2026-11-19).
- **Zusatzfirmen (Entscheidung 2026-11-12, kommt mit Phase 4):** Jeder Nutzer kann einen Firmennamen oder Link eingeben; Karriereseite und ATS werden automatisch erkannt. Standard: Die Stellen sieht nur dieser Nutzer (in der Datenbank abgeschirmt, nicht in der öffentlichen `companies.csv`). Der Admin kann eine Firma für alle freigeben. Welche ATS-Systeme dazukommen, wird zu Beginn von Phase 4 geklärt.
- In der Stellenliste ist **„Liste“ bzw. „Kategorie“ der erste Filter** (Q96). Bei jeder Firma steht je Kategorie eine **Stufe** (Top 3/10/20/50/100/200 nach bestem Platz, ab zwei Listen in den Top 10 mit „(N Listen)“), sofern die Sichtbarkeit das für den Nutzer erlaubt; sonst nur die Kategorie. Sortieren nach Rang: erst Firmen in mehreren Listen in den Top 10, dann in einer, dann der Rest; eine einzeln gefilterte Liste zeigt und sortiert den genauen Platz (Q96, geändert 2026-11-28 durch Q379–Q399).
- Startup-Listen dürfen europäisch oder amerikanisch sein, Gehaltslisten dürfen nur Tech abdecken. Bedingung: Die Firma bietet Stellen in Deutschland an, vor Ort oder remote, auch remote weltweit (Q44).
- **Quellen (Entscheidung 2026-11-17, Q41–Q43, ersetzt 2026-11-10):**
  - **Grundlage sind offene Quellen:** EU R&D Scoreboard (CC BY), Wikidata (CC0, auch Börsenindex-Mitglieder), Technology Dashboard des Europäischen Patentamts, DPMA-Anmelderstatistik, EIC-Geförderte über CORDIS, offen lizenzierte Listen (z. B. Wikipedia CC BY-SA, MIT-Listen auf GitHub), US-Arbeitsministerium Visa-Gehaltsdaten (nur als Gehalts-Indikator). (Behörden und Forschungseinrichtungen entfallen seit Q82.) Eine Firma ist ein Eintrag je Karriereportal (Q43).
  - **Firmenauswahl (Q80–Q93, 2026-11-19, ersetzt „Top 20 je Branche“ und Q42):** Jede Firma muss aus einer „Top“-Liste kommen (Q56). Quellen und Regeln:
    - **Aus jeder Liste höchstens die Top 200** (Nutzer 2026-11-19, Q94); Listen mit weniger Firmen ganz; Listen ohne Rang mit mehr als 200 Firmen (EIC): die 200 mit der höchsten EU-Förderung (Q97).
    - EU R&D Scoreboard: Top 200 weltweit nach Forschungsausgaben (keine EU-800).
    - Börsenindizes: alle Mitglieder von DAX, MDAX, SDAX, TecDAX.
    - EPA: Top 100 Patentanmelder; Rang nur für den Admin sichtbar.
    - „Top 200 Arbeitgeber“: die 200 größten deutschen Arbeitgeber laut Wikidata (mind. 1.000 Mitarbeitende, nicht aufgelöst), ohne Wohlfahrtsverbände, Universitäten, Polizei, Bundeswehr, Kliniken, Pflegeheime, Landesministerien und Behörden (Ausnahmen: Auswärtiges Amt, BND; öffentliche Banken und Firmen in öffentlicher Hand bleiben); Ausschlussliste `data/arbeitgeber_ausschluss.csv`; geht automatisch live, Fehler streicht der Nutzer später.
    - EIC-Accelerator-Geförderte ganz Europa (ohne Rang; Datei lädt der Nutzer 1×/Jahr selbst, weil CORDIS Programme per robots.txt ausschließt).
    - Keine Behörden-/Forschungsliste, keine Wikipedia-Liste.
    - **Anzeige (Q96):** Jede Liste gehört zu einer von sieben Kategorien (Top-Arbeitgeber, Beliebt bei Studierenden, Große Unternehmen, Börsennotiert, Innovation, Wachstum & Startups, Top-Gehalt Tech). Nutzer filtern nach Kategorie; einzelne Listen mit Rang und Sortierung nach Rang nur, wo die Sichtbarkeit der Ausgabe es erlaubt. Herkunft einer Firma öffentlich nur bei offenen Quellen (Q61).
    - Für alle gilt: aktiv nur mit Stellen in Deutschland oder remote (Q44); fällt eine Firma von allen Listen, verschwinden ihre Stellen, Bewerbungen bleiben (Q90).
  - **Sichtbarkeit:** Jeder Rang-Eintrag hat eine Sichtbarkeit (Admin / angemeldet; Gäste sehen nie Ränge, Q73), per RLS durchgesetzt. Gezeigt wird ein Rang nur, wenn die Lizenz der Quelle das für diesen Nutzerkreis erlaubt.
  - **Liste von Hand einfügen (Admin):** Knopf „Diese Liste einfügen“ am Link aus der Linksammlung, dann nur der kopierte Text der Seite (oder aus der PDF); Listenname, Herausgeber, Jahr, Quell-Link und Kategorie kommen vom Link, Sichtbarkeit immer „nur Admin“, kein Lizenzfeld (Nutzer 2026-11-28, Q375–Q378). Regeln, sonst Groq in Stücken, extrahieren die Firmen; ohne Platznummern gilt die Reihenfolge als Rang. Vorschau-Tabelle, erst dann speichern. Nie automatischer Abruf solcher Seiten.
  - **Linksammlung „Rankings zum Stöbern“ (Q51):** einfache Links auf aktuelle Ranglisten, ohne Ränge, Logos oder Einbettung.
  - **Y Combinator über Wikidata (Wunsch 2026-11-12):** geprüft 2026-11-19 – Wikidata kennt zu Y Combinator und anderen Acceleratoren praktisch keine Firmen; keine offene Accelerator-Liste vorhanden.
- **Speicherregeln (Entscheidung 2026-11-10):** Rohseiten werden sofort nach dem Auslesen gelöscht. Gespeichert werden nur Firmenname, Rang, Listenname, Jahr und Quell-Link. Jede Ausgabe lebt bis zur nächsten Ausgabe, höchstens 13 Monate, dann wird sie gelöscht. Quelle und Lizenz stehen sichtbar in der Website (gilt für offene Quellen; Hand-Listen tragen intern nur den Vermerk „Hand-Liste, nur Admin“, Q377). Abruf höchstens 1× je Quelle und Monat, eigener User-Agent mit Kontakt-E-Mail, robots.txt vor jedem Abruf.
- **Vor einem öffentlichen Start:** Lizenzlage jeder angezeigten Quelle erneut prüfen; anwaltliche Prüfung der Datenherkunft (Rechte-Audit, `docs/ranking-recherche-v3.md`).
- Die Prestige-Listen bestimmen die Ausnahme beim Studiums-Filter (Abschnitt 2).

---

## 5. Architektur

**Heute in Betrieb (nach Phase 1):**
- Ein Python-Scraper läuft täglich per GitHub Actions und schreibt in Supabase.
- Die Website ist mit Next.js in `web/` gebaut. Der Umzug zu Vercel ist ein offenes To-do in Phase 2.
- Abgedeckt sind 4 Firmen.

**Zielbild (entschieden 2026-11-08, Gratis-Tarife geprüft):**

| Baustein | Festlegung | Gratis-Grenzen und Fallen |
|---|---|---|
| Datenbank, Login, Dateien | Supabase, Region Frankfurt | Pausiert nach ca. 1 Woche ohne Datenbank-Aktivität. Der tägliche Scraper-Lauf schreibt in die Datenbank und hält sie wach. Limits: 500 MB Datenbank, 1 GB Dateien, 50 MB pro Datei, 2 Projekte. |
| Scraper und Hintergrundjobs | Python, zeitgesteuert per GitHub Actions (Digest, Alarme, Briefings, Gmail-Abgleich, Erinnerungen) | Im öffentlichen Repo unbegrenzt gratis. Abschaltung nach 60 Tagen ohne Aktivität; der tägliche Commit verhindert sie. |
| KI-Auswertung der Anzeigen | Groq Gratis-Tarif (`gpt-oss-120b`) | 1.000 Anfragen und ca. 200.000 Tokens pro Tag, 8.000 Tokens pro Minute (≈ 100–200 Anzeigen/Tag, nur relevante Abschnitte); Rest am nächsten Tag. Nur öffentliche Texte. |
| KI mit persönlichen Daten und Reparatur | Claude Code Action mit Abo-Token | Der Verbrauch zählt gegen das Abo-Kontingent. |
| Website | Next.js auf Vercel (Hobby) | Nur private, nicht-kommerzielle Nutzung. Zeitgesteuerte Jobs laufen deshalb über GitHub Actions statt über Vercel. |
| Benachrichtigung | Telegram-Bot, später zusätzlich Google Kalender (kein Teams). E-Mail erst mit dem Mail-Paket. | – |

- Die Jobsuche zieht in Phase 1 von GitHub Pages in die neue Website um. Danach wird GitHub Pages abgeschaltet.
- **Backup:** Das private Repo `jobradar-privat` sichert täglich alle Supabase-Tabellen als Datei. Dateien wie CVs werden nicht gesichert. Zusätzlich gibt es auf der Website den Knopf „Meine Daten exportieren“ (Excel).
- Das Repo bleibt öffentlich und enthält nur Code und die Firmenliste. Persönliche Daten liegen nur in Supabase.

Tabellen im Zielbild:
- **Gemeinsam:**
  - `companies`: Name, Domain, Mitarbeiterzahl, Typ, Rolle im Markt, Eigentümer, Gründungsjahr, Kundenbranche, Bewertung, Karriere-URL, Adapter
  - `jobs`: Firma, Titel, URL, Text, Text-Hash, erstmals gesehen, zuletzt gesehen, offline seit, extrahierte Felder, Ghost-Score
- **Pro Nutzer:** `profiles`, `search_profiles`, `target_companies`, `blocklist`, `watchlist`, `applications`, `application_events`, `contacts`, `documents`, `templates`
- **Im Repo:** `firmen_korrekturen.csv`. Ihre Werte überschreiben die automatischen Firmendaten.

---

## 6. Phasen

Jede Phase muss für sich benutzbar sein und beginnt mit einer eigenen Klärung und einem eigenen Plan (Abschnitt 7).

**Reihenfolge ab 2026-11-09:** 2b abschließen → Tracker-Paket (Design `docs/superpowers/specs/2026-11-09-tracker-paket-design.md`, freigegeben) **erledigt (2026-11-11)** → Groq-Paket (Zusammenfassungen, Studium ja/nein, Firma/Titel aus eingefügtem Text) → Phase 4 → Phase 6 → Phase 5 → Phase 3 (Q55, 2026-11-17; Pläne so genau, dass Codex sie ausführen kann). Das Paket „Firmen anbinden“ (8 weitere Firmen, Plan `docs/plans/2026-11-09-firmen-anbinden.md`) läuft parallel.

0. **Erledigt:** Scraper-Grundlage mit 4 Firmen, statische Website und täglicher Lauf (Version 1, 2026-11-07).
1. **Erledigt (Code, 2026-11-08): Tracker und neue Website für mich allein:**
   - Login (Google oder E-Mail und Passwort).
   - Stellenliste aus Supabase mit den Filtern Größe, Kategorie, Erfahrungslevel, Arbeitsmodell, Vertragsart, Bereich, Unternehmen, Stadt, Remote, Stichwort und „neu seit“, jeweils mit Trefferzahlen.
   - Bewerbung per Klick aus einem Treffer, per Link oder manuell.
   - Alle Felder aus 4.4, dazu Kanban, Tabelle, Notizen, Ansprechpartner, Interviews und Upload von CV und Anschreiben.
   - Tägliches Backup und Export.
   - Die Daten werden übernommen, und GitHub Pages wird abgeschaltet.
   - **Nicht in Phase 1:** Erinnerungen, „Anzeige offline“, Auswertung.
2. **Freunde (geklärt 2026-11-08):**
   - Anmeldung per Google über den geteilten Link
   - Admin-Seite „Nutzer“
   - Konto löschen mit Export-Empfehlung
   - Datenschutzerklärung
   - Datentrennung testen
   - Als letzter Schritt meine offenen To-dos aus `docs/STATUS.md`, darunter Vercel und die Migrationen.
2b. **Website-Überarbeitung (geklärt 2026-11-08, nach meinem Klicktest), vor dem Einladen von Freunden:**
   - **Stellenliste:**
     - Größe mit „Mitarbeitende“; beim Sortieren nach Größe zuerst die großen Unternehmen, Richtung per Pfeil umkehrbar, ohne Angabe immer zuletzt (Q344, ersetzt „aufsteigend“).
     - Filter „Branche“ (statt Kategorie) und „Funktion“ (statt Bereich).
     - Neuer Filter „Land“ (Deutschland, Österreich, Schweiz, Remote; die Daten kommen mit Phase 4).
     - Erfahrungslevel mit Jahren: Junior 0–2, Mid 2–5, Senior 5–8, Lead 8+ (aus dem Titel abgeleitet).
     - „Online seit“ statt „erstmals gesehen“, als Filter mit Feldern Heute, 3 Tage, 7 Tage, 30 Tage. Das Abzeichen „Neu“ gilt nur bis 3 Tage, mit Erklärung.
     - Suche standardmäßig nur im Titel, Volltext zuschaltbar.
     - Städte bereinigt (kein „Munich, Germany, Germany“ oder „Berlin Office“). Bei Stadtfilter nur diese Stadt, sonst erste Stadt plus „+N weitere“.
     - Kein Firmen-Werbetext. „Startup / Venture-finanziert“ wird ausgeblendet, bis echte Finanzierungsdaten da sind (Phase 4).
   - **Merken und Detailseite:**
     - Knopf „Merken“ an jeder Stelle (Status „gemerkt“).
     - Klick auf eine Stelle öffnet eine eigene Detailseite mit Aufgaben, Anforderungen und Benefits als Stichpunkte, ohne KI aus den Zwischenüberschriften zerlegt, dazu „Original-Anzeige öffnen“ und „Ich habe mich beworben“.
     - Dieselbe Gliederung ersetzt den Fließtext-Snapshot in Bewerbungen.
   - **Navigation:** Reiter „Dokumente“ entfällt, der Export zieht nach „Konto“.
   - **Bewerbungen (2026-11-12):** Reiter „Meine Bewerbungen“ (oben Kanban-Board, darunter Liste links und Detailspalte rechts, Auswahl als `?id=` in der Adresse, am Handy klappt das Detail unter der Zeile auf; bearbeitet wird im Seitenfenster), „+ Bewerbung hinzufügen“ (Formular) und „Auswertung“. `/bewerbungen/kanban` leitet auf `/bewerbungen` um.
   - **Konto:** Name, E-Mail, Anmeldeart, dabei seit, Bewerbungen nach Status, Export. „Konto löschen“ klein unten.
   - **Admin „Nutzer“:**
     - Übersichtlicher, „Entfernen“ im „…“-Menü.
     - Name nur bei Google-Konten.
     - Einblicke nur als Zahlen ohne Inhalte: pro Nutzer letzte Anmeldung und Anzahl Bewerbungen, gesamt aktive Nutzer 7/30 Tage und Bewerbungen pro Woche. Die Datenschutzerklärung nennt das.
   - **Design:** mit dem Skill Hallmark, Variante „utilitär“ (`web/app/stil/utilitaer.css`). Das Aussehen steckt nur in dieser Datei, `globals.css` hat nur den Aufbau.
   - **Steckbrief statt Textwand (ohne KI):**
     - Der Scraper zieht per Regeln heraus: Erfahrung in Jahren, Sprachen, Gehalt (falls angegeben), Sicherheitsüberprüfung.
     - Die Detailseite zeigt oben den Steckbrief, die gegliederte Anzeige eingeklappt darunter.
     - In der Stellenliste steht eine Kurzbeschreibung. Welche Felder sie zeigt, stellt jeder Nutzer auf der Konto-Seite selbst ein.
     - KI-Zusammenfassung per Groq (Groq-Paket, Design `docs/superpowers/specs/2026-11-12-groq-paket-design.md`): 3–5 Stichpunkte zu den nicht-trivialen Aufgaben plus „Das musst du mitbringen“ (3 Muss-Anforderungen ohne Sprachen); kein Bereich „Auffällig“. Erst nach einer Probe mit 20 Anzeigen.
   - **Wichtige Punkte:** Auf der Konto-Seite pflege ich Begriffe, die mir bei einer Stelle wichtig sind. Kommen sie in einem Stichpunkt der Anzeige vor, werden sie auf der Detailseite hervorgehoben. Reiner Textvergleich, ohne KI: Ein Begriff trifft ganze Wörter und Wortanfänge („Team“ trifft „Teamfähigkeit“). Übergangslösung; in Phase 6 kommt der Abgleich nach Bedeutung per KI dazu.
   - **Gegliederte Snapshots für alle:** Jede Bewerbung bekommt die gegliederte Anzeige, auch bestehende. Der tägliche Lauf rüstet fehlende Snapshots automatisch nach, solange die Stelle noch online ist.
3. **Kalender und Gmail** (Design `docs/superpowers/specs/2026-11-19-phase3-google-design.md`, Q138–Q156): vorerst nur für den Admin, Knopf „Google verbinden“ (Token nur von der Website verschließbar, öffnen nur im privaten Repo), stündlicher Lauf, Mails der Firmen setzen Status/Interview/nächsten Schritt mit „Rückgängig“, Mailverlauf je Bewerbung, eigener Kalender „Jobradar“, Interview-Briefing per Telegram etwa 24 h und 1,5–2,5 h vorher mit Briefing-Seite und Vorbereitungsfragen von Claude, Hinweis „Anzeige offline“, Telegram-Erinnerung für fällige Hand-Quellen der Rankings (4.8). **Backlog:** E-Mail als Kanal, Gmail für Freunde (Nachfass-Erinnerung und Antwortfrist: eigenes Paket Nr. 11c).
   - Anschreiben-Vorlagen und Anlagen: eigenes Paket „Runde 1“ (4.5), Codex-Warteschlange Nr. 0.
4. **Ranking-Listen und Scraper für alle Listen-Firmen:** Listen anhand realer Rankings festlegen (Recherche läuft seit 2026-11-09), Listen in der Datenbank, 4-Wochen-Check, Filter „Liste“, automatische Erkennung des Bewerbermanagement-Systems und Anbindung (rund 1000 Firmen), Zusatzfirmen pro Nutzer mit Admin-Freigabe (4.8), Firmendaten anreichern (Rolle im Markt, Eigentümer, Gründungsjahr: zusammen mit den Filtern in Phase 5, Q114), Gesundheitscheck mit Issue, Telegram und Selbstreparatur, Digest, Beobachtung von Wunscharbeitgebern. Offen: TK (Stellen nur per „Mehr laden“, bräuchte Playwright); Entscheidung nach der Portal-Messung in 4c (Q115).
   - **Prüfung Mistral als Alternative oder Ergänzung zu Groq (Wunsch 2026-11-13):** Nur für öffentliche Anzeigentexte, nie für CVs (Q15). Kriterien und Ablauf in `docs/phasen-vorarbeit.md` („Mistral prüfen“). Erst nach bestandener Prüfung und deiner Entscheidung wird die Groq-Regel in Abschnitt 3.2 geändert.
5. **KI-Auswertung und Filter:** Extraktion aus Anzeigen per Groq (Gratis-Tarif), Suchprofile, Facetten. **Umfang (Q116–Q131, 2026-11-19):** Firmen ausschließen (im Filter und dauerhafte Sperrliste), Suchen speichern (ohne Benachrichtigung), Mitarbeiterzahl als Spanne, Eigentümer, Rolle im Markt/Kundenbranche, Jahre Berufserfahrung, Personalverantwortung, Vertriebsanteil (kein/etwas/überwiegend), geforderter Abschluss („Mein Abschluss“, niedrigste Alternative zählt), Mindestgehalt (obere Grenze der Spanne zählt), Vertragsdetails, Präsenztage/Remote-Gebiet, Workation, Ghost-Job-Ampel (lange online, taucht wieder auf), Vermittler kennzeichnen, Synonymgruppen, Dubletten zusammenführen. Gehaltsschätzung aus vorhandenen Anzeigen (Q133). Stellen ohne Angabe bleiben mit Hinweis sichtbar; Bestand wird mit Rest-Kontingent nachgeholt; neue Filter nur für Angemeldete. **Backlog:** Unternehmensalter, eigene Firmenbewertung, Umkreis um München, Muss-/Soll-Kriterien, Ansprechpartner/Bewerbungsweg.
6. **Passung und Analyse:** CV-Abgleich auf der Detailseite (jede Anforderung farbig: Grün = belegt, Gelb = teilweise oder noch nicht belegt, Rot = nachweislich nicht erfüllt, jeweils mit Beleg oder Begründung (Q3); Entscheidung 2026-11-17; ähnliche statt geforderter Fähigkeit = Gelb mit Begründung, Q28; Details in `docs/plans/2026-11-16-cv-abgleich.md`) und Empfehlung eines meiner CVs pro Stelle, beides per KI über den Abo-Token; dazu „Wichtige Punkte“ nach Bedeutung statt nach Wortanfang, nach Bedeutung statt Wortgleichheit (Wunsch 2026-11-08). Dafür das günstigste Modell (Haiku), um das Abo-Kontingent zu schonen; ein größeres Modell nur, wenn Stichproben zeigen, dass Haiku zu oft danebenliegt. **Teil 2 (Q203–Q211, 2026-11-19): nur Pendelzeit** (Design `docs/superpowers/specs/2026-11-19-pendelzeit-design.md`, Warteschlange Nr. 12a): ab eigener Haltestelle (nie Wohnadresse), Büroadresse je Firma und Stadt (Anzeige → OpenStreetMap → Impressum → Wikidata → Admin), eigene Rechnung mit dem DELFI-Nahverkehrsfahrplan für ganz Deutschland, Dienstag Ankunft 9:00, Filter mit „unbekannt“ sichtbar. **Backlog:** Passungs-Score, Skill-Lücken, Gehaltsbenchmark, Sofort-Alarm, monatliche Übersichten.

**Backlog (noch keiner Phase zugeordnet):**
- **Live gehen (Freunde oder öffentlich), Entscheidung 2026-11-10:** Vorerst nutze nur ich Jobradar. Vor dem Einladen von Freunden oder einer Veröffentlichung:
  - Lizenzlage aller angezeigten Ranglisten für den neuen Nutzerkreis prüfen (CLAUDE.md 4.8).
  - Den ersten Freund als Google-Testnutzer eintragen (README „Freunde einladen“), dazu das Mail-Paket prüfen.
- **Mail-Paket:**
  - eigene Domain
  - Mail-Dienst, z. B. Resend (gratis)
  - Google-App veröffentlichen, damit „Link teilen, jeder kommt rein“ ohne Testnutzer klappt
  - dabei entscheiden: neue Nutzer sofort drin oder erst nach Freigabe?
  - spätestens nötig, wenn es Richtung 20 Nutzer geht
- **Dokumente klären:** geklärt 2026-11-19 (Q164): Reiter kommt als „Unterlagen“ zurück; Unterlagen dienen Anschreiben, Anlagen je Bewerbung und dem Bewerben-Helfer.
- **Bewerben-Helfer (Wunsch 2026-11-19, Q160; geplant Q173–Q192, Design `docs/superpowers/specs/2026-11-19-bewerben-helfer-design.md`, Codex-Warteschlange Nr. 11a nach Phase 6):** „Können wir zusätzlich einbauen, dass ich mich über meine Seite bewerben kann? Dass also alles, was möglich ist, bereits auf den Karriereseiten vorausgefüllt wird, sobald ich auf "Bewerben" klicke“. Nur über die Browser-Erweiterung (eine Website darf fremde Formulare nicht füllen), Absenden immer selbst, nie auf LinkedIn/StepStone/XING; vorher Nutzungsbedingungen der Bewerbermanagement-Systeme prüfen.
- **Bewerbungsformular neu definieren:**
  - welche Felder es gibt,
  - was automatisch aus der Stelle übernommen wird,
  - welche Felder erst in späteren Bewerbungsphasen erscheinen,
  - kein manuelles Abtippen bekannter Stellen.
  - Geplant 2026-11-19 (Q196–Q201, Design `docs/superpowers/specs/2026-11-19-bewerbungsformular-design.md`, Warteschlange Nr. 11b): Kästen nach Status, Stellendaten als Text mit ✎, „Portal-Hinweis“ und „Vergleich aktuelles Gehalt“ entfallen (Inhalte in Notizen).
- **Login für Freunde:** E-Mail und Passwort zusätzlich zu Google (braucht das Mail-Paket).
- **„In Jobradar speichern“ per Chrome-Erweiterung (Ein-Klick-Import; Wunsch 2026-11-12 aus der Wettbewerbsanalyse, statt Lesezeichen entschieden 2026-11-17, Q14):** Chrome-Erweiterung übernimmt die geöffnete Anzeige ins eigene Board (Abschnitt 4.4). Reihenfolge Chrome → Edge → Safari → Smartphone → Firefox; Safari nur kostenlos, nie mit Apples Entwicklergebühr (Q239). Auf Jobportalen nur Adresse und Titel (Q16); deren aktuelle Nutzungsbedingungen noch prüfen.
- **Umbau-Plan für eine kommerzielle Nutzung (Wunsch 2026-11-17):** vor jeder kommerziellen/öffentlichen Nutzung erstellen – Datenquellen nur lizenziert (siehe Rechte-Audit in `docs/ranking-recherche-v3.md`), Vercel-Plan, Groq-/KI-Bedingungen, Impressum/Datenschutz, Haftung, Rankings. **Dabei neu bewerten, wer was sehen darf** (Nutzer 2026-11-18, Q73: bis dahin sehen Gäste nie Ränge, nur Angemeldete).
- **Geschätztes Gehalt für jede Stelle (Wunsch 2026-11-12; kommt mit Phase 5, Q133, Plan `docs/superpowers/plans/2026-11-19-phase5-filter.md` Task 0/3b):** Spanne je Stelle, möglichst stellen-, firmen- und landesspezifisch, mit Quellenangabe („geschätzt aus …“) und klar getrennt von Gehältern aus der Anzeige. Reihenfolge der Quellen: (1) Anzeige selbst, (2) andere Anzeigen derselben Firma, (3) Anzeigen mit ähnlichem Titel im selben Land; sonst keine Schätzung (Entgeltatlas ohne offizielle Schnittstelle, Q134). kununu, Glassdoor und levels.fyi nur als Link (Nutzungsbedingungen verbieten automatisches Auslesen). Entgelttransparenzrichtlinie: in Deutschland noch nicht umgesetzt (Stand 2026-11-19, frühestens 2027).
- **Stellen in Österreich und der Schweiz (Wunsch 2026-11-19):** „Schreibe in den Backlog außerdem, dass wir Positionen in Schweiz oder Österreich auch aufnehmen. Für Stellen in der Schweiz, die man auch Remote aus Deutschland belegen kann brauchen wir auch später mal eine Lösung“. Heute filtert der Scraper Orte außerhalb Deutschlands als „Ausland“ heraus (`scraper/filter.py`); der Filter „Land“ (Deutschland, Österreich, Schweiz, Remote) ist schon vorgesehen (Phase 2b). Zu klären: Vorfilter für AT/CH öffnen (Nachtlaufzeit, Groq-Kontingent), und wie „Schweiz, remote aus Deutschland möglich“ erkannt wird (Anzeigentext, Arbeitsvertrag/Sozialversicherung, Grenzgänger).
- **Nachweis der Eigenbemühungen (nur bei Bedarf):** Export aller Bewerbungen für die Arbeitsagentur (Datum, Firma, Stelle, Weg, Ergebnis) als PDF/CSV. Die Daten liegen im Tracker vor; aktuell kein Thema für mich.
- **Automatisch bewerben (Wunsch 2026-11-12; beantwortet 2026-11-19 durch den Bewerben-Helfer: Ausfüllhilfe, Absenden immer selbst, keine Tarnung, Q184):** Bots wie LazyApply schicken Bewerbungen selbst ab. Vor einer Entscheidung prüfen: Nutzungsbedingungen der ATS und Jobbörsen (Kontosperren), Qualität, Datenschutz, Regel 5 „legal und fair“.
- **E-Mail-Registrierung absichern:** Der Knopf „Registrieren“ (E-Mail und Passwort) ist bis zum Mail-Paket bewusst offen (Entscheidung 2026-11-08). Dann: sperren (Hook, der neue E-Mail-Registrierungen ablehnt) oder mit Bestätigungsmail absichern.

---

## 7. Arbeitsweise

**Installierte Skills:**

| Skill | Wofür |
|---|---|
| **Superpowers** | Hauptmethode für Planen, Umsetzen in kleinen Schritten, Testen und Fehlersuche |
| **grill-me / grilling** | Anforderungen klären, bevor geplant wird. Die übrigen Matt-Pocock-Skills nicht verwenden. |
| **Karpathy** | nachfragen statt annehmen, einfache Lösungen, nur Nötiges ändern |
| **Ponytail** | Code klein halten; nach größeren Änderungen `/ponytail-review` |
| **Graphify** | Gemeinsame lokale Codekarte für Architektur und Änderungsfolgen; sichere Aktualisierung gemäß `docs/graphify.md`. |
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

**Kontrollfrage „Ist alles geklärt?“ (Nutzeranweisung 2026-11-19):** „Bevor jede Phase abgeschlossen ist, musst du vor dem Hochladen dir diese Frage selbst stellen und alle Fragen ableiten, die zusätzlich geklärt werden sollten.“ Das gilt für Design und Plan jeder Phase sowie vor dem Hochladen ihrer Ergebnisse. Prüfe dafür nicht nur gegen das Besprochene, sondern gegen alle Quellen: diese Datei (vor allem Abschnitte 3, 4 und 6), das Design, `docs/fragen-und-antworten.md` und `docs/ENTSCHEIDUNGEN.md`. Jede Anforderung muss im Plan umgesetzt oder ausdrücklich als Nicht-Ziel genannt sein. Stille eigene Entscheidungen, die ändern, was ich sehe oder bekomme, werden zu Fragen an mich. Diese Fragen stellst du, bevor hochgeladen wird; rein technische Entscheidungen nennst du als Liste. Anlass: In Phase 6 fehlte „Wichtige Punkte nach Bedeutung“ aus Abschnitt 6, und der Download von Chromes Modell war ungefragt festgelegt (Q105, Q106).

**Arbeit anderer KI-Agenten prüfen (Entscheidung 2026-11-14):** Andere Agenten (z. B. Codex) folgen `AGENTS.md` und tragen jede Sitzung in `docs/agenten-protokoll.md` ein; ihre Commits enden mit `Agent: <Name>`. Zu Beginn **jeder** Sitzung prüfst du: neue Einträge im Protokoll und `git log --grep "Agent:"` seit dem letzten Prüfvermerk. Gibt es Neues, liest du die Diffs, lässt die Tests laufen, prüfst die Regeln (Verbote, Dokumentation, Plan) und schreibst einen Prüfvermerk unter den Eintrag; Probleme meldest du mir, bevor weitergearbeitet wird.

**Selbstständig arbeiten (Nutzer 2026-12-05, Q527/Q528: „Es geht mir eigentlich nur darum, dass du autonomer arbeiten kannst ohne dauernd so viel Input von mir zu brauchen“):**
- Claude arbeitet ohne Rückfrage durch: nach Start und nach jedem erledigten Schritt den nächsten freigegebenen Schritt aus `HANDOFF.md`; ist ein Paket am Halte-Punkt, darf Claude das **nächste Paket der Warteschlange lokal bauen und prüfen, wenn dessen Plan bereits vom Nutzer freigegeben ist** (Q527). Neue Entwürfe/Pläne brauchen weiter die Freigabe.
- Voneinander unabhängige Aufgaben (keine gemeinsamen Dateien, Ports, Server) startet Claude von selbst parallel als Helfer (Modell je Aufgabe wählen); jedes Helfer-Ergebnis prüft Claude selbst nach, bevor es weitergeht.
- **Nur hier anhalten:** Hochladen/Merge/Veröffentlichung, Migration live, echte Läufe/Abrufe, Kosten, alles Unumkehrbare (jeweils Klick-OK); 🛑 Halte-Punkte; Entscheidungen, die ändern, was der Nutzer sieht oder bekommt; Pläne ohne Freigabe.
- **Fragen gesammelt (Q528):** Entscheidungsfragen während der Arbeit nicht sofort stellen; an allem Unabhängigen weiterarbeiten und die Fragen gebündelt am Ende einer Runde stellen, jede einzeln als Klickfrage. Ausnahme: ohne Antwort ist gar nichts mehr sinnvoll zu tun.

**Codex-Warteschlange (Nutzerwunsch 2026-11-18):** Freigegebene Pläne trägst du in `docs/codex-warteschlange.md` ein (Reihenfolge, Plan, Halte-Punkt) und hältst den Status aktuell. Codex schlägt zu Sitzungsbeginn den obersten offenen Eintrag vor; ein „okay“ des Nutzers gibt genau diesen Eintrag bis zum nächsten 🛑 frei (`AGENTS.md` Abschnitt 0).

**Alle Fragen und Antworten dokumentieren (Nutzeranweisung 2026-11-17, gekürzt nach Q17):** Jede Frage im Projekt – vom Nutzer oder von einem Agenten, auch Rück-, Status- und Freigabefragen – wird beim Stellen mit Datum, Kennung, Empfehlung und Antwortoptionen im passenden Protokoll festgehalten, die Antwort und spätere Präzisierungen werden im Wortlaut ergänzt, ohne frühere Fassungen zu überschreiben. Empfehlungen, vorausgewählte Optionen oder Schweigen sind keine Antwort; Entscheidungen, Empfehlungen und offene Punkte bleiben getrennt und werden zusätzlich in `docs/ENTSCHEIDUNGEN.md` bzw. `docs/STATUS.md` nachgeführt. Einstieg ist `docs/fragen-und-antworten.md`: vor jeder neuen Frage dort nachsehen und nichts erneut abfragen, keine Geheimnisse oder persönlichen Daten aufnehmen (Schwärzungen kennzeichnen) und fehlenden historischen Wortlaut als Lücke benennen statt ihn zu erfinden.

**Bei Fehlern:** Ich beschreibe, was passiert ist, oder kopiere die Meldung. Du suchst systematisch die Ursache, bevor du etwas änderst, und erklärst sie mir in einem Satz.

**Hochladen auf GitHub** (Push) und das Übernehmen in `main` (Merge) nur nach meiner Zustimmung. Die Zustimmung zum Merge gebe ich per Klick-Frage im Chat; danach übernimmt Claude den PR selbst mit `gh` (Q449, 2026-12-03). Reparatur-PRs der Claude Code Action merged nie die Action selbst.

---

## 8. Projekt-Gedächtnis

- `docs/STATUS.md`: Was funktioniert, was in Arbeit ist, bekannte Probleme, nächster Schritt. **Zu Beginn jeder Sitzung lesen.**
- `docs/ENTSCHEIDUNGEN.md`: jede Entscheidung mit Datum und einem Satz Begründung.
- `docs/fragen-und-antworten.md`: projektweiter Einstieg zu allen Fragen-/Antwortprotokollen und offenen Fragen. **Zu Beginn jeder Sitzung lesen**, vor weiteren Rückfragen das passende Protokoll prüfen.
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
