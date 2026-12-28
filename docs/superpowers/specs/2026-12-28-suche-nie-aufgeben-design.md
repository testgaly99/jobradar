# Karriere-Suche, die nie aufgibt (P197)

Freigabe: Nutzer 28.12.2026, Q1105 „Ja, so bauen“, Q1106 „Automatisch mit Prüfungen“.

## Warum

Nutzer-Ziel 28.12.: „Es ist nicht zulässig, dass du einmalig nichts findest und deswegen mit der Suche aufgibst. Jede Karriereseite muss schlussendlich gefunden werden.“
Stand 28.12. (Datenbank): 734 private Firmen ohne lesbare Quelle, davon 726 einmal gesucht und seitdem übersprungen; 318 öffentliche, davon 285 nie gesucht.
Ursache: `kandidaten()` übersprang eine Firma, solange ihr `such_hash` gleich blieb. Die öffentliche Suche hatte keinen Zeitplan.

## Ziel und Nicht-Ziele

- Keine offene Firma fällt dauerhaft aus der Suche. Ein Test belegt das über 40 simulierte Tage.
- Nicht-Ziele: stärkeres Modell (erst nach der Trefferquote je Suchart entscheiden), falsche Websites in unserer Liste ersetzen, neue Portal-Leser.
- Darf nicht passieren: lockerere Belege, private Namen im Log, kostenpflichtige Dienste, Abrufe vom Nutzer-PC.

## Ansätze

1. **Reihum mit Ruhezeit (gewählt):** älteste Suche zuerst, Ruhezeit 7 Tage. Braucht keine Migration.
2. Suchstand einmalig zurücksetzen: schneller gebaut, nach einer Runde wieder derselbe Stillstand.
3. Feste Wochentage je Firma: gleichmäßig, aber verpasste Läufe reißen Lücken.

## Verhalten

- **Reihenfolge:** nie gesucht, dann ältestes `am`; bei Gleichstand zuerst Firmen ohne Karriereadresse, dann Rang. `such_hash` entfällt.
- **Ausnahmen:** aktive Firmen, Firmen mit erkanntem Portal und „Ratenbegrenzung“ (Adresse bekannt, die Einrichtung versucht sie jede Nacht selbst).
- **Jobportal als Website** zählt wie „keine Website bekannt“.
- **Suchart je Firma** = `versuche % 4`: normal; Landessprache und Stellenbegriffe; Firmenname plus Bewerbersystem; Umbenennung oder Konzern. Ältere Einträge ohne `versuche` zählen als ein Versuch.
- **Abgelehnte Adressen:** die letzten 5 stehen in `firmen_diagnose.suche.abgelehnt` und gehen bei den Sucharten 2 bis 4 mit. Suchart 1 bekommt sie nicht, damit eine richtige, damals nur nicht erreichbare Adresse eine neue Chance hat.
- **Firma ohne Website:** Die Website allein ist ein Fund, wenn der Titel der Startseite oder das Impressum derselben Domain die Firma nennt. Die Nennung im Fließtext reicht nicht (Zeitungen). Die Einrichtung sucht danach die Karriereseite.
- **Ungültige Antwort:** Das Paket rückt ans Ende, der Versuch zählt nicht. Sind alle Pakete ungültig, endet der Lauf rot.
- **Menge:** 80 Firmen je Lauf, nach 60 Minuten beginnt kein neues Paket.
- **Log:** nur Zahlen, neu je Suchart „Treffer/Versuche“.

## Öffentlicher Lauf

- Täglich 04:41 UTC, also nach der Einrichtung (21:13 UTC, bis 350 Minuten). Die Funde richtet die nächste Nacht ein.
- Übernahme wie bei der Einrichtung: Offline-Tests im vertrauten Stand, `scraper.uebernahme`, Codeprüfung auf dem Vorschlagszweig, Merge genau dieses Stands, Zweig löschen. Sonst Kommentar und roter Lauf.

## Schritte

1. Tests für Reihenfolge, Sucharten, Ablehnungen, Website-Fund, ungültige Antwort, Zeitbudget (rot).
2. Umbau `scraper/karriere_suche.py` (grün).
3. Workflow, Steckbrief `docs/laeufe.yml`, Workflow-Test.
4. Ganze Offline-Suite, Durchsicht, PR. Merge nur nach Klick.
5. Nach dem ersten Lauf: 80 Firmen geprüft? Trefferquote je Suchart, 5 Funde als Stichprobe.
