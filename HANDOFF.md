# Pendelzeit-Anbindung – verbindliche Übergabe
Stand 04.12.2026, Europe/Berlin; Agent Codex; Basis6e4ddef. Worktree wt-pendel-anbindung, Rolle: Koordination, SQL und Dokumentation.

## 1. The Goal
Q523: Nutzer „Mach weiter mit dem nächsten Arbeitspaket“ = Tasks4–6 im Pendelzeitplan lokal vorbauen. Grundlagen d6554b5/da05375/248fd37 bereits unabhängig geprüft und grün. Keine echte Daten, .env, Firmenabrufe, Konten, Push/Merge oder Live-Migration. Claude-Prüfung/Phase5-Abschluss weiter offen; ausschließlich diese separaten Arbeitsbäume. Vor Übernahme/Veröffentlichung bleiben die Abnahmen zwingend.

## 2. Where We Are Right Now
Aus6e4ddef; SQL036, Rechte-/Filter-/Snapshotprobe und Quellen-/Datenschutztexte implementiert, privateWorkflowdatei vorbereitet und YAML/Bashsyntax geprüft. Frontend/Backend in getrennten Worktrees in Arbeit. Root owns SQL036+SQLtests/Docs. Backend owns Python incl db.py und privaten Workflow; UI owns web-Dateien, keine SQL/Python. Keine Änderungen am ursprünglichen Hauptcheckout oder an anderen Paketen. Ein privater Workflow hält Cache/Standortdaten privat; Nominatim-SQLite dauerhaft als explizite Datei im privatenGit (ActionsCache ist flüchtig), Fahrplan separat im privatenActionsCache; dies ersetzt aus Datenschutzgründen den geplanten öffentlichen Ausführungsschritt, bleibt generischer öffentlicher Code mit ausschließlich Zahlenlogs. Keine echte Ausführung.

## 3. Files Being Worked On
Root:036_pendelzeit.sql/SQLprobe/Docs. Backend:scraper/pendeln.py,scraper/db.py,tests/test_pendeln.py, DBtests, ggf scraper/ats/sitemap.py für strukturierte Adresse; Workflow nur imprivatenRepo späterdurchroot. UI:web/lib/pendeln.ts/API/Account/Karten/Filter/Stellenseite/Tests/Offlinefixtures. Keine anderen Featuredateien.

## 4. What Changed
SQL036 erweitert (statische Regression zuerst rot, jetzt grün): sole-RPC Start/Büro-Schreibpfade, globale SQLfilter und atomarer Service-Snapshotwrite. Tatsächliche neue lokale PostgreSQL-Probe mit allen Migrationen001–036 (036zweimal), Owner/Admin/Gast/RLS, globalem Filter, Snapshotänderung und Invalidierung grün; absichtliche Leck-/UPDATE-Gegenproben rot. Quellen-/Datenschutztexte ergänzt, GTFS-Lizenz/Metadaten über gehostete Primärseiten erneut bestätigt; echter ZIP-Download bewusst nicht lokal. Vereinbarte Tabellenfelder zusätzlich in036: pendelzeiten.stadt text und eingaben_hash text; manuelle Standorte können koordinatenlos bis Nachtlauf warten, automatisch gefundene nicht. Root ergänzt sichere DB-RPCs für globalen Pendelfilter VOR Pagination, Startspeicherung/Cacheinvalidierung, Admin-Handstandort. Private Firmen müssen pro Eigentümer auch im Service-Lauf gefiltert bleiben. Keine Benutzer-Start-/Wohnadresse an externen Dienst. Nominatim4/min, private persistenteSQLitecache, gemeinsamerAbruf, Einmaschinenbetrieb. Planrulings6:00/9:00,80km,180min,Fußweg4.5kmh*1.3,15min Bürofußweg.

## 5. What Was Tried and Failed
Neue Ranking-Testfixture zunächst mit ungültiger Sichtbarkeit alle gescheitert, auf vorhandenen Schemawert angemeldet korrigiert; lokale PG-Probe danach inklRanking/RPC-Rechte und engeren Cache-Gegenproben grün. Keine Produktkorrektur daraus. Bekannte Umgebung: Python explizit C:/Users/markg/AppData/Local/Programs/Python/Python312/python.exe; pruefe_offline.py mit eigenem Tempdir unter .pruefung. Node-Netzguard nur absolut, Vorwärts-Slashes und Quotes. Build isoliert pruefe.cjs (keine echten Umgebungsdateien). Commit-Hook benötigt ggf require_escalated wegen py; niemals umgehen. LokaleSQL-Tests nur neue synthetische Wegwerf-Instanz; rootkoordiniert. Kein gitadd pauschal.

## 6. What Comes Next
Tests zuerst rot dann kleinste vollständige Umsetzung. Keine Commits durch Helfer, nur zugewiesene Quellen/Tests und eigene HANDOFF. Root integriert unveränderte Dateien, prüft unabhängig+vollständig und sichert getrennt. Übernahme in entwurf-ui/Veröffentlichung/echterLauf bleiben blockiert bis Claude/Nutzer. Alle offenen Grenzen und Testzahlen im abschließenden Agentenprotokoll.



