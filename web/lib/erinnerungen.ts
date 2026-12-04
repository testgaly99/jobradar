// Fälligkeit der Erinnerungen (Nachfassen, Antwortfrist). Gleiche Regel wie scraper/erinnerungen_faellig.py;
// beide prüfen tests/fixtures/erinnerungen.json. Daten sind "YYYY-MM-DD".
import { tagePlus } from "./filter.ts";
import { tagVon, tageZwischen } from "./karte.ts";
import { anredeText } from "./anschreiben.ts";
import type { SupabaseClient } from "@supabase/supabase-js";

export type Einstellung = { nachfass_an: boolean; nachfass_tage: number };
const STANDARD: Einstellung = { nachfass_an: true, nachfass_tage: 30 };
const VORSCHAU = 7; // wie "Diese Woche fällig"

// Letzter Wechsel auf "beworben"; ohne Ereignis das Bewerbungsdatum; sonst null (Altbestand → keine Erinnerung).
export function beworbenSeit(ereignisse: { datum: string; neuer_status: string | null }[], beworben_am: string | null): string | null {
  const tage = ereignisse.filter((e) => e.neuer_status === "beworben").map((e) => tagVon(e.datum)).sort();
  return tage.at(-1) ?? beworben_am;
}

export function nachfassFaellig(a: { status: string; beworben_seit: string | null; nachfass_erledigt_am: string | null }, e: Einstellung | null, heute: string): { datum: string; tage: number } | null {
  const { nachfass_an, nachfass_tage } = e ?? STANDARD;
  if (!nachfass_an || a.status !== "beworben" || a.nachfass_erledigt_am || !a.beworben_seit) return null;
  const datum = tagePlus(a.beworben_seit, nachfass_tage);
  return datum <= tagePlus(heute, VORSCHAU) ? { datum, tage: tageZwischen(a.beworben_seit, heute) } : null;
}

export function antwortfristFaellig(a: { status: string; angebot_antwort_bis: string | null }, heute: string): { datum: string; frist: string } | null {
  if (a.status !== "angebot" || !a.angebot_antwort_bis) return null;
  const datum = tagePlus(a.angebot_antwort_bis, -2);
  return datum <= tagePlus(heute, VORSCHAU) ? { datum, frist: a.angebot_antwort_bis } : null;
}

// Konto → Erinnerungen (Q219/Q220): Häkchen an/aus, 7–90 Tage.
export function leseEinstellung(form: FormData): Einstellung | { fehler: string } {
  const tage = String(form.get("nachfass_tage") ?? "").trim();
  if (!/^\d{1,2}$/.test(tage) || +tage < 7 || +tage > 90) return { fehler: "Bitte 7 bis 90 Tage." };
  return { nachfass_an: form.get("nachfass_an") === "on", nachfass_tage: +tage };
}

// „Erledigt“ beim Nachfassen: nur eigene (RLS), nur solange noch „beworben“; 0 Zeilen = nichts geändert.
export async function nachfassErledigtMit(sb: SupabaseClient, id: string, heute: string): Promise<{ ok: true } | { fehler: string }> {
  if (!id) return { fehler: "Bewerbung nicht gefunden." };
  const { data, error } = await sb.from("applications").update({ nachfass_erledigt_am: heute })
    .eq("id", id).eq("status", "beworben").is("nachfass_erledigt_am", null).select("id");
  if (error) return { fehler: "Das hat leider nicht geklappt. Bitte versuche es erneut." };
  return data?.length ? { ok: true } : { fehler: "Bewerbung nicht gefunden oder schon erledigt." };
}

// „Mail mit Claude“ (Q218): öffnet das eigene claude.ai mit Firma, Stelle, Datum und Anrede; nichts erfinden.
export function nachfassAuftrag(o: { firma: string; stelle: string; beworben_seit: string | null; kontakt: { name: string | null; anrede: string | null } | null }): string {
  const datum = o.beworben_seit ? `${o.beworben_seit.slice(8, 10)}.${o.beworben_seit.slice(5, 7)}.${o.beworben_seit.slice(0, 4)}` : "unbekannt";
  const text = "Schreibe mir eine kurze, höfliche Nachfass-Mail auf Deutsch zu meiner Bewerbung. Frag freundlich nach dem Stand. " +
    "Bleib sachlich und erfinde nichts über mich oder die Firma.\n\n" +
    `Firma: ${o.firma || "unbekannt"}\nStelle: ${o.stelle || "unbekannt"}\nBeworben am: ${datum}\n` +
    `Anrede: ${anredeText(o.kontakt?.anrede ?? null, o.kontakt?.name ?? null)}`;
  return `https://claude.ai/new?q=${encodeURIComponent(text)}`;
}
