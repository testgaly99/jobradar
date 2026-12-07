import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

// Rückfrage per confirm() gibt es erst nach der Hydration: vorher darf der Löschknopf nicht absendbar sein.
test("LoeschForm sperrt den Knopf bis zur Hydration", () => {
  const k = readFileSync(new URL("../app/bewerbungen/knoepfe.tsx", import.meta.url), "utf8");
  const f = k.slice(k.indexOf("export function LoeschForm"), k.indexOf("type Zustand"));
  assert.match(f, /useState\(false\)/);
  assert.match(f, /useEffect\(\(\) => setBereit\(true\), \[\]\)/);
  assert.match(f, /gesperrt=\{!bereit\}/);
  assert.match(k, /disabled=\{pending \|\| gesperrt\}/);
});
