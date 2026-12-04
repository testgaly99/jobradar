// Welche Kästen die Bewerbungsansicht zeigt (rein, keine Next-Importe, damit testbar).
import { FELDER } from "./bewerbung.ts";

export type Kasten = "kopf" | "ablauf" | "vorbereiten" | "einschaetzung" | "kontakte" | "bewerbung" | "interviews" | "angebot" | "ergebnis" | "verlauf";
const REIHE: Kasten[] = ["kopf", "ablauf", "vorbereiten", "einschaetzung", "kontakte", "bewerbung", "interviews", "angebot", "ergebnis", "verlauf"];

// Felder je Kasten (nur die, die „gefüllt bleibt sichtbar“ auslösen).
const FELD_KASTEN: Partial<Record<Kasten, string[]>> = {
  bewerbung: [...Object.keys(FELDER.bewerbung), "anschreiben_dokument_id", "gehalt_wunsch"],
  angebot: ["angebot_fix", "angebot_variabel", "angebot_urlaub", "angebot_benefits", "angebot_antwort_bis", ...Object.keys(FELDER.rahmen)],
  ergebnis: Object.keys(FELDER.ergebnis),
};
// Status, in dem ein Kasten von selbst erscheint.
const STATUS_KASTEN: Partial<Record<Kasten, string>> = { vorbereiten: "gemerkt", bewerbung: "beworben", interviews: "im_gespraech", angebot: "angebot", ergebnis: "abgeschlossen" };
const IMMER: Kasten[] = ["kopf", "ablauf", "einschaetzung", "kontakte", "verlauf"];

const gefuellt = (x: unknown) => x !== null && x !== undefined && x !== "" && !(Array.isArray(x) && x.length === 0);

export function sichtbareKaesten(
  status: string, _ergebnis: string | null, zeile: Record<string, unknown>, alle: boolean,
  anzahl: { kontakte: number; interviews: number; anlagen: number },
): Kasten[] {
  const mehr: Partial<Record<Kasten, number>> = { interviews: anzahl.interviews, bewerbung: anzahl.anlagen };
  return REIHE.filter((k) =>
    alle || IMMER.includes(k) || STATUS_KASTEN[k] === status || (mehr[k] ?? 0) > 0 || (FELD_KASTEN[k] ?? []).some((f) => gefuellt(zeile[f])));
}

export function ergebnisFelder(ergebnis: string | null, zeile: Record<string, unknown> = {}): string[] {
  const passend = ergebnis === "absage" ? ["absagegrund", "feedback"] : ergebnis === "zurueckgezogen" ? ["rueckzug_grund"] : ["feedback"];
  // Gefülltes bleibt sichtbar: ein nicht gezeigtes Feld würde beim Speichern geleert (parseAbschnitt setzt null).
  return ["ergebnis", "absagegrund", "feedback", "rueckzug_grund"].filter((f) => f === "ergebnis" || passend.includes(f) || gefuellt(zeile[f]));
}

// Bekannte Stelle (Merken aus der Stellenliste): Stellendaten als Text; ohne Stelle als Eingabefelder.
export const stelleAlsText = (zeile: { job_id: string | null }): boolean => !!zeile.job_id;
