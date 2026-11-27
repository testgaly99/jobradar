export type Firma = { name: string; whitelist: boolean | null };

// Angehakte zuerst, dann alphabetisch (deutsche Regeln, Groß/Klein egal).
export function sortiereFirmen(firmen: Firma[]): Firma[] {
  return [...firmen].sort((a, b) => Number(!!b.whitelist) - Number(!!a.whitelist) || a.name.localeCompare(b.name, "de", { sensitivity: "base" }));
}

// Teilstring-Suche ohne Beachtung der Groß-/Kleinschreibung; leere Suche trifft alles.
export function passt(name: string, suche: string): boolean {
  const s = suche.trim().toLocaleLowerCase("de");
  return !s || name.toLocaleLowerCase("de").includes(s);
}
