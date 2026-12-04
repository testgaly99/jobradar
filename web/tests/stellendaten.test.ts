import test from "node:test";
import assert from "node:assert/strict";
import { rueckfall, fehlendeAngaben, ghostText, gehaltSpanneText, neueSpaltenFehlen, weitereOrte, zaehleNeueFilter, schaetzText, leseGehalt, leseSteckbrief } from "../lib/stellendaten.ts";
import { leseFilter } from "../lib/filter.ts";
import { leseSteckbrief as bisherigerImport, kurzzeile, type KurzDaten } from "../lib/steckbrief.ts";

const gehalt = { min: 70000, max: 85000, waehrung: "EUR", zeitraum: "Jahr" };

test("Gehaltsgrenzen, Währung und Zeitraum bleiben unverändert", () => {
  for (const waehrung of ["EUR", "CHF"]) for (const zeitraum of ["Jahr", "Monat", "Stunde"]) {
    const roh = { ...gehalt, min: 25.5, max: 30.75, waehrung, zeitraum };
    assert.deepEqual(leseGehalt(roh), roh);
  }
  assert.deepEqual(leseGehalt({ ...gehalt, max: gehalt.min }), { ...gehalt, max: gehalt.min });
});

test("Unvollständige, ungültige oder nicht unterstützte Gehälter ergeben null", () => {
  for (const roh of [null, [], "70000", {},
    { ...gehalt, min: "70000" }, { ...gehalt, min: 0 }, { ...gehalt, min: -1 },
    { ...gehalt, min: NaN }, { ...gehalt, max: Infinity }, { ...gehalt, max: 60000 },
    { ...gehalt, max: undefined }, { ...gehalt, waehrung: "USD" }, { ...gehalt, zeitraum: "Woche" },
  ]) assert.equal(leseGehalt(roh), null, JSON.stringify(roh));
});

test("Geprüftes Gehalt enthält nur bekannte Felder und teilt kein Objekt mit der Eingabe", () => {
  const roh = { ...gehalt, unbekannt: "nicht übernehmen" };
  const gelesen = leseGehalt(roh)!;
  assert.deepEqual(gelesen, gehalt);
  gelesen.min = 1;
  assert.equal(roh.min, 70000);
});

test("Bekannte Erfahrung einschließlich 0 bleibt von unbekannt unterscheidbar", () => {
  for (const wert of [0, 0.5, 3]) assert.equal(leseSteckbrief({ erfahrung_jahre: wert }).erfahrungJahre, wert);
  for (const wert of [null, undefined, "3", -1, NaN, Infinity, true]) {
    assert.equal(leseSteckbrief({ erfahrung_jahre: wert }).erfahrungJahre, null);
  }
});

test("Ein kaputtes Teilfeld verwirft nicht die übrigen gültigen Daten", () => {
  const s = leseSteckbrief({ erfahrung_jahre: 3, gehalt: { ...gehalt, max: -1 },
    sprachen: [null, 2, { sprache: "Deutsch" }, { sprache: "Deutsch", niveau: "B2" }],
    sicherheitsueberpruefung: true });
  assert.equal(s.erfahrungJahre, 3);
  assert.equal(s.gehalt, null);
  assert.deepEqual(s.sprachen, [{ sprache: "Deutsch", niveau: "B2" }]);
  assert.equal(s.sicherheit, true);
});

test("Leere Rückgaben beeinflussen weder eine andere Stelle noch spätere Rückgaben", () => {
  const a = leseSteckbrief(null), b = leseSteckbrief(null);
  a.erfahrungJahre = 99;
  a.sprachen.push({ sprache: "Nur Test", niveau: "Nur Test" });
  assert.equal(b.erfahrungJahre, null);
  assert.deepEqual(b.sprachen, []);
  assert.deepEqual(leseSteckbrief(null).sprachen, []);
  assert.equal(leseSteckbrief(null).erfahrungJahre, null);
});

test("Auch verschachtelte Felder und wiederholte Lesergebnisse sind unabhängig", () => {
  const roh = { gehalt: { ...gehalt }, sprachen: [{ sprache: "Deutsch", niveau: "B2" }] };
  const a = leseSteckbrief(roh), b = leseSteckbrief(roh);
  a.gehalt!.min = 1;
  a.sprachen[0].niveau = "C2";
  assert.equal(roh.gehalt.min, 70000);
  assert.equal(b.gehalt!.min, 70000);
  assert.equal(roh.sprachen[0].niveau, "B2");
  assert.equal(b.sprachen[0].niveau, "B2");
});

test("Nichtobjekte und Arrays werden wie fehlende Daten behandelt", () => {
  const erwartet = { erfahrungJahre: null, gehalt: null, sprachen: [], sicherheit: false };
  for (const roh of [null, undefined, 1, "x", [], ["x"]]) assert.deepEqual(leseSteckbrief(roh), erwartet);
});

test("Bisherige Importe verwenden denselben Datenleser", () => {
  assert.equal(bisherigerImport, leseSteckbrief);
});

test("Anzeige verwendet explizite 0 statt geschätzter Level-Spanne und doppelt sie nicht", () => {
  const daten: KurzDaten = { groesse: null, level: "Junior", modell: null, vertrag: null, ort: null,
    erstmalsGesehen: null, branchen: [], steckbrief: leseSteckbrief({ erfahrung_jahre: 0 }) };
  assert.deepEqual(kurzzeile(daten, ["level", "erfahrung"]).map(e => e.text), ["Junior (ab 0 Jahren)"]);
  assert.deepEqual(kurzzeile(daten, ["erfahrung"]).map(e => e.text), ["ab 0 Jahren Erfahrung"]);
  assert.deepEqual(kurzzeile({ ...daten, steckbrief: leseSteckbrief(null) }, ["level"]).map(e => e.text), ["Junior (0–2 Jahre)"]);
});

const JETZT = new Date("2026-12-01T12:00:00");

test("Ghost-Text je Grund", () => {
  assert.equal(ghostText("lange_online", "2026-09-18", JETZT), "seit 74 Tagen online");
  assert.equal(ghostText("wieder_neu", "2026-09-18", JETZT), "schon einmal ausgeschrieben, wieder neu");
  assert.equal(ghostText("lange_online", null, JETZT), "lange online");
  assert.equal(ghostText("unbekannt", "2026-09-18", JETZT), null);
});

test("„nicht angegeben“ je Feld, nur bei aktivem Filter und fehlender Angabe", () => {
  const f = leseFilter({ ma_von: "100", eigentuemer: "familie", geschaeft: "beratung", kunde: "Automobil", erf_max: "3", fuehrung: "ohne", vertrieb: "kein",
    abschluss: "2", gehalt_min: "70000", befristet: "nein", urlaub_min: "28", variabel: "1", buero_max: "2", remote_gebiet: "de", workation: "1", ohne_vermittler: "1" });
  const leer = { companies: {} };
  assert.deepEqual(fehlendeAngaben(f, leer), ["Mitarbeitende", "Eigentümer", "Geschäftsmodell", "Kundenbranche", "Erfahrung", "Personalverantwortung", "Vertriebsanteil",
    "Abschluss", "Gehalt", "Befristung", "Urlaubstage", "Variable Vergütung", "Bürotage", "Remote-Gebiet", "Workation", "Vermittler"].map((x) => `${x}: nicht angegeben`));
  // Angaben vorhanden: nichts. Kundenbranche null (z. B. keine Beratung) zählt als fehlend (Q491).
  const voll = { f_kundenbranche: ["Automobil"], f_erfahrung: 2, f_fuehrung: false, f_vertrieb: "kein", f_abschluss: 2, f_gehalt_max: 80000, f_befristet: false, f_urlaubstage: 30,
    f_variabel: true, f_buerotage: 1, f_remote_gebiet: "de", f_workation: true, f_vermittler: false, companies: { mitarbeitende_ca: 500, eigentuemer: ["familie"], geschaeftsmodell: "beratung" } };
  assert.deepEqual(fehlendeAngaben(f, voll), []);
  assert.deepEqual(fehlendeAngaben(leseFilter({}), leer), []);
  // Gespeichertes „Mein Abschluss“ zählt, "alle" nicht; Schätzung füllt die Gehaltslücke nur mit Häkchen
  assert.deepEqual(fehlendeAngaben(leseFilter({}), leer, 2), ["Abschluss: nicht angegeben"]);
  assert.deepEqual(fehlendeAngaben(leseFilter({ abschluss: "alle" }), leer, 2), []);
  const g = { f_schaetz_max: 90000, companies: {} };
  assert.deepEqual(fehlendeAngaben(leseFilter({ gehalt_min: "70000" }), g), ["Gehalt: nicht angegeben"]);
  assert.deepEqual(fehlendeAngaben(leseFilter({ gehalt_min: "70000", schaetzung: "1" }), g), []);
});

test("Zähler aktiver Filter zählt alle neuen Filter mit", () => {
  assert.equal(zaehleNeueFilter(leseFilter({})), 0);
  assert.equal(zaehleNeueFilter(leseFilter({ ma_von: "10", ma_bis: "500", eigentuemer: ["familie", "oeffentlich"], gehalt_min: "60000", variabel: "1", nur_angabe: "1", abschluss: "alle", fuehrung: "mit", ohne_firma: "X" })), 9);
  assert.equal(zaehleNeueFilter(leseFilter({ abschluss: "3" })), 1);
});

test("Gehaltstexte: echte Spanne, Schätzung nach Quelle, weitere Orte", () => {
  assert.equal(gehaltSpanneText(70000, 85000), "70.000–85.000 €");
  assert.equal(schaetzText(65000, 80000, "firma", 4), "≈ 65.000–80.000 € (geschätzt aus 4 Anzeigen derselben Firma)");
  assert.equal(schaetzText(65000, 80000, "aehnlich", 3), "≈ 65.000–80.000 € (geschätzt aus 3 Anzeigen ähnlicher Stellen)");
  assert.equal(schaetzText(65000, 80000, "xyz", 3), null);
  assert.equal(weitereOrte(["München"], ["München", "Köln", "Berlin"]), 2);
  assert.equal(weitereOrte(["München"], null), 0);
});

test("Rückfall ohne Migration 033 bei fehlender Spalte/Funktion/Tabelle", () => {
  for (const c of ["42703", "PGRST204", "PGRST202", "42P01", "PGRST205"]) assert.equal(neueSpaltenFehlen(c), true);
  for (const c of [undefined, null, "PGRST103", "42501"]) assert.equal(neueSpaltenFehlen(c), false);
});

test("Rückfall: nur fehlende 033-Spalten verwerfen die neuen Filter", () => {
  assert.equal(rueckfall({ code: "42703", message: "column jobs.f_abschluss does not exist" }), "neu");
  assert.equal(rueckfall({ code: "PGRST204", message: "Could not find the 'f_vertrieb' column of 'jobs'" }), "neu");
  assert.equal(rueckfall({ code: "PGRST202" }), "neu");
  // Nur Deutsch (Migration 013) fehlt: nur der Deutsch-Filter fällt weg, nicht die neuen Filter
  assert.equal(rueckfall({ code: "42703", message: "column jobs.deutsch_stufe does not exist" }), "deutsch");
  assert.equal(rueckfall({ code: "PGRST204", message: "Could not find the 'deutsch_stufe' column of 'jobs'" }), "deutsch");
  // Echte Fehler (Netz, RLS, Seitenende) und kein Fehler: Filter bleiben
  for (const e of [null, undefined, {}, { code: "42501", message: "permission denied" }, { code: "PGRST103" }, { code: "08006", message: "connection" }]) assert.equal(rueckfall(e), "keiner");
});
