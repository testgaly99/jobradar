import type { SupabaseClient } from "@supabase/supabase-js";
import { RANKING_KATEGORIEN, filterZuUrl, leseFilter, type Filter, type Richtung } from "./filter.ts";
import { ladeRankingZuordnungen, rankingFilter, rankingWerte, rankingStufenText, vergleicheRanking, type RankingZuordnung } from "./rankings.ts";
import { stellenFilter, type AbfrageOpt } from "./stellen.ts";
import { ZEIT_FEHLER } from "./stellen-rueckfall.ts";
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

export async function ladeListenAnsicht(sb: SupabaseClient, f: Filter, rangliste: string, zeigeStufen=false, opt?: AbfrageOpt): Promise<{ bloecke: ListeBlock[]; fehler: string | null }> {
  // Gleiche Filter wie die Stellenliste (stellenFilter), nur Spalte unternehmen, alle Seiten. Sortierung "passung" würde die View brauchen.
  const stellenJeFirma = new Map<string, number>();
  const groesse = new Map<string, number>(); const logos = new Map<string, string>();
  const zaehlF = { ...f, sort: "neu" as const };
  const mitListe = f.liste.length > 0 || f.rangkategorie.length > 0;
  // Aggregat zuerst: eine Zeile je Firma statt einer je Stelle (PostgREST kappt bei 1.000 Zeilen, daher über unternehmen geblättert).
  // Spread-Embed legt groesse_rang/logo_url als Felder je Gruppe ab; der RPC-Weg liefert kein Logo (siehe firmaDaten).
  let aggregatOk = true;
  for (let letzte: string | null = null; ; ) {
    let q = stellenFilter(sb, zaehlF, { tabelle: "unternehmen,anzahl:count(),...companies!inner(groesse_rang,logo_url)", rpc: "unternehmen,anzahl:count()", ohneZaehlung: true }, opt);
    if (letzte !== null) q = q.gt("unternehmen", letzte);
    const { data, error } = await q.order("unternehmen").limit(SEITE);
    if (error) { if (error.code === ZEIT_FEHLER) return { bloecke: [], fehler: FEHLER }; aggregatOk = false; break; }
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
  // shortcut: Rückfall-Schleife bleibt, bis pgrst.db_aggregates_enabled live bestätigt ist (Klickfrage), dann entfernen
  if (!aggregatOk) { stellenJeFirma.clear(); groesse.clear(); logos.clear(); }
  // Rückfall: Blättern über id (Keyset) statt Offset und ohne count: jede Seite kostet gleich viel.
  for (let letzte: string | null = null; !aggregatOk; ) {
    // Tabellenweg: Größe und Logo kommen aus companies mit; der RPC-Weg liefert kein Logo (siehe firmaDaten).
    let q = stellenFilter(sb, zaehlF, { tabelle: "id,unternehmen,companies!inner(aktiv,groesse_klasse,kategorie,groesse_rang,logo_url)", rpc: "id,unternehmen", ohneZaehlung: true }, opt);
    if (letzte !== null) q = q.gt("id", letzte);
    const { data, error } = await q.order("id").limit(SEITE);
    if (error) return { bloecke: [], fehler: FEHLER };
    const teil = (data ?? []) as unknown as { id: string; unternehmen: string; companies?: { groesse_rang: number | null; logo_url: string | null } | null }[];
    for (const j of teil) {
      stellenJeFirma.set(j.unternehmen, (stellenJeFirma.get(j.unternehmen) ?? 0) + 1);
      if (!mitListe && j.companies) {
        if (j.companies.groesse_rang !== null && j.companies.groesse_rang !== undefined) groesse.set(j.unternehmen, j.companies.groesse_rang);
        if (j.companies.logo_url) logos.set(j.unternehmen, j.companies.logo_url);
      }
    }
    if (teil.length < SEITE) break;
    letzte = teil[teil.length - 1].id;
  }
  const firmen = [...stellenJeFirma.keys()];
  const firmaDaten = async () => {
    for (let i = 0; i < firmen.length; i += 40) {
      const { data, error } = await sb.from("companies").select("name,logo_url,groesse_rang").in("name", firmen.slice(i, i + 40));
      if (error) return false;
      for (const c of (data ?? []) as { name: string; logo_url: string | null; groesse_rang: number | null }[]) {
        if (c.groesse_rang !== null) groesse.set(c.name, c.groesse_rang);
        if (c.logo_url) logos.set(c.name, c.logo_url);
      }
    }
    return true;
  };
  // Voneinander unabhaengige Abfragen gleichzeitig.
  const [{ zuordnungen, fehler }, ld, fd] = await Promise.all([ladeRankingZuordnungen(sb, true, firmen), sb.from("ranking_listen").select("id,kategorie"), mitListe ? firmaDaten() : true]);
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
    const q = stellenFilter(sb, f, undefined, o).eq('unternehmen', firma);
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
