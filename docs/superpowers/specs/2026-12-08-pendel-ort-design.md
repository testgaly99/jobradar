# Pendel-Auswahl: Gemeinde und Landkreis je Haltestelle (Q714) – Kurzentwurf

Stand 08.12.2026 ~20:45 Europe/Berlin · Claude · **Freigabe Nutzer 08.12. ~20:50 (Q716): „Ja, freigeben (Empf.)“**

## Warum

Nutzer, Wortlaut: „Das Problem beim Pendeln ist noch nicht behoben“ (Screenshot: 6× „Buchenau“ ohne Ort, Bahnsteige doppelt).
Der bundesweite GTFS-Fahrplan liefert keinen Ort; `ort` wird heute nur aus einem Komma im Namen gesetzt
(`scraper/pendeln.py:54`). Gleichnamige Haltestellen verschiedener Orte sind deshalb nicht unterscheidbar.

## Ziele / Nicht-Ziele / Anti-Ziele

- **Ziel:** Jede Haltestelle ohne Ort bekommt „Gemeinde, Lkr. Landkreis“ (kreisfreie Stadt: nur der Stadtname). Die Auswahl zeigt das über
  die vorhandene Anzeige `Name · Ort` (`web/app/konto/pendeln.tsx:44`). Bahnsteige derselben Haltestelle erhalten denselben Ort und werden
  durch die Codex-Bündelung ec17b63 (gleicher Name + Ort, ≤ 400 m) zusammengefasst.
- **Nicht-Ziel:** Ortsteile, Umbenennen von Haltestellen, Änderung am Routing, neue Suche nach Landkreis.
- **Anti-Ziel (Nutzer Q714, Wortlaut):** „Exakt solange nicht jeder Nutzer dafür etwas runterladen muss“ → Grenzdaten nur auf GitHub Actions beim
  Import; Browser und Website laden nichts Zusätzliches. Kein Live-Abruf vom Nutzer-PC.

## Wege (Q714 entschieden: A)

- **A – exakt (gewählt):** Punkt-in-Fläche gegen die Gemeindegrenzen VG250 (BKG) beim Haltestellen-Import. Immer richtig, mehr Code.
- **B – nächster Gemeindemittelpunkt:** weniger Code, an Grenzen Nachbargemeinde; Mittelpunkte müssten trotzdem aus VG250 berechnet werden.
- Verworfen: Nominatim/OSM-Rückabfrage (Massenabfragen laut Nutzungsregeln unzulässig), Destatis GV-ISys (laut Suche ohne Koordinaten).

## Entschieden / Festlegungen

- **Quelle:** BKG „Verwaltungsgebiete 1:250 000“ (VG250), Lizenz dl-de/by-2-0, Quellenvermerk „© BKG (Jahr) dl-de/by-2-0“ (Metadaten).
  **Vor dem Bau:** Nutzungsbedingungen im Originalwortlaut lesen und Download-Adresse festhalten (Memory „rechtliches-vorrang“).
- **Ort der Berechnung:** `scraper/pendeln.py` beim Haltestellen-Import (`_stopps`/`aktualisiere_haltestellen`), nur auf GitHub Actions; Download
  zwischengespeichert wie der GTFS-Download (`gtfs_region`). Kein neues Paket: GeoPackage = SQLite (`sqlite3`), Geometrie per `struct` lesen,
  Punkt-in-Polygon mit Löchern/Multipolygon selbst, Vorfilter über Begrenzungsrechtecke.
- **Keine Migration:** Spalte `pendel_haltestellen.ort` existiert. Vorhandene Komma-Orte bleiben. Punkte außerhalb Deutschlands: `ort` leer.
- **Neuimport erzwingen:** Der Import läuft heute nur bei neuem Feed (`pendeln.py:258`, Merker) → Merker um eine Versionskennung ergänzen.
- **Quellenvermerk sichtbar:** eine Textzeile unter der Haltestellenauswahl („Gemeindegrenzen: © BKG (Jahr) dl-de/by-2-0“).
- **Veröffentlichung:** zusammen mit ec17b63 in einem PR auf frischem main-Zweig; danach Haltestellen-Handlauf (Klick-OK).

## Dem Bauenden überlassen (Claude-Calls, bitte beim Lesen prüfen)

- Download-Variante mit geografischen Koordinaten wählen (spart Umrechnung); sonst UTM32 → WGS84 selbst umrechnen.
- Bezeichnung Kreis: VG250-Feld für Kreisart nutzen („Lkr.“ bzw. „Kreis“ in NRW/SH, kreisfreie Stadt ohne Zusatz).
- Tests nur mit künstlichem Mini-GeoPackage (ohne Netz): Fläche mit Loch, Multipolygon, Punkt auf Grenze, Punkt außerhalb, Komma-Ort bleibt.

## Nicht geprüft

Laufzeit für ~500.000 Haltepunkte auf Actions; Wortlaut der Nutzungsbedingungen.

## Rechtsprüfung VG250 (08.12. ~20:55, Helfer haiku, BKG-Produktseite + govdata.de; PDF-Text nicht lesbar)

- BKG-Produktseite „Verwaltungsgebiete 1:250 000 (Ebenen), Stand 01.01.“: „Die Daten werden geldleistungsfrei gemäß der Datenlizenz Deutschland Namensnennung 2.0 zur Verfügung gestellt.“ Nutzungsberechtigte „Jedermann“, „kostenfrei“. → **erlaubt.**
- Pflicht: Quellenvermerk „© BKG (Jahr des letzten Datenbezugs) dl-de/by-2-0, Datenquellen: …“, auf Webseiten „BKG“ → https://www.bkg.bund.de und „dl-de/by-2-0“ → https://www.govdata.de/dl-de/by-2-0 verlinkt, „deutlich sichtbar“, dazu Veränderungshinweis (dl-de/by-2-0: „…mit dem Hinweis zu versehen, dass die Daten geändert wurden“).
- Download (Aktualität 01.01.2026): `https://daten.gdz.bkg.bund.de/produkte/vg/vg250_ebenen_0101/aktuell/vg250_01-01.utm32s.gpkg.ebenen.zip` (69 MB). **Nur UTM32s** im Direktdownload → Haltestellen-Koordinaten (WGS84) nach UTM32 umrechnen (Transverse Mercator, Zone 32, ETRS89 ≈ WGS84), kein neues Paket.
