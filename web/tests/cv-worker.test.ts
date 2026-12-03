import assert from "node:assert/strict";
import { test } from "node:test";
import { abgleichImWorker, wichtigImWorker, type AbgleichAnfrage } from "../lib/cv-worker.ts";

const anfrage: AbgleichAnfrage = {
  art: "abgleich",
  anforderungen: [{ id: "a", text: "Erfahrung mit SQL", muss: true }],
  cvs: [
    { id: "abfragen", text: "  \n• Regelmäßig SQL-Abfragen erstellt. Andere Aufgaben geplant!\nKontakt", hash: "hash-a", standard: false },
    { id: "planung", text: "- Aufgaben anderer Teams geplant.", hash: "hash-b", standard: true },
  ],
};

test("Worker vergleicht getrennte CV-Profile mit wörtlichen Belegen", async () => {
  const aufrufe: unknown[] = [];
  const antwort = await abgleichImWorker(anfrage, async (texte, art) => {
    aufrufe.push([art, texte]);
    return texte.map((text) => text.includes("SQL") ? [1, 0] : [0, 1]);
  });
  assert.deepEqual(aufrufe, [
    ["query", ["Erfahrung mit SQL"]],
    ["passage", ["Regelmäßig SQL-Abfragen erstellt.", "Andere Aufgaben geplant!"]],
    ["passage", ["Aufgaben anderer Teams geplant."]],
  ]);
  assert.deepEqual(antwort, {
    art: "fertig",
    bewertungen: {
      abfragen: [{ id: "a", stufe: "sicher", beleg: "Regelmäßig SQL-Abfragen erstellt.", wert: 1 }],
      planung: [{ id: "a", stufe: "nicht_belegt", beleg: null, wert: 0 }],
    },
    empfohlen: ["abfragen", "planung"],
  });
});

test("Fehler beim Modellladen werden ohne interne oder persönliche Daten zurückgegeben", async () => {
  assert.deepEqual(await abgleichImWorker({ ...anfrage, anfrageId: 3 }, async () => {
    throw new Error("404 – interner Testtext");
  }), { art: "fehler", grund: "Abgleich nicht möglich.", anfrageId: 3 });
});

test("Ein leerer CV lädt das Modell nicht und wird nicht abgeglichen", async () => {
  let aufrufe = 0;
  const antwort = await abgleichImWorker({ ...anfrage, cvs: [{ ...anfrage.cvs[0], text: " \r\n" }] }, async () => {
    aufrufe++;
    return [];
  });
  assert.equal(aufrufe, 0);
  assert.deepEqual(antwort, { art: "fehler", grund: "Abgleich nicht möglich." });
});

test("Ein leerer Standard-CV wird nicht empfohlen, wenn eine andere Version Text enthält", async () => {
  const antwort = await abgleichImWorker({ ...anfrage, cvs: [anfrage.cvs[0], { ...anfrage.cvs[1], text: "Nur Titel" }] },
    async (texte) => texte.map(() => [1]));
  assert.equal(antwort.art, "fertig");
  assert.deepEqual(antwort.empfohlen, ["abfragen"]);
});

test("Worker nutzt dieselben Vektoren für wichtige Punkte und lässt direkten Treffer unverändert", async () => {
  const begriffe = ["Teamarbeit", "Budgetplanung"];
  const punkte = ["Zusammenarbeit im Team", "Teamarbeit im Betrieb", "Überwachung von Ausgaben"];
  const antwort = await wichtigImWorker({ art: "wichtig", begriffe, punkte, anfrageId: 2 }, async (texte, art) => {
    if (art === "query") {
      assert.deepEqual(texte, begriffe);
      return [[1, 0], [0, 1]];
    }
    assert.deepEqual(texte, punkte);
    return [[0.87, 0], [0.99, 0], [0, 0.845]];
  });
  assert.deepEqual(antwort, { art: "wichtig-fertig", treffer: [
    { punkt: punkte[0], begriff: begriffe[0] }, { punkt: punkte[2], begriff: begriffe[1] },
  ], anfrageId: 2 });
});

test("Ohne wichtige Begriffe oder Anzeigenpunkte lädt der Worker kein Modell", async () => {
  let aufrufe = 0;
  const antwort = await wichtigImWorker({ art: "wichtig", begriffe: ["  "], punkte: ["Teamleitung"] }, async () => {
    aufrufe++;
    return [];
  });
  assert.equal(aufrufe, 0);
  assert.deepEqual(antwort, { art: "wichtig-fertig", treffer: [] });
});
