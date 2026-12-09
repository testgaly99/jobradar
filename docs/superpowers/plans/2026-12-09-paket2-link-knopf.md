# Paket 2: Link-Knopf (E4) und Wächter-Rest – Teilplan

Stand 09.12.2026 ~23:20 Berlin, Claude. Quelle: Gesamtplan `docs/plans/2026-12-09-gesamtplan-offene-punkte.md` Abschnitt 3 Nr. 2 (E4, F2) und STATUS P98 (Ledger-Rest „CAN WAIT“). Freigabe: Teilplan setzt nur Entscheidungen aus Abschnitt 2 um (Rahmen F1 Abschnitt 1.1).

**Ziel:** Claude kann für jeden PR (öffentlich oder privat) eine Telegram-Nachricht mit Titel, einem Satz Inhalt, Kopf-Commit und dem Knopf „PR ansehen und mergen“ schicken; der Nutzer mergt in der GitHub-App. Dazu die vier geparkten Wächter-Kleinpunkte, die vor dem ersten `umgebaut: true` gelöst sein müssen.

**Nicht-Ziele:** echter Merge-Knopf (F2, Wiedervorlage nach Paket 11); Merge durch den Lauf; Telegram bei Fehlern des Laufs (Claude startet ihn selbst und sieht das Ergebnis; E1).

## Task 1: Wächter-Rest

1. `_untergrenze`: Lesefenster 8 → 35 Tage. Test: letzter Erfolg vor 10 Tagen → Untergrenze 7 Tage + Befund „über 7 Tage“ (vorher still 24 h).
2. M-2: rote Läufe mit `umgebaut: true` werden auch als Befund gemeldet (nur Protokoll, E1). Grund: ein Absturz vor `lauf.abschliessen` (Einrichtung, Zeitgrenze) bliebe sonst ungemeldet.
3. `lauf_steckbrief`: `grenzen` muss ein Dict mit `budget_min` sein (sonst Mangel statt Absturz/Schweigen); `speichern_schritte: []` ist erlaubt (= nichts zu speichern).
4. `_Api.laeufe`: Lauf ohne `created_at`-/`updated_at`-Text → `_Lesefehler` (statt Absturz in `befunde`).
6. (Review) Befund „Wächter über 7 Tage nicht erfolgreich“ geht per Telegram, macht den Lauf aber nicht rot: sonst zählte der Durchgang nicht als Erfolg und die Meldung käme durch das 35-Tage-Fenster bis zu 4 Wochen täglich.
5. Schon erledigt (nur prüfen): Grenztests `t + 3 h` (`test_grenzen_genau_drei_stunden`), Fehlertexte mit Pfad (`test_lesefehler_nennt_pfad`, `test_formfehler_nennen_pfad`).

## Task 2: Link-Knopf

- `scraper/telegram.py`: `sende(…, knopf=(text, url))` hängt einen URL-Knopf (`reply_markup.inline_keyboard`) an das letzte Stück.
- `scraper/freigabe.py`: `--repo o/r --pr N`; liest `GET /repos/{repo}/pulls/{N}` mit `GITHUB_TOKEN`; nur offene PRs; Text: Repo, PR-Nummer, Titel, erster Satz der Beschreibung (≤ 200 Zeichen, Überschriften/Leerzeilen übersprungen), Kopf-Commit (7 Zeichen); Knopf → `html_url`. Ins Protokoll nur „gesendet“/Fehlergrund, nie der Nachrichtentext. Exit 1 bei jedem Fehler (Lesefehler, PR zu, Telegram fehlgeschlagen).
- `.github/workflows/freigabe-anfrage.yml` (öffentlich): nur `workflow_dispatch` mit Eingabe `pr` (Zahl, über `env` statt Shell-Einsetzung), `permissions: contents: read, pull-requests: read`, Zeitgrenze 20 min (Steckbrief-Regel `budget_min` 2 + 15 Puffer; echte Dauer ~1 min).
- Privat `.github/workflows/freigabe-anfrage.yml`: holt den Code aus öffentlichem `main` (wie `waechter.yml`), liest den PR im eigenen Repo.
- `docs/laeufe.yml`: `freigabe-anfrage` und `privat/freigabe-anfrage` mit `umgebaut: true`, `nachstart: melden` (Handlauf, kein Zeitplan); Dienste `github` (`5xx`, `401`, `pr-zu`) und `telegram` (`fehler`) → je `handlungsbedarf`; `budget_min: 2`; Mindestergebnis 1 gesendete Nachricht; Fortsetzung: Claude startet neu.
- Tests `tests/test_freigabe.py` mit `# ausfall(...)`-Markern je Fall; Workflow-Test (Eingabe nur über `env`, Rechte nur lesend).

## Prüfung und Veröffentlichung

`python -B pruefe_offline.py` grün, `tests/test_lauf_steckbrief.py` grün, Review (sonnet: kleine, klar umrissene Änderung), Sperrprüfung `scan_pr.py` 0. Veröffentlichung = Lauf-Logik → Klickfrage im Chat (F1-Grenze, HANDOFF). Erster echter Lauf (Abnahme): Klickfrage, Steckbrief-Satz nach Q760; Probe mit dem eigenen PR dieses Pakets, Nutzer bestätigt, dass Knopf die GitHub-App öffnet.
