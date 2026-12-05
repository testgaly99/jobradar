import { createClient } from "@/lib/supabase/server";
import { cvExportMit } from "@/lib/cv-export";

// Eigene CV-Daten als JSON (Phase 6a); RLS liefert nur Zeilen des angemeldeten Kontos.
export async function GET() {
  const sb = await createClient();
  const { data, error } = await sb.auth.getClaims();
  return error || typeof data?.claims?.sub !== "string"
    ? new Response("Nicht angemeldet", { status: 401, headers: { "Cache-Control": "no-store" } })
    : cvExportMit(sb, data.claims.sub);
}
