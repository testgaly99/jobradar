import { test } from "node:test";
import assert from "node:assert/strict";
import { abgleichen, imWorkerAbgleichen, wichtigNachBedeutung, workerVergessen } from "../lib/cv-worker-start.ts";

const anfrage = { art: "abgleich" as const, anforderungen: [{ id: "a1", text: "SQL", muss: true }], cvs: [{ id: "cv1", text: "SQL täglich eingesetzt.", hash: "c1", standard: true }] };

// Attrappe eines Workers: antwortet je nach Modus oder meldet einen Absturz.
function attrappe(modus: "antwort" | "absturz" | "still") {
  const hoerer: Record<string, ((e: unknown) => void)[]> = { message: [], error: [] };
  const w = {
    beendet: false,
    addEventListener: (t: string, f: (e: unknown) => void) => hoerer[t].push(f),
    removeEventListener: (t: string, f: (e: unknown) => void) => { hoerer[t] = hoerer[t].filter((g) => g !== f); },
    terminate() { this.beendet = true; },
    postMessage(m: { anfrageId: number }) {
      queueMicrotask(() => {
        if (modus === "antwort") hoerer.message.forEach((f) => f({ data: { art: "fertig", bewertungen: {}, empfohlen: ["cv1"], anfrageId: m.anfrageId } }));
        if (modus === "absturz") hoerer.error.forEach((f) => f({}));
        if (modus === "still") hoerer.message.forEach((f) => f({ data: { art: "start", anfrageId: m.anfrageId } })); // beginnt, antwortet nie
      });
    },
  };
  return w;
}

test("Worker-Start: Absturz und Zeitlimit ergeben fehler und verwerfen den Worker; Antwort kommt durch", async () => {
  const kaputt = attrappe("absturz");
  assert.equal((await imWorkerAbgleichen(anfrage, 1000, () => kaputt as never)).art, "fehler");
  assert.equal(kaputt.beendet, true);
  const still = attrappe("still");
  assert.equal((await imWorkerAbgleichen(anfrage, 5, () => still as never)).art, "fehler");
  assert.equal(still.beendet, true);
  assert.equal((await imWorkerAbgleichen(anfrage, 5, () => { throw new Error("kein Worker"); })).art, "fehler");
  const ok = attrappe("antwort");
  assert.equal((await imWorkerAbgleichen(anfrage, 1000, () => ok as never)).art, "fertig");
  assert.equal(ok.beendet, false); // gesunder Worker bleibt für die nächste Stelle
});

const bereit = { art: "bereit" as const, weg: "browser" as const, anforderungen: anfrage.anforderungen, anforderungsHash: "h1", cvs: anfrage.cvs };

test("abgleichen: ohne Einwilligung, CV oder Anmeldung startet kein Worker und nichts wird gespeichert", async () => {
  for (const v of [{ art: "nichts" as const }, { art: "text_fehlt" as const, name: "CV Vertrieb" }]) {
    let gerechnet = 0, gespeichert = 0;
    const r = await abgleichen({ job_id: "x:1" }, { vorbereiten: async () => v, rechnen: async () => { gerechnet++; return { art: "fehler", grund: "" }; },
      speichern: async () => { gespeichert++; return { art: "gespeichert" }; } });
    assert.deepEqual(r, v);
    assert.equal(gerechnet + gespeichert, 0);
  }
});

test("abgleichen: Worker-Fehler ergibt „fehler“ (Anzeige „Abgleich nicht möglich“), nichts wird gespeichert", async () => {
  let gespeichert = 0, begonnen = 0;
  const r = await abgleichen({ job_id: "x:1" }, { vorbereiten: async () => bereit, beginnt: () => begonnen++,
    rechnen: async () => ({ art: "fehler", grund: "Abgleich nicht möglich." }), speichern: async () => { gespeichert++; return { art: "gespeichert" }; } });
  assert.deepEqual(r, { art: "fehler" });
  assert.equal(gespeichert, 0); assert.equal(begonnen, 1);
  // Auch eine abgebrochene Serveranfrage bleibt ein ruhiger Fehler statt einer Ausnahme.
  assert.deepEqual(await abgleichen({ job_id: "x:1" }, { vorbereiten: async () => { throw new Error("offline"); }, speichern: async () => ({ art: "gespeichert" }) }), { art: "fehler" });
});

test("abgleichen: Ergebnis aus Stufe 1 geht an den Server; Admin speichert browser-vorlaeufig", async () => {
  const gesendet: { weg: string; empfohlen: string[] }[] = [];
  const rechnen = async () => ({ art: "fertig" as const, empfohlen: ["cv1"],
    bewertungen: { cv1: [{ id: "a1", stufe: "sicher" as const, beleg: "SQL täglich eingesetzt.", wert: 0.9 }] } });
  const speichern = async (_z: unknown, d: { weg: string; empfohlen: string[] }) => { gesendet.push(d); return { art: "gespeichert" }; };
  assert.deepEqual(await abgleichen({ job_id: "x:1" }, { vorbereiten: async () => bereit, rechnen, speichern }), { art: "fertig" });
  assert.deepEqual(await abgleichen({ application_id: "b" }, { vorbereiten: async () => ({ ...bereit, weg: "browser-vorlaeufig" as const }), rechnen, speichern }), { art: "fertig" });
  assert.deepEqual(gesendet.map((d) => [d.weg, d.empfohlen]), [["browser", ["cv1"]], ["browser-vorlaeufig", ["cv1"]]]);
  // Server lehnt ab: wie ein Fehler anzeigen.
  assert.deepEqual(await abgleichen({ job_id: "x:1" }, { vorbereiten: async () => bereit, rechnen, speichern: async () => ({ art: "fehler" }) }), { art: "fehler" });
});

test("Wichtige Punkte nach Bedeutung: leere Liste ohne Nachricht, Fehler still leer, je Anzeige einmal gerechnet", async () => {
  let aufrufe = 0;
  const treffer = [{ punkt: "Projekte leiten", begriff: "Projektleitung" }];
  const gut = async () => { aufrufe++; return { art: "wichtig-fertig" as const, treffer }; };
  assert.deepEqual(await wichtigNachBedeutung([], ["x"], gut), []);
  assert.deepEqual(await wichtigNachBedeutung(["a"], [], gut), []);
  assert.equal(aufrufe, 0);
  assert.deepEqual(await wichtigNachBedeutung(["Projektleitung"], ["Projekte leiten"], gut), treffer);
  assert.deepEqual(await wichtigNachBedeutung(["Projektleitung"], ["Projekte leiten"], gut), treffer);
  assert.equal(aufrufe, 1);
  assert.deepEqual(await wichtigNachBedeutung(["b"], ["y"], async () => ({ art: "fehler" as const, grund: "x" })), []);
  assert.deepEqual(await wichtigNachBedeutung(["c"], ["z"], async () => { throw new Error("x"); }), []);
});

// Steuerbarer Worker: antwortet erst auf Aufruf, damit Warteschlange und Zeitlimits geprüft werden können.
function handWorker() {
  const hoerer: ((e: unknown) => void)[] = [];
  const w = {
    beendet: false, gesendet: [] as { art: string; anfrageId: number }[],
    addEventListener: (t: string, f: (e: unknown) => void) => { if (t === "message") hoerer.push(f); },
    removeEventListener: (t: string, f: (e: unknown) => void) => { const i = hoerer.indexOf(f); if (t === "message" && i >= 0) hoerer.splice(i, 1); },
    terminate() { this.beendet = true; },
    postMessage(m: { art: string; anfrageId: number }) { this.gesendet.push(m); },
    sende(data: unknown) { [...hoerer].forEach((f) => f({ data })); },
  };
  return w;
}
const warte = (ms: number) => new Promise((r) => setTimeout(r, ms));
const wichtigAnfrage = { art: "wichtig" as const, begriffe: ["a"], punkte: ["b"] };

test("Zeitlimit: Wartezeit in der Warteschlange zählt nicht; Wichtig-Anfrage beendet den Worker nie, solange sie nur wartet", async () => {
  workerVergessen();
  const w = handWorker();
  const abgleich = imWorkerAbgleichen(anfrage, 300, () => w as never);
  const wichtig = imWorkerAbgleichen(wichtigAnfrage, 300, () => w as never);
  const [a, b] = w.gesendet.map((m) => m.anfrageId);
  await warte(400); // länger als das Zeitlimit, aber noch kein start: nichts läuft ab
  w.sende({ art: "start", anfrageId: a });
  await warte(10);
  w.sende({ art: "fertig", bewertungen: {}, empfohlen: [], anfrageId: a });
  assert.equal((await abgleich).art, "fertig");
  w.sende({ art: "start", anfrageId: b });
  w.sende({ art: "wichtig-fertig", treffer: [], anfrageId: b });
  assert.equal((await wichtig).art, "wichtig-fertig");
  assert.equal(w.beendet, false);
});

test("Zeitlimit: hängender Abgleich beendet den Worker und erledigt alle wartenden Anfragen sofort", async () => {
  workerVergessen();
  const w = handWorker();
  const abgleich = imWorkerAbgleichen(anfrage, 20, () => w as never);
  const wichtig = imWorkerAbgleichen(wichtigAnfrage, 100_000, () => w as never);
  const zweiter = imWorkerAbgleichen(anfrage, 100_000, () => w as never);
  w.sende({ art: "start", anfrageId: w.gesendet[0].anfrageId });
  const ergebnis = await Promise.all([abgleich, wichtig, zweiter]);
  assert.deepEqual(ergebnis.map((r) => r.art), ["fehler", "fehler", "fehler"]);
  assert.equal(w.beendet, true);
});

test("Gesamtdeckel: Worker ohne start-Meldung ergibt fehler", async () => {
  workerVergessen();
  const w = handWorker();
  assert.equal((await imWorkerAbgleichen(anfrage, 1000, () => w as never, 20)).art, "fehler");
  assert.equal(w.beendet, true);
});

test("Gestartete, hängende Wichtig-Anfrage gibt die Warteschlange frei: wartender Abgleich endet sofort mit fehler", async () => {
  workerVergessen();
  const w = handWorker();
  const wichtig = imWorkerAbgleichen(wichtigAnfrage, 20, () => w as never);
  const abgleich = imWorkerAbgleichen(anfrage, 100_000, () => w as never, 100_000);
  w.sende({ art: "start", anfrageId: w.gesendet[0].anfrageId });
  assert.deepEqual([(await wichtig).art, (await abgleich).art], ["fehler", "fehler"]);
  assert.equal(w.beendet, true);
});
