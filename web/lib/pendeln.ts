export type Pendelzeit = {
  minuten: number | null;
  umstiege: number | null;
  ungefaehr: boolean;
  stadt: string | null;
};

function minutenVon(p: Pendelzeit | null): number | null {
  const m = p?.minuten;
  return m != null && Number.isInteger(m) && m >= 0 && m <= 180 ? m : null;
}

export function pendelText(p: Pendelzeit | null, remote: boolean): string | null {
  if (remote) return null;
  const m = minutenVon(p);
  if (m === null || !p) return 'Pendelzeit unbekannt';
  const u = p.umstiege;
  const umstiege = u !== null && Number.isInteger(u) && u >= 0 ? ` · ${u} ${u === 1 ? 'Umstieg' : 'Umstiege'}` : '';
  const text = p.ungefaehr ? `ca. ${m} Min.` : `🚆 ${m} Min.${umstiege}`;
  return text + (p.stadt ? ` nach ${p.stadt}` : '');
}

export function passtPendelFilter(p: Pendelzeit | null, max: number | null, nurBekannt: boolean, remote = false): boolean {
  if (remote) return true; // Remote-Stellen haben keine Pendelzeit und bleiben immer sichtbar
  const m = minutenVon(p);
  return m === null ? !nurBekannt : max === null || m <= max;
}
