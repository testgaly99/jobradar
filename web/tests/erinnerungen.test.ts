import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { antwortfristFaellig, beworbenSeit, nachfassFaellig } from "../lib/erinnerungen.ts";
import { wochenListe } from "../lib/woche.ts";
import * as bewerbung from "../lib/bewerbung.ts";
import * as karte from "../lib/tracker-karte.ts";
import { laden, attrappe } from "./attrappe-helfer.ts";

type Fall = { name: string; heute: string; einstellung: { nachfass_an: boolean; nachfass_tage: number } | null;
  bewerbung: { status: string; beworben_am: string | null; ereignisse: { datum: string; neuer_status: string | null }[]; nachfass_erledigt_am: string | null; angebot_antwort_bis: string | null };
  erwartet: { nachfassen: unknown; antwortfrist: unknown } };
const faelle = JSON.parse(readFileSync(new URL("../../tests/fixtures/erinnerungen.json", import.meta.url), "utf8")) as Fall[];

test("gemeinsame Fixture: Website liefert genau erwartet (mind. 10 Fälle)", () => {
  assert.ok(faelle.length >= 10);
  for (const f of faelle) {
    const b = f.bewerbung;
    const a = { ...b, beworben_seit: beworbenSeit(b.ereignisse, b.beworben_am) };
    assert.deepEqual({ nachfassen: nachfassFaellig(a, f.einstellung, f.heute), antwortfrist: antwortfristFaellig(a, f.heute) }, f.erwartet, f.name);
  }
});

test("wochenListe: Nachfassen und Antwortfrist mit Text, sortiert, überfällig markiert", () => {
  const z = (o: object) => ({ id: "1", firma: "F", status: "beworben", naechster_schritt: null, naechster_schritt_faellig: null, interviews: [], ...o }) as Parameters<typeof wochenListe>[0][number];
  const l = wochenListe([
    z({ id: "a", beworben_am: "2026-10-01" }),
    z({ id: "b", status: "angebot", angebot_antwort_bis: "2026-12-08" }),
  ], "2026-12-03");
  assert.deepEqual(l.map((e) => [e.id, e.art, e.text, e.datum, e.ueberfaellig]), [
    ["a", "nachfassen", "Nachfassen (63 Tage ohne Antwort)", "2026-10-31", true],
    ["b", "antwortfrist", "Antwort aufs Angebot bis 08.12.", "2026-12-08", false],
  ]);
});

test("fehlende Migration 032: Zeilen ohne neue Spalten ergeben keine Erinnerungen und keinen Fehler", () => {
  const l = wochenListe([{ id: "1", firma: "F", status: "beworben", naechster_schritt: null, naechster_schritt_faellig: null, interviews: [] }], "2026-12-03");
  assert.deepEqual(l, []);
});

const woche = () => laden("../lib/tracker-daten.ts", { "server-only": {}, "./bewerbung.ts": bewerbung, "./zug.ts": {}, "./filter.ts": {}, "./woche.ts": {}, "./auswertung.ts": {}, "./tracker-karte.ts": karte }) as unknown as { ladeWoche: (sb: unknown) => Promise<{ zeilen: unknown[]; einstellung: unknown; fehler?: string }> };

test("ladeWoche: Migration 032 fehlt → alter Abruf, keine Erinnerungen, kein Fehler", async () => {
  const d = attrappe([{ error: { code: "42703", message: "column does not exist" } }, { data: [{ id: "1", status: "beworben" }] }]);
  const r = await woche().ladeWoche(d.sb);
  assert.equal(r.fehler, undefined);
  assert.equal(r.zeilen.length, 1);
  assert.equal(r.einstellung, null);
  assert.deepEqual(d.spalten.map((x) => x.includes("nachfass_erledigt_am")), [true, false]);
});
