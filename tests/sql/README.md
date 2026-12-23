# Migration 057 – Frühwarnung db_gesundheit() (22.12.2026): lokal ausgeführt

`tests/sql/db_gesundheit.sql` (Kennung `gesundheit`, alles in `begin; … rollback;`) prüft `public.db_gesundheit()` (nur lesend, Plan Ladezeit L4): (1) die Schlüssel `probe_ms`, `db_summe_bytes`, `vorrat_alter_s` sind da, `probe_ms` ist eine Zahl zwischen 0 und 5000, `db_summe_bytes` mindestens so groß wie die eigene Datenbank, `vorrat_alter_s` bei leerem Vorrat JSON-null; (2) Rechte: `anon` und `authenticated` scheitern mit SQLSTATE 42501, `service_role` darf; (3) Vorrat-Alter: frische Zeile ≈ 0 s, künstlich 5 h gealterte Zeile ≈ 18.000 s; (1b) die Probe liest `public.jobs` wirklich per Vollscan (Zähler `seq_scan` in `pg_stat_xact_user_tables` steigt); (4) fehlt der Besitzer der Funktion das CONNECT-Recht auf eine Datenbank (Rolle `gesund_besitzer`, `revoke connect on database template1`), bricht die Funktion nicht ab: `db_summe_bytes` ist dann null, Probe und Vorrat-Alter kommen trotzdem. 057 läuft im Gerüst zweimal.

Rot/Grün (22.12.2026, lokal): ohne 057 → ROT `function public.db_gesundheit() does not exist`; mit 057 (zweimal) → `GRÜN: db_gesundheit.sql (0 Hinweise)`. Gegenproben, je eine Änderung an 057 und danach zurück: ohne Fehlertoleranz → ROT `permission denied for database template1`; `grant … to service_role, anon` → ROT `Rechte: anon darf db_gesundheit()`; Vorrat-Alter ohne Alterung → ROT `gealterter Vorrat: Alter 0 statt ~18000`; `probe_ms` negativ → ROT `probe_ms unplausibel: -1.0`; `perform 1` statt des Scans über `jobs` → ROT `Probe liest public.jobs nicht per Vollscan`.

Einspielen: erst nach 048, im Supabase SQL Editor, mehrfach ausführbar. Danach ruft der tägliche Wächter (`--db-gesundheit`) die Funktion mit dem Service-Schlüssel auf; bis dahin meldet er „Frühwarnung inaktiv: 057 nicht eingespielt“.

Nicht geprüft: echtes Supabase/PostgREST (Rechte von `postgres` auf `pg_database_size` aller Datenbanken, tatsächliche Dauer des Probelaufs im Swap, Antwortform über PostgREST), lokal ist die Probe nur ein schneller Scan auf wenigen Zeilen.

# Migration 052 – Volltext über Abschnitte (21.12.2026): lokal ausgeführt

`tests/sql/volltext.sql` (Kennung `volltext`): Stellen mit Punkt `Erfahrung mit "SAP" und Bürokommunikation` (ohne `text`) → `volltext ilike '%bürokommunikation%'`, `'%"sap"%'` und das Ganzwort-Muster aus `web/lib/filter.ts` treffen; nur `text` → `volltext = text`; `abschnitte` `{}`, null oder kein Array → `''`; `text` gewinnt vor Abschnitten; jeder Titel und Punkt steht wörtlich im Abschnittstext (R8: nur für die Suche, nicht im Format R1), Nicht-Objekte im Array nicht; Ganzwort trifft `SAP`; `volltext(stellen_passung)` = `volltext(jobs)` je ID (8 von 8). `ranking_stellen(liste, '{}', true)` liefert in `text` den Abschnittstext (R9) bzw. den alten Text und alle 8 Stellen; ohne Schalter (Standard, false, null) bleibt `text` NULL bzw. der gespeicherte Text (R9b); `ranking_pendel_stellen` reicht `p_volltext` durch (nur Wortlaut der Funktion geprüft, Pendeldaten fehlen in dieser Probe, Verhalten sonst in `pendelzeit.sql`). Rechte: als `anon` weder `volltext(null::jobs)` (reines Ausführungsrecht) noch `select volltext(j) from jobs j` (42501, Gäste lesen keinen Anzeigentext, Migration 007); `authenticated` und `service_role` dürfen.

Rot/Grün: mit `--ohne 052` rot („function public.volltext(jobs) does not exist“), mit 052 grün (zweimal). Gegenproben rot: `grant … to anon` → „anon darf volltext(jobs) ausführen“; `ranking_stellen` mit altem `j.text` → „ranking_stellen: text bei Abschnitten = <NULL>“.

Einspielen: nach 051, ändert keine Daten, mehrfach ausführbar; ersetzt `ranking_stellen` (sonst wie 041, neuer letzter Parameter `p_volltext boolean default false`) und `ranking_pendel_stellen` (wie 036, ebenfalls `p_volltext`), alte Signaturen werden vorher entfernt – danach nicht 041/036 erneut ausführen. Reihenfolge live: 052 vor dem Web-Deploy (die alte Web-Version ruft mit 2 bzw. 4 Argumenten, der Standardwert greift). Angepasste Signaturen in `groesse_sortierung.sql`, `ranglisten_sichtbarkeit.sql`, `pendelzeit.sql`. Die Ranking-Funktionen haben einen anonymen Rückgabetyp ohne `abschnitte`; die Website setzt dort `p_volltext` nur bei Volltextsuche/Ausschlusswörtern und sucht in `text`.

Messung (Wegwerf-Skript außerhalb des Repos, lokal PostgreSQL 16.2, 40.000 künstliche Stellen mit je ca. 4 KB, je zur Hälfte `text` bzw. Abschnitte): erste Fassung (Unterabfragen je Zeile) `text ilike` 1,7 s, `volltext ilike` 34,6 s; jetzt (`jsonb_path_query_array`, Inlining) `text ilike` 0,8 s, `volltext ilike` 4,1 s, `volltext not ilike` 3,4 s; `ranking_stellen` ohne Suchwort vor 052 0,8 s, nach 052 3,3 s; `ranking_stellen … text ilike` vor 3,0 s, nach 7,9 s. Live gilt für die Web-Rolle ein Zeitlimit von 8 s.

Nicht geprüft: echtes Supabase (PostgREST-Berechnetes-Feld über HTTP, Laufzeit mit echten Daten und dem 8-s-Limit); lokal PostgreSQL 16.2.

# Migration 051 – gleichnamige Haltestellen zusammenfassen (21.12.2026): lokal ausgeführt

`tests/sql/haltestellen.sql` (Kennung `haltestellen`) ist eine Daten-Migration: Probedaten (Präfix `Offline-H-`, drei künstliche Konten) stehen vor `-- @nach-migration`, dann laufen 049, 050 und 051 je zweimal, dann der Prüfteil. Fälle: gleiche Gruppe ohne Referenz → kleinere ID bleibt (`a1` vor `b0`); größere ID in `pendel_start` → sie bleibt; gleicher Name, anderer `ort` → beide; andere Zelle (lat bzw. lon) → alle; `ort` null wie `''` → eine bleibt; zwei Mitglieder einer Gruppe von zwei Konten gewählt → beide bleiben, nur das unbenutzte geht; Byte-Reihenfolge (`Z9` vor `a9`, anders als Sprachsortierung). Zusätzlich: `pendel_start` unverändert und zeigt nur auf vorhandene Haltestellen.

Zweiter Lauf: `051 Lauf 1: 5 Zeilen eingefügt/geändert/gelöscht`, `051 Lauf 2: 0 Zeilen …`.

Rot/Grün: mit `--ohne 051` rot („Haltestellen nach 051 falsch“), mit 051 grün. Gegenprobe rot: 051 ohne `and not g.benutzt` (strikt `nr > 1`) löscht die zweite benutzte ID → rot; mit echter 051 wieder grün.

Einspielen: nach 050, vorher Sicherung prüfen (löscht Zeilen), mehrfach ausführbar; Statuszeile `haltestellen` live erwartet ca. 283.989 (vorher 434.410). Danach separat `vacuum full public.pendel_haltestellen` (nicht Teil der Migration).

Nicht geprüft: echtes Supabase (Laufzeit des DELETE über 434.410 Zeilen, Platzfreigabe erst nach `vacuum full`, Live-Zahl 283.989); lokal PostgreSQL 16.2 mit wenigen Probezeilen.

# Migration 050 – Mini-Notiz für geschlossene Stellen ohne Bewerbung (21.12.2026): lokal ausgeführt

`tests/sql/mini_notiz.sql` (Kennung `mini_notiz`) ist eine Daten-Migration: Probedaten stehen ohne `begin`/`rollback` vor der Zeile `-- @nach-migration` und werden vom Helfer fest eingespielt, danach laufen 049 und 050 je zweimal, dann der Prüfteil (`begin; … rollback;`). Probedaten (künstliche Firma `Offline-M-A`): offene Stelle, geschlossene ohne Bewerbung (mit `dublette_von`), geschlossene mit Bewerbung `beworben`, geschlossene mit Bewerbung `gemerkt`, geschlossene mit nur `beschreibung_kurz`, geschlossene schon leere. Geprüft: bei „geschlossen ohne Bewerbung“ sind `text`, `abschnitte`, `steckbrief`, `anforderungsliste`, `anforderungs_hash`, `beschreibung_kurz` null und `arbeitsorte = '[]'`, während Stammdaten, `text_hash`, `dublette_von`, `ki`, `ki_hash`, `ki_modell`, `ki_version`, `studium`, `taetigkeit` unverändert bleiben; geschlossene mit Bewerbung (auch „gemerkt“) und offene Stellen bleiben vollständig erhalten, nur `text` darf null sein, weil `abschnitte` Inhalt hat (055 „Text nur einmal“, Ruling R23); schon leere Zeile bleibt; Zeilenzahl gleich; Statuszeile `noch_mit_inhalt` = 0.

Zweiter Lauf: Der Helfer loggt je Lauf die Zeilenänderungen: `050 Lauf 1: 3 Zeilen eingefügt/geändert/gelöscht` (2 geleerte Stellen + 1 vom Trigger gelöschtes `cv_ergebnisse`, s. Nebeneffekt), `050 Lauf 2: 0 Zeilen …` (Beleg für „zweiter Lauf ändert 0 Zeilen“).

Rot/Grün: mit `--ohne 050` rot („zu: Inhalt nicht geleert“), mit 050 grün. Gegenprobe rot: 050 ohne `not exists (… applications …)` → „bew: Inhalt verändert“; mit echter 050 wieder grün. Vor der Anpassung an 055 war der Test mit allen Migrationen rot („bew: Inhalt verändert“, `text` null), seitdem grün.

Nebeneffekt: Der Trigger `jobs_anforderungen_geaendert` (018) löscht je geleerter Stelle (`anforderungs_hash` Wert → null) deren `cv_ergebnisse` mit (zusätzliches DELETE je Zeile); der Test prüft: Ergebnis der geleerten Stelle weg, das der Stelle mit Bewerbung bleibt.

Einspielen: nach 049, vorher Sicherung und Platte prüfen (löscht Inhalte; WAL bis Tabellengröße), mehrfach ausführbar; fasst nur `status = 'geschlossen'` an. Portionen zu je 5.000 Zeilen (Final-Review I2): so oft ausführen, bis die Statuszeile `noch_mit_inhalt` 0 zeigt, ≥ 10 Min Pause dazwischen.

Nicht geprüft: echtes Supabase (Laufzeit des UPDATE und Speicherfreigabe erst nach `vacuum full`, Live-Einspielen steht aus); lokal PostgreSQL 16.2.

# Migration 049 – Platz messen (21.12.2026): lokal ausgeführt

`tests/sql/platz.sql` (Kennung `platz`, alles in `begin; … rollback;`) prüft `public.platz_messen()`: (a) Schlüssel `physisch`, `frei`, `belegt`, `je_tabelle`, `gemessen_am` vorhanden, `belegt = physisch − frei`, `frei ≥ 0`, `physisch` deckt alle Datenbanken (`sum(pg_database_size)`); (b) `je_tabelle->'public.jobs'->>'gesamt'` = `pg_total_relation_size('public.jobs')`; (c) nach einer Stelle mit 200 KB kaum komprimierbarem Text ist `toast` für `public.jobs` `true` und `frei` gesetzt; (d) `anon` und `authenticated` scheitern mit SQLSTATE 42501, `service_role` und `supabase_read_only_user` bekommen ein Ergebnis.

Gerüst: Wegwerf-Cluster PostgreSQL 16.2 auf `127.0.0.1`, Migrationen 001–048, danach 049 zweimal; Hilfseinstieg `.pruefung/platz_pg_review.py`, Protokoll `.pruefung/platz-pg-review.log` (nicht im Repository).

(e) Fehlerzweig: eine Ersatz-Attrappe (gleiche OUT-Signatur) wirft für die Haupttabelle bzw. die TOAST-OID von `public.jobs`; verlangt: `frei`/`belegt` JSON-null, `physisch` gesetzt, `je_tabelle.public.jobs.frei` null, `toast` false, `gesamt` bleibt. (a) verlangt vorab `physisch`/`frei`/`belegt` nicht null.

Rot/Grün: mit `--ohne 049` rot (`function public.platz_messen() does not exist`), mit 049 grün. Gegenproben rot: `raise` statt Fehlerbehandlung in 049 („Probefehler pgstattuple“); `ok` nicht auf false gesetzt („frei/belegt nicht JSON-null“); mit echter 049 wieder grün.

Nicht geprüft: echtes Supabase – `pgstattuple` ist lokal eine Attrappe (frei = 10 % der Dateigröße, tote = 0), der lokale Admin ist Superuser; ob `pgstattuple_approx` auf Supabase für Haupttabelle und TOAST wirklich Rechte hat und plausible Werte liefert (entscheidet Plan A/B im Live-Schritt), sind damit nicht geprüft (der Fehlerzweig selbst ist per Ersatz-Attrappe geprüft, siehe (e)).

# Migration 048 – Facetten-Vorrat (20.12.2026): lokal ausgeführt

`tests/sql/facetten_vorrat.sql` (Kennung `vorrat`, alles in `begin; … rollback;`) legt die Fassung aus 047 als `public.facetten_alt()` und die Fassung aus 010 als `public.ranking_katalog_alt()` an, füllt künstliche Probedaten (private Firma von Konto A, Sperrliste von A, inaktive Firma, Firma ohne Stellen, Dublette mit Gruppen-Städten/-Remote, leer/`unbekannt`/NULL, geschlossene und unsichtbare Stellen, Ranglisten mit aktueller und alter Ausgabe, abgeschaltete und leere Liste, Firma in mehreren Listen/Ausgaben), ruft `facetten_vorrat_auffrischen()` auf und verlangt `facetten() = facetten_alt()` für Gast, Konto A und Konto B sowie `ranking_katalog() = ranking_katalog_alt()` für A und B (der Gast darf `ranking_katalog()` nicht aufrufen, schon seit 010). Bei Abweichung `raise exception` mit dem abweichenden Schlüssel. Außerdem: Leck-Probe (B sieht A's private Firma weder in `facetten()` noch per direktem `select` auf `facetten_vorrat`; der Gast liest keine privaten/inaktiven Zeilen und nur die 9 Gast-Gruppen der Variante `konto`, nie die übrigen Gruppen oder `katalog`; A sieht die eigene Firma), Rechte-Probe (anon/authenticated scheitern mit 42501 bei insert/update/delete/truncate auf den Vorrat und beim Aufruf von `facetten_vorrat_auffrischen()`; `service_role` darf), Plan-Probe (Quelltext von `facetten()` und `ranking_katalog()` nennt `jobs` nicht; beide laufen auch, nachdem anon/authenticated alle Rechte auf `public.jobs` verloren haben, lesen also die Tabelle nicht).

Gerüst: wie bei 045/047 (Wegwerf-Cluster PostgreSQL 16.2 nur auf `127.0.0.1`, eigener Port, `postgres.exe` direkt, Testkennung, Supabase-Gerüst mit Standard-Grants an anon/authenticated), Migrationen 001–047, danach 048 zweimal. Lokaler Hilfseinstieg `.pruefung/facetten_vorrat_pg_review.py`, Protokoll `.pruefung/facetten-vorrat-pg-review.log` (nicht im Repository); Server danach gestoppt.

Zusätzlich (Korrektur nach Opus-Review): Admin-Konto und Admin-Ausgaben (Nur-Admin-Liste, gemischte Liste), unfreigegebene/künftige/abgelaufene Ausgaben, Sitzung ohne `sub` und `service_role` (`ranking_katalog()` ist dort leer, K5), Firmenänderung ohne Auffrischen (privat/inaktiv wirkt sofort), Supabase-Standardrechte auch für neue Funktionen im Gerüst (`alter default privileges … on functions`).

Rot/Grün: Gegenproben jeweils rot, mit echter 048 wieder grün: ohne Sperrlisten-Ausschluss in `facetten()` (Schlüssel `abschluss` weicht ab); Policy `using (true)` (Leck-Probe); ohne `revoke all` auf den Vorrat (Rechte-Probe); `facetten_vorrat_auffrischen()` für alle ausführbar; Gast-Policy ohne Variante/Gruppenliste; Katalog-Zahl ohne Sichtbarkeitsfilter. Messung mit 30.000 künstlichen Stellen: siehe Bericht.

Einspielen: erst nach 047; 045 und 047 nach 048 nie erneut ausführen (sie setzen `facetten()` auf die langsame Fassung zurück; 047 bricht dann mit einem Wächter ab, 045 nicht). Erneut nur zu ruhiger Zeit ausführen (RLS-/Regel-Anweisungen sperren Leser bis zum Ende des Auffrischens). Fehlt nur der Zeitplan, nur den `do`-Block (pg_cron) ausführen. Nach dem Einspielen zeigt 048 eine Statuszeile (`zeitplan`, `vorrat_zeilen`, `vorrat_platz`); `zeitplan` muss „stündlich eingerichtet“ lauten. Ohne JWT-`sub` (z. B. `service_role`) liefert `ranking_katalog()` eine leere Liste (anders als 010). Künftige Facetten-Änderungen in `facetten_vorrat_auffrischen()`. 048 füllt den Vorrat am Ende einmal und richtet, falls `pg_cron` verfügbar ist, stündlich (Minute 7) die Auffrischung ein; Zahlen hinken Stellen-Änderungen bis zu 1 h hinterher, die Liste bleibt live.

Nicht geprüft: echtes Supabase/PostgREST, `pg_cron` (lokal nicht verfügbar, der `do`-Block wird nur übersprungen), Laufzeit der Policy-Unterabfrage auf der kleinen Instanz, Auffrischzeit mit echten 30.000+ Stellen auf Nano, Facetten-Stadtname `Remote` als echte Stadt (würde im Vorrat summiert statt überschrieben).

# Migration 047 – Dubletten für Gäste (20.12.2026): lokal ausgeführt

`tests/sql/dubletten_gast.sql` (Kennung `dubletten`, alles in `begin; … rollback;`) prüft als `anon`: Haupteintrags-Filter `dublette_von is null` (Firma A = 1), Gast-Facette ohne Dubletten, den Q953-Fall (Haupteintrag München, Dublette Berlin, `gruppe_staedte` beide: Stadtfilter Berlin = 1, Facette Berlin = 1, München = 2), den NULL-Fall der Gruppe (Firma A fällt auf `staedte` zurück), die Remote-Facette über `gruppe_remote`, den Waisenfall (Haupteintrag geschlossen, Dublette zeigt noch auf ihn: Liste und Facette blenden die Stelle beide aus; dokumentiertes Verhalten, kein Wunschzustand) sowie, dass die Spalten `f_gehalt_min` und `text` (Anzeigentext) für anon `insufficient_privilege` liefern. Seit 048 liest `facetten()` den Vorrat: der Test ruft nach den Probedaten `facetten_vorrat_auffrischen()` auf (ebenso `rankings.sql` und `zusatzfirmen.sql`); `passung.sql` legt seine Konten, Firma, Liste und Stelle selbst an.

Gerüst: neuer Wegwerf-Cluster PostgreSQL 16.2 nur auf `127.0.0.1` (eigener freier Port, `postgres.exe` direkt gestartet), Datenbank `jobradar_ranking_test` mit Testkennung, Supabase-Gerüst (Rollen, `auth.uid()`, `storage`, Standard-Grants), Migrationen 001–045, danach 047 zweimal. Lokaler Hilfseinstieg `.pruefung/dubletten_pg_review.py`, Protokoll `.pruefung/dubletten-pg-review.log` (nicht im Repository); Server danach gestoppt.

Rot/Grün: ohne 047 rot (`permission denied` auf `dublette_von`), mit 047 grün. Gegenproben, jeweils rot und mit echter 047 wieder grün: 047 ohne `gruppe_staedte`-Rechte und ohne `coalesce` (Q953); Gast-Zweig ohne `coalesce` auf die Gruppe; Gast-Zweig ohne `and j.dublette_von is null` (Waise: „Gast-Facette zählt Firma C“); Gast-Zweig ohne `gruppe_remote` („Facette Remote zählt NULL statt 1“); Tabellenrecht `grant select on public.jobs to anon` statt Spaltenrechten („anon liest den Anzeigentext“).

Einspielen: 047 enthält 045 vollständig; ist 045 noch nicht eingespielt, genügt 047. 045 danach nie mehr ausführen (es setzt den Gast-Zweig zurück). Nach dem Einspielen die reine Lese-Abfrage `.pruefung/pruefabfrage-047.sql` im SQL Editor ausführen: erste Zeile „7 von 7 Prüfungen in Ordnung“.

Nicht geprüft: echte Supabase/PostgREST (Live-Einspielen von 047 durch den Nutzer steht aus; die Website braucht 047 vor dem Merge, sonst fällt die Gast-Liste aus), pg_graphql/Realtime, Browserprobe.

# Migration 045 – facetten() in einem Durchlauf (18.12.2026): lokal ausgeführt

`tests/sql/facetten_gleich.sql` (Kennung `facetten`, alles in `begin; … rollback;`) legt die Fassung aus 033 unverändert als `public.facetten_alt()` an, füllt künstliche Probedaten (sichtbare/unsichtbare/inaktive/private Firmen, offene/geschlossene/unsichtbare Stellen, Dublette mit Gruppen-Städten und -Remote, leere Strings, `unbekannt` in allen Schreibweisen, NULL, mehrere Städte/Kategorien je Stelle, Remote ja/nein, Sperrliste, Werte in jeder Facette) und verlangt `facetten() = facetten_alt()` als Gast (`anon`) und als zwei Angemeldete (`authenticated`, `request.jwt.claim.sub`; einer mit Sperrliste und privater Firma). Bei Abweichung `raise exception` mit dem Namen des abweichenden Schlüssels.

Gerüst: neuer Wegwerf-Cluster PostgreSQL 16.2 nur auf `127.0.0.1:55447` (`postgres.exe` direkt gestartet, `pg_ctl.exe` fehlt), Datenbank `jobradar_ranking_test` mit Testkennung, Supabase-Gerüst (Rollen, `auth.uid()`, `storage`, Standard-Grants), Migrationen 001–043 (Lücken wie im Repository), 045 zweimal. Rot/Grün: Die Probe ist ein Charakterisierungstest und wird per Konstruktion auch ohne 045 grün (Selbstvergleich); der Beweis, dass sie zubeißt, ist die Gegenprobe: 045 ohne den `w <> ''`-Ausschluss → Probe rot mit Schlüsselnamen; echte 045 wieder grün. Lokaler Hilfseinstieg `.pruefung/facetten_pg_review.py`, Protokoll `.pruefung/facetten-pg-review.log` (nicht im Repository); Server danach gestoppt. Messung mit 30.000 künstlichen Stellen: siehe Bericht.

Hinweis: Die Probe gilt für den Stand 045; ab 047 weicht der Gast-Zweig von `facetten()` gewollt von der 033-Fassung ab (Gäste ohne Dubletten, Gruppen-Städte), die Gast-Schleife wäre dort rot.

Nicht geprüft: echte Supabase/PostgREST (Live-Einspielen von 045 durch den Nutzer steht aus; 047 baut auf dieser Fassung auf).

# Migration 041 – Kategorie Bayern (15.12.2026): lokal ausgeführt

`tests/sql/bayern_kategorie.sql` (Kennung `bayern`, alles in `begin; … rollback;`) prüft: `ranking_listen` nimmt Kategorie `Bayern` an, `Unbekannt` scheitert mit `check_violation`; `stoebern_links.kategorie='Bayern'` gelingt; `ranking_stellen('{}', array['Bayern'])` und mit allen acht Kategorien laufen ohne Fehler; neun Einträge und `array['Unbekannt']` scheitern jeweils mit SQLSTATE `22023`.

Gerüst: neuer Wegwerf-Cluster PostgreSQL 16.2 nur auf `127.0.0.1:55444` (`postgres.exe` direkt gestartet, `pg_ctl.exe` fehlt im Verzeichnis), Datenbank `jobradar_ranking_test` mit Testkennung, Rollen `anon`, `authenticated`, `service_role`, `supabase_auth_admin`, Schema `auth` mit `auth.uid()`, Schema `storage` und Standard-Grants; Migrationen 001–040 (019/021/022/035-Lücken wie im Repository). Rot ohne 041: `ranking_kategorie_check` verletzt (`Bayern`-Insert). Danach 041 zweimal angewendet, Probe grün. Lokaler Hilfseinstieg `.pruefung/bayern_pg_review.py`, Protokoll `.pruefung/bayern-pg-review.log` (nicht im Repository); Server danach gestoppt.

Gegenprobe: 041 ohne `'Bayern'` nur im `ranking_stellen`-Rumpf (Constraints unverändert) → Probe scheitert mit „Unbekannte Ranglisten-Kategorie.“; mit echter 041 wieder grün.

Nicht geprüft: echte Supabase/PostgREST (Live-Einspielen von 041 steht aus; vor dem Merge des Bayern-PR einspielen).

# Migration 039 – Erlaubte Adressen (06.12.2026): lokal ausgeführt

`tests/sql/erlaubte_adressen.sql` (Kennung `adressen`, alles in `begin; … rollback;`) prüft: Besitzer-Einfügen, Formprüfung der Adresse (Großschreibung scheitert mit `check_violation`), genau eine Zeile in `registrierung` (startet geschlossen); den Hook `hook_vor_neuem_konto` als `supabase_auth_admin` (Google + gelistet, auch mit Leerzeichen/Großschreibung = `{}`; Google + ungelistet, E-Mail-Anbieter, fehlende E-Mail, fehlender Anbieter = 403 „Diese Adresse ist nicht freigeschaltet.“; bei `offen = true` wird alles durchgelassen); sowie, dass `anon` und `authenticated` weder Tabellen lesen noch den Hook aufrufen dürfen (`insufficient_privilege`), `registrierung_offen()` aber für beide `true` liefert.

Minimal-Gerüst statt Migrationen 001–038: neuer Wegwerf-Cluster PostgreSQL 16.2 nur auf `127.0.0.1:55443`, Datenbank `jobradar_ranking_test` mit Testkennung, Rollen `anon`, `authenticated` (nologin), `service_role` (`bypassrls`), `supabase_auth_admin` (nologin, ohne `bypassrls`) und `alter default privileges in schema public grant all on tables to anon, authenticated, service_role` (Supabase-Vorgabe). 039 zweimal angewendet, dann Probe grün. Lokaler Hilfseinstieg `.pruefung/adressen_pg_review.py`, Protokoll `.pruefung/adressen-pg-review.log` (nicht im Repository); Server danach gestoppt.

Gegenprobe: `drop policy hook_liest on public.erlaubte_adressen` (RLS für `supabase_auth_admin` entfernt) → Probe scheitert wie erwartet mit „google+gelistet abgelehnt“.

Nicht geprüft: echte Supabase-Rolle `supabase_auth_admin` (RLS-Verhalten), echter Hook-Aufruf (Live-Probe P1–P5).

# Google-Grundlage 038 – lokal geprüft 2026-12-05

`tests/sql/google.sql` verlangt eine neue künstliche Datenbank `jobradar_ranking_test`, persistente Kennung `nur-kuenstliche-daten` und Sitzungskennung `google`. Nach dem unten beschriebenen Sicherheitsgrundgerüst alle vorhandenen Migrationen bis 037, anschließend 038 zweimal ausführen. Die Google-Probe prüft Gast-/Browser-/Servicegrenzen, zwei künstliche Admin-Konten und ein normales Konto, direkte Token-Unlesbarkeit, eigenen bereinigten Status, Besitzer-Fremdschlüssel auch beim Service, Kandidatenarrays, Eingabegrenzen und Löschkaskaden. Mail-Löschung erhält den Änderungsverlauf; Bewerbungslöschung räumt verbliebene Kandidaten auf. Alle Probeänderungen werden zurückgerollt.

Tatsächlich in eigener frischer PostgreSQL-16.2-Instanz auf `127.0.0.1:55442` ausgeführt, nach den älteren Sicherheitsproben; vollständig grün und eigener Dienst anschließend beendet. Lokaler Hilfseinstieg `.pruefung/google_pg_review.py`, Protokoll `.pruefung/google-pg-review.log`. Keine echte Datenbank, Zugangsdaten oder neuen Pakete; echte Supabase-/PostgREST-Stufe bleibt offen. Der allgemeine Einstieg `pruefe.py --sql` führt diese Probe noch nicht automatisch aus. **Keine Aufforderung, Migration 038 jetzt live einzuspielen:** das Gesamtpaket und dessen Abnahme fehlen noch.

# Sicherheitskorrekturen 032/033/036/037 – lokal geprüft 2026-12-05

Nur neue künstliche Wegwerf-Datenbank, niemals Supabase oder bestehende Nutzerdaten. `tests/sql/sicherheitsgrenzen.sql` verlangt Datenbankname `jobradar_ranking_test`, persistente Testkennung `nur-kuenstliche-daten` und Sitzungskennung `security`. Vorbereitung des hier tatsächlich ausgeführten Prüflaufs: Supabase-kompatibles künstliches Auth-/Storage-Gerüst mit Standardgrants; alle vorhandenen Migrationen bis 036, 032/033/036 jeweils zweimal. Bestehende Proben `pendelzeit.sql` und `bewerben_helfer.sql` zuerst im leeren Testschema ausführen.

Separate Lastfixture vor 037: zwei künstliche Nutzer mit UUID-Endungen `3701`/`3702` (vollständige Kennungen im Prüfskript), Firma `Security Artificial Company`, Stellen `security-test:1` bis `security-test:10000`; ein Browser-CV-Ergebnis für Nutzer 3701/Stelle 1 mit 501 Zeichen Begründung. Dann 037 zweimal und `sicherheitsgrenzen.sql`. Die Probe prüft Konto-Merker bis zum Limit einschließlich Upsert, serverseitige JSON-Längenbegrenzung, erhaltene Altzeilen, Besitzertrennung, entzogene Sonderrechte und Pendelfilter mit gültigen/ungültigen Eingaben. Danach tatsächlicher Plan `EXPLAIN (FORMAT JSON) SELECT id FROM public.pendel_stellen(30,false) LIMIT 1`: keine materialisierende `Function Scan`, oberster Knoten `Limit`.

Tatsächlich ausgeführt mit vorhandenen PostgreSQL-16.2-Binärdateien, neuer Instanz ausschließlich auf `127.0.0.1:55442`, libpq ohne geerbte Dienst-/Passworteinstellungen. Lokaler Hilfseinstieg `.pruefung/security_pg_review.py`, Protokoll `.pruefung/security-pg-review.log`. Keine Installation, kein Download, keine echte Datenbank; jeder eigene Server anschließend gestoppt. Das Gerüst bildet Auth/Storage-Rechte nach, ersetzt aber keine echte Supabase-/PostgREST-Abnahme. Details und Fehlversuche im Agentenprotokoll.

# Migration 036 – Pendelzeit-Grundlagen (04.12.2026): lokal ausgeführt

`tests/sql/pendelzeit.sql` prüft Startdaten-/Zeit-Eigentümerrechte, private Firmen über `firma_sichtbar`, Gastschutz, Admin-Schreiben, Service-Schreiben, verbotene Browser-Schreibrechte auf berechnete Zeiten, Wertebereiche inklusive NaN/Infinity sowie Firmenumbenennung und Nutzer-/Job-Löschkaskaden. Künstliches lokales Wegwerf-PostgreSQL 16.2, nur 127.0.0.1:55440, fest `jobradar_ranking_test` und beide Testkennungen. Supabase-kompatibles auth/storage-Grundgerüst nach früheren Prüfungen mit Standardgrants; alle vorhandenen Migrationen 001–034 in Reihenfolge, 035 aus dem separaten Linksammlung-Worktree, dann 036 zweimal. Vorher ohne 036 rot, mit 036 grün. Gegenproben: permissive SELECT-Policy auf `pendel_start` und zusätzliches UPDATE-Recht auf `pendelzeiten` jeweils rot; nach Entfernen erneut grün. Testserver danach gestoppt. Keine echte Supabase-Verbindung oder Migration live. Echte Auth-/PostgREST-Stufe bleibt offen. Der allgemeine `pruefe.py --sql`-Einstieg führt diese neue Probe noch nicht automatisch aus.

# Migration 035 – Linksammlung-Markierung und Firmen-Diagnose (2026-12-04): lokal ausgeführt

**Codex-Nachtrag Task 3:** 035 ergänzt den nur für service_role ausführbaren RPC `aktualisiere_linksammlung`. Erweiterte Probe erneut lokal mit künstlichem Minimal-Schema grün: 035 zweimal, Erhalt von Nummer/Art, neuer Stöberlink, Rückrollen aller Änderungen bei unbekannter Nummer, Tabellenrechte SELECT/INSERT/UPDATE/DELETE und RPC-EXECUTE für anon/authenticated gesperrt. Gegenprobe mit offenem EXECUTE rot. PostgreSQL 16.2 auf 127.0.0.1:55439 danach gestoppt. Integration sämtlicher Altmigrationen und echte PostgREST-Stufe bleiben ungeprüft.


`tests/sql/linksammlung.sql` prüft die neuen Spalten `stoebern_links.neue_ausgabe_jahr/-seit`, den Check (1999 abgelehnt), `firmen_diagnose` (service_role darf schreiben, `current_date`-Vorgabe, unbekannter Diagnose-Code scheitert) und dass `anon`/`authenticated` weder lesen noch schreiben dürfen. Ausgeführt wie bei 034 (nur lokal, 127.0.0.1, künstliche Daten, pgserver/PostgreSQL 16.2, Minimal-Skelett mit Rollen, Default-Grants, `companies` und `stoebern_links` statt Migrationen 001–034, `jobradar.offline_test='linksammlung'`). 035 zweimal fehlerfrei angewendet, Probe ohne Fehler (vorher ohne 035: „Spalten … fehlen“). Gegenprobe: zusätzlicher `grant select … to authenticated` → Probe scheitert mit „authenticated darf select (Rechte offen)“. Skelett-`service_role` mit BYPASSRLS wie in Supabase. Nicht geprüft: Zusammenspiel mit den echten Migrationen 001–034. Wegwerf-Instanz danach gelöscht.

# Vorbereitete Datenbankabnahme – noch nicht ausgeführt

## Migration 030 – Bewerben-Helfer-Grundlagen (2026-11-30)

Noch kein Einspielauftrag: Das Paket ist unvollständig. Vor späterer produktiver Nutzung ausschließlich auf einem neuen künstlichen lokalen Wegwerf-System mit Supabase-kompatiblem Basisschema Migrationen 001–030 in Reihenfolge und 030 ein zweites Mal anwenden lassen. Danach `tests/sql/bewerben_helfer.sql` mit denselben festen lokalen Verbindungs- und Kennungsvorgaben wie unten ausführen. Der bestehende Einstieg `pruefe.py --sql` führt diese neue Datei noch nicht aus. Sie prüft Profilgrenzen, eigene Konto-Merker, Fremdzugriff und Gastschutz innerhalb einer zurückgerollten Transaktion. PostgreSQL/PostgREST fehlen im aktuellen verbindungsfreien Vorcheck; SQL-Ausführung, Wiederholbarkeit und tatsächliche RLS-Wirkung sind nicht bestätigt. Statische Webtests ersetzen diese Abnahme nicht. Keine echte Supabase-Verbindung verwenden.

## Migration 029 – Link-Kategorie und Herausgeber (2026-11-28)

Nur für das neue künstliche lokale Wegwerf-System wie unten beschrieben: Migrationen 001–029 in Reihenfolge, 029 anschließend ein zweites Mal anwenden. `tests/sql/link_kategorie.sql` prüft danach optionale Werte, gültige Kategorien, Herausgebergrenzen und Ablehnung ungültiger Werte; Testdaten werden zurückgerollt. Die Datei verlangt den festen Datenbanknamen, persistente Testkennung und Sitzungskennung. Keine echte Supabase-Verbindung verwenden. PostgreSQL ist in der aktuellen Codex-Umgebung nicht verfügbar; diese Abnahme ist vorbereitet, noch nicht ausgeführt. Die statischen Python-Prüfungen ersetzen sie nicht. Vor produktivem Einspielen mit Claude nachholen.

Entwickleranleitung für Paket 12/13. Der Nutzer startet keine regelmäßigen Prüfungen von Hand. Die folgenden Verbindungs-/Einrichtungsschritte sind **nicht freigegeben oder ausgeführt**. Kein Werkzeug wurde installiert. Echte Supabase-Verbindung, lokale Zugangsdaten und Sicherungen echter Nutzerdaten bleiben ausgeschlossen.

Korrektur vom 2026-11-16: Start-/Rechte-/Ergebnisprüfungen bleiben auch unter Python `-O`/`-OO` aktiv. Die vorbereitete HTTP-Fixture mischt jetzt alle fünf Größenklassen zyklisch über die IDs und verteilt die Stellen auf drei Erstdaten. Je Klasse entstehen 201, je Größen-/Datumsgruppe 67 Treffer. Der Prüfer erwartet diese Reihenfolge unabhängig durch feste Startgruppen; reine ID-/Datumssortierung reicht nicht mehr. Die vorhandenen 1005 Treffer, zwei Listen und 502 Senior-/Berlin-Treffer bleiben erhalten. Eine ältere künstliche Fixture nicht weiterverwenden; für die spätere Abnahme die korrigierte Datei im leeren isolierten Testschema anwenden. Noch kein SQL-/PostgREST-Lauf durchgeführt.

## Was ohne Verbindung geprüft werden kann

1. Im Projektordner `python -B tests/sql/pruefe.py` ausführen (unter Windows gegebenenfalls den vorhandenen Interpreter direkt).
2. Ergebnis lesen: Exit 2 benennt fehlende Werkzeuge, Exit 0 bedeutet ausschließlich „Werkzeuge gefunden“.

Warum: Der Standardweg prüft nur, ob `psql` und `postgrest` im Suchpfad liegen. Er öffnet keine Verbindung und startet keinen Prozess/Dienst. Er belegt weder ein eingerichtetes Schema noch Rechte.

## Nach Freigabe einzurichtende Voraussetzungen

1. Ausschließlich lokales, neues Wegwerf-System mit PostgreSQL und PostgREST einrichten. PostgreSQL nur auf `127.0.0.1:5433`, Datenbank `jobradar_ranking_test`. Keine Portweiterleitung zu einem bestehenden Server, keine echte Sicherung. Die Website benutzt weiterhin 3002; 3003 ist nur die Test-API.
2. Supabase-kompatibles Basisschema mit `auth.users`, `auth.uid()`, `storage.buckets`, `storage.objects`, `storage.foldername()` und den Rollen `anon`, `authenticated`, `service_role` bereitstellen. Bestehende Supabase-Standardgrants auf Schema/Tabellen müssen auch im Test gelten. Ein nackter PostgreSQL-Server genügt nicht. Herkunft und Version des Basisschemas protokollieren; Platzhalter für Auth/Storage wären keine vollständige Supabase-Abnahme.
3. Lokale Testrollen: `jobradar_test_admin` als Besitzer/Administrator, `jobradar_test_http` als Login ohne Superuser/Bypass-RLS, Mitglied von `anon` und `authenticated` ausschließlich zum `SET ROLE`. HTTP-Login erhält keine eigenen Datenrechte. Nur für diese Wegwerf-Instanz lokale kennwortfreie Anmeldung der zwei Testrollen zulassen; keine globale Authentifizierungsregel ändern.
4. Nutzer/Operator wendet Migrationen 001–010 in Reihenfolge auf dieses leere Testschema an. Codex führt keine Migration aus. Schema enthält keine Firmen, Stellen, Ranglisten oder Nutzerdaten. Persistente Kennung mit `ALTER DATABASE jobradar_ranking_test SET jobradar.testdatenbank = 'nur-kuenstliche-daten';` setzen, anschließend neue Verbindung öffnen. SQL-Sitzungskennung `jobradar.offline_test=rankings` kommt zusätzlich vom Prüfeinstieg.

Warum: Originalmigrationen benötigen Auth-/Storage-Bestandteile und Rollen. Der feste lokale Endpunkt allein beweist keine Trennung; Datenbankname, persistente Kennung und leere Tabellen bilden zusätzliche Startprüfungen. Erfolg: Basisschema/Migrationen bestätigt, keine realen Daten, beide Ports gehören dem ausdrücklich eingerichteten Testsystem.

## Reihenfolge der tatsächlichen Abnahme nach gesonderter Freigabe

1. `python -B tests/sql/pruefe.py --sql`: prüft zuerst Kennung/leeres Schema/generierte Spalte, dann `rankings.sql` und `groesse.sql`. Beide legen ausschließlich künstliche Daten in Transaktionen an und rollen sie vollständig zurück. `psql -X -w` lädt keine Startdatei und fragt kein Passwort ab; geerbte PG-Einstellungen werden verworfen, Passwort-/Servicedateien auf das Nullgerät gelegt. Der Einstieg führt keine Migration und keine beliebig wählbare SQL-Datei aus.
2. Nach grüner SQL-Probe wendet der Operator `tests/sql/http_daten.sql` mit derselben festen Testverbindung und Sitzungskennung an. Diese Fixture **committet absichtlich** 1005 künstliche Firmen/Stellen und zwei Listen; HTTP-Verbindungen könnten zurückgerollte Daten nicht sehen. Bei vorhandenen Daten bricht sie ab. Keine Lösch-/Überschreibautomatik. Ab diesem Schritt ist `--sql` gesperrt, bis der Operator wieder ein neues leeres Testschema bereitgestellt hat.
3. PostgREST mit `tests/sql/postgrest.conf` ausschließlich in bereinigter Prozessumgebung starten: keine geerbten `PGRST_*`/`PG*`-Werte, keine Passwort-/Servicedateien, kein Proxy. `db-config=false` verhindert abweichende Datenbankkonfiguration. Testrollen und feste DB-Verbindung wie oben. Enthaltene JWT-Signatur ist absichtlich öffentlich und nur für diese lokale künstliche Umgebung; kein echter Schlüssel/Testkonto nötig.
4. `python -B tests/sql/pruefe.py --http`: ruft zuerst ausschließlich `/rpc/offline_testkennung` auf. Bei falscher/fehlender Kennung keine weiteren Abfragen. Danach Gast-/Schreibschutz, Katalogzahlen, 1005 Treffer ohne 1000-Kappung, alle 50er-Seiten, globale Größenfolge als Gast/angemeldet, UND-Filter und globale Rangfolge. Weiterleitungen und Systemproxies sind ausgeschaltet. Ein unerwartet erfolgreicher Schreibversuch wird als Fehler erkannt; betroffen wäre ausschließlich die künstliche Fixture.
5. Exit-Codes, Versionen und Code-Commit in `docs/STATUS.md`/Agentenprotokoll festhalten. Testdienst anschließend durch seinen Betreiber beenden. Keine Testfunktion/Fixture in produktive Migrationen übernehmen.

Warum: SQL prüft die ursprünglichen Rollen-/Ausgabewechselregeln, HTTP zusätzlich deren tatsächliche Verarbeitung durch PostgREST. Erfolg ist ausschließlich ein echter grüner Lauf beider Stufen; grüne Offline-Schutztests ersetzen ihn nicht. Produktives Hochladen des Größen-Codes erst nach dieser Abnahme und Migration 010 (Spalte groesse_rang) in der späteren Zielumgebung.

Offizielle Grundlagen, am 2026-11-16 gelesen: [PostgREST-Konfiguration](https://docs.postgrest.org/en/stable/references/configuration.html), [psql-Optionen](https://www.postgresql.org/docs/current/app-psql.html), [libpq-Umgebung](https://www.postgresql.org/docs/16/libpq-envars.html). Die Testdateien sind daraus abgeleitet; konkrete Zielversion und Kompatibilität bleiben bis zur Ausführung offen.

- `diagnose_anbieter.sql`: nach 035 und 040; 040 zweimal anwenden, neue Codes, Suchmetadaten und unveränderte anon/authenticated-Sperre prüfen (nur künstlicher lokaler Cluster).

# Migration 053 – „nein“ löschen und kurzer Schlüssel für verworfene Seiten (21.12.2026): lokal ausgeführt

`tests/sql/nein_loeschen.sql` (Kennung `nein_loeschen`) ist eine Daten-Migration: der Altbestand `('F','x/2')` in `verworfene_stellen` steht ohne `begin`/`rollback` vor der Zeile `-- @nach-migration` und wird vor 053 fest eingespielt; danach läuft 053 zweimal (Lauf 1: 1 Zeile, Lauf 2: 0 Zeilen), dann der Prüfteil (`begin; … rollback;`). Geprüft: `abdruck('beispiel/123') = 1621676215457214811`, `abdruck('stelle-ä-ß/9') = 100996587435297642`, `abdruck('x/2') = -8143269266934118851` (gleiche Werte in `tests/test_db.py::test_abdruck_wie_sql`); Altbestand steht als `('F', -8143269266934118851)` mit altem Datum; `nein_loeschen()`: „nein“ ohne Bewerbung weg und mit `abdruck(ext_id)` in `verworfene_seiten`, `cv_ergebnisse` weg, Dublette hat `dublette_von = null`; mit Bewerbung, fremdes ID-Präfix: bleibt, `sichtbar = false`; Whitelist-Firma bleibt sichtbar; „ja“ und geschlossene bleiben; zweiter Aufruf löscht 0; `whitelist_setzen(…, true)` löscht nur die Einträge der Firma, `false` lässt sie stehen; anon/authenticated bekommen 42501 auf `nein_loeschen()` und `verworfene_seiten`.

Rot/Grün: ohne 053 rot (`function public.abdruck(unknown) does not exist`); Gegenproben (je eine Zeile aus 053 entfernt, danach zurückgesetzt) wurden rot: Bewerbungsschutz, Whitelist-Schutz in `nein_loeschen`, Löschen in `whitelist_setzen`, Ausblenden der übrigen „nein“, Recht für anon. Die alte Tabelle `verworfene_stellen` bleibt bis Migration 054 (Task 11).

Nicht geprüft: echtes Supabase (Laufzeit des Löschens der 3.559 Bestands-Stellen, Rechte der Supabase-Rolle `service_role` auf `verworfene_seiten`); lokal PostgreSQL 16.2 mit wenigen Probezeilen.

# Migrationen 054/055 – alte Verwerfen-Tabelle weg, Text nur einmal (22.12.2026): lokal ausgeführt

`tests/sql/text_einmal.sql` (Kennung `text_einmal`) ist eine Daten-Migration: fünf Probestellen (`Offline-T-A:…`) stehen ohne `begin`/`rollback` vor der Zeile `-- @nach-migration` und werden vor 054/055 fest eingespielt; danach laufen 054 und 055 je zweimal (055: Lauf 1 = 3 Zeilen, Lauf 2 = 0 Zeilen, Statuszeile 0), dann der Prüfteil. Geprüft: mit Abschnitten → `text` null, Abschnitte unverändert; Abschnitte `[]` oder null → `text` bleibt; `''` → null (auch mit Abschnitten).

Rot/Grün: ohne 055 rot (`mit Abschnitten: text müsste null sein, ist doppelt`), mit 055 grün.

Einspielen 055: erst nach Merge und Deploy von Web und Python, vorher Sicherung und Platte prüfen; Portionen zu je 5.000 Zeilen (Final-Review I2): so oft ausführen, bis die Statuszeile `text_doppelt` 0 zeigt, ≥ 10 Min Pause dazwischen. 054 löscht `verworfene_stellen`; der Test dieser Tabelle (`verworfene_stellen.sql`, 034) entfiel, die Übernahme in `verworfene_seiten` prüft `nein_loeschen.sql`.

Nicht geprüft: echtes Supabase (Laufzeit und Sperren beim Leeren von `jobs.text`, Platzgewinn erst nach `vacuum full`); lokal PostgreSQL 16.2 mit wenigen Probezeilen.

# Migration 056 Teil A und B – Entfernung je Stelle, Ortsverzeichnis und Platzwart (22.12.2026): lokal ausgeführt

`tests/sql/rollieren.sql` (Kennung `rollieren`) ist keine Daten-Migration (normales Muster `begin; … rollback;`). Geprüft (Teil A, Task 12): `jobs.entfernung_km` (smallint) und `jobs.gekuerzt_am` sind da; „Neustadt“ mit Haltestellen bei 50,0/8,0 und 48,0/12,0 fehlt in `ortsverzeichnis`; „garching“/„GARCHING“ mit zwei nahen Haltestellen erscheint genau einmal in Kleinschreibung mit dem Mittelwert 48,22 / 11,62; Haltestellen ohne oder mit leerem Ort fehlen; anon und authenticated bekommen 42501 beim Lesen der Ansicht, service_role liest sie. Teil B (Task 13, `platzwart`): mit Schwellen relativ zur gemessenen Größe (Auslöser = belegt − 1, Ziel = belegt − Größe der 300-km-Stelle − 1) werden genau die Stellen 300 km und 50 km gekürzt (`gekuerzt_am` heute, Text/Abschnitte NULL; Titel, Steckbrief, Anforderungsliste, KI, `text_hash` unverändert), 600 km mit Bewerbung, remote (700 km) und unbekannt bleiben; `grenze_km` = 50, `weiter` = false; belegt ≤ Auslöser ohne `p_weiter` kürzt nichts; `p_weiter` mit `p_max_zeilen = 1` kürzt genau eine Zeile (remote vor unbekannt); anon und authenticated bekommen 42501, service_role darf aufrufen. Inhaltsprüfung ohne Entpacken (Final-Review I3, `text <> '' or pg_column_size(abschnitte) > 16`; lokal gemessen `[]` 5 Byte, `'null'` 9 Byte, ein Abschnitt mit Titel und Punkt 50 Byte): Stellen mit `abschnitte` `[]` bzw. `'null'` und `text = ''` werden nie Kandidat und zählen nicht als Rest (`nichts_mehr` = true), eine Stelle mit einem Abschnitt und `text` null wird gekürzt.

Rot/Grün: ohne 056 rot (`Spalten entfernung_km/gekuerzt_am: 0 von 2 da`). Gegenproben (je eine Zeile aus 056 geändert, danach zurückgesetzt): Teil A ohne `revoke` bzw. ohne `having` rot (siehe Bericht); Teil B ohne Bewerbungs-Filter bzw. mit umgedrehter Sortierung rot mit „grenze_km statt 50“; alte Inhaltsprüfung `abschnitte <> '[]'` und Schwelle 0 rot mit „leere Abschnitte ([] bzw. null) mit text '' wurden als Inhalt gekürzt“, Schwelle 0 nur in der Rest-Prüfung rot mit „nichts_mehr statt true“.

Nicht geprüft: echtes Supabase (Standardrechte auf neue Ansichten und PostgREST-Zugriff mit `service_role` auf die echten ~284.000 Haltestellen, Laufzeit der Ansicht; dort misst `pgstattuple` echt, lokal ist es eine Attrappe; Kürzen großer Mengen); lokal PostgreSQL 16.2 mit wenigen Probezeilen.
