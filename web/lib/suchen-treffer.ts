// Paket 4: Der Nachtlauf baut aus einer gespeicherten Suche dieselbe Abfrage wie die Stellen-Seite (app/stellen/page.tsx).
import { leseFilter, type Filter } from "./filter.ts";
import { adresseGueltig, adresseParameter } from "./nutzerfilter.ts";
import { rankingFilter } from "./rankings.ts";
import { deutschWirksam } from "./sprachniveau.ts";

export type Konto = { niveau: string | null; pendelStart: boolean };

// null = Adresse nicht gültig. Sortierung und Seite sind fest: die ID-Menge hängt nicht von der Sortierung ab,
// und stellen_passung kennt mit dem Generalschlüssel keine Passung.
export function sucheFilter(adresse: string, k: Konto): Filter | null {
  const p = adresseGueltig(adresse) ? adresseParameter(adresse) : null;
  if (!p) return null;
  const f = rankingFilter(leseFilter(p), true);
  if (!k.pendelStart) { f.pendel_max = null; f.pendel_bekannt = false; }
  return { ...f, deutsch: deutschWirksam(f.deutsch, k.niveau, true), sort: "neu", seite: 1 };
}
