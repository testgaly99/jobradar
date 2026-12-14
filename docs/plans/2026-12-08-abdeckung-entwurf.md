# Alle Karriereseiten finden und alle Stellen auslesen – Entwurf

Stand 08.12.2026 ~19:50 Europe/Berlin, Claude. **Entwurf, nicht freigegeben.** Auftrag (Nutzer `/goal`, Wortlaut):
„finde eine Lösung, um alle Karriereseiten zuverlässig zu finden und alle Stellen auszulesen. Dieses Bottleneck muss
beseitigt werden. Sei kreativ.“ Ergänzt P89 (`2026-12-08-groq-stau-p89-entwurf.md`) und Plan
`2026-12-06-abrufmodell-filter-zuerst.md`.

## Engpässe in Zahlen (gemessen)

1. **Finden:** 1.685 Firmen, 293 aktiv (17 %). Öffentliche nicht aktive Firmen (06.12.): Karriereseite nicht gefunden
   185 (175 davon Seite erreicht, Anbieter unerkannt: Phenom/Radancy/Avature/Eightfold/SuccessFactors auf eigener Domain),
   Workday 43, 403 36, robots 31, SuccessFactors/SmartRecruiters 19, nicht erreichbar 13. Karriere-Suche (Websuche über
   Claude-Abo) findet 11 von 40 (27 %), 40 Firmen/Lauf.
2. **Abrufen:** 30–45 Firmen pro Nacht, 112 verschiedene in 7 Tagen; 15 Sitemap-Firmen > 5 Min.; höchstens 300 neue
   Stellen je Firma und Nacht. Der Lauf arbeitet die Firmen **nacheinander** ab, obwohl die Höflichkeitsregel
   (1 Anfrage/s) nur **je Domain** gilt.
3. **Auswerten:** P89.

## Menschlicher Weg (Maßstab)

Ein Mensch würde nicht 1.685 Websites einzeln absuchen, sondern (a) nachsehen, **wo die Firmen ihre Stellen ohnehin
melden**, und dem Link zum Original folgen, (b) in einem **Verzeichnis** nachschlagen, welche Firma welches
Bewerbersystem nutzt, und (c) mehrere Firmen **gleichzeitig** bearbeiten.

## Lösungsbausteine (kreativ, je mit Risiko)

**F1 – Bundesagentur für Arbeit als Wegweiser zum Original (Finden + Lücken):** Die Jobbörse der BA hat eine öffentliche
JSON-Schnittstelle (`rest.arbeitsagentur.de/jobboerse/jobsuche-service`, Kopf `X-API-Key: jobboerse-jobsuche`,
Parameter u. a. `arbeitgeber`, `wo`, `umkreis`, `veroeffentlichtseit`). Viele Arbeitgeber spiegeln ihre Stellen dorthin;
die Detailansicht enthält oft den Link zur Originalanzeige im Bewerbersystem. Nutzung **nur als Wegweiser**: aus dem
Original-Link Domain/ATS ableiten (vorhandener `erkenne_portal`), danach liest der normale Adapter die offizielle Seite
(CLAUDE.md 3.5 bleibt gewahrt). Kein Abruf vom Nutzer-PC; Abfragen je Firma, gedrosselt, nur auf Actions.
Offen: Nutzungsbedingungen 2026 nicht gefunden; Feldname des Original-Links nicht belegt (`externeUrl` in
Community-Doku nicht bestätigt) → erst Probe mit 5 Firmen (Klick-OK). Entscheidung Nutzer: BA ist kein Karriereportal
einer Firma, aber auch keines der verbotenen Portale (Stepstone/LinkedIn/Indeed/Glassdoor/kununu).

**F2 – Common Crawl als Telefonbuch der Bewerbersysteme (Finden, ohne Last bei Firmen):** Der öffentliche Index
(`index.commoncrawl.org`, Präfix-/Domainsuche) listet bereits gecrawlte Adressen wie `*.myworkdayjobs.com`,
`*.jobs.personio.de`, `boards.greenhouse.io/*`, `*.wd3.myworkdayjobs.com`, `career*.successfactors.eu`. Einmal je Monat
alle Mandanten-Kennungen je ATS ziehen, offline mit den Firmennamen abgleichen (vorhandene Namensprüfung
`_gleiche_firma`/Impressum aus Mandantenliste #64/#71), Treffer wie Teil C belegen. Kostet kein Abo-Kontingent und
fragt keine Firmenseite an. Ergänzt die bisherige Mandantenliste um Workday/SuccessFactors/Avature/Eightfold.

**F3 – Adapter für die großen Restgruppen (Auslesen):** Workday (43; öffentliche JSON-Schnittstelle `…/wday/cxs/…/jobs`,
heute gesperrt → 11a neu verifizieren, robots prüfen), SuccessFactors/SmartRecruiters (19), Phenom (gebaut, Blättern-Fix
P73 (3) freigeben), Radancy/Avature/Eightfold (Anbieter-Erkennung am Quelltext ist seit #59 da, Adapter fehlen). Je
Adapter 2 echte Firmen testen (CLAUDE.md 9).

**F4 – Paralleler Abruf (Durchsatz ×4–8, Höflichkeit unverändert):** (a) Innerhalb eines Laufs mehrere Firmen
gleichzeitig (Thread-Pool, pro Domain weiter strikt nacheinander mit 1 Anfrage/s; gleiche Domain nie parallel).
(b) Alternativ den Nachtlauf in N Teil-Jobs (Matrix) aufteilen, Firmenliste nach Hash verteilt; öffentliches Repo =
Actions-Minuten frei. Ziel: jede aktive Firma mindestens alle 7 Tage (heute verfehlt). Risiko: mehr Gleichzeitigkeit
in der Datenbank (Schreiben je Firma getrennt, vorhanden) und GitHub-Bedingungen (Scraping läuft dort schon heute;
Umfang moderat halten).

**F5 – Nur Neues laden:** Sitemap-`lastmod`/ATS-Änderungsdatum nutzen, unveränderte Stellen nicht erneut laden
(„verworfen bekannt“ wirkt schon); erst Region-Stellen vollständig laden, Rest danach (Plan „Filter zuerst“).

**F6 – 403/robots (67 Firmen):** robots bleibt verboten (CLAUDE.md 3.5). Für 403: Abruf über GitHub-Runner wechselnder IP
ist schon der Fall; F1/F2 können für diese Firmen ein anderes, erlaubtes Bewerbersystem (z. B. Workday-Mandant)
aufdecken. Keine Umgehung von Schutzmaßnahmen.

## Verworfen

Kommerzielle Job-Aggregatoren/Portale (CLAUDE.md 3.5), Firecrawl ohne Zustimmung (kostet), Umgehen von 403/robots/
CAPTCHAs, Abrufe vom Nutzer-PC, Mehrfachkonten.

## Reihenfolge (Vorschlag, je Klick-OK für echte Läufe)

1. F4a paralleler Abruf (größter Hebel auf „alle Stellen auslesen“, rein Code, Tests mit Attrappen).
2. F2 Common-Crawl-Mandantenliste (Probe 1 ATS, nur Zahlen) → dann alle ATS.
3. F1 BA-Probe 5 Firmen (Bedingungen + Feldnamen klären) → Nutzerentscheid.
4. F3 Workday-Adapter (11a), dann Radancy/Avature/Eightfold nach Zahl betroffener Firmen.
5. Karriere-Suche 4×/Nacht (Q691) läuft parallel für den Rest.

## Befund F2 (08.12. ~18:55, Claude, Quellen gelesen über Websuche-Helfer)

Kleinster Bau: Skript erzeugt aus dem CC-Index eine CSV `ats,slug,company_name` (Name leer); `scraper/mandanten.py`
(`lade_liste` schlüsselt auch über den Slug) + `mandantenliste.yml` Modus `messen` laufen unverändert. **Hindernis:**
`https://index.commoncrawl.org/robots.txt` = `User-agent: *` / `Disallow: /` (Ausnahmen nur Startseite, `collinfo.json`
u. Ä., nicht die CDX-Endpunkte), Kommentar darin: „this file is for crawlers, and doesn't mean that you should not talk
to the CDX API.“ `http.py` respektiert robots.txt strikt (CLAUDE.md 3.5) → Ausnahme nur per Nutzerentscheid. Weiter:
Index-Seite „Please do not overload the URL index server“, für Massenabfragen Columnar Index (Parquet, groß) empfohlen;
Paginierung (`page`, `showNumPages`) laut pywb nur bei ZipNum-Index, für CC nicht belegt; neuester Index CC-MAIN-2026-47;
ToU (Stand 07.03.2024) ohne Verbot privater Nutzung, verlangen Achtung von Rechten Dritter.

## Befund F1 (08.12. ~19:00, Claude, Quellen gelesen über Websuche-Helfer)

Inoffizielle Schnittstelle (bundesAPI/jobsuche-api, openapi 2.1.0): Trefferliste hat `externeUrl` („Externe URL zur
Stellenanzeige (optional)“, nullable), Detail `arbeitgeberdarstellungUrl`; Header `X-API-Key: jobboerse-jobsuche`;
keine Grenzen, keine Lizenz dokumentiert. **Nutzungsbedingungen arbeitsagentur.de (Stand 10.11.2026), Ziffer 2a Abs. 3:**
unzulässig, „Robots, Webspider oder ähnliche Technologien einzusetzen“ sowie „unautorisiert Kommunikations- bzw.
Programmierschnittstellen einzurichten oder zu nutzen und so Inhalte … zum Zweck der Datensammlung und -auswertung
auszulesen“. `rest.arbeitsagentur.de/robots.txt` antwortete dem Helfer mit 403 (nicht gelesen). → Widerspricht CLAUDE.md
3.5; Empfehlung: F1 streichen (Nutzerentscheid).

## Befund F3 Workday (08.12. ~19:40, Claude)

**Korrektur:** Workday ist nicht wegen 11a gesperrt (11a = Formular-Ausfüllen der Erweiterung), sondern wegen **Q76**
(entschieden): „Workday/SuccessFactors nur über die angebotene Sitemap und die Stellenseiten, **nie `/wday/cxs/`**“, weil
die Workday-Bedingungen das Auslesen ihrer Schnittstellen verbieten. Ein CXS-Adapter wurde gebaut (7 Tests grün) und
**verworfen**, bevor er committet wurde. robots.txt NVIDIA (Helfer 08.12.): `Sitemap: …/NVIDIAExternalCareerSite/siteMap.xml`,
`Allow: /NVIDIAExternalCareerSite/`, `/wday/` nicht gesperrt; Siemens 401; Workday-Bedingungsseite 404 (nicht neu gelesen).
Jeder gefundene Workday-Link läuft schon heute durch `einrichtung._sitemap_portal` (Q76-Weg). Warum die 43 trotzdem nicht
aktiv sind, ist **nicht geprüft** (Kandidaten: keine Sitemap-Zeile, `sitemaps[0]` = falscher Seitenbereich, Stellenseiten
ohne JSON-LD). Nächster Schritt nur mit Nutzerentscheid: Q76-konforme Diagnose-Probe (robots/Sitemap/JSON-LD je Firma).

**Rechtsprüfung neu (Q707 „Der rechtliche Aspekt hat immer Vorrang“, Helfer 08.12. ~20:05, Kurzzitate über Webabruf):**
`https://workday.com/en-us/legal/site-terms.html` (Last Updated 08/13/2026), Abschnitt 2 verbietet u. a. „robots or similar
data gathering or extraction methods designed to scrape or extract data from our Sites“, „Bypass or ignore instructions
contained in our robots.txt file“, „Develop or use any applications that interact with our Sites without our prior written
consent“; Geltung: „www.workday.com and all associated web pages, websites“ (Karriereseiten nicht ausdrücklich genannt;
`myworkdayjobs.com` wird von Workday betrieben → als „associated website“ vertretbar). Dafür: robots.txt bietet die
Sitemap an, Workday-Doku „automatically sends these fields to Google for Jobs“, BGH I ZR 224/12 (Screen Scraping nicht
per se unlauter). Fußzeilen-Bedingungen der Karriereseite nicht lesbar (nur JavaScript). **Urteil Claude: nicht
eindeutig erlaubt → nach Q707 nicht ausbauen.** Heute lesen mindestens Pfizer, NXP (2 Einträge), Amadeus über den
Sitemap-Weg Workday-Seiten (`data/companies.csv`); private DB-Firmen nicht gezählt. Entscheidung Nutzer offen.

## Rechtsprüfung weiterer Anbieter (Q707-Regel, Helfer 08.12. ~20:15, Zitate über Webabruf = nicht garantiert wortgetreu)

- **Phenom:** `phenom.com/terms--conditions` gilt für „the website www.phenom.com“; „the Terms and Conditions do not apply
  to Phenom's platform as provided to its customers“. Karriereseite EnBW ohne Bedingungslink; robots `/widgets` bei 27
  Portalen erlaubt (Probe 47638087358); Thales robots.txt 404. → **nach Aktenlage erlaubt.**
- **Radancy** (Standard-Terms = Kundenverträge, „API Use Policy“ nicht gefunden), **Avature** (Terms nur eigene Seite,
  keine Robots-Klausel), **Eightfold** (Acceptable Use Policy ohne Scraping-Klausel; Careers-Seiten nicht geprüft) →
  **unklar**; vor jedem Adapter eigene Prüfung mit Originalwortlaut.
- **Greenhouse** Job-Board-GET ohne Anmeldung dokumentiert; **Ashby** „public job posting API“; **Personio/Recruitee**
  nicht abrufbar (429/404) → als Prüfpunkt offen.

**Nachprüfung 08.12. ~20:15 (Helfer sonnet, nur Anbieter-Seiten, Zitate über Webabruf = nicht zeichengenau):**
- **Phenom:** Zitat bestätigt: „For purposes of clarity, the Terms and Conditions do not apply to Phenom's platform as provided to its customers.“ Bot-Verbot (Abschn. 4) gilt nur für phenom.com. Kundenverträge unbekannt → Helfer „unklar“, Claude: Website-Verbot erfasst Kundenseiten ausdrücklich nicht, kein anderes Verbot gefunden → bleibt **nach Aktenlage erlaubt**.
- **Radancy:** Terms-of-Use 404; „API Use Policy: Job Feeds“ (radancy.com/?p=1594) regelt nur Radancys Zugriff auf Kunden-ATS; Datenschutz gilt nicht für Kunden-Karriereseiten → **unklar** (weder Verbot noch Freigabe). Betrifft Barclays (`search.jobs.barclays`) → Titel-Parser nicht bauen ohne Nutzerentscheid.
- **Avature:** avature.net/terms-of-use nur „this Web site“; „may not be copied, reproduced, republished … without Avature's prior written consent“, „personal, non-commercial use“ → **unklar**, Restrisiko.
- **Eightfold:** AUP (Aug 2025) ohne Robots-/Scraping-Klausel, Terms-of-Use 404 → **unklar**.
- **Personio:** Entwickler-Doku „You can transfer job postings from Personio to your career site via XML feed.“; Website-AGB 429/403 → **unklar, Tendenz erlaubt**.
- **Recruitee/Tellent:** Careers-Site-API „to display a list of job offers“; tellent.com/terms (15.06.2026) ohne Scraping-Klausel, Careers Site „to provide the public with a list of job opportunities“ → **unklar, Tendenz erlaubt**. **Ab 10.02.2027 Token für `/offers`** (STATUS P92).

## Nicht geprüft

BA-Nutzungsbedingungen 2026 und Original-Link-Feld; Common-Crawl-Abdeckung je ATS; tatsächliche Anbieter der 185;
GitHub-Toleranz für parallele Läufe; Datenbank-Last bei parallelem Schreiben.

## Quellen (08.12.2026)

- BA-Jobsuche-API (Community-Doku): https://github.com/bundesAPI/jobsuche-api ·
  https://dev.to/fast_data_asap/germanys-job-board-has-a-free-json-api-821306-open-jobs-and-what-its-facets-reveal-2116
- Common Crawl Index: https://index.commoncrawl.org/ · https://commoncrawl.org/cdxj-index
