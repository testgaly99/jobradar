# Anzeige mit dem Chrome-Knopf merken

**Für Nutzer:** Herunterladen und Schritt-Anleitung (Chrome und Edge) stehen auf der Jobradar-Seite **Konto** → Abschnitt „Browser-Erweiterung“. Die Anleitung unten ist für die Entwicklung aus diesem Ordner.

Lokale Version 0.2.0 für Chrome. Der automatische Ablauf wurde mit künstlichen Daten in einem frischen Chrome-Testprofil geprüft; bestehende Nutzerprofile und Konten wurden nicht verändert. Nichts veröffentlicht.

Ausfüllhilfe nur in ausdrücklich aus Jobradar gestarteten Tabs. Inhaltsskripte werden für die verbundene App, den genauen Zielhost und geprüfte ATS-Hosts registriert; auf Jobportal-Adressen wird kein Helferskript geladen. Es gibt keine öffentlich lesbaren Erweiterungsdateien oder externe Nachrichtenbrücke. Profile, Links und Tab-Bindungen liegen nur im geschützten Sitzungsspeicher, Dateiinhalte nur vorübergehend im Arbeitsspeicher.

## Bewerbung ausfüllen

**Was:**
1. Nach separat freigegebener Veröffentlichung auf **Konto → Browser-Erweiterung** die neue ZIP herunterladen, entpacken und den bisherigen Ordner ersetzen.
2. Unter `chrome://extensions` bei Jobradar **Neu laden** wählen und die neue HTTPS-Seitenberechtigung bestätigen. Den Jobradar-Tab ebenfalls neu laden.
3. **Bewerbung anlegen → Bewerbung vorbereiten** öffnen, CV/Anlagen/Anschreiben prüfen und **Bewerben** drücken. Jobradar und Karrieretab geöffnet lassen.
4. Auf der Karriereseite **Jetzt ausfüllen** drücken. Dateien werden erst mit dem eigenen Knopf **Dateien anhängen** freigegeben. Auf jeder weiteren Seite erneut bewusst klicken; nachgeladene Felder werden nicht automatisch gefüllt.
5. Ausgefüllte Felder und Dateien prüfen. Passwort, Einwilligungen, Weiter und Absenden selbst bedienen.

**Warum:** Eine Website kann fremde Formulare nicht selbst füllen. Die Erweiterung bindet den bewusst geöffneten Tab höchstens zwei Stunden. Bekanntes Greenhouse-, Personio- und Lever-Markup wird über eindeutige Beschriftungen erkannt. Workday und SmartRecruiters bleiben nach der [öffentlichen Vorprüfung](../../docs/bewerben-formularpruefung-2026-11-30.md) gesperrt; Jobportale ebenfalls. Unklare oder bereits gefüllte Felder bleiben unverändert. Das ist keine Zusage für jede Arbeitgeberanpassung.

**Erfolg:** Der Kasten nennt ausgefüllte und noch leere Pflichtfelder. Die Erweiterung sendet nie selbst ab. Innerhalb von 60 Sekunden nach echtem Nutzer-Absenden kann eine neue sichtbare Bestätigung „Beworben“ auslösen; Fehler, Login/Registrierung und schon vorher sichtbare Bestätigungen zählen nicht. „Rückgängig“ wird zusätzlich serverseitig auf unveränderten Status und Erkennungsquelle begrenzt. Alternativ nach eigenem Absenden „Abgeschickt → als beworben markieren“ wählen. „Ausfüllhilfe beenden“ hebt die Tab-Freigabe auf, ohne die Karriereseite zu schließen.

Vor dem Füllklick schreibt die Hilfe keine Profilwerte oder Konto-E-Mail in die Seite. Programmatisch ausgelöste Klicks werden verworfen. Vor beiden Freigaben zeigt ein nativer Browserdialog die Datenarten und den Zielhost samt Seiten-/Firmenpfad; erst nach Bestätigung wird ausgefüllt bzw. heruntergeladen und angehängt. So genügt auch ein vom Seitencode getarnter echter Knopf nicht zur Datenfreigabe. Ein Dateiklick füllt keine Textfelder; ein Füllklick lädt keine Dateien. Bei Greenhouse, Lever, Ashby, Workable, Manatal und JOIN bleibt die Freigabe auf die gewählte Firma innerhalb des gemeinsamen Hosts begrenzt.

Dateien werden über zehn Minuten gültige Links geladen und in begrenzten Stücken an das freigegebene Formular gegeben (höchstens 50 MB je Datei). Ein Portal kann bereits bei Auswahl der Datei hochladen. Abgelaufener Link oder nicht unterstützter Upload: erneut in Jobradar vorbereiten oder manuell hochladen. Ein einzelnes allgemeines Dateifeld erhält nur den CV; weitere Dateien müssen dann selbst ergänzt werden. Konto-Merker speichern nur bestätigten Host/E-Mail, keine Passwörter. Merker/Profile lassen sich unter **Konto → Profilwerte und Konto-Merker exportieren** herunterladen.

## Einmal einrichten

**Was:**

1. In Chrome `chrome://extensions` öffnen und **Entwicklermodus** einschalten.
2. **Entpackte Erweiterung laden** wählen und diesen Ordner `browser-erweiterung/chrome` auswählen.
3. Bei **Jobradar – Anzeige merken** die **Erweiterungsoptionen** öffnen.
4. Die Adresse der eigenen Jobradar-Website ohne Unterseite eintragen und **Verbinden** drücken. Falls Chrome nach Berechtigungen fragt, bestätigen. Für die lokale Prüfung ausschließlich `http://localhost:3002` verwenden.
5. Bei Jobradar wie gewohnt anmelden. Über Chromes Erweiterungssymbol den Jobradar-Knopf **anheften**.

**Warum:** Der Knopf braucht einmal die Zieladresse und die Erlaubnis für Jobradar. Die bestehende Anmeldung wird im Jobradar-Tab verwendet; keine Schlüssel, Passwörter oder Abo-Tokens werden kopiert.

**Erfolg:** Die Optionen melden „Verbunden“. Der angeheftete Knopf heißt „Anzeige in Jobradar merken“. Eine laufende kompatible Jobradar-Version mit Importseite und Import-Endpunkt ist Voraussetzung; die Erweiterung allein aktualisiert keine Website.

## Eine Anzeige übernehmen

**Was:**

1. Die einzelne Stellenanzeige im Browser öffnen. Bei Bedarf vorher den gewünschten Anzeigentext markieren.
2. Einmal den Jobradar-Knopf drücken.
3. Der Jobradar-Tab öffnet anschließend das Board mit der gespeicherten oder bereits vorhandenen Karte. Neue Karten stehen unter **Gemerkt**, ohne Bewerbungsdatum. Bereits vorhandene Karten werden einschließlich Archiv sichtbar geöffnet; ihr Status bleibt erhalten.

**Warum:** Die Erweiterung übernimmt die aktuelle Adresse und eine passende Überschrift. Firma und Beschreibung kommen nur aus einem eindeutig erkannten `JobPosting`-Datensatz der Seite; eine bewusste Textauswahl hat Vorrang. Auswahl in Eingabefeldern oder bearbeitbaren Bereichen wird vor dem Auslesen ausgeschlossen. Sie liest weder die gesamte Seite noch Formularwerte oder Cookies. Ohne eindeutige Firmendaten bleibt die Firma unbekannt.

**LinkedIn, StepStone, XING:** Dort übernimmt die Erweiterung nichts, auch nicht Adresse oder Titel (Q135/Q137): LinkedIn verbietet Browser-Erweiterungen, die Inhalte kopieren, und StepStone und XING werden nie ausgelesen. Den Link kopierst du selbst aus der Adresszeile und fügst ihn in Jobradar ein. Liste `GESPERRT` in `kern.mjs`.

**Übrige Jobportale (Indeed, Glassdoor, Monster, kununu):** Dort wird kein Skript in die Seite eingeschleust; übernommen werden nur Adresse und Titel aus den Tab-Angaben des Browsers, nie Anzeigentext, Firma oder markierter Text. Warum: Die Nutzungsbedingungen der Portale verbieten das Kopieren von Inhalten per Erweiterung. Den Anzeigentext fügst du bei Bedarf selbst in Jobradar ein. Die Website verwirft Text und Firma für diese Adressen zusätzlich selbst. Erkannt wird die Domain samt Subdomains (z. B. `de.linkedin.com`), nicht ähnlich klingende Adressen. Die Liste steht in `kern.mjs` (`PORTALE`) und in `web/lib/stellen-import.ts`; ein Test prüft, dass beide gleich sind.

**Erfolg:** Der Knopf zeigt ein Häkchen und das Board wählt die Karte aus. Ein Häkchen erscheint erst nach bestätigter Speicherung. Ist die Anmeldung abgelaufen, zuerst im geöffneten Jobradar-Tab anmelden; der begrenzte Entwurf wartet höchstens zehn Minuten und setzt danach auf der Importseite fort.

Bei **!** den Mauszeiger über den Knopf halten und die Meldung auf der Importseite lesen. Bei einem unklaren Netzfehler zuerst das Board prüfen: Es wird nicht automatisch noch einmal gespeichert. Nach zehn Minuten startet ein noch wartender Entwurf keine Übernahme mehr. Seine flüchtigen Daten werden beim nächsten geprüften Ereignis, Schließen des Ziel-Tabs oder Browserneustart/Deaktivieren/Neuladen der Erweiterung entfernt; keine minutengenaue automatische Löschung im ruhenden Browser. Falls Text gekürzt werden muss, steht am Ende `[Auszug gekürzt]`.

## Technische Grenze und Prüfung

- Manifest V3, mindestens Chrome 102; verwendet `activeTab`, `scripting`, `storage`. Die Ausfüllhilfe benötigt zusätzlich die im Manifest aufgeführte HTTPS-Seitenberechtigung. Auf unterstützten ATS-Seiten startet das schmale Inhalts-Skript, liest aber ohne geprüfte Tab-Bindung keine Formulare.
- `https://*/*` steht seit 0.2.0 als feste Seitenberechtigung im Manifest, damit bewusst geöffnete Firmenziele befüllbar sind; der optionale Rahmen bleibt für die bestehende Einrichtung erhalten. Tatsächliche Skriptregistrierung wird wie oben begrenzt. HTTP ist nur für `localhost:3002` vorgesehen.
- Der Hintergrund hält jeweils maximal zehn wartende Importe und zehn Bewerben-Bindungen in `chrome.storage.session`, gebunden an selbst geöffnete Zieltabs. Inhalte werden nicht synchronisiert. Nur die verbundene eigene App besitzt eine geprüfte `postMessage`-Brücke für Bewerben; kein `externally_connectable`, keine Nutzdaten in URL/Fragment und keine externen Modellaufrufe.
- Ein isoliertes Skript auf der geprüften Jobradar-Importseite sendet nur `POST /api/stellen-import` mit begrenztem JSON. Vorhandene Cookies bleiben beim Browser; Anmeldung, Origin-Prüfung und Eigentümerschutz werden zusätzlich vom Server erzwungen.
- Die Rückgabe muss eine gültige UUID enthalten. Navigation erfolgt ausschließlich zur festen Boardadresse mit dieser UUID. Eine Adresse aus der Serverantwort wird nie als Weiterleitungsziel verwendet.
- Mehrdeutige strukturierte Anzeigen werden nicht vermischt. Ganze Suchseiten, gesperrte Browserseiten und beliebige Seitenformate sind nicht als vollständig automatisch auslesbar abgenommen. Die Erweiterung umgeht keine Zugangssperren.
- Der Browser verhindert parallele Wiederholung desselben noch wartenden Auftrags. Das ersetzt keine atomare Datenbankregel für zwei unterschiedliche gleichzeitige Importe derselben Fremd-URL.

**Wiederholbare Prüfung:** Im Repository-Ordner `node --test browser-erweiterung/chrome/vertrag.test.mjs` ausführen. Die Tests verwenden den tatsächlichen Erfassungs-, Übertragungs- und Ablaufcode mit künstlichem DOM und Chrome-/HTTP-Antworten. Keine neue Bibliothek erforderlich.

**Nicht geprüft:** Das bestehende Nutzerprofil, normale Chrome-Berechtigungsdialoge beim Versionswechsel, reale Login-Cookies, echte Datenbankrechte und tatsächliches Ausfüllen bei Arbeitgebern. Die installierte Erweiterung wurde ausschließlich in einem neuen künstlichen Testprofil mit synthetischem Server geprüft. Das ersetzt keine unabhängige Claude-/SQL-Abnahme. Der lokale Prüfserver ist kein Ziel für echte Anzeigen. Die Website wurde nicht veröffentlicht.

Entwicklerprüfungen aus dem Repo: `node --test browser-erweiterung/chrome/vertrag.test.mjs browser-erweiterung/chrome/helfer.test.mjs`, `python -B browser-erweiterung/chrome/tests/ausfuellen.py .test-temp`, `python -B browser-erweiterung/chrome/tests/erweiterung.py .test-temp`. Der letzte Einstieg verwendet Chromes dokumentierte Test-Debugschnittstelle nur im eigens erzeugten Profil und benötigt den freien Port 3002. Testserver wird beendet; Profile bleiben unter `.test-temp`, nie committen. Keine neuen Pakete nötig.

## Offizielle Grundlagen

- [Chrome: activeTab](https://developer.chrome.com/docs/extensions/develop/concepts/activeTab) – vorübergehender Zugriff nach Nutzeraktion.
- [Chrome: isolierte Content Scripts](https://developer.chrome.com/docs/extensions/develop/concepts/content-scripts) und [Netzwerkanfragen](https://developer.chrome.com/docs/extensions/develop/concepts/network-requests) – isolierte Ausführung und Anfragen im Web-Origin des App-Tabs.
- [Chrome: optionale Berechtigungen](https://developer.chrome.com/docs/extensions/reference/api/permissions) – einzelne Zieladresse erst bei Einrichtung freigeben.
- [Chrome: Storage](https://developer.chrome.com/docs/extensions/reference/api/storage) – flüchtige Aufträge, standardmäßig kein Zugriff aus Content Scripts auf Session-Daten.
- [MDN: Request credentials](https://developer.mozilla.org/en-US/docs/Web/API/Request/credentials) und [Origin](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Origin) – Cookies nur für dieselbe Origin und serverseitige Herkunftsprüfung.

Import-Grundlagen geprüft am 2026-11-16; Erweiterungs-/Formularvorprüfung ergänzt am 2026-11-30. [Dynamische Skriptregistrierung](https://developer.chrome.com/docs/extensions/reference/api/scripting#method-registerContentScripts) und [Chrome-Test-Debugschnittstelle](https://chromedevtools.github.io/devtools-protocol/tot/Extensions/) zusätzlich herangezogen. Native künstliche Browserprobe erfolgreich, reale Betriebsabnahme weiterhin offen.
