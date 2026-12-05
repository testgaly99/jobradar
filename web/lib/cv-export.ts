import type { SupabaseClient } from "@supabase/supabase-js";

export async function cvExportMit(sb: SupabaseClient, owner: string): Promise<Response> {
  const headers = { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" };
  if (!owner) return new Response("Nicht angemeldet", { status: 401, headers });
  try {
    const daten: Record<string, unknown[]> = {};
    for (const [t, id] of [["cv_texte", "dokument_id"], ["cv_profile", "dokument_id"], ["cv_ergebnisse", "id"], ["cv_einwilligung", "owner_id"]]) {
      daten[t] = [];
      for (let von = 0; ; von += 1000) {
        const r = await sb.from(t).select("*").eq("owner_id", owner).order(id).range(von, von + 999);
        if (r.error || !r.data) throw new Error("Export fehlgeschlagen");
        daten[t].push(...r.data);
        if (r.data.length < 1000) break;
      }
    }
    return new Response(JSON.stringify(daten, null, 2), { headers: { ...headers,
      "Content-Disposition": `attachment; filename="jobradar-cv-daten-${new Date().toISOString().slice(0, 10)}.json"` } });
  } catch { return new Response("Export fehlgeschlagen", { status: 500, headers }); }
}
