import type { Anforderung } from "./cv-ergebnis.ts";
import { aehnlichkeit, type einbetten } from "./cv-modell.ts";
import regeln from "./cv-regeln.json" with { type: "json" };
import { saetze } from "./cv-saetze.ts";
import { bewerte, waehle, type Bewertung } from "./cv-stufe1.ts";
import { wichtigTreffer, type WichtigTreffer } from "./wichtig-bedeutung.ts";

export type CvEingabe = { id: string; text: string; hash: string; standard: boolean };
export type CvBewertungen = Record<string, Bewertung[]>;
type Kennung = { anfrageId?: number };
type WorkerFehler = { art: "fehler"; grund: string };
export type AbgleichAnfrage = { art: "abgleich"; anforderungen: Anforderung[]; cvs: CvEingabe[] } & Kennung;
export type AbgleichAntwort = ({ art: "fertig"; bewertungen: CvBewertungen; empfohlen: string[] } | WorkerFehler) & Kennung;
export type WichtigAnfrage = { art: "wichtig"; begriffe: string[]; punkte: string[] } & Kennung;
export type WichtigAntwort = ({ art: "wichtig-fertig"; treffer: WichtigTreffer[] } | WorkerFehler) & Kennung;
export type WorkerAnfrage = AbgleichAnfrage | WichtigAnfrage;
export type WorkerAntwort = AbgleichAntwort | WichtigAntwort;

const FEHLER = { art: "fehler", grund: "Abgleich nicht möglich." } as const;

export async function abgleichImWorker(anfrage: AbgleichAnfrage, vektorenFuer: typeof einbetten): Promise<AbgleichAntwort> {
  const { anforderungen, cvs, anfrageId } = anfrage;
  const kennung = anfrageId === undefined ? {} : { anfrageId };
  try {
    const profile = cvs.map((cv) => ({ cv, profil: saetze(cv.text).map((beleg) => ({ aussage: beleg, beleg })) }))
      .filter(({ profil }) => profil.length > 0);
    if (!anforderungen.length || !profile.length) return { ...FEHLER, ...kennung };

    const fragen = await vektorenFuer(anforderungen.map(({ text }) => text), "query");
    const ergebnisse: [string, Bewertung[]][] = [];
    for (const { cv, profil } of profile) {
      const belege = await vektorenFuer(profil.map(({ aussage }) => aussage), "passage");
      const aehnlich = fragen.map((frage) => belege.map((beleg) => aehnlichkeit(frage, beleg)));
      ergebnisse.push([cv.id, bewerte(anforderungen, profil, aehnlich)]);
    }
    const bewertungen = Object.fromEntries(ergebnisse);
    const standardId = profile.find(({ cv }) => cv.standard)?.cv.id;
    return { art: "fertig", bewertungen, empfohlen: waehle(bewertungen, anforderungen, standardId), ...kennung };
  } catch {
    return { ...FEHLER, ...kennung };
  }
}

export async function wichtigImWorker(anfrage: WichtigAnfrage, vektorenFuer: typeof einbetten): Promise<WichtigAntwort> {
  const { punkte, anfrageId } = anfrage;
  const kennung = anfrageId === undefined ? {} : { anfrageId };
  const begriffe = anfrage.begriffe.map((begriff) => begriff.trim()).filter(Boolean);
  if (!begriffe.length || !punkte.length) return { art: "wichtig-fertig", treffer: [], ...kennung };

  try {
    const fragen = await vektorenFuer(begriffe, "query");
    const belege = await vektorenFuer(punkte, "passage");
    const aehnlich = fragen.map((frage) => belege.map((beleg) => aehnlichkeit(frage, beleg)));
    return { art: "wichtig-fertig", treffer: wichtigTreffer(aehnlich, begriffe, punkte, regeln.wichtig_schwelle), ...kennung };
  } catch {
    return { ...FEHLER, ...kennung };
  }
}
