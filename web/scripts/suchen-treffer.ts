// Paket 4: schreibt je Konto und gespeicherter Suche die neuen Stellen-IDs als JSON (Eingabe für den Telegram-Digest).
// Aufruf (Ordner web): node scripts/suchen-treffer.ts <ausgabedatei>; Umgebung SUPABASE_URL, SUPABASE_SERVICE_KEY.
import { writeFileSync } from "node:fs";
import { createClient } from "@supabase/supabase-js";
import { suchenTreffer } from "../lib/suchen-treffer.ts";

export async function hauptprogramm(datei: string, umgebung: Record<string, string | undefined>, log: (zeile: string) => void, fetch?: typeof globalThis.fetch): Promise<number> {
  const url = umgebung.SUPABASE_URL, key = umgebung.SUPABASE_SERVICE_KEY;
  if (!url || !key) { log("Suchen-Abgleich fehlgeschlagen (Umgebung)"); return 1; }
  try {
    const sb = createClient(url, key, { auth: { persistSession: false, autoRefreshToken: false }, ...(fetch ? { global: { fetch } } : {}) });
    const r = await suchenTreffer(sb, new Date().toISOString().slice(0, 10));
    writeFileSync(datei, JSON.stringify(r.konten), "utf8");
    const treffer = Object.values(r.konten).flat().reduce((n, s) => n + s.ids.length, 0);
    log(`Suchen-Abgleich: ${Object.keys(r.konten).length} Konten, ${r.suchen} Suchen, ${treffer} Treffer, ${r.fehler} übersprungen, ${r.gekappt} gekappt, ${r.rangliste} mit Rangliste`);
    return 0;
  } catch (e) {
    const c = (e as { code?: unknown })?.code; // nie e.message: kann Daten aus der Datenbank enthalten
    log(`Suchen-Abgleich fehlgeschlagen (${typeof c === "string" && /^\w{1,12}$/.test(c) ? c : "Fehler"})`);
    return (e as { fremd?: unknown })?.fremd === true ? 2 : 1; // 2 = fremder Ausfall (Teilergebnis), 1 = unser Fehler
  }
}

if ((import.meta as { main?: boolean }).main) process.exit(await hauptprogramm(process.argv[2] ?? "", process["env"], console.log));
