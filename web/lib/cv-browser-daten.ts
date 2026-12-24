import type { SupabaseClient } from "@supabase/supabase-js";
import einwilligungen from "./cv-einwilligung.json" with { type: "json" };
import { passungSortwert, type BrowserErgebnis, type Gespeichert, type RechenCv, type Ziel } from "./cv-ausloeser.ts";
import { gueltig, type Anforderung, type Cv, type Eintrag } from "./cv-ergebnis.ts";
import { saetze } from "./cv-saetze.ts";

export type Konto = { id: string; admin: boolean };
type Stand = { art: "bereit"; cvs: (RechenCv & Cv)[]; anforderungen: Anforderung[]; anforderungsHash: string; vorhanden: Gespeichert | null }
  | { art: "ohne" | "fehler" } | { art: "text_fehlt"; name: string };

export async function eingewilligt(sb: SupabaseClient, n: Konto) {
  const ew = await sb.from("cv_einwilligung").select("fassung").eq("owner_id", n.id).maybeSingle();
  return !ew.error && ew.data?.fassung === einwilligungen[n.admin ? "admin" : "browser"].fassung;
}

export async function ladeBrowserStand(sb: SupabaseClient, n: Konto, ziel: Ziel): Promise<Stand> {
  if (!await eingewilligt(sb, n)) return { art: "ohne" };
  const felder = "anforderungsliste,anforderungs_hash";
  // Nach der Einwilligung sind Stelle, CV-Liste, CV-Texte und Ergebnis voneinander unabhängig: eine Runde statt zwei.
  // shortcut: bei einer Stelle ohne Anforderungsliste werden CV-Zeilen umsonst gelesen, wenn das häufig wird, wieder trennen.
  const [stelle, docs, texte, erg] = await Promise.all([
    ziel.job_id !== undefined
      ? sb.from("jobs").select(felder).eq("id", ziel.job_id).maybeSingle()
      : sb.from("applications").select(felder).eq("owner_id", n.id).eq("id", ziel.application_id).is("job_id", null).maybeSingle(),
    sb.from("documents").select("id,name,standard").eq("owner_id", n.id).eq("art", "cv").order("id"),
    sb.from("cv_texte").select("dokument_id,text,hash").eq("owner_id", n.id),
    sb.from("cv_ergebnisse").select("id,erstellt,weg,empfohlen,anforderungen,anforderungs_hash,cv_hashes")
      .eq("owner_id", n.id).eq(ziel.job_id !== undefined ? "job_id" : "application_id", ziel.job_id ?? ziel.application_id).maybeSingle(),
  ]);
  if (stelle.error) return { art: "fehler" };
  const anforderungen = stelle.data?.anforderungsliste, anforderungsHash = stelle.data?.anforderungs_hash;
  if (!Array.isArray(anforderungen) || !anforderungen.length || !anforderungsHash) return { art: "ohne" };
  if (docs.error || texte.error || erg.error) return { art: "fehler" };
  if (!docs.data?.length) return { art: "ohne" };
  const versionen = new Map(texte.data?.map(t => [t.dokument_id, t]));
  const cvs: (RechenCv & Cv)[] = [];
  for (const d of docs.data) {
    const t = versionen.get(d.id);
    if (!t?.hash || typeof t.text !== "string" || !saetze(t.text).length) return { art: "text_fehlt", name: d.name || "Lebenslauf" };
    cvs.push({ id: d.id, name: d.name || "Lebenslauf", standard: !!d.standard, hash: t.hash, text: t.text });
  }
  return { art: "bereit", cvs, anforderungen, anforderungsHash, vorhanden: erg.data as Gespeichert | null };
}

export async function schreibeBrowserZeile(sb: SupabaseClient, owner: string, ziel: Ziel, daten: BrowserErgebnis, alt?: Gespeichert) {
  if (!alt) {
    const r = await sb.from("cv_ergebnisse").insert({ ...daten, ...ziel, owner_id: owner });
    return !r.error ? "gespeichert" : r.error.code === "23505" ? "konflikt" : "fehler";
  }
  const erstellt = new Date(Math.max(Date.now(), Date.parse(alt.erstellt) + 1)).toISOString();
  const r = await sb.from("cv_ergebnisse").update({ ...daten, erstellt }).eq("owner_id", owner)
    .eq(ziel.job_id !== undefined ? "job_id" : "application_id", ziel.job_id ?? ziel.application_id)
    .eq("id", alt.id).eq("erstellt", alt.erstellt).eq("weg", alt.weg).select("id");
  return r.error ? "fehler" : r.data?.length === 1 ? "gespeichert" : "konflikt";
}

const objekt = (x: unknown): x is Record<string, unknown> => !!x && typeof x === "object" && !Array.isArray(x);
const gleicheIds = (ids: unknown, alle: string[]): ids is string[] =>
  Array.isArray(ids) && ids.length === alle.length && new Set(ids).size === alle.length && ids.every(id => alle.includes(id));

function eintrag(x: unknown, text: string, admin: boolean): Eintrag | null {
  if (!objekt(x)) return null;
  const { farbe, grund, beleg, begruendung } = x;
  if (typeof grund !== "string" || typeof begruendung !== "string"
    || !(beleg === null || typeof beleg === "string" && !!beleg.trim() && text.includes(beleg))) return null;
  if (farbe === "gruen" && grund === "belegt" && beleg
    || farbe === "gruen" && grund === "zusagbar" && beleg === null
    || farbe === "gruen" && !admin && grund === "uebertragbar" && beleg && begruendung.trim()
    || farbe === "rot" && !admin && grund === "nicht_erfuellt" && beleg && begruendung.trim()
    || farbe === "gelb" && (admin ? ["nicht_belegt", "nicht_pruefbar"] : ["nicht_belegt", "nicht_automatisch", "teilweise", "nicht_pruefbar"]).includes(grund)) {
    return { farbe, grund, beleg, begruendung: Array.from(begruendung).slice(0, 500).join("") }; // Migration 037: höchstens 500 Zeichen
  }
  return null;
}

// Nur bekannte Felder übernehmen. Sortierwert, Rolle, CV- und Anforderungs-IDs kommen vom Server.
export function pruefeBrowserErgebnis(x: unknown, anf: Anforderung[], hash: string, cvs: RechenCv[], admin: boolean): BrowserErgebnis | null {
  const weg = admin ? "browser-vorlaeufig" : "browser";
  const cvIds = cvs.map(c => c.id);
  const hashes = Object.fromEntries(cvs.map(c => [c.id, c.hash]));
  if (!objekt(x) || x.weg !== weg || x.anforderungs_hash !== hash || !objekt(x.cv_hashes)
    || !gleicheIds(Object.keys(x.cv_hashes), cvIds) || !gleicheIds(x.geprueft, cvIds)
    || !Array.isArray(x.empfohlen) || x.empfohlen.length < 1 || x.empfohlen.length > 2
    || new Set(x.empfohlen).size !== x.empfohlen.length || !x.empfohlen.every(id => cvIds.includes(id))
    || !Array.isArray(x.anforderungen) || x.anforderungen.length !== anf.length) return null;
  const daten: BrowserErgebnis = { weg, anforderungs_hash: hash, cv_hashes: hashes, geprueft: cvIds,
    empfohlen: x.empfohlen, anforderungen: [], passung_sortwert: null };
  for (const cv of cvs) if (x.cv_hashes[cv.id] !== cv.hash) return null;
  const texte = new Map(cvs.map(c => [c.id, c.text]));
  for (const [i, a] of anf.entries()) {
    const zeile = x.anforderungen[i];
    if (!objekt(zeile) || zeile.id !== a.id || !objekt(zeile.je_cv) || !gleicheIds(Object.keys(zeile.je_cv), daten.empfohlen)) return null;
    const je_cv: Record<string, Eintrag> = {};
    for (const id of daten.empfohlen) {
      const e = eintrag(zeile.je_cv[id], texte.get(id)!, admin);
      if (!e) return null;
      je_cv[id] = e;
    }
    daten.anforderungen.push({ id: a.id, je_cv });
  }
  // Schätzungen speichern keine Belegtexte (To-do 49): geprüft wurde der Beleg oben, gespeichert wird er für Admin nicht.
  if (admin) for (const z of daten.anforderungen) for (const e of Object.values(z.je_cv)) e.beleg = null;
  daten.passung_sortwert = passungSortwert(anf, daten);
  return daten;
}

export function kannGenauer(alt: Gespeichert | null) {
  return alt?.weg === "browser" && alt.anforderungen.some(a => Object.values(a.je_cv).some(e => e.grund === "nicht_automatisch"));
}

// Ein zweiter Tab darf bereits geprüfte Grenzfälle desselben Stands nicht zurücksetzen.
export function gleicheOderGenauereZellen(alt: Gespeichert, neu: BrowserErgebnis) {
  if (!gueltig(alt, neu.anforderungs_hash, neu.cv_hashes) || alt.weg === "schaetzung") return true;
  if (!kannGenauer(alt) || !gleicheIds(neu.empfohlen, alt.empfohlen)) return false;
  return alt.anforderungen.every(a => Object.entries(a.je_cv).every(([id, e]) => {
    const n = neu.anforderungen.find(z => z.id === a.id)?.je_cv[id];
    return n && (e.grund === "nicht_automatisch" || e.grund === n.grund && e.farbe === n.farbe && e.beleg === n.beleg && e.begruendung === n.begruendung);
  }));
}
