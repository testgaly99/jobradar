import { gueltig, type Anforderung, type Eintrag, type Ergebnis } from "./cv-ergebnis.ts";
import { zusagbar } from "./cv-stufe1.ts";

export type Ziel = { job_id: string; application_id?: never } | { application_id: string; job_id?: never };
export type Weg = "browser" | "browser-vorlaeufig";
export type BrowserErgebnis = Ergebnis & { weg: Weg; geprueft: string[]; passung_sortwert: number | null };
export type Gespeichert = Ergebnis & { weg: string; id: number; erstellt: string };
export type RechenCv = { id: string; text: string; hash: string; standard: boolean };
type Bewertung = { id: string; stufe: "sicher" | "grenzfall" | "nicht_belegt"; beleg: string | null; wert: number };

export function sollRechnen({ istAdmin, vorhanden, gueltig: aktuell }: {
  istAdmin: boolean; vorhanden: { weg: string } | null; gueltig: boolean;
}): Weg | null {
  // Admin: Nachtlauf (Schätzung/Claude) ist zuständig; der Browser füllt nur die Lücke ganz ohne Ergebnis (Q356).
  if (istAdmin) return vorhanden ? null : "browser-vorlaeufig";
  return aktuell && vorhanden?.weg !== "schaetzung" ? null : "browser";
}

export function auftraegeWaehlen<T extends { schluessel: string; gemerkt: boolean }>(kandidaten: T[], grenze = 20): T[] {
  const gesehen = new Set<string>();
  return kandidaten.toSorted((a, b) => Number(b.gemerkt) - Number(a.gemerkt)).filter((a) => {
    if (gesehen.has(a.schluessel)) return false;
    gesehen.add(a.schluessel); return true;
  }).slice(0, Math.max(0, Math.min(20, grenze)));
}

export type MerkZeile = { id: string; job_id: string | null; erstellt_am: string | null; merk_stufe?: string | null };
// Nach CV-Änderung: „Neu gemerkt“/„Gemerkt“ (fehlende Stufe = gemerkt) vor „Für später“, darin neueste zuerst; höchstens 20.
export function merkAuftraege(zeilen: MerkZeile[], grenze = 20): Ziel[] {
  const neueste = zeilen.toSorted((a, b) => (b.erstellt_am ?? "").localeCompare(a.erstellt_am ?? ""));
  return auftraegeWaehlen(neueste.map((z) => ({ schluessel: z.job_id ?? `bewerbung ${z.id}`, gemerkt: z.merk_stufe !== "spaeter", z })), grenze)
    .map(({ z }): Ziel => z.job_id ? { job_id: z.job_id } : { application_id: z.id });
}

export function ergebnisAusStufe1(anforderungen: Anforderung[], anforderungsHash: string, cvs: RechenCv[],
  bewertungen: Record<string, Bewertung[]>, empfohlen: string[], istAdmin: boolean): BrowserErgebnis {
  const texte = new Map(cvs.map((c) => [c.id, c.text]));
  const versionen = [...new Set(empfohlen)].filter((cv) => texte.has(cv)).slice(0, 2);
  const ergebnis: BrowserErgebnis = {
    weg: istAdmin ? "browser-vorlaeufig" : "browser", empfohlen: versionen, geprueft: cvs.map((c) => c.id),
    anforderungs_hash: anforderungsHash, cv_hashes: Object.fromEntries(cvs.map((c) => [c.id, c.hash])), passung_sortwert: null,
    anforderungen: anforderungen.map((a) => ({ id: a.id, je_cv: Object.fromEntries(versionen.map((cv) => {
      const b = bewertungen[cv]?.find((b) => b.id === a.id);
      let e: Eintrag;
      if (b?.stufe === "sicher" && b.beleg && texte.get(cv)!.includes(b.beleg)) {
        e = { farbe: "gruen", grund: "belegt", beleg: b.beleg, begruendung: "" };
      } else if (zusagbar(a.text)) {  // wie _farbe im Nachtlauf (Q464)
        e = { farbe: "gruen", grund: "zusagbar", beleg: null, begruendung: "kannst du zusagen" };
      } else if (b?.stufe === "nicht_belegt") {
        e = { farbe: "gelb", grund: "nicht_belegt", beleg: null, begruendung: "noch nicht belegt" };
      } else if (istAdmin) {  // wie _farbe/_schaetzen: Grenzfall = gelb nicht_pruefbar, nie rot (Q357)
        e = { farbe: "gelb", grund: "nicht_pruefbar", beleg: null, begruendung: "konnte nicht geprüft werden" };
      } else {
        e = { farbe: "gelb", grund: "nicht_automatisch",
          beleg: b?.beleg && texte.get(cv)!.includes(b.beleg) ? b.beleg : null, begruendung: "nicht automatisch prüfbar" };
      }
      return [cv, e];
    })) })),
  };
  ergebnis.passung_sortwert = passungSortwert(anforderungen, ergebnis);
  return ergebnis;
}

// Wie Python round(): bei genau halbem Abstand zur geraden Ganzzahl.
const geradeRunden = (x: number) => { const n = Math.floor(x), r = x - n; return r > 0.5 || r === 0.5 && n % 2 ? n + 1 : n; };
export function passungSortwert(anforderungen: Anforderung[], ergebnis: Ergebnis): number | null {
  if (!anforderungen.length || !ergebnis.empfohlen.length) return null;
  return Math.min(...ergebnis.empfohlen.map((cv) => {
    let mussRot = 0, gelb = 0, sollRot = 0;
    for (const a of anforderungen) {
      const farbe = ergebnis.anforderungen.find((e) => e.id === a.id)?.je_cv[cv]?.farbe;
      if (farbe === "rot") { if (a.muss !== false) mussRot++; else sollRot++; }
      else if (farbe !== "gruen") gelb++;
    }
    return 1000 * mussRot + geradeRunden((100 * gelb + 150 * sollRot) / anforderungen.length);
  }));
}

type Kontext = { anforderungsHash: string; cvHashes: Record<string, string>; vorhanden: Gespeichert | null };
type Schreibstand = "gespeichert" | "konflikt" | "fehler";
export type SpeicherPort = {
  laden: () => Promise<Kontext | null>;
  einfuegen: (daten: BrowserErgebnis) => Promise<Schreibstand>;
  // Adapter muss ID UND erstellt des gelesenen Datensatzes atomar prüfen; niemals DELETE/Replace.
  ersetzen: (daten: BrowserErgebnis, alt: Gespeichert) => Promise<Schreibstand>;
};
export type SpeicherAntwort = { art: "gespeichert" | "vorhanden"; ergebnis: Gespeichert } | { art: "veraltet" | "fehler" };

export async function browserSpeichernMit(daten: BrowserErgebnis, port: SpeicherPort, verbessern = false): Promise<SpeicherAntwort> {
  try {
    for (let versuch = 0; versuch < 3; versuch++) {
      const stand = await port.laden();
      if (!stand || !gueltig(daten, stand.anforderungsHash, stand.cvHashes)) return { art: "veraltet" };
      const alt = stand.vorhanden;
      if (alt && gueltig(alt, stand.anforderungsHash, stand.cvHashes)
        && (alt.weg === "claude" || alt.weg !== "schaetzung" && !verbessern)) return { art: "vorhanden", ergebnis: alt };
      const r = alt ? await port.ersetzen(daten, alt) : await port.einfuegen(daten);
      if (r === "fehler") return { art: "fehler" };
      if (r === "konflikt") continue;
      const danach = await port.laden();
      if (!danach || !gueltig(daten, danach.anforderungsHash, danach.cvHashes)) return { art: "veraltet" };
      if (danach.vorhanden && gueltig(danach.vorhanden, danach.anforderungsHash, danach.cvHashes)) {
        return { art: "gespeichert", ergebnis: danach.vorhanden };
      }
      return { art: "veraltet" };
    }
  } catch { /* Keine CV-Daten oder Datenbankantworten protokollieren. */ }
  return { art: "fehler" };
}
