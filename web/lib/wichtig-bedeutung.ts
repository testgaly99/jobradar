import { markiere } from "./anzeige.ts";

export type WichtigTreffer = { punkt: string; begriff: string };
export function wichtigTreffer(aehnlich: number[][], begriffe: string[], punkte: string[], schwelle: number): WichtigTreffer[] {
  const treffer: WichtigTreffer[] = [];
  const gesehen = new Set<string>();
  for (const [j, punkt] of punkte.entries()) {
    // Wörtlich hervorgehobene Punkte behalten ihre bestehende Darstellung.
    if (markiere(punkt, begriffe).some((s) => s.treffer)) continue;
    for (const [i, roh] of begriffe.entries()) {
      const begriff = roh.trim();
      const wert = aehnlich[i]?.[j];
      const schluessel = JSON.stringify([punkt, begriff]);
      if (begriff && Number.isFinite(wert) && wert >= schwelle && !gesehen.has(schluessel)) {
        gesehen.add(schluessel); treffer.push({ punkt, begriff });
      }
    }
  }
  return treffer;
}

export function wichtigeAnzahl(text: string, begriffe: string[], treffer: WichtigTreffer[]): number {
  return [...new Set(begriffe.map((b) => b.trim()).filter(Boolean))].filter((begriff) =>
    markiere(text, [begriff]).some((s) => s.treffer) || treffer.some((t) => t.begriff === begriff)).length;
}
