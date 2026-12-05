import test from "node:test";
import assert from "node:assert/strict";
import { createClient } from "@supabase/supabase-js";
import { cvExportMit } from "../lib/cv-export.ts";

test("CV-Export enthält mehr als 1000 Ergebnisse mit stabilem Besitzerfilter und ohne Cache", async () => {
  const seiten: number[] = [];
  const sb = createClient("https://synthetisch.example.invalid", "synthetisch", {
    auth: { persistSession: false, autoRefreshToken: false, detectSessionInUrl: false },
    global: { fetch: async input => {
      const u = new URL(String(input));
      assert.equal(u.searchParams.get("owner_id"), "eq.eigen");
      const start = Number(u.searchParams.get("offset") ?? 0);
      assert.ok(u.searchParams.get("order"));
      if (u.pathname.endsWith("cv_ergebnisse")) {
        seiten.push(start);
        return Response.json(Array.from({ length: Math.min(1000, 1001 - start) }, (_, i) => ({ id: start + i })));
      }
      return Response.json([]);
    } },
  });
  const r = await cvExportMit(sb, "eigen");
  assert.equal(r.status, 200);
  assert.equal(r.headers.get("cache-control"), "no-store");
  assert.equal((await r.json()).cv_ergebnisse.length, 1001);
  assert.deepEqual(seiten, [0, 1000]);
  assert.equal((await cvExportMit(sb, "")).status, 401);
});
