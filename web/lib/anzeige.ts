// Reine Helfer für die gegliederte Stellenanzeige (keine Next-Importe, damit testbar).
export type Anzeigenteil = { titel: string; punkte: string[] };
export type Segment = { text: string; treffer: boolean };

const maskiere = (s: string) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");

// Zerlegt text in Segmente; treffer=true für Wortanfänge (und ganze Wörter) aus begriffe (ohne Groß/Klein, Unicode-sicher, \b taugt für ä/ö/ü nicht).
export function markiere(text: string, begriffe: string[]): Segment[] {
  const liste = [...new Set(begriffe.map((b) => b.trim()).filter(Boolean))].sort((a, b) => b.length - a.length);
  if (!liste.length || !text) return text ? [{ text, treffer: false }] : [];
  const re = new RegExp(`(?<![\\p{L}\\p{N}])(?:${liste.map(maskiere).join("|")})`, "giu");
  const out: Segment[] = [];
  let pos = 0;
  for (const m of text.matchAll(re)) {
    if (m.index > pos) out.push({ text: text.slice(pos, m.index), treffer: false });
    out.push({ text: m[0], treffer: true });
    pos = m.index + m[0].length;
  }
  if (pos < text.length) out.push({ text: text.slice(pos), treffer: false });
  return out;
}

// Wie viele der Begriffe kommen im Text vor?
export const zaehleTreffer = (text: string, begriffe: string[]): number =>
  [...new Set(begriffe.map((b) => b.trim()).filter(Boolean))].filter((b) => markiere(text, [b]).some((s) => s.treffer)).length;

// jsonb aus der Datenbank prüfen: nur Form [{titel, punkte[]}], sonst null (dann Rückfall auf den Text).
export function leseAbschnitte(x: unknown): Anzeigenteil[] | null {
  if (!Array.isArray(x)) return null;
  const teile = x.flatMap((a): Anzeigenteil[] => {
    if (!a || typeof a !== "object") return [];
    const { titel, punkte } = a as Record<string, unknown>;
    const p = Array.isArray(punkte) ? punkte.filter((s): s is string => typeof s === "string" && s.trim() !== "") : [];
    return typeof titel === "string" && p.length ? [{ titel, punkte: p }] : [];
  });
  return teile.length ? teile : null;
}

// Die Texte, die als einzelne Punkte angezeigt werden (Abschnittspunkte, sonst Absätze des Fließtexts); Grundlage für die Bedeutungssuche.
export const anzeigePunkte = (abschnitte: Anzeigenteil[] | null, text: string | null): string[] =>
  abschnitte?.length ? abschnitte.flatMap((a) => a.punkte) : (text ?? "").split(/\n\s*\n|\n/).map((s) => s.trim()).filter(Boolean);

// Quelle der Anzeige in der Bewerbung: Text der verknüpften Stelle, sonst Rückfall auf den Snapshot der Bewerbung.
export function waehleAnzeige(
  job: { text?: unknown; abschnitte?: unknown } | null | undefined,
  snap: { text?: unknown; abschnitte?: unknown },
): { abschnitte: Anzeigenteil[] | null; text: string; quelle: "stelle" | "snapshot" | "leer" } {
  const t = (x: unknown) => (typeof x === "string" ? x : "");
  const ja = leseAbschnitte(job?.abschnitte);
  if (ja || t(job?.text).trim()) return { abschnitte: ja, text: t(job?.text), quelle: "stelle" };
  const sa = leseAbschnitte(snap.abschnitte);
  if (sa || t(snap.text).trim()) return { abschnitte: sa, text: t(snap.text), quelle: "snapshot" };
  return { abschnitte: null, text: "", quelle: "leer" };
}

// Anzeigentext einer Stelle: nicht leerer text, sonst die Abschnitte im Format von Python als_text (je Zeile Titel/Punkt, Abschnitte durch Leerzeile).
export function jobText(job: { text?: unknown; abschnitte?: unknown }): string {
  if (typeof job.text === "string" && job.text.length > 0) return job.text;
  if (!Array.isArray(job.abschnitte)) return "";
  const str = (x: unknown) => (typeof x === "string" ? x : "");
  return job.abschnitte
    .map((a) => {
      if (!a || typeof a !== "object") return "";
      const { titel, punkte } = a as Record<string, unknown>;
      return [str(titel), ...(Array.isArray(punkte) ? punkte.map(str) : [])].filter((_, i) => i > 0 || str(titel)).join("\n");
    })
    .filter(Boolean)
    .join("\n\n");
}

// Hinweiszeile, wenn der Anzeigentext der Stelle aus Platzgründen gekürzt wurde (Design 6.7); sonst null.
export function anzeigeHinweis(gekuerztAm: string | null, quelle: "stelle" | "snapshot" | "leer"): string | null {
  if (!gekuerztAm || quelle === "stelle") return null;
  return "Anzeigentext aus Platzgründen nicht gespeichert – bitte die Original-Anzeige öffnen." + (quelle === "snapshot" ? " Angezeigt wird deine gespeicherte Fassung." : "");
}
