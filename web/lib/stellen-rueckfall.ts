import type { SupabaseClient } from "@supabase/supabase-js";
import type { Filter } from "./filter.ts";
import { stellenAbfrage, type AbfrageOpt } from "./stellen.ts";

// Postgres 57014: statement timeout (Supabase kappt nach 8 s).
export const ZEIT_FEHLER = "57014";

// Günstige Wiederholung für die Stellenliste: neueste zuerst (Index jobs_offen_neueste_idx, Migration 043) und nur geschätzte
// Trefferzahl (count=planned statt exact). Erst-Ergebnis ohne 57014 bleibt unverändert; es gibt nie einen zweiten Versuch.
// shortcut: Prefer-Kopf am Builder überschrieben statt count in stellen.ts zu parametrisieren (Merge-Konflikt mit #162), bei Gelegenheit nachziehen.
export async function stellenMitRueckfall<R extends { error: { code?: string | null } | null }>(
  sb: SupabaseClient, f: Filter, opt: AbfrageOpt | undefined, erst: R,
): Promise<{ ergebnis: R; rueckfall: boolean }> {
  if (erst.error?.code !== ZEIT_FEHLER) return { ergebnis: erst, rueckfall: false };
  const q = stellenAbfrage(sb, { ...f, sort: "neu", richtung: "ab" }, opt);
  (q as unknown as { headers: Headers }).headers.set("Prefer", "count=planned");
  return { ergebnis: (await q) as unknown as R, rueckfall: true };
}
