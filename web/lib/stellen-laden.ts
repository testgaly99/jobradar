import type { SupabaseClient } from "@supabase/supabase-js";
import { PRO_SEITE, ausschlussWoerter, seitenBereich, type Filter } from "./filter.ts";
import { schaetzung, stellenAbfrage, stellenFilter, type AbfrageOpt } from "./stellen.ts";
import { trefferOhneFilter } from "./stellen-rueckfall.ts";

type Fehler = { code?: string | null; message?: string };
type Antwort = { data: unknown[] | null; count: number | null; error: Fehler | null; geschaetzt?: boolean; gekappt?: boolean };

// Die Stellenliste der Seite. „Mensch zählt nur, wenn er muss; bewertete Stellen liest er aus seiner sortierten Liste“:
// - Wirkt kein Filter, kommt die Trefferzahl aus den Firmen-Facetten (trefferOhneFilter), die Abfrage zählt nicht.
// - Wirkt ein Filter, sortiert sie nach Größe oder blättert sie: erst nur die ids der Seite, dann deren Zeilen (listenSeite).
// - Sortierung nach Passung: erst die bewerteten Stellen (Index des Kontos in Sortreihenfolge), dann mit unbewerteten
//   (nach „neu“) auffüllen. Eine Abfrage ohne passung_sortwert-Filter wäre ein Vollscan (Migration 059).
//   Wirkt ein Filter, holen beide nur ids, die Zeilen folgen wie bei listenSeite (P183: sonst je Kandidat ein Heap-Zugriff, > 8 s).
// - Volltext (text ilike über den Anzeigentext) exakt zu zählen dauert kalt 12–36 s (Nachmessung M8, L3): dann nur die
//   Planer-Schätzung (geschaetzt, die Seite zeigt „ca.“), nie weniger als die Zeilen bis einschließlich dieser Seite.
// shortcut: der Planer schätzt text ilike grob (Anzeigentexte sind zu lang für seine Statistik), exakt wieder mit #180/060 (p_volltext).
export async function ladeStellen(sb: SupabaseClient, f: Filter, opt: AbfrageOpt | undefined, facettenFirma: Record<string, number> | undefined): Promise<Antwort> {
  const vorab = trefferOhneFilter(f, opt, facettenFirma);
  const geschaetzt = f.volltext && (f.q !== "" || ausschlussWoerter(f.ohne).length > 0);
  const r = f.sort === "passung" ? await passungSeite(sb, f, opt, vorab, geschaetzt) : await listenSeite(sb, f, opt, vorab, geschaetzt);
  return geschaetzt && r.data ? { ...r, count: Math.max(r.count ?? 0, seitenBereich(f.seite).von + r.data.length), geschaetzt } : r;
}

// Schritt 2: die Zeilen zu den ids aus Schritt 1, in deren Reihenfolge.
async function zeilenZu(sb: SupabaseClient, f: Filter, opt: AbfrageOpt | undefined, reihe: string[]): Promise<Pick<Antwort, "data" | "error">> {
  if (!reihe.length) return { data: [], error: null };
  const zeilen = await stellenFilter(sb, f, { ohneZaehlung: true }, opt).in("id", reihe);
  if (zeilen.error) return { data: null, error: zeilen.error };
  const nachId = new Map(((zeilen.data ?? []) as unknown as { id: string }[]).map((z) => [z.id, z]));
  return { data: reihe.flatMap((id) => nachId.get(id) ?? []), error: null };
}
const idsAus = (data: unknown) => ((data ?? []) as { id: string }[]).map((z) => z.id);

// Ranglisten- und Pendelfilter lesen über Datenbankfunktionen (wie in stellenFilter): dort hilft der Zählindex nicht, und ob Postgres
// die Funktion für Schritt 2 (id=in.) einbettet statt sie ein zweites Mal ganz auszuführen, ist live nicht gemessen → eine Abfrage wie bisher.
const ueberFunktion = (f: Filter, opt: AbfrageOpt | undefined) => f.liste.length > 0 || f.rangkategorie.length > 0 || (!!opt?.pendel && (f.pendel_max !== null || f.pendel_bekannt));

// Mit Filter, nach Größe oder ab Seite 2 liefe die Abfrage mit allen Spalten über den ganzen Heap (Nachmessung M8, L2: kalt 7–20 s).
// Darum zwei Schritte: Schritt 1 holt mit denselben Filtern, derselben Sortierung und Seite nur die ids und liest in jobs nur Spalten
// von jobs_offen_zaehl_idx (Migration 061), dazu Firmenspalten aus dem kleinen companies-Join: Postgres kann per Index-Only-Scan
// filtern, sortieren und blättern. Schritt 2 lädt die ≤ 50 Zeilen mit derselben Abfrage per id=in.(…) (gleiche Spalten und Rechte)
// in der Reihenfolge aus Schritt 1. Ohne Filter auf Seite 1 bleibt es eine Abfrage (jobs_offen_neueste_idx liest genau 50 Zeilen).
async function listenSeite(sb: SupabaseClient, f: Filter, opt: AbfrageOpt | undefined, vorab: number | null, geschaetzt: boolean): Promise<Antwort> {
  if (ueberFunktion(f, opt) || (vorab !== null && f.sort !== "groesse" && !(f.seite > 1))) {
    const [r, zahl] = await Promise.all([
      stellenAbfrage(sb, f, opt, { ohneZaehlung: vorab !== null || geschaetzt }),
      geschaetzt ? schaetzung(sb, f, opt) : null,
    ]);
    if (r.error || zahl?.error) return { data: null, count: null, error: r.error ?? zahl?.error ?? null };
    return { data: r.data as unknown[] | null, count: vorab ?? (zahl ? zahl.count : r.count), error: null };
  }
  // groesse_sort muss im Embed stehen, wenn danach sortiert wird (sonst 42703); die Ranking-Funktionen liefern companies als Spalte.
  const nurIds = f.sort === "groesse" ? { tabelle: "id,companies!inner(aktiv,groesse_sort)", rpc: "id,companies" } : { tabelle: "id,companies!inner(aktiv)", rpc: "id" };
  // Schätzung als eigene Kopf-Abfrage: an der Seitenabfrage antwortet PostgREST mit 416 (PGRST103), sobald offset > Schätzung.
  const [ids, zahl] = await Promise.all([
    stellenAbfrage(sb, f, opt, { ...nurIds, ohneZaehlung: vorab !== null || geschaetzt }),
    geschaetzt ? schaetzung(sb, f, opt) : null,
  ]);
  if (ids.error || zahl?.error) return { data: null, count: null, error: ids.error ?? zahl?.error ?? null };
  const zeilen = await zeilenZu(sb, f, opt, idsAus(ids.data));
  return { ...zeilen, count: zeilen.error ? null : vorab ?? (zahl ? zahl.count : ids.count) };
}

// Passung: die Zahl braucht den CV-Join der Sicht nicht (Q1041/Q1043): ids aus jobs mit denselben Filtern, ab 1.001 nur „mehr als“.
const GRENZE = 1000; // = db-max-rows: mehr Zeilen liefert PostgREST nie, darum die Probe auf die nächste Zeile
async function zaehleBisGrenze(sb: SupabaseClient, f: Filter, opt: AbfrageOpt | undefined) {
  const ids = () => stellenFilter(sb, { ...f, sort: "neu" }, { tabelle: "id,companies!inner(aktiv)", rpc: "id", ohneZaehlung: true }, opt);
  const erste = await ids().limit(GRENZE);
  const n = erste.data?.length ?? 0;
  if (erste.error || n < GRENZE) return { count: n, error: erste.error };
  const mehr = await ids().range(GRENZE, GRENZE);
  return { count: n, error: mehr.error, gekappt: !!mehr.data?.length };
}

async function passungSeite(sb: SupabaseClient, f: Filter, opt: AbfrageOpt | undefined, vorab: number | null, geschaetzt: boolean): Promise<Antwort> {
  const { von, bis } = seitenBereich(f.seite);
  const um = f.richtung === "auf";
  const zweistufig = vorab === null && !ueberFunktion(f, opt);
  const basis = (z: { ohneZaehlung?: boolean; nurZaehlung?: boolean }) => stellenFilter(sb, f, zweistufig ? { ...z, tabelle: "id,companies!inner(aktiv)" } : z, opt);
  const fertig = async (data: unknown[]): Promise<Antwort> => {
    const zeilen = zweistufig ? await zeilenZu(sb, f, opt, idsAus(data)) : { data, error: null };
    return zeilen.error ? { data: null, count: null, error: zeilen.error } : { ...zeilen, count, gekappt };
  };
  const [bew, gesamt] = await Promise.all([
    basis({ ohneZaehlung: true }).not("passung_sortwert", "is", null)
      .order("passung_sortwert", { ascending: !um, nullsFirst: false }).order("erstmals_gesehen", { ascending: false }).order("id").range(von, bis),
    vorab === null ? (geschaetzt ? schaetzung(sb, f, opt) : zaehleBisGrenze(sb, f, opt)) : null,
  ]);
  if (bew.error || gesamt?.error) return { data: null, count: null, error: bew.error ?? gesamt?.error ?? null };
  const rated = (bew.data ?? []) as unknown[];
  const count = vorab ?? gesamt?.count ?? null;
  const gekappt = !!gesamt && "gekappt" in gesamt && gesamt.gekappt === true;
  if (rated.length === PRO_SEITE) return fertig(rated);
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
  return fertig([...rated, ...((un.data ?? []) as unknown[])]);
}
