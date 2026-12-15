# Graphify für Jobradar

Auf Nutzerauftrag vom 30.11.2026 für Claude und Codex eingerichtet. Offizielle
Quelle: https://github.com/Graphify-Labs/graphify, PyPI-Paket `graphifyy`.
Installierte Version: **0.9.124**, Python 3.12; eigene lokale Umgebung unter
`.pruefung/graphify-venv/`. Keine Änderung der Website-/Scraper-Abhängigkeiten.

## Grafische Ansicht

1. Im Projektordner `jobradar-entwurf` den Ordner `graphify-out` öffnen.
2. `graph.html` mit Chrome oder Edge öffnen (Doppelklick oder „Öffnen mit“).
3. Rechts bei „Search nodes...“ beispielsweise `bewerben` suchen, einen Treffer
   wählen und seine Verbindungen ansehen. Mit dem Mausrad zoomen, die Karte
   ziehen und rechts unter „Communities“ Gruppen ein-/ausblenden.

Warum: Die Karte macht Codebeziehungen sichtbar. Jeder Knoten ist ein Codeelement;
Verbindungen zeigen z. B. Importe oder Aufrufe. Gruppen sind automatisch erkannt,
ihre Namen vom zentralen Codeelement abgeleitet, keine fachliche Abnahme.

Erfolg: Die Karte mit Suchfeld und Knoten erscheint. Der verwendete eingebaute
Canvas-Export enthält alle Skripte und Daten; keine Zusatzsoftware, Anmeldung,
API-Schlüssel, Server oder Internetverbindung zum Betrachten erforderlich.

## Nutzung durch beide Agenten

Nur bei Bedarf (Q630, 2026-12-07): bei echten Architekturfragen über mehrere
Dateien die Karte direkt davor neu bauen, dann abfragen, danach die betreffenden
Quelldateien lesen. Keine Pflicht zum Abfragen oder regelmäßigen Aktualisieren. Kleine Textsuchen benötigen keinen Graphlauf.
`HANDOFF.md` bleibt das maßgebliche Übergabegedächtnis; Graph ist keine Freigabe,
kein Sicherheitsnachweis und kein Ersatz für Tests. Neu installierte Skills
stehen im nächsten Turn zur Verfügung; falls ein laufender Client sie noch
nicht anzeigt, eine neue Sitzung in diesem Projektordner öffnen. Die Regeln in
AGENTS/CLAUDE gelten auch ohne automatische Skill-Erkennung.

PowerShell-Befehle aus dem Projektstamm:

```powershell
# Erstaufbau und Aktualisierung (gleicher sicherer Befehl)
& '.pruefung/graphify-venv/Scripts/python.exe' -B werkzeuge/graphify_jobradar.py

# Gezielte Abfragen, ohne KI und ohne Netz
& '.pruefung/graphify-venv/Scripts/python.exe' -m graphify query 'bewerben' --budget 1500
& '.pruefung/graphify-venv/Scripts/python.exe' -m graphify explain 'erstelleHelfer'
& '.pruefung/graphify-venv/Scripts/python.exe' -m graphify affected 'erstelleHelfer'
```

Du kannst stattdessen einfach sagen: „Nutze Graphify und zeige mir, was von
dieser Änderung betroffen ist.“ Du musst keine Befehle lernen. In Claude ist
der Projektskill auch als `/graphify` ansprechbar, in Codex als `$graphify`;
beide folgen hier der eingeschränkten Projektanleitung.

## Eingabegrenze und Aktualität

Der Projektbefehl liest nur Pfadnamen aus `git ls-files`, dann ausdrücklich
erlaubte vorhandene Quelldateien: Python/JS/TS/TSX/MJS unter `scraper/`,
`web/app/`, `web/lib/`, `browser-erweiterung/chrome/` und `werkzeuge/`.
`web/package.json` und `web/tsconfig.json` werden ausschließlich für die
Importauflösung in die isolierte Arbeitskopie übernommen, nicht als Code analysiert.
Geänderte Git-erfasste Dateien werden in ihrem aktuellen Arbeitsstand verwendet.
Neue noch nicht in Git erfasste Dateien sind nicht enthalten; diese Grenze bei
laufender Arbeit ausdrücklich beachten, nicht ungefragt Dateien stagen.

Kein Lesen von Umgebungsdateien, persönlichen Unterlagen, Datenverzeichnissen,
Dokumenten, Testdaten, SQL, Bildern oder Medien. Versteckte Pfade, erkennbare
Geheimnisdateinamen und verlinkte Eingaben bleiben ausgeschlossen. Die Analyse
läuft auf einer temporären Kopie der erlaubten Dateien; Netzwerkzugriffe der
Analyse werden per Python-Audit-Hook abgewiesen. Es wird kein Projektcode ausgeführt.
Kein `detect .`, `graphify update .`, `watch`, automatische Modellwahl oder
Dokumenten-KI. Erweiterung des Umfangs nur mit gesonderter Nutzerfreigabe.

`graphify-out/quellen.json` enthält relative Eingabepfade mit Inhaltsprüfsummen;
nach relevanten Änderungen vor belastbaren Aussagen aktualisieren. Graphdateien
und lokale Python-Umgebung sind ignorierte, wiederherstellbare Arbeitsartefakte.
Der Aktualisierer ersetzt die reine Codekarte vollständig, auch nach Löschungen;
hier keine manuell kuratierten oder semantischen Graphen ablegen. Die erzeugte
HTML enthält Codebezeichnungen und Pfade und soll lokal bleiben.

Auf einem anderen Computer die lokale Umgebung einmal mit Python 3.12 neu anlegen:

```powershell
python -m venv .pruefung/graphify-venv
& '.pruefung/graphify-venv/Scripts/python.exe' -m pip install graphifyy==0.9.124
```

Danach den sicheren Aktualisierungsbefehl oben ausführen. Kein globaler
Graphify-Installer, PATH-Eingriff oder neuer Dienst nötig. Versionswechsel
gezielt prüfen, nicht automatisch aktualisieren: der Aktualisierer verwendet
die APIs dieser festgehaltenen Version.
