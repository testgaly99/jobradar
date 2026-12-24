import type { SupabaseClient } from "@supabase/supabase-js";
import { RANKING_KATEGORIEN, type Filter } from "./filter.ts";

export type RankingListe = { id: string; name: string; anzahl: number };
export type RankingKatalog = { listen: RankingListe[]; verfuegbar: boolean; fehler: string | null };
export type RankingZuordnung = {
  unternehmen: string; liste_id: string; name: string; jahr: number; rang: number | null; quelle_url: string; lizenz: string;
};

export function rangStufe(rang:number|null):3|10|20|50|100|200 {
  return ([3,10,20,50,100,200] as const).find(s=>rang!==null&&rang<=s)??200;
}
export function rankingWerte(zu:RankingZuordnung[],kategorien:Map<string,string>,bereich:string[]=[]) {
  const listen=new Map(zu.filter(z=>!bereich.length||bereich.includes(kategorien.get(z.liste_id)??'')).map(z=>[z.liste_id,z]));
  const werte=[...listen.values()];
  const oben=werte.filter(z=>z.rang!==null&&z.rang<=10).length;
  return {gruppe:oben>=2?1:oben===1?2:werte.length?3:4,
    stufe:Math.min(200,...werte.map(z=>rangStufe(z.rang))),oben,gesamt:werte.length};
}
export function vergleicheRanking(a:ReturnType<typeof rankingWerte>&{firma:string},b:ReturnType<typeof rankingWerte>&{firma:string}) {
  return a.gruppe-b.gruppe||a.stufe-b.stufe||b.oben-a.oben||b.gesamt-a.gesamt||a.firma.localeCompare(b.firma,'de');
}
export function rankingStufenText(zu:RankingZuordnung[],kategorien:Map<string,string>,bereich:string[]=[],einzelliste?:string):string[] {
  if(einzelliste) {
    const z=zu.find(z=>z.liste_id===einzelliste);
    return z?[z.rang===null?'Top 200':`Platz ${z.rang}`]:[];
  }
  const kats=[...new Set(zu.map(z=>kategorien.get(z.liste_id)).filter((k):k is string=>!!k))];
  kats.sort((a,b)=>Number(bereich.includes(b))-Number(bereich.includes(a))||RANKING_KATEGORIEN.indexOf(a as typeof RANKING_KATEGORIEN[number])-RANKING_KATEGORIEN.indexOf(b as typeof RANKING_KATEGORIEN[number]));
  const text=kats.slice(0,2).map(k=>{
    const w=rankingWerte(zu,kategorien,[k]);
    return `${k} · Top ${w.stufe}${w.oben>=2?` (${w.oben} Listen)`:''}`;
  });
  if(kats.length>2) text.push(`+${kats.length-2} weitere`);
  return text;
}
// Für Nicht-Admins (CLAUDE.md 4.8): nur die Kategorien, nie Stufe oder Platz.
export function rankingKategorien(zu:RankingZuordnung[],kategorien:Map<string,string>):string[] {
  return RANKING_KATEGORIEN.filter(k=>zu.some(z=>kategorien.get(z.liste_id)===k));
}
const SEITE = 500;
export async function ladeListenKategorien(sb:SupabaseClient,angemeldet:boolean):Promise<Map<string,string>> {
  const result=new Map<string,string>();
  if(!angemeldet) return result;
  for(let von=0;;von+=SEITE) {
    const {data,error}=await sb.from('ranking_listen').select('id,kategorie').order('id').range(von,von+SEITE-1);
    if(error) return new Map();
    for(const z of data??[]) if(z.kategorie) result.set(z.id,z.kategorie);
    if((data??[]).length<SEITE) return result;
  }
}
const fehlt = (code?: string) => ["PGRST202", "42883", "42P01"].includes(code ?? "");

// Die Anmeldung entscheidet vor jeder Abfrage. Gäste können Listenparameter auch per Hand in die Adresse schreiben.
export function rankingFilter(f: Filter, angemeldet: boolean): Filter {
  return {
    ...f, liste: angemeldet ? f.liste : [], rangkategorie: angemeldet ? f.rangkategorie : [], volltext: angemeldet && f.volltext,
    sort: f.sort === "rangliste" && !angemeldet ? "neu" : f.sort,
  };
}

export type RankingKategorie = { unternehmen: string; kategorie: string };
export type StoebernLink = { id: number; titel: string; url: string; geprueft_am: string };

// Keine Service-Rolle: die RPC liefert ausdrücklich nur Kategorien, auch aus verborgenen Listen.
export async function ladeRankingKategorien(sb: SupabaseClient, angemeldet: boolean, firmen: string[]): Promise<{ kategorien: RankingKategorie[]; fehler: string | null }> {
  const kategorien: RankingKategorie[] = [];
  if (!angemeldet) return { kategorien, fehler: null };
  const namen = [...new Set(firmen)].filter(Boolean);
  const portionen: Set<string>[] = [];
  for (let i = 0; i < namen.length; i += 40) portionen.push(new Set(namen.slice(i, i + 40)));
  // Portionen gleichzeitig; die Seiten innerhalb einer Portion bleiben nacheinander (ob es eine weitere gibt, zeigt erst die vorige).
  const ergebnisse = await Promise.all(portionen.map(async (erlaubt) => {
    const zeilen: RankingKategorie[] = [];
    for (let von = 0; ; von += SEITE) {
      const { data, error } = await sb.rpc("ranking_kategorien", { p_firmen: [...erlaubt] })
        .order("unternehmen").order("kategorie").range(von, von + SEITE - 1);
      if (error) return { fehlercode: error.code ?? "", zeilen };
      const teil = (data ?? []) as RankingKategorie[];
      zeilen.push(...teil.filter(z => erlaubt.has(z.unternehmen)));
      if (teil.length < SEITE) return { fehlercode: null, zeilen };
    }
  }));
  const kaputt = ergebnisse.find(e => e.fehlercode !== null);
  if (kaputt) return { kategorien: [], fehler: fehlt(kaputt.fehlercode ?? undefined) ? null : "Ranglisten-Kategorien konnten nicht geladen werden." };
  for (const { zeilen } of ergebnisse) for (const z of zeilen) if (RANKING_KATEGORIEN.includes(z.kategorie as typeof RANKING_KATEGORIEN[number])) {
    if (!kategorien.some(k => k.unternehmen === z.unternehmen && k.kategorie === z.kategorie))
      kategorien.push({ unternehmen: z.unternehmen, kategorie: z.kategorie });
  }
  return { kategorien, fehler: null };
}

export async function ladeStoebernLinks(sb: SupabaseClient, angemeldet: boolean): Promise<StoebernLink[]> {
  if (!angemeldet) return [];
  const links: StoebernLink[] = [];
  for (let von = 0; ; von += SEITE) {
    const { data, error } = await sb.from("stoebern_links").select("id,titel,url,geprueft_am")
      .eq("art", "stoebern").order("reihenfolge").order("id").range(von, von + SEITE - 1);
    if (error) return [];
    const teil = (data ?? []) as StoebernLink[];
    for (const z of teil) {
      const url = rankingQuellUrl(z.url);
      if (url && typeof z.titel === "string" && z.titel.trim() && /^\d{4}-\d{2}-\d{2}$/.test(z.geprueft_am))
        links.push({ id: z.id, titel: z.titel.trim(), url, geprueft_am: z.geprueft_am });
    }
    if (teil.length < SEITE) return links;
  }
}

export function rankingHinweis(f: Filter, katalog: RankingKatalog): string | null {
  if (katalog.fehler) return katalog.fehler;
  if (!f.liste.length) return null;
  if (!katalog.verfuegbar) return "Der Listenfilter ist noch nicht eingerichtet. Bitte setze den Listenfilter zurück.";
  if (f.liste.some((id) => !katalog.listen.some((l) => l.id === id)))
    return "Eine ausgewählte Liste ist nicht mehr verfügbar. Bitte setze den Listenfilter zurück.";
  return null;
}

export function rankingQuellUrl(wert: unknown): string | null {
  if (typeof wert !== "string" || wert.length > 2000 || /[\s\u0000-\u001f\u007f\\]/.test(wert)) return null;
  try {
    const url = new URL(wert);
    return url.protocol === "https:" && !url.username && !url.password ? url.href : null;
  } catch { return null; }
}

// Vergleichsschlüssel für „Liste schon eingetragen“: Link aus der Linksammlung = Quell-Link einer aktuellen Ausgabe.
export function quellSchluessel(wert: unknown): string | null {
  const url = rankingQuellUrl(wert);
  if (!url) return null;
  const u = new URL(url); u.hash = "";
  return u.href.replace(/\/$/, "");
}

export async function ladeRankingKatalog(sb: SupabaseClient, angemeldet: boolean): Promise<RankingKatalog> {
  if (!angemeldet) return { listen: [], verfuegbar: false, fehler: null };
  const listen: RankingListe[] = [];
  for (let von = 0; ; von += SEITE) {
    const { data, error } = await sb.rpc("ranking_katalog").order("id").range(von, von + SEITE - 1);
    if (error) return { listen: [], verfuegbar: false, fehler: fehlt(error.code) ? null : "Ranglisten konnten nicht geladen werden." };
    const teil = (data ?? []) as RankingListe[];
    listen.push(...teil.map((l) => ({ ...l, anzahl: Number(l.anzahl) })));
    if (teil.length < SEITE) return { listen, verfuegbar: true, fehler: null };
  }
}

export async function ladeRankingZuordnungen(sb: SupabaseClient, angemeldet: boolean, firmen: string[]): Promise<{ zuordnungen: RankingZuordnung[]; fehler: string | null }> {
  const zuordnungen: RankingZuordnung[] = [];
  if (!angemeldet) return { zuordnungen, fehler: null };
  const namen = [...new Set(firmen)].filter(Boolean);
  // POST: die Namen stehen im Body, keine Adresslängengrenze; daher eine RPC für alle.
  for (let von = 0; ; von += SEITE) {
    const { data, error } = await sb.rpc("ranking_zuordnungen", { p_firmen: namen })
      .order("unternehmen").order("liste_id").range(von, von + SEITE - 1);
    if (error) return { zuordnungen: [], fehler: fehlt(error.code) ? null : "Ranglistenangaben konnten nicht geladen werden." };
    const teil = (data ?? []) as RankingZuordnung[];
    zuordnungen.push(...teil);
    if (teil.length < SEITE) break;
  }
  return { zuordnungen, fehler: null };
}
