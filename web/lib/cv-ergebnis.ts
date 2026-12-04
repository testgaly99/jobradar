// Plan 6a, Task 5: gespeichertes CV-Abgleich-Ergebnis prüfen und je Anzeigenpunkt eine Markierung bilden.
// Reine Funktionen ohne Datenbank; die Stellen- und Bewerbungsseite reichen nur eigene Ergebnisse herein.
import regeln from "./cv-regeln.json" with { type: "json" };

export type Eintrag = { farbe: "gruen" | "gelb" | "rot"; grund: string; beleg: string | null; begruendung: string };
export type Ergebnis = {
  weg?: string;
  empfohlen: string[];
  anforderungs_hash: string;
  cv_hashes: Record<string, string>;
  anforderungen: { id: string; je_cv: Record<string, Eintrag> }[];
};
export type Anforderung = { id: string; text: string; muss: boolean };
// "grau": Schätzung ohne KI, Claude prüft noch (Q465); gespeichert bleibt gelb.
export type Markierung = { farbe: Eintrag["farbe"] | "grau"; label: string; beleg: string | null; begruendung: string; cvName: string };

export const LABEL = {
  gruen: "belegt",
  uebertragbar: "übertragbar",
  zusagbar: "kannst du zusagen",
  wird_geprueft: "wird noch geprüft",
  teilweise: "teilweise",
  nicht_belegt: "noch nicht belegt",
  nicht_pruefbar: "konnte nicht geprüft werden",
  nicht_automatisch: "nicht automatisch prüfbar",
  rot: "nicht erfüllt",
} as const;

// Gültig nur, wenn Anzeige und alle CV-Fassungen noch dieselben sind (A11); eine neue oder entfernte CV-Version
// ändert die Vergleichsgrundlage ebenfalls.
export function gueltig(ergebnis: Ergebnis | null | undefined, anforderungsHash: string | null | undefined,
  cvHashes: Record<string, string>): boolean {
  if (!ergebnis || !anforderungsHash || ergebnis.anforderungs_hash !== anforderungsHash) return false;
  const nacht = ergebnis.weg === "claude" || ergebnis.weg === "schaetzung";
  if (nacht && ergebnis.cv_hashes?.__profil_fassung !== regeln.profil_fassung) return false;
  const a = Object.keys(ergebnis.cv_hashes ?? {}).filter((id) => !nacht || id !== "__profil_fassung"), b = Object.keys(cvHashes);
  return a.length === b.length && b.every((id) => ergebnis.cv_hashes[id] === cvHashes[id]);
}

// Nur Stufe 1, ohne Prüfung: Nachtschätzung und vorläufiges Admin-Ergebnis sehen gleich aus (blass, „geschätzt“).
export const istGeschaetzt = (weg: string | null | undefined) => weg === "schaetzung" || weg === "browser-vorlaeufig";

function label(e: Eintrag): string {
  if (e.farbe === "gruen") return e.grund === "uebertragbar" ? LABEL.uebertragbar : e.grund === "zusagbar" ? LABEL.zusagbar : LABEL.gruen;
  if (e.farbe === "rot") return LABEL.rot;
  return e.grund === "teilweise" ? LABEL.teilweise : e.grund === "nicht_belegt" ? LABEL.nicht_belegt
    : e.grund === "nicht_automatisch" ? LABEL.nicht_automatisch : LABEL.nicht_pruefbar;
}

// Zuordnung Anzeigenpunkt ↔ Anforderung über exakt gleichen Text (die Liste entsteht aus denselben Punkten).
export function markierung(punkt: string, liste: Anforderung[] | null | undefined, ergebnis: Ergebnis | null | undefined,
  cvId: string, cvName: string): Markierung | null {
  const anforderung = (liste ?? []).find((a) => a.text === punkt);
  const e = anforderung && ergebnis?.anforderungen.find((x) => x.id === anforderung.id)?.je_cv?.[cvId];
  if (!e || !["gruen", "gelb", "rot"].includes(e.farbe)) return null;
  if (e.farbe === "gelb" && istGeschaetzt(ergebnis?.weg)) return { farbe: "grau", label: LABEL.wird_geprueft, beleg: null, begruendung: "", cvName };
  return { farbe: e.farbe, label: label(e), beleg: e.beleg ?? null, begruendung: e.begruendung ?? "", cvName };
}

export type Cv = { id: string; name: string; standard: boolean; hash: string | null };
export type Spalte = { cv: Cv; markierungen: Record<string, Markierung> };
export type Abgleich = { zustand: "kein_abschnitt" } | { zustand: "offen" } | { zustand: "fertig"; spalten: Spalte[]; geschaetzt?: boolean };

// Die Browser-Komponente (Rechnen, Chrome-Angebot, Nachprüfung) gehört zu jedem Block mit CV und Anforderungsabschnitt, auch bei fertigem Ergebnis;
// ob gerechnet wird, entscheidet allein der Server.
export const hatAbgleich = (a: Abgleich | null | undefined) => !!a && a.zustand !== "kein_abschnitt";

// Was Stellen- und Bewerbungsseite zeigen; null = keine CV, dann kein Abgleich-Block.
// Je empfohlener CV eine vollständige Spalte (A7), Standard-CV zuerst.
export function abgleich(liste: Anforderung[] | null | undefined, anforderungsHash: string | null | undefined,
  ergebnis: Ergebnis | null | undefined, cvs: Cv[]): Abgleich | null {
  if (!cvs.length) return null;
  if (Array.isArray(liste) && !liste.length) return { zustand: "kein_abschnitt" };
  const hashes = Object.fromEntries(cvs.filter((c) => c.hash).map((c) => [c.id, c.hash as string]));
  if (!liste || cvs.some((c) => !c.hash) || !gueltig(ergebnis, anforderungsHash, hashes)) return { zustand: "offen" };
  const empfohlen = cvs.filter((c) => ergebnis!.empfohlen.includes(c.id))
    .sort((x, y) => Number(y.standard) - Number(x.standard) || ergebnis!.empfohlen.indexOf(x.id) - ergebnis!.empfohlen.indexOf(y.id));
  if (!empfohlen.length) return { zustand: "offen" };
  return { zustand: "fertig", spalten: empfohlen.map((cv) => ({ cv, markierungen: Object.fromEntries(liste.flatMap((a) => {
    const m = markierung(a.text, liste, ergebnis, cv.id, cv.name);
    return m ? [[a.text, m]] : [];
  })) })) };
}

// Korrigierter CV-Text: Formulare senden \r\n; gespeichert und gehasht wird die bereinigte Fassung.
export const cvTextBereinigen = (t: string) => t.replace(/\r\n?/g, "\n").trim();
