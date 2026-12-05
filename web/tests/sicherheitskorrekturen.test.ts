import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const sql = (name: string) => readFileSync(new URL(`../../supabase/migrations/${name}`, import.meta.url), "utf8");
test("032/033 entziehen auch authenticated geerbte Tabellenrechte vor der gezielten Freigabe", () => {
  for (const name of ["032_erinnerungen.sql", "033_filter.sql"]) {
    const text = sql(name);
    for (const m of text.matchAll(/revoke all on public\.(erinnerung_einstellungen|sperrliste)[^;]+;/g)) {
      assert.match(m[0], /from public, anon, authenticated;/);
    }
  }
});
test("033 begrenzt Bewerberkonten auch bei Direktzugriff auf 500 und erhält bestehende Upserts", () => {
  const text = sql("033_filter.sql");
  assert.match(text, /create trigger bewerberkonten_limit before insert on public\.bewerberkonten[\s\S]*?nutzerdaten_limit\('500'\)/);
  assert.match(text, /tg_table_name = 'bewerberkonten'[\s\S]*?host = to_jsonb\(new\)->>'host'/);
});
test("Pendel-RPC bleibt eine inlinefähige SQL-Abfrage statt alle Stellen vor Pagination zu materialisieren", () => {
  const text = sql("036_pendelzeit.sql");
  const fn = text.slice(text.indexOf("create or replace function public.pendel_stellen("), text.indexOf("revoke all on function public.pendel_stellen("));
  assert.match(fn, /language sql stable security invoker/);
  assert.doesNotMatch(fn, /return query|language plpgsql/);
  assert.match(fn, /public\.pendelfilter_gueltig\(p_max,p_nur_bekannt\)/);
  assert.match(text, /p_max not in \(15,30,45,60,90\)/);
});
