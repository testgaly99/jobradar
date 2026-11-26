import { chromeStatus, pruefeGrenzfaelle, type GrenzBelege } from "./cv-chrome.ts";
import { kannGenauer } from "./cv-browser-daten.ts";
import type { BrowserErgebnis, Gespeichert, RechenCv } from "./cv-ausloeser.ts";
import type { Anforderung } from "./cv-ergebnis.ts";

// Was der Browser für das Nachprüfen offener Grenzfälle braucht (nur Freunde, nur Weg "browser").
export type GrenzDaten = { anforderungen: Anforderung[]; cvs: RechenCv[]; belege: GrenzBelege; vorhanden: Gespeichert };
type Stand = { art: string; cvs?: RechenCv[]; anforderungen?: Anforderung[]; vorhanden?: Gespeichert | null };

// Reine Entscheidung des Servers: Admin nie (er bekommt Claude nachts), sonst nur bei offenen "nicht_automatisch"-Zellen.
export function grenzDatenAus(admin: boolean, s: Stand): GrenzDaten | null {
  if (admin || s.art !== "bereit" || !s.vorhanden || !s.cvs || !s.anforderungen || !kannGenauer(s.vorhanden)) return null;
  const belege: GrenzBelege = {}, offen = new Set<string>();
  for (const a of s.vorhanden.anforderungen) for (const [cv, e] of Object.entries(a.je_cv)) {
    if (e.grund !== "nicht_automatisch") continue;
    offen.add(a.id);
    (belege[cv] ??= []).push({ id: a.id, beleg: e.beleg });
  }
  const cvs = s.cvs.map(({ id, text, hash, standard }) => ({ id, text, hash, standard }));
  return { anforderungen: s.anforderungen.filter((a) => offen.has(a.id)), cvs, belege, vorhanden: s.vorhanden };
}

// Fragt nur bei ladbarem oder schon bereitem Modell den Server; startet nie einen Download (das tut allein der Klick).
export type Angebot = { stufe: "ladbar" | "bereit"; daten: GrenzDaten };
export async function chromeAngebot(vorbereiten: () => Promise<GrenzDaten | null>): Promise<Angebot | null> {
  const stufe = await chromeStatus();
  if (stufe === "nein") return null;
  const daten = await vorbereiten();
  return daten ? { stufe, daten } : null;
}

// Prüft die offenen Zellen mit Chrome und speichert das zusammengeführte Ergebnis über den bestehenden Verbessern-Weg.
export async function genauerPruefen(d: GrenzDaten, speichern: (daten: BrowserErgebnis) => Promise<{ art: string }>): Promise<"fertig" | "fehler"> {
  const texte = Object.fromEntries(d.cvs.map((c) => [c.id, c.text]));
  const neu = await pruefeGrenzfaelle(d.anforderungen, d.belege, texte);
  const v = d.vorhanden;
  const daten: BrowserErgebnis = { weg: "browser", empfohlen: v.empfohlen, anforderungs_hash: v.anforderungs_hash, cv_hashes: v.cv_hashes,
    geprueft: d.cvs.map((c) => c.id), passung_sortwert: null,
    anforderungen: v.anforderungen.map((a) => ({ id: a.id, je_cv: Object.fromEntries(Object.entries(a.je_cv).map(([cv, e]) => {
      const n = e.grund === "nicht_automatisch" ? neu[a.id]?.[cv] : undefined;
      // Konnte Chrome die Zelle nicht beurteilen, bleibt sie offen (später erneut versuchbar).
      return [cv, n && !(n.farbe === "gelb" && n.grund === "nicht_pruefbar") ? n : e];
    })) })) };
  try { return (await speichern(daten)).art === "fehler" ? "fehler" : "fertig"; } catch { return "fehler"; }
}
