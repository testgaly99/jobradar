import regelnStandard from "./cv-regeln.json" with { type: "json" };
import type { Anforderung } from "./cv-ergebnis.ts";

export type Profilaussage = { aussage: string; beleg: string };
export type Bewertung = { id: string; stufe: "sicher" | "nicht_belegt" | "grenzfall"; beleg: string | null; wert: number };
type Regeln = Pick<typeof regelnStandard, "oben" | "unten" | "fachbegriff" | "verneinung">;

// JavaScript \b erfasst keine Unicode-Buchstaben und -Zahlen. Python re verwendet beides als Wortzeichen.
const WORTZEICHEN = "[\\p{L}\\p{N}_]";
const WORTGRENZE = `(?:(?<!${WORTZEICHEN})(?=${WORTZEICHEN})|(?<=${WORTZEICHEN})(?!${WORTZEICHEN}))`;

export function fachbegriffe(text: string, regeln: Pick<Regeln, "fachbegriff"> = regelnStandard): string[] {
  const muster = new RegExp(regeln.fachbegriff.replaceAll("\\b", WORTGRENZE), "gu");
  return [...new Set(text.match(muster))];
}

// Haltung/Bereitschaft (Q464): kann man zusagen, braucht keinen CV-Beleg; nicht, wenn zugleich Fachliches verlangt wird.
export function zusagbar(text: string): boolean {
  const t = text.toLowerCase();
  return new RegExp(regelnStandard.zusagbar, "u").test(t) && !new RegExp(regelnStandard.zusagbar_nicht, "u").test(t);
}

function verneint(text: string, regeln: Regeln): string[] {
  // Python re.I erkennt zusätzlich I mit/ohne Punkt und das lange s als ASCII-Varianten.
  const vergleich = text.replace(/[İı]/gu, "i").replace(/ſ/gu, "s");
  return regeln.verneinung.filter((wort) => {
    const literal = wort.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    return new RegExp(`(?<!${WORTZEICHEN})${literal}(?!${WORTZEICHEN})`, "iu").test(vergleich);
  });
}

function runde(wert: number): number {
  // Exakt darstellbare Halbwerte bei vier Nachkommastellen sind ungerade Vielfache von 1/32.
  // An diesen Stellen wählt Python die gerade letzte Ziffer.
  if (Math.abs(wert * 32) % 2 === 1) return Math.round(wert * 5000) / 5000;
  return Number(wert.toFixed(4));
}

export function bewerte(anforderungen: readonly Pick<Anforderung, "id" | "text">[], profil: readonly Profilaussage[],
  aehnlich: readonly (readonly number[])[], regeln: Regeln = regelnStandard): Bewertung[] {
  return anforderungen.slice(0, aehnlich.length).map(({ id, text }, index) => {
    const zeile = aehnlich[index];
    if (!profil.length || !zeile.length) return { id, stufe: "nicht_belegt", beleg: null, wert: 0 };

    let beste = 0;
    for (let j = 1; j < zeile.length; j++) {
      if (zeile[j] > zeile[beste]) beste = j;
    }
    const wert = zeile[beste];
    if (wert < regeln.unten) return { id, stufe: "nicht_belegt", beleg: null, wert: runde(wert) };

    const { beleg } = profil[beste];
    const belegKlein = beleg.toLowerCase();
    const verneinungen = new Set(verneint(text, regeln));
    const sicher = wert >= regeln.oben
      && fachbegriffe(text, regeln).every((wort) => belegKlein.includes(wort.toLowerCase()))
      && verneint(beleg, regeln).every((wort) => verneinungen.has(wort));
    return { id, stufe: sicher ? "sicher" : "grenzfall", beleg, wert: runde(wert) };
  });
}

export function waehle(bewertungen: Record<string, readonly Bewertung[]>,
  anforderungen: readonly (Pick<Anforderung, "id"> & Partial<Pick<Anforderung, "muss">>)[], standardId?: string | null): string[] {
  const muss = new Map(anforderungen.map((a) => [a.id, a.muss ?? true]));
  const rang = Object.entries(bewertungen).map(([id, liste]) => {
    let sichereMuss = 0;
    let sichereSoll = 0;
    for (const bewertung of liste) {
      if (bewertung.stufe !== "sicher") continue;
      if (muss.get(bewertung.id) === false) sichereSoll++;
      else sichereMuss++;
    }
    return { id, sichereMuss, sichereSoll };
  }).sort((a, b) => b.sichereMuss - a.sichereMuss || b.sichereSoll - a.sichereSoll
    || Number(b.id === standardId) - Number(a.id === standardId));

  const [erste, zweite] = rang;
  if (!erste) return [];
  if (zweite && erste.sichereMuss - zweite.sichereMuss <= 1) return [erste.id, zweite.id];
  return [erste.id];
}
