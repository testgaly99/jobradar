// Paket 4: Der Nachtlauf baut aus einer gespeicherten Suche dieselbe Abfrage wie die Stellen-Seite (app/stellen/page.tsx).
import type { SupabaseClient } from "@supabase/supabase-js";
import { leseFilter, type Filter } from "./filter.ts";
import { ladeAbfrageOpt, stellenFilter } from "./stellen.ts";
import { adresseGueltig, adresseParameter } from "./nutzerfilter.ts";
import { rankingFilter } from "./rankings.ts";
import { deutschWirksam } from "./sprachniveau.ts";

export type Konto = { niveau: string | null; pendelStart: boolean };

// null = Adresse nicht gültig. Sortierung und Seite sind fest: die ID-Menge hängt nicht von der Sortierung ab,
// und stellen_passung kennt mit dem Generalschlüssel keine Passung.
export function sucheFilter(adresse: string, k: Konto): Filter | null {
  const p = adresseGueltig(adresse) ? adresseParameter(adresse) : null;
  if (!p) return null;
  const f = rankingFilter(leseFilter(p), true);
  if (!k.pendelStart) { f.pendel_max = null; f.pendel_bekannt = false; }
  return { ...f, deutsch: deutschWirksam(f.deutsch, k.niveau, true), sort: "neu", seite: 1 };
}

export type SuchTreffer = { name: string; adresse: string; ids: string[] };

// Wie SQL pendel_passt (Migration 036) für ein Konto mit Start-Haltestelle.
export function pendelPasst(z: { minuten: number | null } | undefined, remote: boolean, max: number | null, nurBekannt: boolean): boolean {
  if (remote) return true;
  if (!z || z.minuten === null) return !nurBekannt;
  return max === null || z.minuten <= max;
}

const LIMIT = 1000;
// Nur der Fehlercode wird weitergereicht, nie der Text (kann Listennamen o. Ä. enthalten).
export class AbgleichFehler extends Error { code: string; fremd: boolean; constructor(code: string, fremd = false) { super(code); this.code = code; this.fremd = fremd; } }
const codeVon = (e: { code?: string }) => (typeof e.code === "string" && /^\w{1,12}$/.test(e.code) ? e.code : "Fehler");

const tageZurueck = (tag: string, n: number) => { const d = new Date(`${tag}T00:00:00Z`); d.setUTCDate(d.getUTCDate() - n); return d.toISOString().slice(0, 10); };

export async function suchenTreffer(sb: SupabaseClient, heute: string): Promise<{ konten: Record<string, SuchTreffer[]>; suchen: number; fehler: number; gekappt: number; rangliste: number }> {
  const aus = { konten: {} as Record<string, SuchTreffer[]>, suchen: 0, fehler: 0, gekappt: 0, rangliste: 0 };
  const { data, error, status } = await sb.from("suchen").select("owner_id,name,adresse").order("owner_id").order("name");
  // fremder Ausfall: Supabase 5xx/429 oder keine Verbindung (Status 0); alles andere ist unser Fehler (Workflow: Exit 2 = Teilergebnis, 1 = rot)
  if (error) throw new AbgleichFehler(codeVon(error), status === 0 || status >= 500 || status === 429);
  const je: Record<string, { name: string; adresse: string }[]> = {};
  for (const s of (data ?? []) as { owner_id: string; name: string; adresse: string }[]) {
    if (/\(still\)\s*$/i.test(s.name)) continue;
    (je[s.owner_id] ??= []).push(s);
    aus.suchen += 1;
  }
  for (const [owner, liste] of Object.entries(je)) {
    aus.konten[owner] = [];
    const opt = await ladeAbfrageOpt(sb, true, owner);
    if (!opt) { aus.fehler += liste.length; continue; }
    const [sp, pe, st] = await Promise.all([
      sb.from("sprach_einstellung").select("niveau").eq("owner_id", owner).limit(1),
      sb.from("pendel_start").select("haltestelle_id").eq("owner_id", owner).limit(1),
      sb.from("digest_stand").select("ab").eq("owner_id", owner).limit(1),
    ]);
    if (sp.error || pe.error || st.error) { aus.fehler += liste.length; continue; } // kein Rückfall auf Standardwerte; Text nie behalten
    const konto: Konto = { niveau: sp.data?.[0]?.niveau ?? null, pendelStart: (pe.data?.length ?? 0) > 0 };
    const ab: string = st.data?.[0]?.ab ?? tageZurueck(heute, 3);
    for (const s of liste) {
      const f = sucheFilter(s.adresse, konto);
      if (!f) { aus.fehler += 1; continue; }
      // shortcut: Ranglisten-RPCs brauchen auth.uid()/ist_admin(), Generalschlüssel liefert nichts; Lösung RPC mit p_owner (STATUS P101).
      if (f.liste.length > 0 || f.rangkategorie.length > 0) { aus.rangliste += 1; continue; }
      const { data: zeilen, error: e } = await stellenFilter(sb, f, { tabelle: "id,remote,companies!inner(aktiv)", rpc: "id,remote" }, { ...opt, pendel: false })
        .gt("erstmals_gesehen", ab).order("erstmals_gesehen", { ascending: false }).order("id").limit(LIMIT);
      if (e) { aus.fehler += 1; continue; }
      let treffer = (zeilen ?? []) as unknown as { id: string; remote: boolean }[];
      if (treffer.length >= LIMIT) aus.gekappt += 1;
      if (konto.pendelStart && (f.pendel_max !== null || f.pendel_bekannt)) {
        const minuten = new Map<string, number | null>();
        let pendelFehler = false;
        for (let i = 0; i < treffer.length; i += 100) {
          const { data: pz, error: pf } = await sb.from("pendelzeiten").select("job_id,minuten").eq("owner_id", owner).in("job_id", treffer.slice(i, i + 100).map((t) => t.id));
          if (pf) { pendelFehler = true; break; } // nur diese Suche überspringen, Text nie behalten
          for (const z of (pz ?? []) as { job_id: string; minuten: number | null }[]) minuten.set(z.job_id, z.minuten);
        }
        if (pendelFehler) { aus.fehler += 1; continue; }
        treffer = treffer.filter((t) => pendelPasst(minuten.has(t.id) ? { minuten: minuten.get(t.id)! } : undefined, t.remote, f.pendel_max, f.pendel_bekannt));
      }
      if (treffer.length) aus.konten[owner].push({ name: s.name, adresse: s.adresse, ids: treffer.map((t) => t.id) });
    }
  }
  return aus;
}
