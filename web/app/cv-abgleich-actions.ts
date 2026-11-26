"use server";
import { createClient } from "@/lib/supabase/server";
import { aktuellerNutzer } from "@/lib/nutzer";
import { ID_FORM } from "@/lib/filter";
import { istUuid } from "@/lib/bewerbung";
import { spaltenFehlen } from "@/lib/tracker-karte";
import { gueltig } from "@/lib/cv-ergebnis";
import { browserSpeichernMit, merkAuftraege, sollRechnen, type MerkZeile, type RechenCv, type Ziel } from "@/lib/cv-ausloeser";
import { gleicheOderGenauereZellen, kannGenauer, ladeBrowserStand, pruefeBrowserErgebnis, schreibeBrowserZeile } from "@/lib/cv-browser-daten";
import { grenzDatenAus, type GrenzDaten } from "@/lib/cv-genauer";
import type { Vorbereitung } from "@/lib/cv-worker-start";

// Das Ziel kommt vom Browser: nur genau eine der beiden bekannten Formen zulassen.
function zielPruefen(x: unknown): Ziel | null {
  if (!x || typeof x !== "object") return null;
  const { job_id, application_id, ...rest } = x as Record<string, unknown>;
  if (Object.keys(rest).length) return null;
  if (typeof job_id === "string" && application_id === undefined && ID_FORM.test(job_id)) return { job_id };
  if (typeof application_id === "string" && job_id === undefined && istUuid(application_id)) return { application_id };
  return null;
}

const hashes = (cvs: RechenCv[]) => Object.fromEntries(cvs.map((c) => [c.id, c.hash]));

// Liest den eigenen Stand (RLS) und entscheidet nach Rangfolge und Rolle, ob der Browser rechnen darf.
async function stand(zielRoh: unknown) {
  const ziel = zielPruefen(zielRoh), n = await aktuellerNutzer();
  if (!ziel || !n) return null;
  const sb = await createClient();
  const s = await ladeBrowserStand(sb, n, ziel);
  const weg = s.art !== "bereit" ? null : sollRechnen({ istAdmin: n.admin, vorhanden: s.vorhanden,
    gueltig: !!s.vorhanden && gueltig(s.vorhanden, s.anforderungsHash, hashes(s.cvs)) });
  return { ziel, n, sb, s, weg };
}

// Gibt CV-Texte nur an den angemeldeten Eigentümer zurück, und nur wenn er eingewilligt hat und gerechnet werden soll.
export async function abgleichVorbereiten(zielRoh: unknown): Promise<Vorbereitung> {
  const x = await stand(zielRoh);
  if (x?.s.art === "text_fehlt") return { art: "text_fehlt", name: x.s.name };
  if (x?.s.art !== "bereit" || !x.weg) return { art: "nichts" };
  return { art: "bereit", weg: x.weg, anforderungen: x.s.anforderungen, anforderungsHash: x.s.anforderungsHash,
    cvs: x.s.cvs.map(({ id, text, hash, standard }) => ({ id, text, hash, standard })) };
}

// Prüft das Browser-Ergebnis erneut auf dem Server (nie dem Browser trauen) und speichert nach Rangfolge claude > browser > schaetzung.
export async function abgleichSpeichern(zielRoh: unknown, daten: unknown): Promise<{ art: "gespeichert" | "vorhanden" | "veraltet" | "fehler" }> {
  const x = await stand(zielRoh);
  if (!x || x.s.art !== "bereit") return { art: x ? "veraltet" : "fehler" };
  const { ziel, n, sb, s } = x;
  if (!x.weg) return { art: "vorhanden" };
  const geprueft = pruefeBrowserErgebnis(daten, s.anforderungen, s.anforderungsHash, s.cvs, n.admin);
  if (!geprueft) return { art: "fehler" };
  const r = await browserSpeichernMit(geprueft, {
    laden: async () => {
      const t = await ladeBrowserStand(sb, n, ziel);
      return t.art === "bereit" ? { anforderungsHash: t.anforderungsHash, cvHashes: hashes(t.cvs), vorhanden: t.vorhanden } : null;
    },
    einfuegen: (d) => schreibeBrowserZeile(sb, n.id, ziel, d),
    // Admin ersetzt nie ein vorhandenes Ergebnis (Q356): nichts schreiben; browserSpeichernMit liest danach neu und meldet den Stand.
    ersetzen: async (d, alt) => n.admin ? "gespeichert" : schreibeBrowserZeile(sb, n.id, ziel, d, alt),
  });
  return { art: r.art }; // gespeicherte Zeile nicht zurückschicken
}

// Chrome-KI-Angebot: nur Freunde (nie Admin) und nur wenn ein eigenes Browser-Ergebnis offene Grenzfälle hat.
export async function abgleichGrenzfaelle(zielRoh: unknown): Promise<GrenzDaten | null> {
  const x = await stand(zielRoh);
  return x ? grenzDatenAus(x.n.admin, x.s) : null;
}

// Gleicher Speicherweg wie abgleichSpeichern, aber mit verbessern=true; ersetzt nur, wenn alle schon geprüften Zellen gleich bleiben.
export async function abgleichVerbessern(zielRoh: unknown, daten: unknown): Promise<{ art: "gespeichert" | "vorhanden" | "veraltet" | "fehler" }> {
  const x = await stand(zielRoh);
  if (!x || x.s.art !== "bereit" || x.n.admin) return { art: x ? "veraltet" : "fehler" };
  const { ziel, n, sb, s } = x;
  const geprueft = pruefeBrowserErgebnis(daten, s.anforderungen, s.anforderungsHash, s.cvs, false);
  if (!geprueft) return { art: "fehler" };
  if (!kannGenauer(s.vorhanden) || !gleicheOderGenauereZellen(s.vorhanden!, geprueft)) return { art: "vorhanden" };
  const r = await browserSpeichernMit(geprueft, {
    laden: async () => {
      const t = await ladeBrowserStand(sb, n, ziel);
      return t.art === "bereit" ? { anforderungsHash: t.anforderungsHash, cvHashes: hashes(t.cvs), vorhanden: t.vorhanden } : null;
    },
    einfuegen: (d) => schreibeBrowserZeile(sb, n.id, ziel, d),
    ersetzen: (d, alt) => schreibeBrowserZeile(sb, n.id, ziel, d, alt),
  }, true);
  return { art: r.art };
}

// Nach CV-Upload/-Korrektur: gemerkte Stellen und Bewerbungen ohne Stelle, höchstens 20, in fester Reihenfolge.
export async function gemerkteZiele(): Promise<Ziel[]> {
  const n = await aktuellerNutzer();
  if (!n) return [];
  const sb = await createClient();
  // shortcut: höchstens 500 gemerkte werden sortiert, reicht für ein Konto; bei mehr die Sortierung in die Abfrage legen.
  const lade = (spalten: string) => sb.from("applications").select(spalten).eq("owner_id", n.id).eq("status", "gemerkt")
    .order("erstellt_am", { ascending: false }).limit(500);
  let r = await lade("id,job_id,erstellt_am,merk_stufe");
  if (spaltenFehlen(r.error)) r = await lade("id,job_id,erstellt_am"); // Migration 026 fehlt: alle gelten als gemerkt
  return r.error ? [] : merkAuftraege((r.data ?? []) as unknown as MerkZeile[]);
}
