import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const sql = readFileSync(new URL("../../supabase/migrations/031_felder_streichen.sql", import.meta.url), "utf8");

test("031: Inhalte werden vor dem Löschen an notizen angehängt, alles in einer Transaktion", () => {
  assert.match(sql, /^\s*(--[^\n]*\n\s*)*begin;/i);
  assert.match(sql, /commit;\s*$/i);
  for (const [spalte, praefix] of [["portal_hinweis", "Portal-Hinweis: "], ["gehalt_aktuell_vergleich", "Vergleich aktuelles Gehalt: "]]) {
    assert.ok(sql.includes(`concat_ws(E'\\n\\n', nullif(notizen, ''), '${praefix}' || ${spalte})`), spalte);
    assert.match(sql, new RegExp(`where ${spalte} is not null and ${spalte} <> ''`));
    assert.match(sql, new RegExp(`drop column if exists ${spalte}`));
    assert.ok(sql.indexOf(`'${praefix}'`) < sql.indexOf(`drop column if exists ${spalte}`), "erst kopieren, dann löschen");
  }
});

test("031: wiederholbar, weil das Update nur läuft, wenn die Spalte noch existiert", () => {
  assert.equal(sql.match(/information_schema\.columns/g)?.length, 2);
  assert.equal(sql.match(/do \$\$/gi)?.length, 2);
});

test("die zwei Feldnamen kommen im Web-Code nicht mehr vor", () => {
  for (const datei of ["lib/bewerbung.ts", "lib/export.ts", "lib/schalter.ts", "app/bewerbung/[id]/inhalt.tsx"]) {
    const text = readFileSync(new URL(`../${datei}`, import.meta.url), "utf8");
    assert.doesNotMatch(text, /portal_hinweis|gehalt_aktuell_vergleich|Portal-Hinweis|Vergleich zum aktuellen/, datei);
  }
});
