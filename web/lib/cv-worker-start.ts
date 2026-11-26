import { ergebnisAusStufe1, type BrowserErgebnis, type RechenCv, type Weg, type Ziel } from "./cv-ausloeser.ts";
import type { Anforderung } from "./cv-ergebnis.ts";
import type { AbgleichAnfrage, AbgleichAntwort, WichtigAnfrage, WichtigAntwort } from "./cv-worker.ts";
import type { WichtigTreffer } from "./wichtig-bedeutung.ts";

type WorkerArtig = Pick<Worker, "postMessage" | "terminate" | "addEventListener" | "removeEventListener">;
const FEHLER = { art: "fehler", grund: "Abgleich nicht möglich." } as const;

// Ein Worker je Seite: das Modell bleibt nach dem ersten Laden im Speicher.
let worker: WorkerArtig | null = null;
let naechsteId = 0;
const starte = (): WorkerArtig => new Worker(new URL("../app/cv-abgleich.worker.ts", import.meta.url), { type: "module" });

// Liefert immer eine Antwort: fertig, oder fehler bei Absturz, Zeitlimit oder fehlendem Worker (nie eine Ausnahme).
export function imWorkerAbgleichen(anfrage: Omit<AbgleichAnfrage, "anfrageId">, zeitlimit?: number, erzeuge?: () => WorkerArtig): Promise<AbgleichAntwort>;
export function imWorkerAbgleichen(anfrage: Omit<WichtigAnfrage, "anfrageId">, zeitlimit?: number, erzeuge?: () => WorkerArtig): Promise<WichtigAntwort>;
export function imWorkerAbgleichen(anfrage: Omit<AbgleichAnfrage, "anfrageId"> | Omit<WichtigAnfrage, "anfrageId">, zeitlimit = 180_000, erzeuge = starte): Promise<AbgleichAntwort | WichtigAntwort> {
  const anfrageId = ++naechsteId;
  return new Promise((fertig) => {
    let w: WorkerArtig;
    try { w = worker ??= erzeuge(); } catch { return fertig(FEHLER); }
    const ende = (antwort: AbgleichAntwort | WichtigAntwort, kaputt = false) => {
      clearTimeout(uhr);
      w.removeEventListener("message", nachricht as EventListener);
      w.removeEventListener("error", absturz);
      // Abgestürzter oder hängender Worker wird verworfen; die nächste Anfrage startet neu.
      if (kaputt) { w.terminate(); if (worker === w) worker = null; }
      fertig(antwort);
    };
    const nachricht = ({ data }: MessageEvent<AbgleichAntwort | WichtigAntwort>) => { if (data?.anfrageId === anfrageId) ende(data); };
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

// Bedeutungstreffer der wichtigen Punkte: leere Liste ohne Nachricht, Fehler und Absturz ergeben still [] (nur Wortanfang-Treffer bleiben).
// Je Anzeige einmal gerechnet; mehrere Aufrufer teilen sich die Antwort.
const gemerkt = new Map<string, Promise<WichtigTreffer[]>>();
export function wichtigNachBedeutung(begriffe: string[], punkte: string[], rechnen: (a: Omit<WichtigAnfrage, "anfrageId">) => Promise<WichtigAntwort> = imWorkerAbgleichen): Promise<WichtigTreffer[]> {
  if (!begriffe.length || !punkte.length) return Promise.resolve([]);
  const schluessel = JSON.stringify([begriffe, punkte]);
  let p = gemerkt.get(schluessel);
  if (!p) {
    p = rechnen({ art: "wichtig", begriffe, punkte }).then((r) => (r.art === "wichtig-fertig" ? r.treffer : []), () => []);
    gemerkt.set(schluessel, p);
  }
  return p;
}
