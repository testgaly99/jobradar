import { createClient } from "@/lib/supabase/server";
import { nutzerfilterExportMit } from "@/lib/nutzerfilter";

// Sperrliste, Synonymgruppen, gespeicherte Suchen und „Mein Abschluss“ des angemeldeten Kontos (JSON).
export async function GET() {
  const sb = await createClient();
  const { data, error } = await sb.auth.getClaims();
  return error || typeof data?.claims?.sub !== "string" ? new Response("Nicht angemeldet", { status: 401 }) : nutzerfilterExportMit(sb, data.claims.sub);
}
