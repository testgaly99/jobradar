import { ergebnisAusStufe1, type BrowserErgebnis, type RechenCv, type Weg, type Ziel } from "./cv-ausloeser.ts";
import type { Anforderung } from "./cv-ergebnis.ts";
import type { AbgleichAnfrage, AbgleichAntwort } from "./cv-worker.ts";

type WorkerArtig = Pick<Worker, "postMessage" | "terminate" | "addEventListener" | "removeEventListener">;
const FEHLER = { art: "fehler", grund: "Abgleich nicht möglich." } as const;

// Ein Worker je Seite: das Modell bleibt nach dem ersten Laden im Speicher.
let worker: WorkerArtig | null = null;
let naechsteId = 0;
const starte = (): WorkerArtig => new Worker(new URL("../app/cv-abgleich.worker.ts", import.meta.url), { type: "module" });

// Liefert immer eine Antwort: fertig, oder fehler bei Absturz, Zeitlimit oder fehlendem Worker (nie eine Ausnahme).
export function imWorkerAbgleichen(anfrage: Omit<AbgleichAnfrage, "anfrageId">, zeitlimit = 180_000, erzeuge = starte): Promise<AbgleichAntwort> {
  const anfrageId = ++naechsteId;
  return new Promise((fertig) => {
    let w: WorkerArtig;
    try { w = worker ??= erzeuge(); } catch { return fertig(FEHLER); }
    const ende = (antwort: AbgleichAntwort, kaputt = false) => {
      clearTimeout(uhr);
      w.removeEventListener("message", nachricht as EventListener);
      w.removeEventListener("error", absturz);
      // Abgestürzter oder hängender Worker wird verworfen; die nächste Anfrage startet neu.
      if (kaputt) { w.terminate(); if (worker === w) worker = null; }
      fertig(antwort);
    };
    const nachricht = ({ data }: MessageEvent<AbgleichAntwort>) => { if (data?.anfrageId === anfrageId) ende(data); };
    const absturz = () => ende(FEHLER, true);
    const uhr = setTimeout(() => ende(FEHLER, true), zeitlimit);
    w.addEventListener("message", nachricht as EventListener);
    w.addEventListener("error", absturz);
    try { w.postMessage({ ...anfrage, anfrageId }); } catch { ende(FEHLER, true); }
  });
}

export type Vorbereitung = { art: "bereit"; weg: Weg; anforderungen: Anforderung[]; anforderungsHash: string; cvs: RechenCv[] }
  | { art: "nichts" } | { art: "text_fehlt"; name: string };
export type Ablauf = { art: "fertig" | "fehler" | "nichts" } | { art: "text_fehlt"; name: string };
type Port = {
  vorbereiten: (ziel: Ziel) => Promise<Vorbereitung>;
  speichern: (ziel: Ziel, daten: BrowserErgebnis) => Promise<{ art: string }>;
  rechnen?: (anfrage: Omit<AbgleichAnfrage, "anfrageId">) => Promise<AbgleichAntwort>;
  beginnt?: () => void;
};

// Der Server entscheidet, ob gerechnet wird (angemeldet, Einwilligung, CV-Text, Rangfolge); erst dann startet der Worker.
export async function abgleichen(ziel: Ziel, { vorbereiten, speichern, rechnen = imWorkerAbgleichen, beginnt }: Port): Promise<Ablauf> {
  try {
    const v = await vorbereiten(ziel);
    if (v.art !== "bereit") return v;
    beginnt?.();
    const r = await rechnen({ art: "abgleich", anforderungen: v.anforderungen, cvs: v.cvs });
    if (r.art !== "fertig") return { art: "fehler" };
    const daten = ergebnisAusStufe1(v.anforderungen, v.anforderungsHash, v.cvs, r.bewertungen, r.empfohlen, v.weg === "browser-vorlaeufig");
    return (await speichern(ziel, daten)).art === "fehler" ? { art: "fehler" } : { art: "fertig" };
  } catch {
    return { art: "fehler" };
  }
}
