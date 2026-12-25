import type { SupabaseClient } from "@supabase/supabase-js";
import { leseFilter, type Filter } from "./filter.ts";
import { stufenRang } from "./sprachniveau.ts";
import { schaetzung, stellenAbfrage, type AbfrageOpt } from "./stellen.ts";

// Kein Filter: Seite, Sortierung, Ranglisten-Sicht; volltext nur mit q; deutsch und abschluss prüft trefferOhneFilter eigens.
const KEIN_FILTER = new Set(["seite", "sort", "richtung", "rangliste", "volltext", "deutsch", "abschluss"]);

// Im Rückfall (count=planned) war die Zahl live 1.254 statt ~22.400. Wirkt kein Filter, ist die Treffermenge die Grundmenge
// (offen, sichtbar, aktive Firma, Haupteintrag), und die zählt facetten() je Firma schon vor (facetten_vorrat, nach jedem Lauf
// frisch, Sperrliste abgezogen). null = ein Filter wirkt oder Facetten fehlen: dann bleibt die Schätzung.
export function trefferOhneFilter(f: Filter, opt: AbfrageOpt | undefined, firma: Record<string, number> | undefined): number | null {
  const leer = leseFilter({}) as unknown as Record<string, unknown>;
  const abschluss = f.abschluss !== "alle" && (f.abschluss !== "" || (!!opt?.angemeldet && opt.abschluss != null));
  const wirkt = abschluss || stufenRang(f.deutsch) !== null
    || Object.entries(f).some(([k, v]) => !KEIN_FILTER.has(k) && JSON.stringify(v) !== JSON.stringify(leer[k]));
  const n = Object.values(firma ?? {}).reduce((s, x) => s + x, 0);
  return wirkt || n === 0 ? null : n;
}

// Postgres 57014: statement timeout (Supabase kappt nach 8 s).
export const ZEIT_FEHLER = "57014";

// Günstige Wiederholung für die Stellenliste: neueste zuerst (Index jobs_offen_neueste_idx, Migration 043) und nur geschätzte
// Trefferzahl (count=planned statt exact). Erst-Ergebnis ohne 57014 bleibt unverändert; es gibt nie einen zweiten Versuch.
// Schätzung als eigene Kopf-Abfrage: an der Seitenabfrage antwortet PostgREST mit 416 (PGRST103), sobald offset > Schätzung (P172).
export async function stellenMitRueckfall<R extends { error: { code?: string | null } | null }>(
  sb: SupabaseClient, f: Filter, opt: AbfrageOpt | undefined, erst: R,
): Promise<{ ergebnis: R; rueckfall: boolean }> {
  if (erst.error?.code !== ZEIT_FEHLER) return { ergebnis: erst, rueckfall: false };
  const neu: Filter = { ...f, sort: "neu", richtung: "ab" };
  const [seite, zahl] = await Promise.all([stellenAbfrage(sb, neu, opt, { ohneZaehlung: true }), schaetzung(sb, neu, opt)]);
  return { ergebnis: { ...seite, count: zahl.count, error: seite.error ?? zahl.error } as unknown as R, rueckfall: true };
}
