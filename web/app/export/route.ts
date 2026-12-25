import { createClient } from "@/lib/supabase/server";
import { ladeExport } from "@/lib/export";

export async function GET() {
  const sb = await createClient();
  const { data: c, error: authFehler } = await sb.auth.getClaims();
  const owner = c?.claims?.sub;
  const headers = { "Cache-Control": "no-store" };
  if (authFehler || typeof owner !== "string") return new Response("Nicht angemeldet", { status: 401, headers });

  try {
    const csv = await ladeExport(sb, owner);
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
