# Nachprüfung 11a: Workday und SmartRecruiters – 15.12.2026

## Auftrag und Regeln

Frage: Darf der Bewerben-Helfer (füllt nach Klick des Nutzers Felder vor, sendet nie ab, keine Passwörter, keine Häkchen) Formulare von Workday und SmartRecruiters befüllen? Unabhängige Nachprüfung zur Codex-Vorprüfung vom 30.11. (`bewerben-formularpruefung-2026-11-30.md`) und zu Q420 (Workday gesperrt lassen) und Q708 (Workday-Auslesen ausgesetzt).
Regeln: nur serverseitige Werkzeuge (WebSearch/WebFetch), keine Abrufe vom Nutzer-PC, keine Anmeldung, nichts eingegeben, kein CAPTCHA. 10 von 12 erlaubten Seitenabrufen genutzt. Alle Abrufe am 15.12.2026. Zitate stammen aus dem Abrufwerkzeug (Kurzfassung mit Teilzitaten, Originalseiten nicht selbst gesehen); wo nur eine Zusammenfassung kam, steht das dabei.

## Workday

### Quellen

1. [Workday Site Terms](https://www.workday.com/en-us/legal/site-terms.html), „Last Updated: 08/13/2026“, abgerufen 15.12.2026.
   - Geltungsbereich: „apply to your access to and use of (a) the website located at www.workday.com and all associated web pages“ (gekürzt) – Geltung für workday.com und zugehörige Seiten.
   - Abschnitt 2: „Use any data mining, robots or similar data gathering or extraction methods designed to scrape or extract data from our Sites“ – verboten: Robots/Scraping zur Datenextraktion.
   - Abschnitt 2: „Bypass or ignore instructions contained in our robots.txt file“ – robots.txt nicht ignorieren.
   - Abschnitt 2: „Develop or use any applications that interact with our Sites without our prior written consent“ – Anwendungen, die mit den Seiten interagieren, nur mit schriftlicher Zustimmung.
   - Abschnitt 2 (gekürzt): „…could damage, disable, overburden or impair the functioning of our Sites“.
   - Nicht enthalten: Wörter „bots“, „scripts“, Browser-Erweiterungen, „Karriereseiten“, „Bewerber“; die Formulierung „interfere with proper working“ steht so nicht da.
2. Frühere Befunde (Codex/Claude 02.–03.12.): Karriereseiten NVIDIA und Workday selbst verweisen im Seitenfuß nicht auf die Site Terms; Workdays Kontoformular vereinbart nur „I agree to creating this account…“ plus Recruitment Privacy Statement; NVIDIAs Kontoformular bindet NVIDIAs Terms (Automatisierungsverbot, Abschnitt 3.2, Wortlaut unbestätigt). Von mir nicht erneut geprüft (Seiten per Abruf leer, siehe unten).
3. Karriereseite-Abruf `nvidia.wd5.myworkdayjobs.com/NVIDIAExternalCareerSite`: Abrufwerkzeug bekam leeren Inhalt (nur per JavaScript aufgebaut). Footer, Formulare, iframes, CAPTCHA damit nicht serverseitig prüfbar.

### Unterscheidung Auslesen / Selbst-Ausfüllen

Die Site Terms unterscheiden nicht. Das Verbot „applications that interact with our Sites“ ist weit gefasst und würde ein Ausfüll-Werkzeug dem Wortlaut nach erfassen, falls die Terms für die Karriereseite gelten. Eine Ausnahme für Autofill/Passwortmanager steht nicht darin. Ob sie gelten, ist nicht belegt (kein Verweis im Seitenfuß, kein Vereinbarungs-Häkchen bei Workday selbst; bei NVIDIA stattdessen NVIDIAs eigene Terms).

### robots.txt (nur zur Information)

- `nvidia.wd5.myworkdayjobs.com/robots.txt`: Zusammenfassung des Werkzeugs (kein Volltext): gilt für alle Crawler; Hauptkarriereseite „/NVIDIAExternalCareerSite/“ erlaubt; gesperrt: Research-Seiten, Talent Community, Recruiting-Ads, Facet-Refresh; Sitemap „…/NVIDIAExternalCareerSite/siteMap.xml“.
- `workday.wd5.myworkdayjobs.com/robots.txt`: `User-agent: *`; erlaubt vier Site-Pfade (`/Workday/`, `/Workday_Early_Career/`, `/Workday_Executive_Site/`, `/Workday_Jobs/`), gesperrt `/refreshFacet/`; vier Sitemaps.
- Bewerbungsseiten (`…/apply`) sind darin nicht ausdrücklich gesperrt; der Helfer liest ohnehin nicht aus.

### Technische Merkmale (zwei Formulare)

Selbst nicht prüfbar (Seiten JavaScript-only, Abruf leer; Formular liegt hinter Konto). Stützt sich auf Nutzer-Screenshots 02.12. (NVIDIA, Workday) und Sekundärquellen (Hochschul-Anleitungen, per Websuche): Konto je Arbeitgeber nötig vor dem Formular; Assistent mit 6–7 Schritten; Start-Optionen „Autofill with Resume / Apply Manually / Use my last application“ (Wesleyan-Anleitung, nach Suchauszug); Lebenslauf-Upload mit Parser. `autocomplete`-Attribute, iframe, CAPTCHA: **nicht belegt**. Die Selektoren (`data-automation-id`) sind nicht öffentlich dokumentiert (Suche ohne Treffer).

### Ergebnis Workday: **Sperre** (bestehende Entscheidung Q420 bestätigt)

Begründung: Ausdrückliches Verbot nicht freigegebener interagierender Anwendungen in den Site Terms, kein Weg, die Nichtgeltung für Karriereseiten zu beweisen; Arbeitgeber (NVIDIA) binden zusätzlich eigene Automatisierungsverbote ein; Konto + Mehrschritt-Assistent hinter Login, nichts davon ohne Anmeldung prüfbar; Workdays eigenes „Autofill with Resume“ deckt den Bedarf. Risiko Kontosperre beim Bewerberkonto (je Arbeitgeber) wiegt schwerer als der Nutzen. Kein neuer Grund zur Änderung.

## SmartRecruiters

### Quellen

1. [Candidate Terms of Use](https://www.smartrecruiters.com/legal/terms-of-use/), „Last modified on 14th May 2019“, abgerufen 15.12.2026 (Werkzeug: Text vollständig, nicht abgeschnitten).
   - „apply to you („You“, „Your“) when You use our Talent Acquisition Platform and our services“; Kandidaten: „when You apply, You have access to a Candidate Portal“.
   - Verbote (Abschnitt 1): „Use automatic means to access content or data from other users;“ – automatischer Zugriff auf Daten **anderer** Nutzer; „Harvest, collect, gather or assemble information or data regarding other users without their consent;“ – Daten anderer sammeln.
   - „…could damage, disable, overburden or impair any SmartRecruiters server“ – Überlastung.
   - Nicht erwähnt: Robots, Skripte, Software, Browser-Erweiterungen, Autofill.
2. Customer Terms (Suchauszug, nicht von mir abgerufen): untersagen Kunden „software or automated agents or scripts“ für Mehrfachkonten, automatisierte Suchen, Datenabzug aus Bewerbungen – bindet Arbeitgeber, nicht Bewerber.
3. [Candidate Privacy Policy](https://www.smartrecruiters.com/legal/candidate-privacy-policy/), „Latest update, 01/03/2026“, abgerufen 15.12.2026: enthält nichts zu Bots, Skripten, Erweiterungen, Autofill oder Bewerberpflichten.
4. Probe Solidigm (`jobs.smartrecruiters.com/Solidigm/744000135309309-…`), abgerufen 15.12.2026: Stellenseite zeigt „I'm interested“-Knöpfe, Fußzeile „Privacy Notice“ (Arbeitgeber) und „Candidate Privacy Policy“ (SmartRecruiters), **kein Link auf Nutzungsbedingungen**, kein Zustimmungstext. Der Formularlink `…/oneclick-ui/company/Solidigm/publication/…` lieferte dem Abrufwerkzeug **HTTP 403** (Bot-Schutz gegenüber automatischem Abruf, passt zu Hinweis auf DataDome vom 04.12.; Anbieter selbst nicht bestätigt).

### Unterscheidung Auslesen / Selbst-Ausfüllen

Die Candidate Terms verbieten nur automatischen Zugriff auf Daten **anderer** Nutzer und Datensammeln über andere. Das Ausfüllen der eigenen Bewerbung durch den Bewerber mit einem Hilfsmittel wird weder verboten noch erlaubt; die Terms sind erkennbar auf Scraping fremder Daten ausgerichtet. Beim Ausfüllen eigener Daten (Helfer liest keine fremden) ist die Klausel nicht einschlägig – wörtliche Lesart. Stand der Terms: 2019, ob heute noch gültig, nicht belegt.

### robots.txt (nur zur Information)

- `jobs.smartrecruiters.com/robots.txt`: **404** (keine Datei).
- `careers.smartrecruiters.com/robots.txt`: 302-Weiterleitung auf `https://jobs.smartrecruiters.com/` (keine eigene Datei erreichbar). Keine Einschränkung auffindbar.

### Technische Merkmale (zwei Formulare)

Nur teilweise belegbar. Stellenseiten (Solidigm; Bosch-Seite per Suche nur als Liste bestätigt, Einträge teils „Do Not Apply“-Testjobs) sind serverseitig lesbar; das eigentliche Formular (`oneclick-ui`) nicht (403). Aus Suchauszügen: „Easy Apply“ mit Lebenslauf-Parsing; Application API existiert („submit … without visiting the job ad“). Konto vor dem Formular, iframe, mehrseitiger Ablauf, CAPTCHA, `autocomplete`-Attribute, Upload-Feld: **nicht belegt**. Zweiter Arbeitgeber (Bosch, Ubisoft, Inter IKEA aus 04.12.): Formular nicht geprüft.

### Ergebnis SmartRecruiters: **Ungeklärt** (Empfehlung: vorerst gesperrt lassen)

Begründung: Rechtlich spricht der Wortlaut der Candidate Terms nicht gegen Ausfüllen eigener Daten (tendenziell unkritisch), aber (a) Terms von 2019, Geltung für Karriereseiten der Arbeitgeber nicht belegt, kein Terms-Link auf der geprüften Stellenseite; (b) Arbeitgeberbedingungen im Formular unbekannt; (c) Formular hinter Bot-Schutz (403), kein einziges Formular technisch ansehbar, daher kein belastbarer Fixture-Nachbau und Risiko, dass das Setzen von Feldern als Bot gewertet wird; (d) „Easy Apply“ ist Ausweichlösung. Freigabe wäre nur mit Nutzer-Screenshots der Formularseiten (Seitenfuß, Pflichthäkchen, CAPTCHA) bei zwei Arbeitgebern vertretbar.

## Abweichungen zur Codex-Vorprüfung vom 30.11.

- Bestätigt: Workday Site Terms (Verbot interagierender Anwendungen, nun mit Stand 08/13/2026 und wörtlichen Zitaten) und SmartRecruiters Candidate Terms (nur Daten anderer Nutzer).
- Präzisiert: Codex las die SmartRecruiters-Terms als Grund für pauschale Sperre; Wortlaut trägt das nicht (kein Verbot eigener Ausfüllhilfe). Sperre bleibt aus technischen/Unklarheitsgründen, nicht wegen der Terms.
- Neu: SmartRecruiters `jobs.smartrecruiters.com/robots.txt` = 404; Formularlink liefert 403 beim Abruf; Stellenseite zeigt keinen Terms-Link.
- Keine Abweichung im Endergebnis (beide bleiben gesperrt).

## Nicht geprüft

- Wortlaut NVIDIA Terms of Service 3.2 (nicht erneut abgerufen).
- Footer und Terms-Links auf Workday-Karriereseiten (JavaScript-only, Abruf leer).
- Alle Formulare beider Systeme technisch (Konto, iframe, Schritte, CAPTCHA, `autocomplete`, Upload): nur Nutzer-Screenshots/Sekundärquellen, keine eigene Ansicht; für SmartRecruiters kein Formular gesehen.
- Zweiter SmartRecruiters-Arbeitgeber; Gültigkeit der Terms von 2019; Customer Terms nur aus Suchauszug.
- Robots.txt NVIDIA nur als Zusammenfassung des Werkzeugs, nicht im Volltext.
- Rechtliche Beurteilung nach deutschem/EU-Recht (keine Rechtsberatung).

## Vorschlag Klickfragen

**Workday** – „Workday im Bewerben-Helfer nach Nachprüfung 15.12.?“
1. „Gesperrt lassen (Empfohlen)“ – Site Terms verbieten interagierende Anwendungen ohne Zustimmung; Hinweis-Dialog mit CV-Info bleibt (Q420).
2. „Workday anfragen, ob der Helfer erlaubt ist“ – schriftliche Zustimmung einholen.
3. „Freigeben mit Warnhinweis“ – nicht empfohlen (Kontosperre-Risiko, NVIDIA-Verbot).

**SmartRecruiters** – „SmartRecruiters im Bewerben-Helfer?“
1. „Gesperrt lassen, Screenshots abwarten (Empfohlen)“ – Terms unkritisch, aber Formulare und Bot-Schutz nicht prüfbar.
2. „Screenshots von zwei Arbeitgeberformularen liefern, dann neu entscheiden“ – ohne Eingabe, nur ansehen.
3. „Freigeben mit Warnhinweis“ – nicht empfohlen (Formular unbekannt, Bot-Erkennung möglich).
