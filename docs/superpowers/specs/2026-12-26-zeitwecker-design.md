# Zeitwecker: Der Tägliche Lauf hängt nie wieder stumm (P181)

Stand 26.12.2026, kleine Änderung. Auftrag Q1068, Umfang Q1070 (Weg C). Status: freigegeben (Q1071).

## Anlass

Lauf 51938887078 (26.12.) hing ab 12:15Z vier Stunden ohne Ausgabe, vermutlich in der ersten Groq-Anfrage der
Titel-Vorprüfung. GitHub brach nach 315 min ab: kein Endbericht, keine KI-Auswertung, kein Digest.

- Nachgewiesen (lokale Probe, 127.0.0.1): `requests`-`timeout` begrenzt nur die Stille zwischen zwei Datenstücken.
  Mit `timeout=2` und einem Zeichen je Sekunde wartete der Aufruf 12 s, also bis der Server aufhörte.
- Nicht bewiesen: dass Groq am 26.12. so geantwortet hat. Das Protokoll enthält keinen Stack-Abzug.
- `run._frist` hilft nicht: `stopp()` wird nur zwischen zwei Bündeln gefragt.

## Ziele

1. Eine einzelne Netzanfrage hält den Lauf höchstens eine feste Gesamtzeit auf, danach geht er weiter.
2. Hängt er trotzdem, beendet er sich selbst vor dem GitHub-Limit, speichert den Bericht und zeigt im Protokoll, wo er stand.

Nicht-Ziele: neue Budgets oder Phasenreihenfolge; andere Workflows umbauen; Obergrenze für eine ganze Firma.
Darf nicht passieren: ein Hänger endet grün; Firmennamen oder Schlüssel im öffentlichen Protokoll; der Zielschutz
(öffentliche IP) entfällt beim Abruf.

## Ansätze

| Weg | Abwägung |
|---|---|
| A nur Notbremse | kleinster Umbau; KI-Auswertung des Tages bleibt verloren |
| B Notbremse + Obergrenze für KI | deckt die Stelle vom 26.12. ab; Firmenabruf und Datenbank behalten die Lücke |
| **C Notbremse + Obergrenze überall (gewählt, Q1070)** | ein Baustein an drei Stellen; sehr langsame Einzelabrufe über 5 min gelten als Fehler |

Verworfen für die Obergrenze: `signal` je Anfrage (geht nur im Hauptthread, Firmen laufen in vier Threads) und
`stream=True` mit eigener Uhr (greift nicht bei Namensauflösung und tröpfelnden Kopfzeilen).

## Entwurf

**Schicht 1, Obergrenze je Anfrage:** neues Modul `scraper/zeitgrenze.py`, Funktion `hoechstens(sekunden, fn, *args, **kw)`.
Sie führt `fn` in einem Daemon-Thread mit kopiertem Kontext (`contextvars`) aus, gibt Ergebnis oder Ausnahme unverändert
weiter und wirft nach Ablauf `Gesamtgrenze(requests.ReadTimeout)`. Vorhandene Fehlerwege greifen damit ohne Änderung.

| Stelle | Grenze | Folge |
|---|---|---|
| `ki.anfrage` | 120 s | bis zu drei Wiederholungen, dann `GroqWeg`: Schritt endet, Lauf geht weiter (`teilweise`) |
| `http._get` (GET, POST, gepinnt) | 300 s | normaler Zeitüberschreitungs-Fehler dieser Firma, nichts wird geschlossen |
| `db._req` | 300 s | `DatenbankFehler` mit Ursache `Gesamtgrenze`, gilt wie bisher als fremder Ausfall |

`fehler`/`lauf` müssen `Gesamtgrenze` als Netzursache kennen (`_NETZ`). Der verlassene Thread endet mit der Verbindung oder
dem Programm; eine Firma kann so kurz zwei offene Verbindungen haben (bewusst hingenommen).

**Schicht 2, Notbremse:** in `run.main` rund um `lauf()`, Konstante `NOTBREMSE_MIN = LAUF_BUDGET_MIN + 2` (302).
- Minute 301: `faulthandler.dump_traceback_later` schreibt die Aufrufliste aller Threads nach stderr. Sie enthält nur Datei,
  Zeile und Funktion, keine Werte.
- Minute 302, danach alle 2 min: `signal.setitimer` wirft `LaufUeberzug` im Hauptthread. Der Handler vermerkt sie vorher in
  `LAUFSTAND["eigene"]`; so endet der Lauf rot, auch wenn eine Phase die Ausnahme abfängt.
- `lauf()` schaltet den Wecker als Erstes in seinem `finally` ab, damit er das Speichern nicht unterbricht; `main` räumt immer auf.
- Ohne `setitimer` (Windows) passiert nichts; echte Läufe sind Linux.

**Bekannte Grenze:** Schlägt die Notbremse noch während des Firmenabrufs zu, gibt es keinen Zwischenbericht, aber rot und
Aufrufliste. Mit Schicht 1 bräuchte es dafür sehr viele langsame Abrufe derselben Firma.

**Steckbrief `docs/laeufe.yml`:** `taeglich.dienste.groq.haenger: teilweise`, `grenzen.notbremse_min: 302`.

## Prüfung

- `hoechstens`: Ergebnis, Ausnahme und Kontext kommen durch; Hänger endet nach der Gesamtzeit (echter tröpfelnder Server: Handprobe 26.12., 12 s → 3 s).
- `ki.anfrage`, `http._get`, `db._req`: Hänger wird zum jeweils beschriebenen Fehler; Marker `# ausfall("groq", "haenger")`.
- `lauf` läuft nach hängender Titel-Vorprüfung weiter bis zum Endbericht.
- Notbremse mit kurzen Zeiten: Bericht gespeichert, Exit rot, auch wenn eine Phase die Ausnahme fängt (nur Linux, also in der Codeprüfung).
- Danach live: nächster Täglicher Lauf; `Gesamtgrenze` im Protokoll wäre der Beleg für die vermutete Ursache.
