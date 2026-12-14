# Spätere Phasen: Vorarbeit und offene Punkte

Stand: 2026-11-17. Sammelt Vorarbeit und offene To-dos für Phase 3, 4 und 5 (Phase 6 / CV-Abgleich: [eigener Plan](plans/2026-11-16-cv-abgleich.md)). Zusammengeführt aus `docs/vorarbeit-spaetere-phasen.md` (Recherche 2026-11-15 auf `601ec4a`, Anschlussstellen 2026-11-16 auf `ae9c463`), `docs/beispiele/spaetere-phasen.json` und dem STATUS-Abschnitt „Offene To-dos für spätere Phasen“.

**Keine Implementierungsfreigabe.** Bestandsaufnahme und Recherche, kein Bauplan. Vor einer Übernahme passende Fragen mit dem Nutzer klären und die Planung ausdrücklich freigeben lassen. Alle Aussagen zum Datenbestand beziehen sich auf Quellcode/Migrationsdateien, nicht auf die Live-Datenbank; keine echten Bewerbungen, Dokumente, E-Mails, Termine oder Zugangsdaten gelesen. Anbieterinformationen bei geänderter Lage erneut prüfen.

## Phase 3: Google-Anbindung, Statusvorschläge, Erinnerungen

**Offenes To-do:** Erinnerungs-Mail an den Admin (`ADMIN_EMAIL`) einrichten, sobald jährlich von Hand gepflegte Listen fällig sind. Bis dahin erinnert die Checkliste.

### Vorhandene Anschlussstellen

| Aufgabe | Stelle | Bedeutung |
|---|---|---|
| Google-Anmeldung | `web/app/login/page.tsx`, `google` | `signInWithOAuth` mit Weiterleitung; keine Gmail-/Kalender-Scopes oder Offline-Parameter. |
| Rückkehr von Google | `web/app/auth/callback/route.ts`, `GET` | Tauscht Code gegen Supabase-Sitzung; keine verschlüsselte Provider-Token-Ablage oder Erneuerung. Weiterleitungsziele beschränkt. |
| Anwendungsdaten | Migration 001: `applications`, `contacts`, `interviews`, `application_events` | Firma, Referenz, Kontakte, Status, nächster Schritt, Interviewzeit (`timestamptz`); Fälligkeit des nächsten Schritts nur `date`. |
| Statusmodell | `web/lib/bewerbung.ts`, `STATUS` | gemerkt/beworben/im_gespraech/angebot/abgeschlossen; `eingang_bestaetigt` aus Migration 001 nicht übernehmen (Migration 008). |
| Zeit | `berlinZuIso`, `zeitDe`, `tagDe`; `web/instrumentation.ts` | Paket 7: Frühlingslücke abgewiesen, Herbstwahl erhalten. Google-Event-Importregeln damit nicht festgelegt. |
| Export/Löschen | `web/app/export/route.ts`, `web/lib/nutzer-loeschen-kern.ts` | Neue Verbindungs-/Mail-/Vorschlagsdaten müssen in Export und Löschung. |
| Namensvergleich | `web/lib/link-import.ts`, `firmaPasst` | Präfixvergleich ist kein Identitätsnachweis für Mail-Absender. |

Das Firmenschema hat keine bestätigte Mail-Domain-Zuordnung; eine ATS-Domain ist keine erlaubte Absenderdomain. Migrationen 001–010 enthalten keine Tabellen für Google-Verbindungen, verschlüsselte Tokens, Sync-Stände, Erinnerungszustellungen oder Event-/Nachrichten-IDs.

### Offizielle Grundlagen (geprüft 2026-11-15)

- **Anmeldung ≠ API-Zugriff:** Google liefert den Provider-Refresh-Token nicht standardmäßig; Supabase dokumentiert zusätzliche OAuth-Parameter. [Supabase: Saving Google tokens](https://supabase.com/docs/guides/auth/social-sign-in/auth-google#saving-google-tokens).
- **Hintergrundzugriff:** `access_type=offline` nötig (Googles Begriff, nichts mit unserer Offline-Testprüfung). [Google: Refresh an access token](https://developers.google.com/identity/protocols/oauth2/web-server#offline).
- **Testmodus:** Refresh-Tokens externer Apps im Status Testing laufen nach sieben Tagen ab; Ausnahme nur für Name/E-Mail/Profil-Scopes. Reinen Login und Mail-Synchronisation nicht gleichsetzen. [Google: Refresh token expiration](https://developers.google.com/identity/protocols/oauth2#expiration).
- **Gmail-Scopes:** `gmail.readonly` und `gmail.metadata` sind Restricted; Metadata enthält keine Texte. [Gmail API scopes](https://developers.google.com/workspace/gmail/api/auth/scopes).
- **Absender-Suche:** `users.messages.list` erlaubt `q` nicht mit `gmail.metadata`; Listen liefern nur IDs. „Nur Metadaten plus Absendersuche“ ist daher nicht ohne Weiteres möglich. [messages.list](https://developers.google.com/workspace/gmail/api/reference/rest/v1/users.messages/list).
- **Verifizierung:** Ausnahme für persönliche Nutzung unter 100 Nutzern; Richtlinien gelten trotzdem, Restricted-Scopes mit Serververarbeitung haben Zusatzanforderungen. [Ausnahmen](https://support.google.com/cloud/answer/13464323?hl=en), [Restricted scope verification](https://developers.google.com/identity/protocols/oauth2/production-readiness/restricted-scope-verification).
- **Kalender:** `calendar.events.readonly` liest; `calendar.events.owned` darf alle Termine in eigenen Kalendern ändern (nicht nur von Jobradar angelegte); `calendar.app.created` betrifft von der App erstellte Zweitkalender. Die Regel „nur eigene Termine ändern“ braucht passende Architektur; noch keinen Scope wählen. [Calendar scopes](https://developers.google.com/workspace/calendar/api/auth).

### Limited Use (Recherche Task 0, 2026-12-04)

**Historische Vorprüfung; maßgeblicher Quellenabgleich vom 05.12.2026 direkt unten.** Die alte Behauptung zur zwingend doppelt sichtbaren Formulierung ist dort korrigiert; frühere Fragen sind teils durch Q138–Q156 entschieden.

Quellen: [User Data Policy](https://developers.google.com/terms/api-services-user-data-policy), [Gmail API policy](https://developers.google.com/workspace/gmail/api/policy). Wiedergabe sinngemäß über das Abrufwerkzeug, **nicht wortgenau gegengelesen**.

- **Zweck:** Daten nur für nutzersichtbare Funktionen. **Weitergabe** verboten außer für nutzersichtbare Funktionen mit Einwilligung, Sicherheit, Recht, Firmenverkauf. **Menschen lesen nicht mit**, außer ausdrückliche Zustimmung/Sicherheit/Recht/anonymisiert. Kein Verkauf, keine Werbung, keine Bonitätsbewertung.
- **KI-Regel (Gmail):** Kein Training/Verbessern von KI-Modellen mit Nutzerdaten, außer dem persönlichen Modell dieses Nutzers. Gmail-Zusammenfassungen per KI sind als erlaubter Fall genannt.
- **Restricted Scope `gmail.readonly`:** jährliche Sicherheitsprüfung durch Dritte „depending on the API and number of grants“; ob das im Eigengebrauch/Testmodus greift: nicht geprüft.
- **Offenlegung:** Pflichtsatz „…will adhere to the Google API Services User Data Policy, including the Limited Use requirements“ muss **zusätzlich in der App/Website** sichtbar sein, nicht nur in der Datenschutzerklärung.
- **Risiko Briefing an Claude:** Weitergabe an Anthropic nur als nutzersichtbare Funktion mit Einwilligung vertretbar (Auslegungsfrage), und nur wenn Anthropic die Auszüge nicht zum Training nutzt.
- **Vor dem Bau offen (STATUS P63):** exakter Pflichtsatz auf der Originalseite; Anthropic-Trainingsregeln für den Abo-Token; nur minimale Mailauszüge senden.

### Quellenabgleich Task 0 – 05.12.2026, Codex (keine Live-Freigabe)

**Aktualisierung 06.12.2026:** Q552 gibt `cryptography` frei, Q553 entscheidet ausschließlich Hauptkalender (`primary`), ohne CalendarList-Aufruf oder sechste Berechtigung. Der bisher unten als offen geführte Kalenderentscheid ist damit erledigt. Lokaler Google-Code und sichtbare Offenlegung/Datenschutz sind gebaut; rechtliche Prüfung des konkreten Consumer-CLI-Verarbeitungswegs, tatsächliche Claude-Privatsphäre-Einstellung, Region, Google-Projekt und Backup-Ausschlüsse bleiben vor echter Aktivierung bei Claude/Nutzer. Die neue Offenlegung wird in `web/app/datenschutz/page.tsx#google` aus Konto und Fußzeile verlinkt; kein pauschales 30-Tage- oder API-Aufbewahrungsversprechen.

Nur öffentliche Primärquellen geprüft, keine Kontoeinstellungen, Nachrichten, Schlüssel oder Tokens. Der lokale technische Beginn von Nr. 13 folgt dem aktuellen Nutzerauftrag; Task 0 und die nachstehende Freigabe zur echten Verarbeitung sind dadurch nicht erledigt.

- **Offenlegung korrigiert:** Die aktuelle [Workspace-Datenrichtlinie](https://developers.google.com/workspace/workspace-api-user-data-developer-policy) enthält folgenden englischen Beispielsatz: „The use of information received from Google Workspace scopes will adhere to the Google User Data Policy, including the Limited Use requirements.“ Es ist ein Beispiel für eine zugängliche ausdrückliche Offenlegung. Die Richtlinie nennt auch einen Homepage-Link zur speziellen Seite/Datenschutzerklärung; eine zwingend zweite identische Formulierung außerhalb der Datenschutzerklärung ist nicht belegt. Erst zusammen mit tatsächlich gebautem Datenfluss in die Produktseite übernehmen.
- **Kalender-Planfehler:** [CalendarList.list](https://developers.google.com/workspace/calendar/api/v3/reference/calendarList/list) akzeptiert keinen der fünf exakt geplanten Scopes. Kleinste funktionswahrende Ergänzung: `calendar.calendarlist.readonly`, anschließend nur Kalender mit `accessRole=owner` lesen. Nutzerfrage dazu gestellt, noch offen; Alternative nur Hauptkalender ohne Listenabruf. [Calendars.insert](https://developers.google.com/workspace/calendar/api/v3/reference/calendars/insert) erlaubt hingegen bereits `calendar.app.created`; kein Vollzugriff nötig.
- **Consumer-Abo statt API-Zusagen:** [Claude Code Data usage](https://code.claude.com/docs/en/data-usage) bezieht Pro/Max auf Consumer-Bedingungen. Bei ausgeschalteter Modellverbesserung gilt regulär 30 Tage, jedoch keine ausnahmslose Frist. Die [Aufbewahrungsregeln](https://privacy.claude.com/en/articles/10023548-how-long-do-you-store-my-data) nennen längere Safety-/Feedback-/Rechtsausnahmen. [Modellverbesserung](https://privacy.claude.com/en/articles/12109829-how-do-i-change-my-model-improvement-privacy-settings) gilt auch für Code; die tatsächliche Einstellung wurde nicht neu eingesehen. Kein API-/Zero-Retention-Versprechen auf Abo-Token übertragen.
- **Ausnahme ist kein Gesamtfreibrief:** Die [Restricted-Scope-Anleitung](https://developers.google.com/identity/protocols/oauth2/production-readiness/restricted-scope-verification) dokumentiert persönliche Nutzung/kleine persönlich bekannte Gruppe; [Cloud-Hilfe](https://support.google.com/cloud/answer/13464323?hl=en) erläutert unverifizierte Nutzung und Nutzungsmodus. Daraus keine pauschale Ausnahme von Sicherheit, Einwilligung und Weitergaberegeln ableiten. „Personal mode“ passt nicht ohne neue Entscheidung zum bestehenden Zwei-Admin-/Freunde-Entwurf.
- **Vor echter Mailweitergabe offen:** Den konkreten Consumer-CLI-Pfad samt Safety-/Speicherausnahmen gegen Googles [Workspace-Richtlinie](https://developers.google.com/workspace/workspace-api-user-data-developer-policy) und [Verifizierungs-FAQ](https://support.google.com/cloud/answer/13463817?hl=en) belastbar bestätigen. Weder generelles Verbot noch gesicherte Freigabe aus den gelesenen Seiten ableiten. Google-Projekt und produktive Schlüssel bleiben Task 0 bei Claude/Nutzer. Keine kostenpflichtige Prüfung beauftragt.

**Vorläufiger deutscher Text, erst am fertigen Datenfluss prüfen:** Google/Gmail und Google Kalender stehen zunächst nur Admin-Konten zur Verfügung. Nach ausdrücklicher Verbindung sucht Jobradar nach Nachrichten zu laufenden Bewerbungen. Daraus entstehen zugeordnete Nachrichten, Statushinweise, Termine und Vorbereitungsfragen. Andere Kalender werden nur gelesen, Änderungen erfolgen ausschließlich im von Jobradar angelegten Kalender. Die Verbindung kann getrennt und gespeicherte Nachrichten können gelöscht werden. Für die ausdrücklich gewählte Auswertung können erforderliche Auszüge über das eigene Claude-Abo an Anthropic gehen. Vor Aktivierung müssen die dafür geltenden Google-/Anthropic-Bedingungen, Modellverbesserungseinstellung und Einwilligung geprüft sein. Speicherung und Nutzung richten sich nach dem Consumer-Konto und dessen aktuellen Bedingungen, einschließlich längerer Ausnahmen. Speicherorte, Exporte, Löschungen und Backup-Ausschlüsse am fertigen Code ergänzen. Kein Rechtsgutachten und noch kein fertiger Produkttext.

Bereits beschlossen (CLAUDE.md 4.7): Mail nur von Domains laufender Bewerbungen; Status nur vorschlagen; Terminzuordnung über Teilnehmerdomain, Firma im Titel oder Anlage aus Bewerbung; Briefing 24 h und 1 h vorher.

**Vor dem Bau fragen:** Was zuerst – Kalender, Statusvorschläge oder Erinnerungen? Welche Mailinhalte anzeigen/speichern? Welche Kalender, eigene Termine erstellen? Mehrdeutige Zuordnung? Aufbewahrung der Sync-Daten? Automatik läuft im Hintergrund; einmalige Verbindungsfreigabe ist keine tägliche Bedienarbeit, Token-Erneuerung muss geplant werden.

## Phase 4: offene To-dos

- **Rechtslage der Rankings (2026-11-17, entschieden Q41):** Rechte-Audit in `docs/ranking-recherche-v3.md`: öffentlich sauber EU-R&D-Scoreboard (CC BY), Wikidata (CC0), eingeschränkt EPA. Folgen für den Ranking-Unterbau (Migration 010, [Plan](plans/2026-11-15-ranking-grundlage.md)): Sichtbarkeit je Rang-Eintrag ergänzen, Admin-Formular „Liste von Hand einfügen“, Linksammlung.
- **Ein-Klick-Import:** Chrome lokal gebaut; Plattformabnahme und Edge → Safari → Smartphone → Firefox offen. Details und Q6/Q7/Q14/Q16 im [Importplan](plans/2026-11-16-ein-klick-import.md).
- **Firmenportal-Erkennung:** [Plan](plans/2026-11-15-firmenportal-erkennung.md), Q13 am 2026-11-17 freigegeben („Ja, bauen“).
- **Whitelist entschieden 2026-11-17 (Q45–Q47):** alle Stellen der Firma, Admin-Häkchen sofort wirksam, Prestige ergänzt (Häkchen haben Vorrang). Remote weltweit zählt mit (Q44). Ursprünglicher Stand: **Whitelist „Stellen ohne Studium trotzdem zeigen“ (Wunsch 2026-11-14):** Admin pflegt Firmen, bei denen „Studium: nein“ nicht ausblendet. Zu klären: (1) nur Tätigkeit „anspruchsvoll“ oder alle? (Vorschlag: nur anspruchsvoll, wie die Prestige-Regel in CLAUDE.md 2); (2) Pflege per Häkchen auf der Konto-Seite, sofort wirksam?; (3) als „Prestige“ markierte Listen ergänzen die Liste, überschreiben sie nie? Technisch: Feld an `companies` (Migration), `nein_ausblenden` berücksichtigt es; `taetigkeit` wird schon gespeichert.
- **Mistral prüfen (Wunsch 2026-11-13), als Alternative oder Ergänzung zu Groq – nur für öffentliche Anzeigentexte, nie für CVs (Q15, 2026-11-17):**
  1. *Bedingungen an der Quelle prüfen* (offizielle Doku, kein Vorwissen): Gratis-Tarif „Experiment“ noch vorhanden? Echte Grenzen (Anfragen/Sekunde, Tokens/Minute und /Monat) aus dem eigenen Konto. Training, Speicherdauer, Serverstandort, erlaubte Nutzung (automatisiert, privat, nicht-kommerziell), Pausierung, Ablauf von Schlüsseln (CLAUDE.md 3.3). Material: Anbieterfakten vom 2026-11-16 im [CV-Plan](plans/2026-11-16-cv-abgleich.md#verifizierte-anbieterfakten-prüftag-2026-11-16-nur-offizielle-quellen) (API verlangt laut aktueller Doku Billing/PAYG).
  2. *Konto:* legt der Nutzer selbst an (Handynummer nötig, Zustimmung nach CLAUDE.md 10); `MISTRAL_API_KEY` nur in `.env` und als GitHub-Secret.
  3. *Modelle:* Kandidaten (z. B. Mistral Medium/Large/Small), jedes mit eigener Anleitung `ki_prompt_<modell>.md` (Regel 2026-11-13).
  4. *Qualität:* dieselbe Probe wie bei Groq, Stichprobe A und B mit je 20 Anzeigen; bestanden = höchstens 1 echter Fehler je Stichprobe; der Nutzer liest die unveränderten Antworten.
  5. *Durchsatz:* real messen gegen den Bedarf (Erstbestand ~10.000, neue Anzeigen pro Tag).
  6. *Zuverlässigkeit:* eine Woche Probebetrieb neben Groq (Fehlerquote, Ausfälle, Antwortzeit).
  7. *Datenregel:* nur öffentliche Anzeigentexte, **nie** Teil C (vom Nutzer eingefügter Text), solange Eingaben im Gratis-Tarif zum Training dienen dürfen.
  8. *Entscheidung mit dem Nutzer* per Vergleichstabelle Groq vs. Mistral: ersetzen, ergänzen oder nein. Erst dann CLAUDE.md 3.2 und 5 anpassen.
- **Weitere Groq-Modelle prüfen (Auftrag 2026-11-13, sobald Kapazität frei):** dieselbe Probe A/B mit z. B. `qwen/qwen3.8-27b`; nur bestandene Modelle als zusätzliches Kontingent (jedes Modell hat eigenes Tageslimit). Backup-Anleitung `scraper/ki_prompt_qwen.md` ist nicht freigegeben.
- **KI-Durchsatz (Frage 2026-11-13):** Bei ~10.000 Stellen reicht Groq gratis (≈ 100 Anzeigen/Tag mit `gpt-oss-120b`) nicht für den Erstbestand. Zu Beginn von Phase 4 klären: nur relevante Abschnitte, Vorrang nach Filterprofil, Auswertung beim Öffnen, weitere Groq-Modelle, Batch-API im Gratis-Tarif.
- **Zusatzfirmen:** Die Tabelle `laeufe` (Laufberichte mit Firmennamen) ist für alle lesbar; private Zusatzfirmen dürfen dort nicht sichtbar werden. Eigener Rechteplan auch für Facetten.
- **TK** (Techniker Krankenkasse): nur per JSF-Nachladen erreichbar; Playwright-Entscheidung in Phase 4.
- **„Ähnliche Stellen“** (Wettbewerbsanalyse 2026-11-12, erstmal nicht): gleiche Funktion/Level bei anderen Firmen; wieder aufgreifen, wenn mehr Firmen angebunden sind.

## Phase 5: Datenlage für zusätzliche Filter

**Stand 2026-12-04:** gebaut (lokal, `entwurf-ui`), Migration 033 nicht eingespielt, nichts veröffentlicht; Dokumentation Task 8. Die Tabelle unten ist die ursprüngliche Datenlage vor dem Bau.

**Nutzerwünsche für Phase 5 (2026-11-19, Q79):** „Ich möchte auf der Website in den Filtern auch Firmen ausschließen können. Außerdem möchte ich frühere Suchen speichern können“ (= Sperrliste für Firmen und gespeicherte Suchprofile, CLAUDE.md 4.1).

| Kriterium | Im Code/Schema | Fehlt noch |
|---|---|---|
| Mitarbeiterzahl als Spanne | `companies.mitarbeitende_ca`, Größenklasse | URL-/Abfrage-/Facettenanschluss; Datenqualität. Keine Klassenmitte als Zahl erfinden. |
| Berufserfahrung | `jobs.steckbrief.erfahrung_jahre` | Zahlenfilter; Mindestwert vs. Spanne vs. unbekannt klären. `jobs.ki.erfahrung` ist Freitext. |
| Gehalt | `jobs.steckbrief.gehalt` (min/max/waehrung/zeitraum) | Jahresnormalisierung, Wechselkurse, Schätzung. Monat nicht mit Jahr vergleichen. |
| Sprachen/Sicherheitsüberprüfung | `jobs.steckbrief`, `leseSteckbrief` | Nur Anzeige; `sicherheit=false` heißt auch „nichts erkannt“. |
| Studium/Anspruch | `jobs.studium`, `jobs.taetigkeit` (Migration 009) | Groq-Halte-Punkt; Whitelist entschieden (Q45–Q47, Phase 4a). |
| Personalverantwortung, Präsenztage, Remote-Gebiet | Arbeitsmodell/Remote-Boolean | Keine Einzelfelder; aus „Hybrid“ keine Präsenztage ableiten. |
| Benefits/Muss | Listen in `jobs.ki`, `leseKi` | Freitext, keine Urlaubstage oder Skill-IDs. |
| Marktrolle/Eigentümer/Alter | Name, Portal, Größe, Kategorie, Hauptsitz | Felder und Quellen fehlen; nicht aus Werbetext ableiten. |
| Suchprofile, Muss/Soll, Gewichte | `leseFilter`, `filterZuUrl`, `formZuUrl` | Keine gespeicherten Profile/Gewichte im Schema. |

**Anschlussfolge nach Freigabe:** `web/lib/filter.ts` → `web/lib/stellen.ts` **und** `ranking_stellen` (Migration 010; Änderungen als neue Migration) → Facetten → `web/app/stellen/page.tsx` → Tests. Sonst funktioniert ein Filter nur ohne Ranking-Auswahl. Quellbasis: `scraper/steckbrief.py`, `leseSteckbrief`, `leseKi`, Migrationen 001/005/009. **Gastschutz:** Migration 007 vergibt Spaltenrechte einzeln; neue KI-Spalten sind für Gäste gesperrt und dürfen nicht über Freitext oder breite RPCs umgangen werden; ob ein Kriterium Gästen angeboten wird, ist eine spätere Entscheidung. Bereits gebaut: `web/lib/stellendaten.ts` (siehe [Codex-Pakete](plans/2026-11-16-codex-pakete.md)).

## Phase 6 Teil 2: Pendelzeit – Datenquellen (Recherche Task 0, 2026-12-04)

- **Fahrplan [gtfs.de de_nv](https://gtfs.de/en/feeds/de_nv/)** (`nv_free/latest.zip`): CC BY 4.0, Quelle „DELFI e.V.“, 320 MB, gilt 30 Tage, Download ohne erkennbaren Login. Quellenangabe-Vorschlag: „Fahrplandaten: DELFI e.V. (gtfs.de), CC BY 4.0, bearbeitet.“ Eigene NVBW/DELFI-Lizenzseite nicht gefunden.
- **[Nominatim](https://operations.osmfoundation.org/policies/nominatim/):** absolut höchstens 1 Anfrage/s; **regelmäßige oder über einen Tag laufende Skripte höchstens 4/Minute**; eigener User-Agent; Ergebnisse cachen, gleiche Anfrage nie wiederholen; regelmäßiges Geocoding aus Apps „strongly discouraged“ (Graubereich). OSM-Quellenangabe Pflicht. Folge: Plan-Angabe „1/s“ (Pendelzeit-Plan, Globale Regeln) gilt für den Nachtlauf als 4/min.
- **[Wikidata Query Service](https://www.mediawiki.org/wiki/Wikidata_Query_Service/User_Manual):** 60 s je Abfrage, 60 s Rechenzeit je Minute und Client, 5 parallel je IP, bei 429 `Retry-After` beachten; beschreibender User-Agent mit Kontakt Pflicht. Daten CC0. **WDQS v1 laut Seite nur bis Juni 2027, ab Feb. 2027 evtl. schlechter** – betrifft auch die Ranglisten-Abrufe (STATUS P63).

## Künstliche Beispiele (aus `docs/beispiele/spaetere-phasen.json`)

Vollständig künstlich, reduziert; kein API-/Datenbankschema, kein Import, wird von Anwendung und Lauf nicht gelesen. Fälle: vier Gehalts-/Steckbriefvarianten, gültige KI-Zusammenfassung, Mail-Zuordnung (laufende Bewerbung, zwei Bewerbungen derselben Firma, fremder Nutzer, ähnliche fremde Domain, doppelte Nachricht, fehlender Text), Kalender (normal, von App erstellt, Berliner Sommerzeitgrenzen). Vor Nutzung als Regressionstests die jeweilige Phase klären; für ungeklärte Erwartungen keine grünen Tests behaupten. Der CV-Fall steht im CV-Plan.

```json
{
  "hinweis": "Vollständig künstliche, reduzierte Eingaben. Kein API-/Datenbankschema, kein Import und keine echte Nutzerinformation. Neue Funktionserwartungen vor Verwendung klären.",
  "filterdaten": [
    {"fall": "eur_jahr", "steckbrief": {"erfahrung_jahre": 3, "sprachen": [{"sprache": "Deutsch", "niveau": "B2"}], "gehalt": {"min": 70000, "max": 85000, "waehrung": "EUR", "zeitraum": "Jahr"}, "sicherheitsueberpruefung": false}},
    {"fall": "eur_monat", "steckbrief": {"erfahrung_jahre": 5, "sprachen": [], "gehalt": {"min": 6000, "max": 7000, "waehrung": "EUR", "zeitraum": "Monat"}, "sicherheitsueberpruefung": true}},
    {"fall": "chf_jahr", "steckbrief": {"erfahrung_jahre": 2, "sprachen": [], "gehalt": {"min": 85000, "max": 95000, "waehrung": "CHF", "zeitraum": "Jahr"}, "sicherheitsueberpruefung": false}},
    {"fall": "unbekannt", "steckbrief": {"erfahrung_jahre": null, "sprachen": [], "gehalt": null, "sicherheitsueberpruefung": false}}
  ],
  "ki_zusammenfassung": {
    "aufgaben": ["Kennzahlen auswerten", "Datenqualität prüfen", "Analysen dokumentieren"],
    "rahmen": ["Hybrides Arbeitsmodell"],
    "abschluss": "Abgeschlossenes fachlich passendes Studium",
    "erfahrung": "Mindestens drei Jahre relevante Erfahrung",
    "muss": ["SQL-Kenntnisse"],
    "benefits": [],
    "sprache": "de"
  },
  "bewerbungen": [
    {"id": "a1", "nutzer": "a", "firma": "Synthetische Firma A", "domain": "firma-a.example.invalid", "referenz": "TEST-101", "status": "beworben"},
    {"id": "a2", "nutzer": "a", "firma": "Synthetische Firma A", "domain": "firma-a.example.invalid", "referenz": "TEST-102", "status": "beworben"},
    {"id": "b1", "nutzer": "b", "firma": "Synthetische Firma A", "domain": "firma-a.example.invalid", "referenz": "TEST-101", "status": "beworben"}
  ],
  "mailfaelle": [
    {"fall": "referenz_vorhanden", "nutzer": "a", "nachricht_id": "m1", "von": "jobs@firma-a.example.invalid", "betreff": "Einladung zu TEST-101", "text": "Wir möchten ein Gespräch vereinbaren."},
    {"fall": "mehrdeutig", "nutzer": "a", "nachricht_id": "m2", "von": "jobs@firma-a.example.invalid", "betreff": "Ihre Bewerbung", "text": "Wir möchten ein Gespräch vereinbaren."},
    {"fall": "aehnliche_fremde_domain", "nutzer": "a", "nachricht_id": "m3", "von": "jobs@firma-a.example.invalid.evil.invalid", "betreff": "TEST-101", "text": "Synthetischer fremder Absender."},
    {"fall": "doppelte_nachricht", "nutzer": "a", "nachricht_id": "m1", "von": "jobs@firma-a.example.invalid", "betreff": "Einladung zu TEST-101", "text": "Wir möchten ein Gespräch vereinbaren."},
    {"fall": "fehlender_text", "nutzer": "a", "nachricht_id": "m4", "von": "jobs@firma-a.example.invalid", "betreff": "Ihre Bewerbung", "text": null}
  ],
  "kalenderfaelle": [
    {"fall": "normal", "nutzer": "a", "event_id": "e1", "start": "2026-11-17T09:00:00Z", "zeitzone": "Europe/Berlin", "von_app_erstellt": false},
    {"fall": "app_termin", "nutzer": "a", "event_id": "e2", "start": "2026-11-18T09:00:00Z", "zeitzone": "Europe/Berlin", "von_app_erstellt": true},
    {"fall": "nicht_existierende_wanduhrzeit", "lokale_zeit": "2026-03-29T02:30", "zeitzone": "Europe/Berlin", "fachliche_behandlung": "um 1 Stunde nach vorn verschieben (03:30)"},
    {"fall": "doppelte_wanduhrzeit", "lokale_zeit": "2026-10-25T02:30", "zeitzone": "Europe/Berlin", "fachliche_behandlung": "erstes Vorkommen (Sommerzeit, +02:00)"}
  ],
  "bestehende_invarianten": [
    "Nutzerdaten nicht über Nutzergrenzen zusammenführen.",
    "Status aus E-Mails automatisch setzen mit Hinweis und „Rückgängig“ (Q142 ersetzt „nur vorschlagen“).",
    "Fremde Kalendertermine nicht verändern.",
    "Persönliche Texte nicht an Groq senden.",
    "Aus unbekannten Werten keine belegten negativen Tatsachen ableiten."
  ]
}
```

## Gehaltsschätzung: Vorab-Prüfung (Claude, 2026-11-19)

- **Entgeltatlas der Bundesagentur:** nur als Webseite, keine offizielle Schnittstelle. Die Statistik-API der Bundesagentur (seit Dezember 2025) liefert bisher nur „Aktuelle Eckwerte“; die bundesAPI-Projekte decken nur Jobbörse und Bewerberbörse ab. Automatisches Auslesen der Webseite wäre gegen Regel 3.5 → entfällt (Q134). Neu prüfen, falls die Statistik-API Entgeltdaten aufnimmt.
- **EU-Entgelttransparenzrichtlinie (2023/970):** Umsetzungsfrist 7.6.2026 verpasst; laut Verfassungsblog (6.11.2026) noch kein Referentenentwurf; deutsches Gesetz frühestens 2027. Art. 5 verlangt Gehaltsinformation vor dem ersten Gespräch, nicht zwingend in der Anzeige. Folge: Gehaltsangaben in Anzeigen bleiben vorerst freiwillig, die Schätzung wird oft gebraucht.
- Quellen: statistik.arbeitsagentur.de (API-Seiten), github.com/bundesAPI/jobsuche-api, verfassungsblog.de (6.11.2026), haufe.de (Stand Juni 2026).

## Bewerben-Helfer: Vorab-Prüfung (2026-11-19, Q173–Q185)

**Rechtliches (Stand 2026-11-19, keine Rechtsberatung):**
- SmartRecruiters, Candidate Terms of Use („Last modified on 14th May 2019“): verbietet „Use automatic means to access content or data from other users“, also fremde Daten; Ausfüllen der eigenen Daten nicht erfasst.
- Greenhouse: keine Bewerber-Nutzungsbedingungen; der Hauptvertrag (MSA, „Last Updated: February 1, 2026“) bindet nur die Firma als Kunden.
- Workday, Website-Bedingungen („Last Updated: 13/08/2026“): „Develop or use any applications that interact with our Sites without our prior written consent“. Gilt für workday.com und Seiten, die ausdrücklich darauf verweisen; ob eine Karriereseite `*.myworkdayjobs.com` darauf verweist, wird je Seite geprüft. Graubereich, Risiko gering (Kontosperre, keine Strafbarkeit).
- Personio, Lever: keine Bewerber-Nutzungsbedingungen gefunden; es gelten die Hinweise der jeweiligen Firma.
- Deutsches Recht: kein Überwinden von Zugangssicherungen (§ 202a StGB nicht berührt), private Nutzung (kein UWG), eigene Daten des Nutzers (DSGVO-Haushaltsausnahme für den Admin; für Freunde ist jobradar wie bisher Verantwortlicher). Absenden und Einwilligungen gibt der Mensch selbst.
- Grenzen: keine Tarnung (Q184), kein Absenden, keine Captchas, keine Massen-Registrierung, kein Speichern von Passwörtern (CLAUDE.md 3.6).
- Chrome Web Store (erst bei Veröffentlichung, Q63): Berechtigung „alle Websites“ verlängert die Prüfung und braucht Begründung und Datenschutzerklärung.

**Folgen für andere Pakete:**
- Runde 1 (Nr. 0): Art je Anlage (Q182); Anschreiben-Block wiederverwendbar für „Bewerbung anlegen“.
- Phase 6a/6b (Nr. 10/11): `cv_ergebnisse.empfohlen` kann zwei CVs enthalten; für Nicht-Admins rechnet 6b nur auf Knopfdruck, bei Link-Bewerbungen ohne Stelle erst der Nachtlauf.
- Erweiterung (`kern.mjs`, `manifest.json`): neue Seitenberechtigung, Inhalts-Skript, Sperrlisten; Neu-Laden durch die Nutzer.
- Phase 4b/Link-Schnellstart: ATS-Erkennung aus dem Link wählt den Adapter. Phase 4g-1: findet zu Portal-Anzeigen den Original-Link, auf dem der Helfer arbeiten kann.
- Phase 3 (Nr. 13): Mails „Konto bestätigen“ können den Konto-Merker setzen; „Abgeschickt“ und Eingangsbestätigung widersprechen sich nicht.
- Bewerbungsformular-Runde: Knopf „Bewerbung anlegen“ unter „Merken“; Standardwerte für Gehaltswunsch, Kündigungsfrist, frühesten Start.
- Datenschutzseite: Erweiterung läuft auf allen Seiten, füllt nur in Tabs, die jobradar geöffnet hat.
- CLAUDE.md Backlog „Automatisch bewerben“: beantwortet als Ausfüllhilfe ohne Absenden.
