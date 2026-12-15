# Prüfung der HANDOFF-Vorgaben (15.12.2026, Claude)

Auftrag (Nutzer 15.12., Wortlaut): „Prüfe nach dem clear, inwiefern die Vorgaben für den Handoff relevant sind“. Anlass: Die Kopfzeile trug „Clear vorbereitet (Kontext-Wächter 86 %)“, ein Begleitumstand der Vorsitzung (Nutzer: „komplett irrelevant“). Maßstab je Vorgabe: Braucht die nächste Sitzung das, um weiterzuarbeiten? Änderungen an `CLAUDE.md` oder am Wegweiser nur nach Klickfrage.

| Nr. | Vorgabe (Quelle) | Nutzen | Vorschlag (Klickfrage; Empfehlung zuerst) |
|---|---|---|---|
| 1 | Zuerst `HANDOFF.md` vollständig lesen, sonst nichts vorab (CLAUDE.md „Zuerst lesen“, Q583) | hoch: einziger Einstieg | behalten, keine Frage |
| 2 | „Stand prüfen“: Übergabe mit Code und Git-Zweig abgleichen, Widersprüche klären | mittel: ein voller Abgleich kostet je Start 5–10k Token, nötig ist er nur für den Schritt, der als Nächstes kommt | **Empfehlung:** Abgleich nur für den nächsten autorisierten Schritt (Satz ergänzen) / so lassen |
| 3 | „Gezielt fortsetzen“: dokumentierten nächsten Schritt ohne Startfrage aufnehmen | hoch | behalten, keine Frage |
| 4 | „Sofort aktualisieren“ nach jedem wesentlichen Schritt **und** vor jeder finalen Antwort die gesamte Übergabe prüfen | Pflege je Schritt: hoch (Schutz vor Abbruch); Vollprüfung vor jeder Antwort: kostet je Antwort ~8k Token und bringt selten etwas | **Empfehlung:** Pflege je Schritt behalten, Vollprüfung nur bei „Clear vorbereiten“ und am Rundenende / so lassen |
| 5 | Sechs Pflichtabschnitte (Goal, Where We Are, Files, What Changed, Tried and Failed, What Comes Next) | gering: Abschnitte 2–6 sind seit 14.12. fast nur Archiv-Verweise, der Inhalt steht in der Kopfzeile | **Empfehlung:** Struktur ersetzen durch „Gilt · Läuft (Ergebnispfad + Neustart) · Nächste Schritte · Offene Fragen · Nicht geprüft · Regeln“ / sechs Abschnitte behalten |
| 6 | „Kompakt und überprüfbar“: Zeitstempel mit Zeitzone, Zweig, letzter Agent; keine Geheimnisse | hoch | behalten; Zusatz „keine Kontextstände, Token-Zahlen, Uhrzeit-Herleitungen, Begleitumstände“ (Nutzer 15.12.) als Klickfrage |
| 7 | Weiche Obergrenze 20k/25k Zeichen, Überschuss wortgleich ins Archiv (Q525, Q626/Q627) | hoch | behalten; Verschiebung per Skript mit Wortgleich-Prüfung (15.12. so gemacht), keine Frage |
| 8 | „Zusätzliches Arbeitsgedächtnis“: Details zusätzlich in STATUS, ENTSCHEIDUNGEN, Fragenprotokoll, Plan, Agentenprotokoll; Testzahlen nur im Agentenprotokoll | mittel: fünf Pflegeorte je Schritt; das Agentenprotokoll für Claude-Sitzungen wird nie gelesen | **Empfehlung:** Agentenprotokoll nur noch für fremde Agenten (Codex) und für Testzahlen; Claude-Sitzungen dort nicht mehr protokollieren / so lassen |
| 9 | Wegweiser `Jobsuche Website/CLAUDE.md`, Block „Vertrauliche Folgearbeit – Stand 06.12.“ und „Nächster Schritt (Stand 11.12.)“ | veraltet (Registrierung Q613–Q615, Schritt vom 11.12.) und doppelt zum HANDOFF | **Empfehlung:** Block streichen, nur Verweis auf HANDOFF und `jobradar-privat` behalten; Grenze „höchstens 6 Zeilen“ bleibt / so lassen |
| 10 | Startdateien enthalten nur „was gilt + was kommt“; Fragen-Wortlaut, Rückfragen, Verlauf nur in Protokollen (Nutzer 06.12.) | hoch | behalten, keine Frage |
| 11 | Kopfzeile als ein Absatz mit allem (Praxis seit 09.12.; heute ~10.000 Zeichen am Stück) | gering: schwer lesbar, Erledigtes und Laufendes vermischt | **Empfehlung:** Kopf nach der Gliederung aus Nr. 5 aufteilen, Inhalt gleich / so lassen |

Klickfragen am Rundenende (je einzeln): Nr. 2, 4, 5, 6 (Zusatz), 8, 9, 11. Nr. 1, 3, 7, 10 werden nur als „behalten“ genannt. Nach den Antworten: CLAUDE.md-Abschnitt „Verbindliche gemeinsame Sitzungsübergabe“ und Wegweiser anpassen (nur die beantworteten Punkte), HANDOFF einmalig umgliedern.
