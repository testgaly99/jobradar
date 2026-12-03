// Fälligkeit der Erinnerungen (Nachfassen, Antwortfrist). Gleiche Regel wie scraper/erinnerungen_faellig.py;
// beide prüfen tests/fixtures/erinnerungen.json. Daten sind "YYYY-MM-DD".
import { tagePlus } from "./filter.ts";
import { tagVon, tageZwischen } from "./karte.ts";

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
