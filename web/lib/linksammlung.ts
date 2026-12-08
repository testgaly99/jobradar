export type Markierung = 'neu' | 'unsicher' | null;

export function markierung(
  link: { id: number; neue_ausgabe_seit: string | null; neue_ausgabe_jahr: number | null },
  ausgaben: { liste_id: string; veroeffentlicht_am: string }[],
): Markierung {
  const seit = link.neue_ausgabe_seit;
  if (!seit || ausgaben.some(a =>
    a.liste_id === 'hand-link-' + link.id && a.veroeffentlicht_am >= seit)) return null;
  return link.neue_ausgabe_jahr === null ? 'unsicher' : 'neu';
}
