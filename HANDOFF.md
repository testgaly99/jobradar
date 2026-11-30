# Verbindliche Projektübergabe

Zuletzt aktualisiert und vollständig auf Aktualität abgeglichen: 2026-11-30, 20:22 MEZ (Europe/Berlin). Zweig: `entwurf-ui`. Letzter Agent: Codex.

## 1. The Goal

Jobradar ist eine private Jobsuche mit offiziellen Firmen-Karriereseiten, Filtern, CV-Passung und persönlichem Bewerbungs-Tracker. Freunde erhalten getrennte Konten; persönliche Daten bleiben eigentümergeschützt. Öffentliche Anzeigentexte nur an das festgelegte kostenlose Groq-Modell, persönliche KI-Verarbeitung ausschließlich über den erlaubten Claude-Abo-Weg. Keine neuen Dienste, Pakete, Kosten oder Konten ohne Zustimmung.

**Letzter Auftrag erledigt:** Dauerhaftes, werkzeugunabhängiges Übergabeprotokoll in `AGENTS.md`, `CLAUDE.md` und dieser Datei eingeführt, alte Regeln erhalten. Datei ab sofort nach jedem wesentlichen Schritt aktualisieren und vor jeder finalen Antwort abgleichen; keine Abhängigkeit von Chatverlauf, automatischer Verdichtung oder einem bestimmten Agenten. Regeln, Detaildokumentation und Struktur-/Pfad-/Regelerhaltprüfung fertig, lokal als `ad65214` gesichert. Git danach abgeglichen: weiterhin `entwurf-ui`, nur die vorbestehenden CSV-Änderungen außerhalb des Protokolls offen. Keine weitere Funktionsarbeit durch diesen Auftrag autorisiert.

**Akzeptanz:** Beide Agenten werden ausdrücklich auf dieselbe Datei verwiesen; sie lesen sie beim Start/Reset vollständig, prüfen den Stand am Arbeitsbaum und pflegen alle sechs Abschnitte fortlaufend. Ziel, Anforderungen, Stand, genaue Dateien, Entscheidungen, Fehlversuche und nächster Schritt müssen ohne Chat verständlich sein. Verifizierte Fakten, Annahmen und offene Prüfungen unterscheiden; keine unbelegten Erledigtmeldungen. Alte Details konsolidieren statt endlos anhängen.

**Weiter geltende Nutzerentscheidungen/Grenzen:**

- Deutsch, knapp und verständlich; keine Kanban-Animationen ändern. Firmen sind die Sortiereinheit, Stellen bleiben aufklappbar zugeordnet. Handlisten nur als Text einfügen, Metadaten vom gewählten Link, nur Admin; neue Firmenstufen/Reihenfolge lokal gebaut.
- Nur in diesem Checkout `jobradar-entwurf` auf `entwurf-ui` arbeiten; nicht gleichzeitig mit Claude darin schreiben. Kein Wechsel in den benachbarten produktiven Checkout.
- Codex liest keine Umgebungsdateien (`.env`, `*.env*`), Schlüssel, echten Unterlagen oder Live-Datenbank. Keine echten Firmenabrufe von der Nutzer-IP; öffentliche Vorprüfung nur über bereitgestellte gehostete Websuche. Keine echten Bewerbungen/Formularübermittlung. Lokal nur künstliche Daten, Website-Port 3002.
- Kein Push/Merge, keine Historienumschreibung, Migration, Workflow oder Veröffentlichung durch diesen Auftrag. **P35/Q372 vor jedem Push:** alte unveröffentlichte Commits enthalten persönliche Angaben. Claude muss den separat freigegebenen Bereinigungsschritt erledigen; sensible Historie nicht zur Übergabe auslesen/kopieren.
- Beim Wiederaufnehmen keine neue Zustimmung für bereits autorisierte Arbeit verlangen; Haltepunkte und Paketgrenzen bleiben. `HANDOFF.md` erteilt keine neue Bau-/Live-/Uploadfreigabe.

## 2. Where We Are Right Now

- **Nr. 11a:** Website und Chrome-Erweiterung 0.2.0 lokal gebaut, nicht veröffentlicht. Vorbereitung wählt eigenen CV/Anschreiben/Anlagen und Eckdaten. Erweiterung öffnet gebundenen Karrieretab, befüllt eindeutige Felder/Dateien, bietet Konto-Merker, manuelle Bestätigung und Rückgängig. Absenden immer durch Nutzer; automatische Erkennung nur nach echter Nutzeraktion und neuer positiver Bestätigung innerhalb 60 Sekunden. Passwörter, Einwilligungen und vorhandene Feldwerte geschützt.
- **Offen für Claude, ausdrücklich erneut verifizieren:** Workday und SmartRecruiters unabhängig anhand aktueller Arbeitgeberformulare und geltender Bedingungen prüfen, je System datierte Quellen und begründetes Freigabe-/Sperr-/Ungeklärt-Ergebnis dokumentieren. Beide bleiben gesperrt, auch über allgemeinen Fallback. Codex' Vorprüfung ist keine unabhängige Claude-Abnahme. Greenhouse/Personio/Lever haben begrenzte Grundlage für Standardfelder, keine Zusage für jede Arbeitgeberanpassung.
- **030:** laut Nutzer „030 ist drin“; nicht erneut anfordern. Echte isolierte SQL-/RLS-/Wiederholbarkeitsabnahme fehlt. Lokale PostgreSQL-/PostgREST-Werkzeuge fehlten beim Vorcheck. Migration 024 ist bereits CV-Einwilligung und darf nicht für 11a ersetzt werden.
- **Nr. 14:** Textimport, Link-Metadaten und Firmenstufen lokal gebaut, Migration 029 laut Nutzer eingespielt. Echte Metadatenpflege, unabhängige Import-/Veröffentlichungsabnahme bei Claude offen. Kein erneuter konzeptioneller Umbau der Firmenkacheln erforderlich.
- **Firmenrecherche:** bekannte Karrierewege und Restfälle dokumentiert; keine vollständige Konzernabdeckung/technische Funktionsprüfung behaupten. Apple-/Alphabet-Korrekturen liegen in zwei vorbestehenden CSV-Änderungen, noch nicht in die Website importiert.
- **Validierung 11a:** vollständige Web-/Erweiterungstests, Typprüfung und isolierter Produktionsbau grün; neue Website-/Formularklickfälle bei 1280/390 sowie tatsächlich entpackte Erweiterung im frischen künstlichen Chrome-Profil grün. Exakte Zahlen, Befehle und Grenzen nur in `docs/agenten-protokoll.md`, Eintrag 30.11., 19:45 MEZ. Native Probe verwendet künstliche App/API, keine echte Supabase-Sitzung. Echte Arbeitgeberformulare/Bestätigungsseiten, Berechtigungsdialoge im bestehenden Nutzerprofil und SQL/RLS nicht abgenommen.
- **Git-/Commitstand:** Protokoll eingeführt in `ad65214`, Abschlussstand in `ab6739c`; Rückversicherung zur Aktualität nur in Übergabe/Fragen-/Agentenprotokoll nachgeführt. `data/companies.csv` und `data/firmen_korrekturen.csv` weiterhin vorbestehend geändert, ungestaged; erhalten und aus Dokumentationscommits ausschließen. Weitere relevante lokale Commits: Erweiterung `4cd4307`, Protokoll `47ba49d`, Claude-Nachprüfung `f78b666`, Zeitprognose `4d3f066`. Älter: Website 11a `d6e75f4`, Grundlagen `a7e7457`. Kein Push/Merge.
- **Protokollprüfung:** Beide Regelergänzungen vorhanden; ursprüngliche AGENTS-/CLAUDE-Inhalte durch Vergleich mit Git unverändert erhalten. Sechs geordnete Pflichtabschnitte und alle tabellarisch dokumentierten Dateipfade geprüft, Exit 0. Anschließender Staging-Abgleich ebenfalls grün: ausschließlich beabsichtigte Dokumente, keine ausgeschlossenen Dateien oder Geheimnismuster in neuen Zeilen, `git diff --cached --check` sauber. Keine neue Programmausführung nötig. Ein echter neuer Agentenstart nach gelöschtem Kontext wurde nicht simuliert.
- **Planungsschätzung, keine Zusage:** Version 1 grob 7.–14.12.2026; konkret geplanter Umfang inklusive Version 2 grob 21.12.2026–11.01.2027, unter angenommener regelmäßiger Arbeit und zeitnahen Abnahmen. Neue/unausgearbeitete Backlog-Ideen und Zulässigkeit beider gesperrter Systeme nicht garantiert.

## 3. Files Being Worked On

Alle Pfade relativ zu diesem Projektstamm. Aufgeführte Laufzeitdateien sind bereits gebaut; im aktuellen Auftrag nur Dokumentation ändern.

| Genaue Pfade | Zweck / Stand |
|---|---|
| `HANDOFF.md`, `AGENTS.md`, `CLAUDE.md` | Erledigt: gemeinsame lebende Übergabe und permanente Start-/Pflegeregeln; fortlaufende Pflicht ab jetzt, bestehende Regeln erhalten. |
| `docs/STATUS.md`, `docs/ENTSCHEIDUNGEN.md`, `docs/fragen-und-antworten.md`, `docs/agenten-protokoll.md` | Stand/Abnahmen, Begründungen, Nutzerwortlaut/Freigaben, chronologische Nachweise/Testzahlen; bleiben maßgebliche Detaildokumente. |
| `docs/codex-warteschlange.md` | Paketgrenzen und nächste Freigaben; 11a wartet auf Claude, 11b nicht automatisch starten. |
| `docs/superpowers/plans/2026-11-19-bewerben-helfer.md`, `docs/superpowers/specs/2026-11-19-bewerben-helfer-design.md` | Aktiver 11a-Bauplan/Design, Ergebnisse und abweichende Umsetzung; spätere Entscheidungen gehen älteren Absätzen vor. |
| `docs/bewerben-formularpruefung-2026-11-30.md` | Öffentliche Belege und Grenzen; Workday-/SmartRecruiters-Nachprüfung offen. |
| `browser-erweiterung/chrome/helfer.mjs` | `erstelleHelfer`, `pruefeHelferPaket`, `ausfuellenGesperrt`, `meldeImApp`: Tab-/Dateivertrauen, Sitzung, Rückmeldung in eigene App. |
| `browser-erweiterung/chrome/inhalt.js`, `browser-erweiterung/chrome/danke.js`, `browser-erweiterung/chrome/danke.mjs` | Standardfelder/Kasten, gemeinsame `istDankeSeite` und kompatibler ESM-Import. |
| `browser-erweiterung/chrome/background.js`, `browser-erweiterung/chrome/kern.mjs`, `browser-erweiterung/chrome/manifest.json` | Import erhalten, Helfernachrichten und genaue Skriptregistrierung, Version/Berechtigungen. |
| `browser-erweiterung/chrome/options.html`, `browser-erweiterung/chrome/README.md` | Verbindung, Installation, Rechte und Grenzen. |
| `browser-erweiterung/chrome/helfer.test.mjs`, `browser-erweiterung/chrome/vertrag.test.mjs` | Herkunft/Tab/Frame, Ablauf, Importvertrag, Dateitransport und Sperren. |
| `browser-erweiterung/chrome/tests/formular.html`, `browser-erweiterung/chrome/tests/allgemein.html`, `browser-erweiterung/chrome/tests/ausfuellen.py`, `browser-erweiterung/chrome/tests/erweiterung.py` | Freie künstliche Formulare, DOM- und native Erweiterungsprobe; bestehender Chrome/Playwright, keine neue Abhängigkeit. |
| `web/lib/bewerben-api.ts`, `web/app/api/bewerberkonten/route.ts`, `web/app/api/bewerben/[id]/route.ts` | `bewerbenAnfrage`, eigene Profil-/Dokumentpakete/Konto-Merker; Status-Unterwege gemäß Bauplan, Besitzer-/Herkunftsprüfung. |
| `web/lib/bewerben.ts`, `web/app/bewerbung/[id]/vorbereiten.tsx`, `web/app/unterlagen/briefkopf.tsx`, `web/app/unterlagen/konten.tsx` | Reine Berechnungen/Statusschutz, Vorbereitung/ACK oder Ersatzlink, eigene Profilwerte und Merker. |
| `web/app/erweiterung-rueckmeldung.tsx`, `web/app/layout.tsx` | Rückmeldeereignis aktualisiert eigene Website. |
| `web/lib/bewerben-export.ts`, `web/app/export/bewerben/route.ts`, `web/app/konto/page.tsx`, `web/app/datenschutz/page.tsx` | `bewerbenExportMit`: eigener Profil-/Merkerexport und Datenschutz/Benutzerzugang. |
| `web/lib/erweiterung-anleitung.ts`, `web/lib/erweiterung-version.json`, `web/scripts/erweiterung-zip.mjs` | Installationshinweis/Version 0.2.0, ZIP aus Laufzeitdateien; ZIP ignoriertes Buildartefakt. |
| `web/tests/bewerben-api.test.ts`, `web/tests/bewerben-export.test.ts`, `web/scripts/offline/bewerben.py`, `web/scripts/offline/pruefe.cjs`, `web/scripts/offline/netz-sperre.cjs` | API-/Export- und geschützte Website-Prüfungen; bestehende Offline-Infrastruktur verwenden. |
| `supabase/migrations/030_bewerben_helfer.sql`, `tests/sql/bewerben_helfer.sql`, `tests/sql/README.md` | Schema und vorbereitete echte isolierte SQL-Probe; Ausführung nicht bestätigt. |
| `docs/plans/2026-11-28-handliste-nur-text.md`, `docs/uebergabe-2026-11-27.md` | Nr. 14 und frühere Firmen-/CV-Übergabe; verbleibende Abnahmen in STATUS, keine pauschale Erledigung alter Checkboxen. |
| `data/companies.csv`, `data/firmen_korrekturen.csv` | Vorbestehende öffentliche Apple-/Alphabet-Korrekturen; unverändert ungestaged lassen, kein Import. |

`.test-temp/` und `.pruefung/` enthalten nur lokale ignorierte Prüfarbeitsstände, nicht committen. Letzter geprüfter Webbau `.pruefung/web-9E2MZs`; nicht als Voraussetzung für eine neue Sitzung behandeln, bei Bedarf neu bauen. `.superpowers/` niemals committen/löschen. Keine sensiblen oder ausgeschlossenen Dateien für Kontextgewinn durchsuchen.

## 4. What Changed

- 11a lokal ergänzt: Herkunft/Tab vor jeder Paket-/Dateianfrage prüfen, Bindung höchstens zwei Stunden, signierte Links zehn Minuten, Dateien maximal 50 MB, kleine Transportblöcke und begrenzter flüchtiger Cache. Kein privates Paket im dauerhaften Erweiterungsspeicher, keine Downloadcookies/Weiterleitungen.
- HTTPS-Berechtigung, aber schmale bekannte ATS-Skripte und dynamische Registrierung nur auf eigener App/genauem Firmenziel; keine Skripte auf Jobportalen. Exakter Zielhost plus seine Unterdomains statt unsicherer Domainvermutung aus letzten zwei Teilen; geteilte Greenhouse-/Lever-Hosts zusätzlich an Mandantenpfad gebunden. Geschwisterdomains gegebenenfalls neu vorbereiten.
- Gemeinsame vorsichtige Beschriftungserkennung statt fünf fast gleicher Adapter mit erfundenen internen IDs; unbekannte Fragen bleiben leer. Vorhandener Chrome statt neuer jsdom-Abhängigkeit, frei geschriebene Fixtures statt kopiertem Arbeitgeber-HTML. Workday/SmartRecruiters auch im allgemeinen Fallback gesperrt.
- Automatische Bestätigung schützt vorhandenes Bewerbungsdatum und spätere Statusstände; manuelle Eingaben als `hand`, Rückgängig nur bei unveränderter automatischer Quelle. Datei-/Anlagenwahl bleibt beim Wiederöffnen erhalten; Anschreiben abwählen löscht keine Unterlage. Erweiterungsablehnung zeigt normalen Link und konkrete Erklärung; Rückmeldung aktualisiert App.
- Nutzer hat ausdrücklich Claudes erneute unabhängige Verifizierung beider gesperrter Systeme verlangt. Nachprüfung offen, nicht aus vorhandenen öffentlichen Vorbelegen ableiten.
- Aktuelle neue Anforderung ist dieses fortlaufende Übergabeprotokoll; Änderung von `CLAUDE.md` dadurch ausdrücklich beauftragt, keine erneute Rückfrage nötig. Beide Regeldateien ergänzt und unveränderten Erhalt der alten Anweisungen verifiziert. STATUS, Entscheidungen, Nutzerauftrag und Agentenprotokoll nachgeführt. Es ergänzt Detaildokumente und ersetzt weder Regeln noch Autorisierungen.

## 5. What Was Tried and Failed

- Erste Helfer-/DOM-/Exporttests waren vor Implementierung absichtlich rot (Module fehlten); Konto-GET zunächst HTTP 405. Implementiert und grün. Keine fehlenden Module als verbleibenden Fehler melden.
- Verdeckter Datei-Input wurde zuerst nicht gefüllt. Korrektur: nur bei sichtbarer zugehöriger Beschriftung zulassen, keine beliebigen versteckten Felder öffnen. Spezifische Dokumentarten vor allgemeinem „Sonstiges“ reservieren; Einzeldateifeld bekommt nur CV.
- Erste native CDP-Ladung scheiterte am von Playwright gesetzten `--disable-extensions`. Nur im neuen künstlichen Profil dieses Standardargument auslassen und dokumentierte Test-Debugschnittstelle nutzen. Kein bestehendes Nutzerprofil verändern.
- `requestSubmit()` kann ein browserseitig vertrauenswürdiges Submit-Ereignis auslösen. `isTrusted` allein genügt deshalb nicht: vorausgehende echte Klick-/Enter-Aktion verlangen, Registrierung und schon vorher sichtbaren Danke-Text ausschließen.
- Neues Versionsprüfungsergebnis war vor ZIP-Neuerzeugung noch 0.1.1 statt 0.2.0. Vor neuer Prüfung `node scripts/erweiterung-zip.mjs` aus `web/` ausführen; Buildartefakt nicht committen.
- Öffentliche Workday-Seiten im Webwerkzeug textlos, SmartRecruiters-Proben teilweise abgelaufen/unzugänglich. Keine fehlenden Formular-/Bedingungs-/Danke-Merkmale erfinden; erneut durch Claude prüfen lassen. SCS-Personio-Apply ebenfalls nicht vollständig lesbar; konservative Feldbeschreibung ersetzt keine genaue interne ID.
- SQL-Vorcheck fand psql/PostgREST nicht; tatsächliche SQL/RLS-Abnahme weiterhin offen. Nutzerbestätigung „eingespielt“ ersetzt diesen Nachweis nicht.
- Werkzeughinweise: `py` fehlt, vorhandenen Python direkt verwenden. Git braucht in dieser Umgebung `-c safe.directory=.../jobradar-entwurf`; Warnung zum globalen Ignore-Zugriff ist kein Testergebnis. Umlaute nicht über ungeeignete PowerShell-/Python-Here-Strings erzeugen; UTF-8 und gezielte Patches nutzen.

## 6. What Comes Next

**Genaue nächste Aktion bei Wiederaufnahme:** Diese Datei vollständig lesen, dann vorgeschriebene Detaildokumente; `entwurf-ui` und Arbeitsbaum gegen den obigen Stand abgleichen. Der Dokumentationsauftrag ist erledigt und muss nicht neu gebaut werden. Funktionale Fortsetzung steht am Claude-Abnahmehalt: neue Änderungen unabhängig prüfen, insbesondere die beiden Systeme wie unten. Codex startet kein neues Paket allein aus der Übergabe; neuer Nutzerauftrag oder bestehende paketbezogene Freigabe und Haltepunkte bestimmen die Fortsetzung.

**Danach, gemäß Freigaben und Haltepunkten:**

1. Claude prüft neue lokale Änderungen unabhängig; Workday und SmartRecruiters ausdrücklich erneut je System mit aktuellen Formularen/Bedingungen, Quellen und begründetem Ergebnis. Fehlende Nachweise bleiben offen, beide bis dahin gesperrt.
2. Isolierte künstliche SQL-/RLS-Probe für 001–030 plus 030 ein zweites Mal; echte Gesamtabnahme mit Wegwerf-Konto/lokaler Karriereseite. Migration nicht erneut vom Nutzer anfordern. Echte freigegebene Arbeitgeberformulare nur bis zum Ausfüllen ohne Absenden.
3. Nr. 14: Link-Kategorie/Herausgeber, unabhängige Importabnahme; frühere Firmen-/CV-/Nachtlaufpunkte aus STATUS nicht vergessen. Vor jeder freigegebenen Veröffentlichung P35 durch Claude erfüllen. Neue Erweiterung und App danach neu laden, neue HTTPS-Berechtigung bestätigen.
4. Weitere Pakete laut Warteschlange: 11b Bewerbungsformular, 11c Erinnerungen, Phase-5-Filter, Linksammlung B für Version 1; Pendelzeit (zuerst Transitous prüfen), Gmail/Kalender für Version 2. Jeweilige Freigaben/Einrichtung offen; kein selbsttätiger Start allein aus dieser Liste.

**Wiederholbare lokale Prüfungen bei relevanten Codeänderungen:** aus Projektstamm `node --require ./web/scripts/offline/netz-sperre.cjs --test browser-erweiterung/chrome/helfer.test.mjs browser-erweiterung/chrome/vertrag.test.mjs`; in `web/` `node --require ./scripts/offline/netz-sperre.cjs --test tests/*.test.ts`, `node node_modules/typescript/bin/tsc --noEmit`, `node scripts/offline/pruefe.cjs`. Künstliche Erweiterungsproben aus Stamm mit vorhandenem Python: `python -B browser-erweiterung/chrome/tests/ausfuellen.py .test-temp`, `python -B browser-erweiterung/chrome/tests/erweiterung.py .test-temp`. Falls `python` nicht auf PATH: lokale Installation `Python312/python.exe` verwenden. Nicht blind Normalbuilds mit echten Umgebungsdateien ausführen. Für reine Dokumentation Struktur-/Pfad-/Diffprüfung, keine unbegründete Wiederholung aller Programmläufe.

**Fertig heißt:** konkreter Auftrag samt Aufrufern/Tests/Dokumentation erledigt und aktuell in dieser Datei, bestandene Prüfungen belegt, ungetestete Grenzen ausdrücklich offen, fremde Änderungen erhalten. Lokal fertig ist nicht veröffentlicht. Beim nächsten Start diese Datei zuerst vollständig lesen, dann AGENTS/CLAUDE/Detaildokumente, Stand und autorisierte nächste Aktion am Git-Arbeitsbaum prüfen. Bei Abweichungen echte Dateien und neueste explizite Nutzeranweisung zugrunde legen, Widerspruch dokumentieren, keine Geheimnisse oder sensible Historie lesen.
