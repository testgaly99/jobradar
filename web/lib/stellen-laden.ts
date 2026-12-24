import type { SupabaseClient } from "@supabase/supabase-js";
import { PRO_SEITE, seitenBereich, type Filter } from "./filter.ts";
import { stellenAbfrage, stellenFilter, type AbfrageOpt } from "./stellen.ts";
import { trefferOhneFilter } from "./stellen-rueckfall.ts";

type Fehler = { code?: string | null; message?: string };
type Antwort = { data: unknown[] | null; count: number | null; error: Fehler | null };

// Die Stellenliste der Seite. „Mensch zählt nur, wenn er muss; bewertete Stellen liest er aus seiner sortierten Liste“:
// - Wirkt kein Filter, kommt die Trefferzahl aus den Firmen-Facetten (trefferOhneFilter), die Abfrage zählt nicht.
// - Sortierung nach Passung: erst die bewerteten Stellen (Index des Kontos in Sortreihenfolge), dann mit unbewerteten
//   (nach „neu“) auffüllen. Eine Abfrage ohne passung_sortwert-Filter wäre ein Vollscan (Migration 059).
export async function ladeStellen(sb: SupabaseClient, f: Filter, opt: AbfrageOpt | undefined, facettenFirma: Record<string, number> | undefined): Promise<Antwort> {
  const vorab = trefferOhneFilter(f, opt, facettenFirma);
  if (f.sort !== "passung") {
    const { data, count, error } = await stellenAbfrage(sb, f, opt, vorab !== null);
    return { data: data as unknown[] | null, count: vorab ?? count, error };
  }
  const { von, bis } = seitenBereich(f.seite);
  const um = f.richtung === "auf";
  const basis = (z: { ohneZaehlung?: boolean; nurZaehlung?: boolean }) => stellenFilter(sb, f, z, opt);
  const [bew, gesamt] = await Promise.all([
    basis({ ohneZaehlung: true }).not("passung_sortwert", "is", null)
      .order("passung_sortwert", { ascending: !um, nullsFirst: false }).order("erstmals_gesehen", { ascending: false }).order("id").range(von, bis),
    vorab === null ? basis({ nurZaehlung: true }) : null,
  ]);
  if (bew.error || gesamt?.error) return { data: null, count: null, error: bew.error ?? gesamt?.error ?? null };
  const rated = (bew.data ?? []) as unknown[];
  const count = vorab ?? gesamt?.count ?? null;
  if (rated.length === PRO_SEITE) return { data: rated, count, error: null };
  // Auffüllen: bewertete Stellen insgesamt = von + rated.length; ist die Seite leer (hinter dem bewerteten Teil), exakt zählen.
  let bewertetGesamt = von + rated.length;
  if (rated.length === 0 && von > 0) {
    const z = await basis({ nurZaehlung: true }).not("passung_sortwert", "is", null);
    if (z.error) return { data: null, count: null, error: z.error };
    bewertetGesamt = z.count ?? 0;
  }
  const fehlen = PRO_SEITE - rated.length;
  const start = Math.max(0, von - bewertetGesamt);
  const un = await basis({ ohneZaehlung: true }).is("passung_sortwert", null)
    .order("erstmals_gesehen", { ascending: false }).order("id").range(start, start + fehlen - 1);
  if (un.error) return { data: null, count: null, error: un.error };
  return { data: [...rated, ...((un.data ?? []) as unknown[])], count, error: null };
}
