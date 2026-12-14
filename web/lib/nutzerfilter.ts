// Phase 5 (Migration 033): Sperrliste, Synonymgruppen, gespeicherte Suchen, "Mein Abschluss".
// Reine Logik ohne Next.js: die Actions in app/stellen und app/konto reichen den RLS-Client und die Nutzer-ID aus der Sitzung herein.
// Die Grenzen (200/50/30) erzwingt die Datenbank (Trigger nutzerdaten_limit); hier stehen nur die verständlichen Meldungen.
import type { SupabaseClient } from "@supabase/supabase-js";
import { filterZuUrl, leseFilter } from "./filter.ts";
import { neueSpaltenFehlen } from "./stellendaten.ts";

type Fehler = { code?: string | null; message?: string | null; hint?: string | null } | null;
const OHNE_033 = "Das geht erst nach Migration 033.";
const KAPUTT = "Speichern fehlgeschlagen. Bitte später erneut versuchen.";
const STEUERZEICHEN = /[\u0000-\u001f\u007f]/;

// limit = Meldung, wenn die Obergrenze erreicht ist; sonst allgemeine Texte.
function meldung(e: Fehler, limit: string): string | null {
  if (!e) return null;
  if (neueSpaltenFehlen(e.code)) return OHNE_033;
  if ((e.message ?? "").includes("nutzerdaten_limit") || (e.hint ?? "").startsWith("LIMIT_")) return limit;
  return KAPUTT;
}

const text = (x: unknown, min: number, max: number): string | null => {
  if (typeof x !== "string" || STEUERZEICHEN.test(x)) return null;
  const s = x.trim();
  return s.length >= min && s.length <= max ? s : null;
};
// Datenbank-ID (bigint) aus Formular oder Aufruf; alles andere ist ungültig.
const idText = (x: unknown): string | null => {
  const s = typeof x === "number" ? String(x) : x;
  return typeof s === "string" && /^[1-9][0-9]{0,18}$/.test(s) ? s : null;
};

// ---------- Sperrliste ----------
export async function firmaSperrenMit(sb: SupabaseClient, owner: string, name: unknown): Promise<string | null> {
  const firma = text(name, 1, 200);
  if (!owner || !firma) return "Ungültige Firma.";
  const { error } = await sb.from("sperrliste").insert({ owner_id: owner, unternehmen: firma });
  // 23505 = schon gesperrt (zweiter Klick); 23503/42501 = Firma gibt es nicht oder ist für dieses Konto nicht sichtbar
  if (error?.code === "23505") return null;
  if (error?.code === "23503" || error?.code === "42501") return "Diese Firma ist nicht verfügbar.";
  return meldung(error, "Du kannst höchstens 200 Firmen sperren.");
}
export async function firmaEntsperrenMit(sb: SupabaseClient, owner: string, name: unknown): Promise<string | null> {
  const firma = text(name, 1, 200);
  if (!owner || !firma) return "Ungültige Firma.";
  return meldung((await sb.from("sperrliste").delete().eq("owner_id", owner).eq("unternehmen", firma)).error, "");
}

// ---------- Synonymgruppen ----------
// Komma-getrennt; je 2–60 Zeichen, 2–10 verschiedene Begriffe (Groß/Klein zählt nicht), Doppelte fallen weg.
export function begriffeEingabe(roh: unknown): { begriffe: string[] } | { fehler: string } {
  if (typeof roh !== "string" || roh.length > 2000) return { fehler: "Ungültige Begriffe." };
  const teile = roh.split(",").map((t) => t.trim()).filter(Boolean);
  if (teile.some((t) => text(t, 2, 60) === null)) return { fehler: "Jeder Begriff muss 2 bis 60 Zeichen lang sein." };
  const begriffe = teile.filter((t, i) => teile.findIndex((u) => u.toLowerCase() === t.toLowerCase()) === i);
  return begriffe.length >= 2 && begriffe.length <= 10 ? { begriffe } : { fehler: "Eine Gruppe braucht 2 bis 10 verschiedene Begriffe." };
}
export async function synonymgruppeSpeichernMit(sb: SupabaseClient, owner: string, id: unknown, roh: unknown): Promise<string | null> {
  const e = begriffeEingabe(roh);
  if (!owner || "fehler" in e) return "fehler" in e ? e.fehler : "Ungültige Anfrage.";
  if (id === null || id === undefined || id === "") {
    return meldung((await sb.from("synonymgruppen").insert({ owner_id: owner, begriffe: e.begriffe })).error, "Du kannst höchstens 50 Synonymgruppen speichern.");
  }
  const i = idText(id);
  if (!i) return "Ungültige Gruppe.";
  return meldung((await sb.from("synonymgruppen").update({ begriffe: e.begriffe }).eq("id", i).eq("owner_id", owner)).error, "");
}
export async function synonymgruppeLoeschenMit(sb: SupabaseClient, owner: string, id: unknown): Promise<string | null> {
  const i = idText(id);
  if (!owner || !i) return "Ungültige Gruppe.";
  return meldung((await sb.from("synonymgruppen").delete().eq("id", i).eq("owner_id", owner)).error, "");
}

// ---------- Gespeicherte Suchen ----------
// Nur relative Stellen-Adressen, die leseFilter→filterZuUrl unverändert lassen: keine fremden Adressen, keine Zusatzparameter.
// Parameter einer Stellen-Adresse (Präfix, Länge, Form geprüft); null = keine Stellen-Adresse. Auch für den Nachtlauf (suchen-treffer.ts).
export function adresseParameter(adresse: string): Record<string, string[]> | null {
  if (typeof adresse !== "string" || adresse.length > 2000 || !adresse.startsWith("/stellen")) return null;
  const p: Record<string, string[]> = {};
  const rest = adresse.slice("/stellen".length);
  if (rest !== "" && !rest.startsWith("?")) return null;
  for (const [k, v] of new URLSearchParams(rest.slice(1))) (p[k] ??= []).push(v);
  return p;
}
export function adresseGueltig(adresse: unknown): adresse is string {
  const p = typeof adresse === "string" ? adresseParameter(adresse) : null;
  return p !== null && filterZuUrl(leseFilter(p)) === adresse;
}
export async function sucheSpeichernMit(sb: SupabaseClient, owner: string, name: unknown, adresse: unknown): Promise<string | null> {
  const n = text(name, 1, 60);
  if (!owner || !n) return "Der Name muss 1 bis 60 Zeichen lang sein.";
  if (!adresseGueltig(adresse)) return "Diese Suche kann nicht gespeichert werden.";
  return meldung((await sb.from("suchen").insert({ owner_id: owner, name: n, adresse })).error, "Du kannst höchstens 30 Suchen speichern.");
}
export async function sucheLoeschenMit(sb: SupabaseClient, owner: string, id: unknown): Promise<string | null> {
  const i = idText(id);
  if (!owner || !i) return "Ungültige Suche.";
  return meldung((await sb.from("suchen").delete().eq("id", i).eq("owner_id", owner)).error, "");
}
export async function sucheUmbenennenMit(sb: SupabaseClient, owner: string, id: unknown, name: unknown): Promise<string | null> {
  const i = idText(id), n = text(name, 1, 60);
  if (!owner || !i) return "Ungültige Suche.";
  if (!n) return "Der Name muss 1 bis 60 Zeichen lang sein.";
  return meldung((await sb.from("suchen").update({ name: n }).eq("id", i).eq("owner_id", owner)).error, "");
}

// ---------- Mein Abschluss (1 Ausbildung … 4 Promotion; leer = keine Voreinstellung) ----------
export async function abschlussSetzenMit(sb: SupabaseClient, owner: string, stufe: unknown): Promise<string | null> {
  const leer = stufe === null || stufe === undefined || stufe === "";
  const n = leer ? null : Number(stufe);
  if (!owner || (!leer && !(Number.isInteger(n) && n! >= 1 && n! <= 4))) return "Ungültiger Abschluss.";
  return meldung((await sb.from("such_einstellung").upsert({ owner_id: owner, abschluss: n }, { onConflict: "owner_id" })).error, "");
}

// ---------- Export (JSON wie /export/bewerben): Filter, Pendeln und Erinnerungen des Kontos ----------
export async function nutzerfilterExportMit(sb: SupabaseClient, owner: string): Promise<Response> {
  const kopf = { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" };
  if (!owner) return new Response("Nicht angemeldet", { status: 401, headers: kopf });
  try {
    const fehlen = new Set<string>();
    const lies = async (t: string, spalten: string, ordnung: string) => {
      const zeilen: unknown[] = [];
      for (let von = 0; ; von += 1000) {
        const r = await sb.from(t).select(spalten).eq("owner_id", owner).order(ordnung).range(von, von + 999);
        if (r.error) {
          if (neueSpaltenFehlen(r.error.code)) { fehlen.add(t); return []; }
          throw r.error;
        }
        zeilen.push(...r.data ?? []);
        if ((r.data?.length ?? 0) < 1000) return zeilen;
      }
    };
    const [sperrliste, synonymgruppen, suchen, abschluss, pendel_start, pendelzeiten, erinnerung_einstellungen] = await Promise.all([
      lies("sperrliste", "unternehmen,erstellt_am", "unternehmen"), lies("synonymgruppen", "begriffe", "id"),
      lies("suchen", "name,adresse,erstellt", "id"), lies("such_einstellung", "abschluss", "owner_id"),
      lies("pendel_start", "haltestelle_id,haltestelle_name,lat,lon,fussweg_min", "owner_id"),
      lies("pendelzeiten", "job_id,minuten,umstiege,standort_id,ungefaehr,berechnet_am,stadt,eingaben_hash", "job_id"),
      lies("erinnerung_einstellungen", "nachfass_an,nachfass_tage", "owner_id"),
    ]);
    const hinweis = fehlen.size ? `Noch nicht eingerichtet (Migration 032/033/036): ${[...fehlen].sort().join(", ")}.` : undefined;
    return new Response(JSON.stringify({ sperrliste, synonymgruppen, suchen, abschluss, pendel_start, pendelzeiten, erinnerung_einstellungen, hinweis }, null, 2), { headers: { ...kopf, "Content-Disposition": `attachment; filename="jobradar-filter-${new Date().toISOString().slice(0, 10)}.json"` } });
  } catch (e) {
    return new Response("Export fehlgeschlagen", { status: 500, headers: kopf });
  }
}
