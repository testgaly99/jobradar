import { createClient } from "@/lib/supabase/server";
import { APPLICATIONS_SPALTEN, bewerbungenCsv } from "@/lib/export";

export async function GET() {
  const sb = await createClient();
  const { data: c, error: authFehler } = await sb.auth.getClaims();
  const owner = c?.claims?.sub;
  const headers = { "Cache-Control": "no-store" };
  if (authFehler || typeof owner !== "string") return new Response("Nicht angemeldet", { status: 401, headers });

  // PostgREST kappt bei 1000 Zeilen: seitenweise holen, stabil nach id sortiert.
  const alle = async (tabelle: string, spalten: string, ordnung = ["id"]) => {
    const zeilen: Record<string, unknown>[] = [];
    for (let von = 0; ; von += 1000) {
      let q = sb.from(tabelle).select(spalten).eq("owner_id", owner);
      for (const o of ordnung) q = q.order(o);
      const { data, error } = await q.range(von, von + 999);
      if (error) throw error;
      zeilen.push(...(data as unknown as Record<string, unknown>[]));
      if (data.length < 1000) return zeilen;
    }
  };
  try {
    const csv = bewerbungenCsv(
      await alle("applications", APPLICATIONS_SPALTEN),
      await alle("contacts", "application_id,name,rolle,email,telefon"),
      await alle("interviews", "application_id,datum,format,teilnehmer"),
      await alle("documents", "id,name"),
      await alle("bewerbung_anlagen", "application_id,document_id", ["application_id", "document_id"]),
    );
    return new Response(csv, {
      headers: {
        ...headers,
        "Content-Type": "text/csv; charset=utf-8",
        "Content-Disposition": `attachment; filename="jobradar-bewerbungen-${new Date().toISOString().slice(0, 10)}.csv"`,
      },
    });
  } catch {
    return new Response("Export fehlgeschlagen", { status: 500, headers });
  }
}
