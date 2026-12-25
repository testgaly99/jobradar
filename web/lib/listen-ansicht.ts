import type { SupabaseClient } from "@supabase/supabase-js";
import { RANKING_KATEGORIEN, filterZuUrl, leseFilter, type Filter, type Richtung } from "./filter.ts";
import { ladeRankingZuordnungen, rankingFilter, rankingWerte, rankingStufenText, vergleicheRanking, type RankingZuordnung } from "./rankings.ts";
import { stellenFilter, type AbfrageOpt } from "./stellen.ts";
import { trefferOhneFilter } from "./stellen-rueckfall.ts";
import { passungVerfuegbar } from "./passung.ts";
import { pendelFehlt } from './pendel-daten.ts';

// Kategorie -> Listen in fester Reihenfolge. Die Kategorie ist nur Ordnungshilfe; unbekannte Listen folgen danach nach Name.
export const LISTEN_REIHENFOLGE: Record<string, string[]> = { "Börsennotiert": ["dax", "mdax", "sdax", "tecdax"] };

export type Kachel = { firma: string; logo: string | null; rang: number | null; stellen: number; hinweis?:string };
export type ListeBlock = { id: string; name: string; kacheln: Kachel[] };

const SEITE = 1000;
const UNBEKANNT = 99; // groesse_rang (Migration 010): 0 klein ... 3 groß, 99 unbekannt

export function gruppiere(
  zuordnungen: RankingZuordnung[], stellenJeFirma: Map<string, number>, groesseRang: Map<string, number>,
  logos: Map<string, string>, rangliste: string, listenKategorie: Map<string, string>, richtung: Richtung = "ab", bereich:string[]=[], zeigeStufen=true,
): ListeBlock[] {
  if(rangliste==='alle') {
    const firmen=[...stellenJeFirma].filter(([,n])=>n>0).map(([firma,stellen])=>{
      const zu=zuordnungen.filter(z=>z.unternehmen===firma);
      const werte=rankingWerte(zu,listenKategorie,bereich);
      const hinweis=zeigeStufen?rankingStufenText(zu,listenKategorie,bereich).join(' · '):
        [...new Set(zu.map(z=>listenKategorie.get(z.liste_id)).filter(Boolean))].join(' · ');
      return {firma,stellen,logo:logos.get(firma)??null,rang:null,hinweis,...werte};
    });
    firmen.sort((a,b)=>zeigeStufen?(richtung==='auf'?-1:1)*vergleicheRanking(a,b):a.firma.localeCompare(b.firma,'de'));
    return firmen.length?[{id:'alle',name:bereich.length?bereich.join(' · '):'Alle Kategorien',kacheln:firmen.map(({firma,stellen,logo,rang,hinweis})=>({firma,stellen,logo,rang,hinweis}))}]:[];
  }
  const u = richtung === "auf" ? -1 : 1; // dreht nur den Vergleich innerhalb eines Blocks
  const gr = (f: string) => { const g = groesseRang.get(f); return g === undefined || g === UNBEKANNT ? -1 : g; }; // -1 = zuletzt
  const nachListe = new Map<string, { name: string; kacheln: Kachel[] }>();
  for (const z of zuordnungen) {
    const stellen = stellenJeFirma.get(z.unternehmen) ?? 0;
    if (stellen < 1 || (rangliste !== "alle" && z.liste_id !== rangliste)) continue;
    const b = nachListe.get(z.liste_id) ?? { name: z.name, kacheln: [] };
    if (!b.kacheln.some((k) => k.firma === z.unternehmen))
      b.kacheln.push({ firma: z.unternehmen, logo: logos.get(z.unternehmen) ?? null, rang: zeigeStufen?z.rang:null, stellen,
        ...(zeigeStufen&&z.rang===null?{hinweis:'Top 200'}:{}) });
    nachListe.set(z.liste_id, b);
  }
  const katPos = (id: string) => { const i = RANKING_KATEGORIEN.indexOf(listenKategorie.get(id) as typeof RANKING_KATEGORIEN[number]); return i < 0 ? RANKING_KATEGORIEN.length : i; };
  const listPos = (id: string) => { const i = (LISTEN_REIHENFOLGE[listenKategorie.get(id) ?? ""] ?? []).indexOf(id); return i < 0 ? Infinity : i; };
  return [...nachListe].map(([id, b]) => ({ id, name: b.name, kacheln: b.kacheln.sort((a, c) =>
      a.rang !== null && c.rang !== null ? u * (a.rang - c.rang) || a.firma.localeCompare(c.firma, "de")
      : a.rang !== null ? -1 : c.rang !== null ? 1
      : gr(a.firma) < 0 || gr(c.firma) < 0 ? gr(c.firma) - gr(a.firma) || a.firma.localeCompare(c.firma, "de") // unbekannte Größe immer hinten
      : u * (gr(c.firma) - gr(a.firma)) || a.firma.localeCompare(c.firma, "de")) }))
    .sort((a, c) => katPos(a.id) - katPos(c.id) || listPos(a.id) - listPos(c.id) || a.name.localeCompare(c.name, "de"));
}

const FEHLER = "Die Listenansicht konnte nicht geladen werden.";

export async function ladeListenAnsicht(sb: SupabaseClient, f: Filter, rangliste: string, zeigeStufen=false, opt?: AbfrageOpt, facettenFirma?: Record<string, number>): Promise<{ bloecke: ListeBlock[]; fehler: string | null }> {
  // Gleiche Filter wie die Stellenliste (stellenFilter), nur Spalte unternehmen, alle Seiten. Sortierung "passung" würde die View brauchen.
  const stellenJeFirma = new Map<string, number>();
  const groesse = new Map<string, number>(); const logos = new Map<string, string>();
  const zaehlF = { ...f, sort: "neu" as const };
  const mitListe = f.liste.length > 0 || f.rangkategorie.length > 0;
  // Wirkt kein Filter, stehen die Zahlen je Firma schon in den Facetten (facetten_vorrat, Sperrliste abgezogen): keine Abfrage über jobs.
  // Jede Zählung über jobs liest kalt den ganzen Heap (85 MB, ~7 s auf Nano) – Live-Störung 24.12. (Brief FX7, Abschnitt 8).
  const ausFacetten = trefferOhneFilter(zaehlF, opt, facettenFirma) !== null;
  if (ausFacetten) for (const [firma, n] of Object.entries(facettenFirma ?? {})) if (n > 0) stellenJeFirma.set(firma, n);
  // Sonst ein Aggregat je Firma (PostgREST kappt bei 1.000 Zeilen, daher über unternehmen geblättert). count() mit Spalte: ohne Spalte
  // wird daraus COUNT(jobs.*), das jede Zeile samt Anzeigentext ausflacht (26 s statt 7 s). Fehler → Meldung; eine Schleife über alle
  // Stellen wäre kalt genauso langsam. Spread-Embed legt groesse_rang/logo_url je Gruppe ab; der RPC-Weg liefert kein Logo (siehe firmaDaten).
  for (let letzte: string | null = null; !ausFacetten; ) {
    let q = stellenFilter(sb, zaehlF, { tabelle: "unternehmen,anzahl:id.count(),...companies!inner(groesse_rang,logo_url)", rpc: "unternehmen,anzahl:id.count()", ohneZaehlung: true }, opt);
    if (letzte !== null) q = q.gt("unternehmen", letzte);
    const { data, error } = await q.order("unternehmen").limit(SEITE);
    if (error) return { bloecke: [], fehler: FEHLER };
    const teil = (data ?? []) as unknown as { unternehmen: string; anzahl: number | string; groesse_rang?: number | null; logo_url?: string | null }[];
    for (const g of teil) {
      stellenJeFirma.set(g.unternehmen, (stellenJeFirma.get(g.unternehmen) ?? 0) + Number(g.anzahl));
      if (!mitListe) {
        if (g.groesse_rang !== null && g.groesse_rang !== undefined) groesse.set(g.unternehmen, g.groesse_rang);
        if (g.logo_url) logos.set(g.unternehmen, g.logo_url);
      }
    }
    if (teil.length < SEITE) break;
    letzte = teil[teil.length - 1].unternehmen;
  }
  const firmen = [...stellenJeFirma.keys()];
  // Größe und Logo aus companies, Portionen gleichzeitig (Facetten- und RPC-Weg liefern beides nicht).
  const firmaDaten = async () => {
    const portionen = Array.from({ length: Math.ceil(firmen.length / 100) }, (_, k) => sb.from("companies").select("name,logo_url,groesse_rang").in("name", firmen.slice(k * 100, k * 100 + 100)));
    for (const { data, error } of await Promise.all(portionen)) {
      if (error) return false;
      for (const c of (data ?? []) as { name: string; logo_url: string | null; groesse_rang: number | null }[]) {
        if (c.groesse_rang !== null) groesse.set(c.name, c.groesse_rang);
        if (c.logo_url) logos.set(c.name, c.logo_url);
      }
    }
    return true;
  };
  // Voneinander unabhaengige Abfragen gleichzeitig.
  const [{ zuordnungen, fehler }, ld, fd] = await Promise.all([ladeRankingZuordnungen(sb, true, firmen), sb.from("ranking_listen").select("id,kategorie"), mitListe || ausFacetten ? firmaDaten() : true]);
  if (fehler) return { bloecke: [], fehler };
  if (ld.error || !fd) return { bloecke: [], fehler: FEHLER };
  const listenKategorie = new Map<string, string>();
  for (const l of (ld.data ?? []) as { id: string; kategorie: string | null }[]) if (l.kategorie) listenKategorie.set(l.id, l.kategorie);
  return { bloecke: gruppiere(zuordnungen, stellenJeFirma, groesse, logos, rangliste, listenKategorie, f.richtung,f.rangkategorie,zeigeStufen), fehler: null };
}

const MAX_FIRMA_STELLEN = 100;

// Stellen einer Firma unter den aktuellen Filtern (query = Adressteil nach "?"); nur fuer Angemeldete. Nach Passung, sonst neueste zuerst.
// Liest dieselben Spalten wie die Stellenliste, damit die Karten gleich aussehen (Q493).
export async function firmenStellenMit<J extends { id: string } = { id: string; titel: string; ort: string | null }>(sb: SupabaseClient, nutzer: { admin: boolean } | null, firma: unknown, query: unknown, opt?: AbfrageOpt):
  Promise<{ stellen: J[]; f: Filter; alle?: string; pendel?: boolean; hinweis?: string } | { fehler: string }> {
  if (!nutzer) return { fehler: "Bitte anmelden." };
  if (typeof firma !== "string" || !firma || firma.length > 200 || typeof query !== "string" || query.length > 4000) return { fehler: "Ungültige Anfrage." };
  const u = new URLSearchParams(query);
  const params: Record<string, string[]> = {};
  for (const k of new Set(u.keys())) params[k] = u.getAll(k);
  const f = rankingFilter(leseFilter(params), true);
  if (!opt?.pendel) { f.pendel_max = null; f.pendel_bekannt = false; }
  f.sort = (await passungVerfuegbar(sb, nutzer)) ? "passung" : "neu"; f.richtung = "ab";
  const laden = (o?: AbfrageOpt) => {
    const q = stellenFilter(sb, f, { ohneZaehlung: true }, o).eq('unternehmen', firma);
    return (f.sort === 'passung' ? q.order('passung_sortwert', { ascending: true, nullsFirst: false }) : q)
      .order('erstmals_gesehen', { ascending: false }).order('id').limit(MAX_FIRMA_STELLEN + 1); // eine mehr: zeigt, ob es weitere gibt
  };
  let { data, error } = await laden(opt);
  let hinweis: string | undefined;
  if (opt?.pendel && (f.pendel_max !== null || f.pendel_bekannt) && pendelFehlt(error?.code)) {
    f.pendel_max = null; f.pendel_bekannt = false;
    ({ data, error } = await laden({ ...opt, pendel: false }));
    hinweis = 'Der Pendelfilter ist erst nach vollständiger Migration 036 verfügbar. Die Auswahl wird ohne Pendelfilter angezeigt.';
  }
  if (error) return { fehler: "Stellen konnten nicht geladen werden." };
  const zeilen = (data ?? []) as unknown as J[];
  const stellen = zeilen.slice(0, MAX_FIRMA_STELLEN);
  return { stellen, f, ...(zeilen.length > MAX_FIRMA_STELLEN ? { alle: filterZuUrl({ ...f, firma: [firma], seite: 1 }) } : {}), ...(hinweis ? { hinweis, pendel: false } : {}) };
}
