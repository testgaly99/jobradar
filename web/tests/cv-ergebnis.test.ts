import { test } from "node:test";
import assert from "node:assert/strict";
import { abgleich, cvTextBereinigen, gueltig, hatAbgleich, istGeschaetzt, markierung, LABEL, type Ergebnis } from "../lib/cv-ergebnis.ts";

const liste = [{ id: "a1", text: "Erfahrung mit SQL", muss: true }, { id: "a2", text: "Englisch C1", muss: true },
  { id: "a3", text: "Power BI", muss: false }, { id: "a4", text: "Führerschein", muss: true }, { id: "a5", text: "Ungeprüft", muss: true }];
const ergebnis: Ergebnis = {
  empfohlen: ["cv1"], anforderungs_hash: "h1", cv_hashes: { cv1: "c1" },
  anforderungen: [
    { id: "a1", je_cv: { cv1: { farbe: "gruen", grund: "belegt", beleg: "SQL-Abfragen", begruendung: "" } } },
    { id: "a2", je_cv: { cv1: { farbe: "gelb", grund: "teilweise", beleg: "Englisch B2", begruendung: "B2 statt C1" } } },
    { id: "a3", je_cv: { cv1: { farbe: "gelb", grund: "nicht_belegt", beleg: null, begruendung: "noch nicht belegt" } } },
    { id: "a4", je_cv: { cv1: { farbe: "rot", grund: "nicht_erfuellt", beleg: "Führerschein nicht vorhanden", begruendung: "verneint" } } },
    { id: "a5", je_cv: { cv1: { farbe: "gelb", grund: "nicht_pruefbar", beleg: null, begruendung: "konnte nicht geprüft werden" } } },
  ],
};

test("gueltig nur bei gleichen Prüfsummen", () => {
  assert.equal(gueltig(ergebnis, "h1", { cv1: "c1" }), true);
  assert.equal(gueltig(ergebnis, "h2", { cv1: "c1" }), false);
  assert.equal(gueltig(ergebnis, "h1", { cv1: "neu" }), false);
  assert.equal(gueltig(ergebnis, "h1", { cv1: "c1", cv2: "c2" }), false);
  assert.equal(gueltig(null, "h1", { cv1: "c1" }), false);
});

test("Nachtergebnisse brauchen die aktuelle Profilfassung und unveränderte CV-Hashes", () => {
  for (const weg of ["claude", "schaetzung"]) {
    const alt = { ...ergebnis, weg };
    assert.equal(gueltig(alt, "h1", { cv1: "c1" }), false);
    assert.equal(gueltig({ ...alt, cv_hashes: { cv1: "c1", __profil_fassung: "2" } }, "h1", { cv1: "c1" }), false);
    const aktuell = { ...alt, cv_hashes: { cv1: "c1", __profil_fassung: "3" } };
    assert.equal(gueltig(aktuell, "h1", { cv1: "c1" }), true);
    assert.equal(gueltig(aktuell, "h1", { cv1: "neu" }), false);
    assert.equal(gueltig(aktuell, "h1", { cv1: "c1", cv2: "c2" }), false);
    assert.equal(gueltig({ ...aktuell, cv_hashes: { ...aktuell.cv_hashes, cv2: "c2" } }, "h1", { cv1: "c1" }), false);
  }
});

test("Browserergebnisse bleiben ohne Profilfassung gültig und erlauben keine zusätzlichen Hash-Schlüssel", () => {
  for (const weg of ["browser", "browser-vorlaeufig"]) {
    assert.equal(gueltig({ ...ergebnis, weg }, "h1", { cv1: "c1" }), true);
    assert.equal(gueltig({ ...ergebnis, weg, cv_hashes: { cv1: "c1", __profil_fassung: "2" } }, "h1", { cv1: "c1" }), false);
  }
});

test("markierung liefert für jede Farbe und jeden Grund das Label", () => {
  const erwartet: Record<string, [string, string]> = {
    "Erfahrung mit SQL": ["gruen", LABEL.gruen], "Englisch C1": ["gelb", LABEL.teilweise], "Power BI": ["gelb", LABEL.nicht_belegt],
    "Führerschein": ["rot", LABEL.rot], "Ungeprüft": ["gelb", LABEL.nicht_pruefbar],
  };
  for (const [punkt, [farbe, label]] of Object.entries(erwartet)) {
    const m = markierung(punkt, liste, ergebnis, "cv1", "CV Daten");
    assert.ok(m, punkt);
    assert.equal(m.farbe, farbe); assert.equal(m.label, label); assert.equal(m.cvName, "CV Daten");
  }
  assert.equal(markierung("Führerschein", liste, ergebnis, "cv1", "x")?.beleg, "Führerschein nicht vorhanden");
});

test("Punkt ohne passende Anforderung oder fremde CV-Version ergibt null", () => {
  assert.equal(markierung("Teamfähigkeit", liste, ergebnis, "cv1", "x"), null);
  assert.equal(markierung("Erfahrung mit SQL", liste, ergebnis, "cv2", "x"), null);
  assert.equal(markierung("Erfahrung mit SQL", liste, null, "cv1", "x"), null);
});

test("Label-Texte wie im Plan", () => {
  assert.deepEqual(LABEL, { gruen: "belegt", teilweise: "teilweise", nicht_belegt: "noch nicht belegt",
    nicht_pruefbar: "konnte nicht geprüft werden", nicht_automatisch: "nicht automatisch prüfbar", rot: "nicht erfüllt",
    uebertragbar: "übertragbar", zusagbar: "kannst du zusagen", wird_geprueft: "wird noch geprüft" });
});

const cvs = [{ id: "cv2", name: "CV B", standard: true, hash: "c2" }, { id: "cv1", name: "CV A", standard: false, hash: "c1" }];
const zwei: Ergebnis = { ...ergebnis, empfohlen: ["cv1", "cv2"], cv_hashes: { cv1: "c1", cv2: "c2" },
  anforderungen: [{ id: "a1", je_cv: { cv1: ergebnis.anforderungen[0].je_cv.cv1, cv2: ergebnis.anforderungen[1].je_cv.cv1 } }] };

test("abgleich: Zustände ohne CV, ohne Abschnitt, ohne gültiges Ergebnis", () => {
  assert.equal(abgleich(liste, "h1", ergebnis, []), null);
  assert.deepEqual(abgleich([], "h1", ergebnis, cvs), { zustand: "kein_abschnitt" });
  assert.deepEqual(abgleich(liste, "h1", null, cvs), { zustand: "offen" });
  assert.deepEqual(abgleich(null, null, null, cvs), { zustand: "offen" });
  assert.deepEqual(abgleich(liste, "h1", zwei, [{ ...cvs[0], hash: null }, cvs[1]]), { zustand: "offen" });
});

test("abgleich: Standard-CV zuerst, je empfohlener CV eine Spalte mit Markierungen", () => {
  const a = abgleich(liste, "h1", zwei, cvs);
  assert.ok(a && a.zustand === "fertig");
  assert.deepEqual(a.spalten.map((s) => s.cv.name), ["CV B", "CV A"]);
  assert.equal(a.spalten[0].markierungen["Erfahrung mit SQL"].label, LABEL.teilweise);
  assert.equal(a.spalten[1].markierungen["Erfahrung mit SQL"].label, LABEL.gruen);
  assert.equal(a.spalten[1].markierungen["Englisch C1"], undefined);
});

test("cvTextBereinigen vereinheitlicht Zeilenenden und Ränder", () => {
  assert.equal(cvTextBereinigen("  SQL\r\nPython \r\n"), "SQL\nPython");
});

test("geschätzt gilt für Nachtschätzung und vorläufiges Admin-Ergebnis, nicht für Browser/Claude", () => {
  assert.equal(istGeschaetzt("schaetzung"), true);
  assert.equal(istGeschaetzt("browser-vorlaeufig"), true);
  assert.equal(istGeschaetzt("browser"), false);
  assert.equal(istGeschaetzt("claude"), false);
  assert.equal(istGeschaetzt(undefined), false);
});

test("hatAbgleich: Chrome-Angebot und Nachprüfung auch bei fertigem Ergebnis (zweiter Besuch), nur nicht ohne CV oder Abschnitt", () => {
  assert.equal(hatAbgleich({ zustand: "offen" }), true);
  assert.equal(hatAbgleich({ zustand: "fertig", spalten: [] }), true);
  assert.equal(hatAbgleich({ zustand: "kein_abschnitt" }), false);
  assert.equal(hatAbgleich(null), false);
});

test("übertragbar und zusagbar sind grün mit eigenem Label (Q463/Q464)", () => {
  const e: Ergebnis = { ...ergebnis, anforderungen: [
    { id: "a1", je_cv: { cv1: { farbe: "gruen", grund: "uebertragbar", beleg: "SQL-Abfragen", begruendung: "übertragbar: Abfragen" } } },
    { id: "a2", je_cv: { cv1: { farbe: "gruen", grund: "zusagbar", beleg: null, begruendung: "kannst du zusagen" } } }] };
  const m = markierung("Erfahrung mit SQL", liste, e, "cv1", "x")!;
  assert.deepEqual([m.farbe, m.label, m.begruendung], ["gruen", LABEL.uebertragbar, "übertragbar: Abfragen"]);
  assert.deepEqual([markierung("Englisch C1", liste, e, "cv1", "x")?.farbe, markierung("Englisch C1", liste, e, "cv1", "x")?.label], ["gruen", LABEL.zusagbar]);
});

test("Schätzung: Gelb erscheint grau „wird noch geprüft“, Grün und Claude-Gelb bleiben (Q465)", () => {
  for (const weg of ["schaetzung", "browser-vorlaeufig"]) {
    const m = markierung("Power BI", liste, { ...ergebnis, weg }, "cv1", "x")!;
    assert.deepEqual([m.farbe, m.label, m.beleg], ["grau", LABEL.wird_geprueft, null]);
    assert.equal(markierung("Erfahrung mit SQL", liste, { ...ergebnis, weg }, "cv1", "x")?.farbe, "gruen");
  }
  assert.equal(markierung("Power BI", liste, { ...ergebnis, weg: "claude" }, "cv1", "x")?.farbe, "gelb");
  assert.equal(markierung("Power BI", liste, { ...ergebnis, weg: "browser" }, "cv1", "x")?.farbe, "gelb");
});
