import type { Abgleich } from './cv-ergebnis';

// Firmen, deren Nutzungsbedingungen die Wiedergabe der Anzeige verbieten (Kopierklausel): Titel, Ort, Link, Steckbrief,
// Zusammenfassung und eine Ergebnis-Zählung ja, den Anzeigentext nie. Der Server liefert ihn dann gar nicht erst aus.
// shortcut: Liste im Code statt Merkmal je Firma; Spalte companies.volltext (Migration 047) erst bei einer zweiten Firma mit Kopierklausel.
const HOSTS = ['careers.microsoft.com'];

export function ohneVolltext(url: string | null | undefined): boolean {
  let host: string;
  try { host = new URL(url ?? '').hostname.toLowerCase().replace(/\.$/, ''); } catch { return false; }
  return HOSTS.some((h) => host === h || host.endsWith('.' + h));
}

export type Zaehlung = { name: string; gruen: number; gelb: number; rot: number };

// Nur Zahlen je Lebenslauf (grau = „wird noch geprüft“ zählt als gelb); keine Anforderungssätze, Belege oder Begründungen.
export function zaehleAbgleich(a: Abgleich | null | undefined): Zaehlung[] {
  if (a?.zustand !== 'fertig') return [];
  return a.spalten.map((s) => {
    const farben = Object.values(s.markierungen).map((m) => m.farbe);
    const n = (f: string) => farben.filter((x) => x === f).length;
    return { name: s.cv.name, gruen: n('gruen'), gelb: n('gelb') + n('grau'), rot: n('rot') };
  });
}
