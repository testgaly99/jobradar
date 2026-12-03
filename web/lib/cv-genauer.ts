import { chromeLaden, chromeStatus, pruefeGrenzfaelle, type GrenzBelege } from "./cv-chrome.ts";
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

export const RUECKFRAGE_TEXT = "Chrome lädt dafür einmalig Gemini Nano herunter, ein KI-Modell von Google. Es wird von Chrome auf diesem Computer gespeichert "
  + "(nicht bei jobradar) und steht danach allen Websites in Chrome zur Verfügung. Der Download ist mehrere GB groß; Chrome verlangt dafür etwa 22 GB freien Speicher. "
  + "Dein CV bleibt auf deinem Gerät – die KI prüft nur hier im Browser. Ohne diese KI siehst du Grün und Gelb, aber kein Rot.";

// Der erste Klick zeigt nur die Rückfrage; erst "Jetzt laden" ruft das auf (und ist die Nutzergeste), "Abbrechen" tut nichts.
export async function nachRueckfrage(entscheidung: "laden" | "abbrechen", fortschritt: (anteil: number) => void): Promise<boolean | null> {
  return entscheidung === "laden" ? chromeLaden(fortschritt) : null;
}

export const NANO_MEHR = {
  titel: "Was Gemini Nano sonst kann",
  einleitung: "Gemini Nano gehört zu Chrome, nicht zu jobradar. Hast du es einmal geladen, können auch andere Websites und Erweiterungen es nutzen – direkt auf deinem Computer, ohne deine Texte an einen Server zu schicken:",
  punkte: [
    "Texte zusammenfassen – zum Beispiel lange Artikel, Gesprächsverläufe oder Bewertungen in Stichpunkten.",
    "Texte schreiben und umformulieren – etwa eine Mail höflicher oder kürzer machen (noch in der Testphase).",
    "Korrekturlesen – Rechtschreibung, Grammatik und Zeichensetzung prüfen (noch in der Testphase).",
    "Freie Fragen an die KI – so nutzt jobradar sie für die unsicheren Punkte deines Abgleichs.",
  ],
  schluss: "Ob du außerhalb von jobradar etwas davon hast, hängt davon ab, ob andere Websites diese Funktionen anbieten – bisher tun das noch wenige. Das Modell hat je nach Computer etwa 2 bis 4 Milliarden Parameter und belegt rund 1,5 bis 4 GB. Fällt der freie Speicher unter 10 GB, löscht Chrome es automatisch wieder.",
};
