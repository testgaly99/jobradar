# Modern Web Guidance: Nutzen und Einsatz in Jobradar

Geprüft und auf bedingten Nutzerauftrag vom 30.11.2026 für Claude und Codex
installiert. Offizielle Quellen: [GoogleChrome/modern-web-guidance](https://github.com/GoogleChrome/modern-web-guidance),
[Google-Dokumentation](https://developer.chrome.com/docs/modern-web-guidance).
Gemeinsame Anleitung/Guides unter `.agents/skills/modern-web-guidance/`,
Claude-Einstieg unter `.claude/skills/modern-web-guidance/`.
Die mitinstallierte Guide-Kopie ist ein ignoriertes lokales Artefakt. Der sichere
CLI verwendet seinen eigenen, mit Version 1.0.3 gelieferten Katalog; auf einem
neuen Rechner genügt dessen Wiederherstellung unten. So landen nicht sämtliche
Nachschlagedokumente zusätzlich im Produktrepository.

## Ergebnis der Vorprüfung

**Sinnvoll als gezielte technische Referenz.** Die Website hat Formulare,
Filter/Sortiermenüs, native Dialoge und Browser-KI. Hier sind Browser-Unterstützung,
Fokus, Tastaturbedienung und Ladeverhalten relevant. Das bevorstehende
Bewerbungsformular und die Filter können von konkreten HTML-/CSS-/DOM-Hinweisen
profitieren. Bereits `web/app/bewerbungen/fenster.tsx` verwendet `<dialog>`,
`showModal()` und einen zugänglichen Titel: kein Anlass, funktionierende Dialoge
neu zu bauen. Installation allein ist keine gemessene Verbesserung der Website.

Probeabfrage `accessible modal dialog` liefert u. a. `dialog`, `accessibility`
und `prevent-page-scroll-under-modal-dialog`. Die gelesenen Dialog-/Scroll-Guides
behandeln reale Randfälle wie Fokus-Rückgabe, Scrollen hinter Dialogen und
abweichende Unterstützung in Safari. Keine bestätigte Fehlermeldung oder neue
Browser-Support-Zusage daraus ableiten. Kein Produktcode durch diesen Auftrag geändert.

Konkreter späterer Prüfpunkt: In `web/app/globals.css` hat `.fenster` bereits
`overscroll-behavior: contain`, dessen `::backdrop` bislang nur die Hintergrundfarbe.
Der Scroll-Guide behandelt zusätzlich Gesten über diesem Hintergrund. Das ist
ein belegter Unterschied zur Empfehlung, aber noch kein im Browser bestätigter
Fehler. Bei einer passenden Dialogaufgabe gezielt mit langer Hintergrundseite,
Touch-/Mausgesten und erforderlichen Browsern prüfen; nicht nebenbei ändern.

## Überschneidungen und klare Zuständigkeiten

| Bestehender Skill / Regel | Verhältnis zu Modern Web Guidance |
|---|---|
| Hallmark / utilitäres Design | Überschneidung bei CSS, Fokus und Bewegung; Hallmark/Bestand bestimmt Gestaltung, Google liefert technische Plattformhinweise. Kein neues Design und keine erneute Hallmark-Gestaltung durch Installation. |
| web-design-guidelines (bei Claude vorhanden) | Größte Überschneidung: allgemeine UX-/Barrierefreiheitsprüfung. Google ergänzt konkrete APIs, Randfälle und Browserdaten; keine doppelten Vollprüfungen für jede kleine Aufgabe. |
| Ponytail / Karpathy | Gemeinsames Ziel: wenig Code und native Fähigkeiten. Bestehende passende Hauskomponenten vor neuer API oder neuem Paket verwenden. |
| webapp-testing / playwright-cli | Empfehlungen sind keine funktionale Abnahme. Bestehende wiederholbare Klicktests bleiben Standard; playwright-cli nur zum gezielten Nachstellen. |
| Graphify | Ergänzt sich: Graphify findet betroffene Codebeziehungen, Google beschreibt geeignete Browsermechanismen. Beide ersetzen HANDOFF oder Quellcodelektüre nicht. |
| Superpowers / grill-me | Ablauf, Anforderungen, Pläne und Freigaben bleiben bestehen. Technische Empfehlungen erteilen keine neue Funktionsfreigabe. |
| web/AGENTS.md / Next.js-Dokumentation | Framework- und Server-/Client-Grenzen anhand installierter Next.js-Version prüfen; allgemeine Vanilla-JS-Beispiele passend integrieren. |

## Widersprüche und Vorrangregeln

1. **„FIRST“ in der Originalanleitung:** gilt vor der Umsetzung relevanter
   Browseraufgaben, nach HANDOFF, Projektkontext, Freigaben und Ermittlung der
   betroffenen Dateien. Nicht bei Backend, Python, SQL, reiner Dokumentation
   oder bloßen Umbenennungen starten. Nur passende Guides laden.
2. **Neueste API versus kleinste vollständige Lösung:** keine funktionierende
   Hauskomponente pauschal ersetzen. Insbesondere keine Polyfill-Pakete,
   CDN-Skripte oder Typ-`any` nur zur Übernahme eines Guide-Beispiels hinzufügen.
   Browser-Unterstützung und bestehende Anforderungen zuerst prüfen; gegebenenfalls
   die vorhandene kompatible Lösung behalten und begründen. Experimentelle APIs
   und Origin Trials nicht selbst freischalten. Google-Herkunft ist keine
   Freigabe für Chrome-only-Verhalten; erforderliche Safari-/Firefox-Fallbacks beachten.
3. **Allgemeine Fokus-/Dialoghinweise versus Router:** Ein Guide rät von manueller
   Fokus-Rückgabe ab. Unser Seitenfenster wird über Navigation ein-/ausgehängt.
   Bestehende Router-/Fokusbehandlung nur nach konkreter Prüfung und Klicktest ändern,
   nicht mechanisch löschen. Das ist keine bestätigte Fehlfunktion des Bestands.
4. **Gestaltung/Animationen:** Aussehen nur in `web/app/stil/utilitaer.css`,
   Aufbau in `globals.css`; bestehende Kanban-Animationen nicht ändern. Neue
   CSS-Beispiele sind keine Ausnahme von diesen Regeln.
5. **Datenschutz:** Das offizielle CLI hat standardmäßig Telemetrie einschließlich
   Suchtext, Ergebnis-/Guide-IDs und Werkzeugmetadaten. Vor der ersten Ausführung
   festgestellt und für unsere Aufrufe abgeschaltet. Keine privaten Daten,
   Codeausschnitte, URLs oder Projektnamen als Suche verwenden. Nur generische
   englische Fachabfragen. Hinweise zu Browser-KI ändern keine erlaubten
   Verarbeitungswege, Einwilligungen oder Modellentscheidungen.

## Sicherer gemeinsamer Aufruf

Vorhandener Node 24 erfüllt die Mindestanforderung Node 22. Offizielles Paket
**`modern-web-guidance@1.0.3`**, isoliert unter `.pruefung/modern-web-guidance/`;
ohne Installationsskripte installiert, keine neuen Laufzeitabhängigkeiten der
Website. Keine globalen Einstellungen, Hooks oder Browsererweiterungen angelegt.

Aus dem Projektstamm:

```powershell
node werkzeuge/modern_web_guidance.mjs search "accessible modal dialog"
node werkzeuge/modern_web_guidance.mjs retrieve "dialog"
node werkzeuge/modern_web_guidance.mjs list
```

Der kleine Einstieg setzt `DISABLE_TELEMETRY=1`, schaltet Dateilogging aus und
verwendet die bestehende Netzsperre `web/scripts/offline/netz-sperre.cjs`.
Suche und Abruf funktionieren mit den mitgelieferten Daten lokal, ohne Konto,
API-Schlüssel oder Modell-Download. Er erlaubt nur `search`, `retrieve`, `list`;
keine Scans, Installations-/Freischaltbefehle oder fremde Dateipfade.
Große Guides werden vom CLI als eigene `mwg-guide-*.md`-Datei im temporären
Verzeichnis ausgegeben; die genannte Datei vollständig lesen. Nicht ungefragt
den gesamten Guide-Katalog in den Kontext laden.

Die npx-Befehle in Upstream-Texten/Guide-Beispielen dienen hier nur als Referenz;
stattdessen den sicheren Einstieg oben mit gleicher Guide-ID verwenden. Keine
automatischen Updates auf `@latest`. Bei einem gezielten Update Version und
Projektvorrang erneut prüfen; lokale Datensätze können mit der Zeit veralten.
Ist das Werkzeug nicht verfügbar, die Lücke nennen und aktuelle offizielle
Browser-Dokumentation heranziehen; keine Kompatibilitätsdaten aus Erinnerung erfinden.

Wiederherstellung auf einem neuen Rechner:

```powershell
npm.cmd install --prefix .pruefung/modern-web-guidance --ignore-scripts --no-audit --no-fund --save-exact --cache .pruefung/npm-cache modern-web-guidance@1.0.3
```

Die Entwicklungsumgebung ist ignoriert und wird nicht veröffentlicht. Die
Projektskills stehen im nächsten Turn zur Verfügung; falls ein laufender Client
sie noch nicht erkennt, neue Sitzung in diesem Projektordner öffnen. Die
Projektregeln gelten unabhängig von der automatischen Skill-Erkennung.
