import "server-only";
import type { SupabaseClient } from "@supabase/supabase-js";
import { escapeLike, istStatus, istUuid, type TabellenFilter } from "./bewerbung.ts";
import type { ZugAlt } from "./zug.ts";
import { heuteLokal } from "./filter.ts";
import { wochenListe } from "./woche.ts";
import { kennzahlen } from "./auswertung.ts";
import { baueKarte, spaltenFehlen, vorauswahl, type Ereignis, type Karte, type Termin } from "./tracker-karte.ts";

export { spaltenFehlen };
export type { Karte };

const BASIS = "id,firma,titel,status,ergebnis,interesse,beworben_am,erstellt_am,naechster_schritt,naechster_schritt_faellig,geaendert_am,angebot_fix,gehalt_wunsch,gehalt_spanne_anzeige";
const VOLL = `${BASIS},runde,kommentar,jobs(steckbrief,status,zuletzt_gesehen,companies(logo_url))`;
const OHNE = `${BASIS},jobs(steckbrief,status,zuletzt_gesehen)`;

const LADEFEHLER = "Bewerbungen konnten nicht geladen werden.";

// Erster Fehler (in Chunk-Reihenfolge) wird zurückgegeben statt verschluckt: sonst fehlen Verlauf/Termine unbemerkt.
// Die Chunks sind voneinander unabhängig und laufen parallel (eine Runde statt eine je 100 Bewerbungen).
async function inChunks<T>(sb: SupabaseClient, tabelle: string, spalten: string, ids: string[]): Promise<{ zeilen: T[]; error: { message: string } | null }> {
  const teile: string[][] = [];
  for (let i = 0; i < ids.length; i += 100) teile.push(ids.slice(i, i + 100));
  const antworten = await Promise.all(teile.map((t) => sb.from(tabelle).select(spalten).in("application_id", t)));
  const zeilen: T[] = [];
  for (const { data, error } of antworten) {
    if (error) return { zeilen, error };
    zeilen.push(...((data ?? []) as T[]));
  }
  return { zeilen, error: null };
}

export async function ladeKarten(sb: SupabaseClient, f: TabellenFilter & { archiv: boolean }): Promise<{ karten: Karte[]; ohneSpalten: boolean; fehler?: string }> {
  const lade = (spalten: string) => {
    let q = sb.from("applications").select(spalten).order(f.sort, { ascending: f.dir === "asc", nullsFirst: false }).limit(500);
    if (!f.archiv) q = q.neq("status", "abgeschlossen"); // Archiv an: alle Status, abgeschlossen wird eigene Spalte
    if (f.status.length) q = q.in("status", f.status);
    if (f.firma) q = q.ilike("firma", `%${escapeLike(f.firma)}%`);
    if (f.interesse) q = q.gte("interesse", f.interesse);
    return q;
  };
  // Spalte merk_stufe (Migration 026) kann fehlen, 006-Spalten ebenso: erst beide, dann nur eine, dann keine; fehlende Stufe = "gemerkt".
  const M = ",merk_stufe";
  const versuche = [VOLL + M, OHNE + M, VOLL, OHNE];
  let data: unknown, error: { code?: string; message: string } | null = null, nr = 0;
  for (; nr < versuche.length; nr++) {
    ({ data, error } = await lade(versuche[nr]));
    if (!spaltenFehlen(error)) break;
  }
  const ohneSpalten = nr === 1 || nr === 3;
  if (error) { console.error("ladeKarten applications:", error.message); return { karten: [], ohneSpalten, fehler: LADEFEHLER }; }
  const zeilen = (data ?? []) as unknown as { id: string }[];
  const ids = zeilen.map((z) => z.id);
  const [ev, iv] = await Promise.all([
    inChunks<Ereignis & { application_id: string }>(sb, "application_events", "id,application_id,datum,neuer_status,notiz", ids),
    inChunks<Termin & { application_id: string }>(sb, "interviews", "application_id,datum,aufgabe,aufgabe_frist", ids),
  ]);
  const ladefehler = ev.error ?? iv.error;
  if (ladefehler) { console.error("ladeKarten Verlauf/Termine:", ladefehler.message); return { karten: [], ohneSpalten, fehler: LADEFEHLER }; }
  const [events, interviews] = [ev.zeilen, iv.zeilen];
  const heute = heuteLokal();
  const karten = zeilen.map((z) => baueKarte(z as never, events.filter((e) => e.application_id === z.id), interviews.filter((i) => i.application_id === z.id), heute));
  return { karten, ohneSpalten };
}

// Zeile für einen Zug lesen; ohne 006 fehlt `runde` (dann ohne006 = true, runde = null).
export async function ladeZugZeile(sb: SupabaseClient, id: string): Promise<{ alt: ZugAlt | null; ohne006: boolean; fehler: boolean; offline: boolean }> {
  const lade = (spalten: string) => sb.from("applications").select(spalten).eq("id", id).maybeSingle();
  // jobs(status): offline = verknüpfte Stelle geschlossen; ohne job_id nie offline.
  let { data, error } = await lade("status,runde,ergebnis,beworben_am,jobs(status)");
  const ohne006 = spaltenFehlen(error);
  if (ohne006) ({ data, error } = await lade("status,ergebnis,beworben_am,jobs(status)"));
  const z = data as (Partial<ZugAlt> & { jobs?: { status?: string } | null }) | null;
  return { alt: z && istStatus(z.status) ? { status: z.status, runde: z.runde ?? null, ergebnis: z.ergebnis ?? null, beworben_am: z.beworben_am ?? null } : null, ohne006, fehler: !!error, offline: z?.jobs?.status === "geschlossen" };
}

// "Diese Woche": offene Bewerbungen mit Schritt, Terminen und Erinnerungen (Migration 032; fehlt sie, entfallen die Erinnerungen).
export async function ladeWoche(sb: SupabaseClient) {
  const lade = (neu: boolean) => sb.from("applications")
    .select(`id,firma,status,naechster_schritt,naechster_schritt_faellig,${neu ? "titel,beworben_am,nachfass_erledigt_am,angebot_antwort_bis,contacts(name,anrede,art)," : ""}interviews(datum,aufgabe,aufgabe_frist)`)
    .neq("status", "abgeschlossen").limit(500);
  // Einstellungen hängen nicht von den Bewerbungen ab: gleichzeitig laden (bei fehlender 032 ungenutzt, harmlos).
  const [erste, es] = await Promise.all([lade(true), sb.from("erinnerung_einstellungen").select("nachfass_an,nachfass_tage").limit(1)]);
  let { data, error } = erste;
  const ohne032 = spaltenFehlen(error);
  if (ohne032) ({ data, error } = await lade(false));
  if (error) { console.error("ladeWoche:", error.message); return { zeilen: [], einstellung: null, fehler: LADEFEHLER }; }
  const zeilen = (data ?? []) as unknown as (Parameters<typeof wochenListe>[0][number])[];
  if (ohne032) { console.error("ladeWoche: Migration 032 offen, keine Erinnerungen."); return { zeilen, einstellung: null, fehler: undefined }; }
  const beworben = zeilen.filter((z) => z.status === "beworben").map((z) => z.id);
  const ev = await inChunks<Ereignis & { application_id: string }>(sb, "application_events", "application_id,datum,neuer_status", beworben);
  if (ev.error) { console.error("ladeWoche Verlauf:", ev.error.message); return { zeilen: [], einstellung: null, fehler: LADEFEHLER }; }
  for (const z of zeilen) z.ereignisse = ev.zeilen.filter((e) => e.application_id === z.id);
  // Einstellungen nicht lesbar: lieber kein Nachfassen als eines gegen den Willen des Nutzers.
  if (es.error) console.error("ladeWoche Einstellungen:", es.error.message);
  const einstellung = es.error ? { nachfass_an: false, nachfass_tage: 30 } : ((es.data?.[0] as { nachfass_an: boolean; nachfass_tage: number } | undefined) ?? null);
  return { zeilen, einstellung, fehler: undefined };
}

// Auswertung: alle Bewerbungen samt Statusverlauf.
export async function ladeAuswertung(sb: SupabaseClient) {
  const { data, error } = await sb.from("applications")
    .select("status,ergebnis,beworben_am,erstellt_am,events:application_events(datum,neuer_status)").limit(2000);
  if (error) { console.error("ladeAuswertung:", error.message); return { zeilen: [], fehler: LADEFEHLER }; }
  return { zeilen: (data ?? []) as unknown as Parameters<typeof kennzahlen>[0], fehler: undefined };
}

// Meine Bewerbungen: Zusatzangaben nur für die gewählte Bewerbung (eine Abfrage samt Personen und Interviews).
export type Detail = {
  standort: string | null; praesenzmodell: string | null; link: string | null; job_id: string | null;
  naechster_schritt: string | null; naechster_schritt_faellig: string | null;
  personen: { name: string | null; rolle: string | null }[]; interviews: { datum: string | null; format: string | null }[];
};
export async function ladeDetail(sb: SupabaseClient, id: string): Promise<Detail | null> {
  const { data, error } = await sb.from("applications")
    .select("standort,praesenzmodell,link,job_id,naechster_schritt,naechster_schritt_faellig,personen:contacts(name,rolle),interviews(datum,format)")
    .eq("id", id).maybeSingle();
  if (error || !data) { if (error) console.error("ladeDetail:", error.message); return null; }
  const d = data as unknown as Detail;
  return { ...d, personen: d.personen ?? [], interviews: [...(d.interviews ?? [])].sort((a, b) => (a.datum ?? "").localeCompare(b.datum ?? "")) };
}

// Liste und Detail der gewählten Bewerbung: die Kennung aus der Adresse ist vorab bekannt, also beide gleichzeitig laden.
// Gehört sie nicht zur Liste (oder fehlt sie), gilt wie bisher die Vorauswahl; deren Detail wird dann nachgeladen.
export async function ladeKartenMitDetail(sb: SupabaseClient, f: TabellenFilter & { archiv: boolean }, id: string | undefined) {
  const [liste, vorab] = await Promise.all([ladeKarten(sb, f), id && istUuid(id) ? ladeDetail(sb, id) : null]);
  const gewaehlt = vorauswahl(liste.karten, id);
  const detail = !gewaehlt ? null : gewaehlt.id === id ? vorab : await ladeDetail(sb, gewaehlt.id);
  return { ...liste, gewaehlt, detail };
}
