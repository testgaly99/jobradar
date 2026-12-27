import type { SupabaseClient } from "@supabase/supabase-js";
import { ohneVolltext } from "./ohne-volltext.ts";
import { bewerbungenBei } from "./bewerbung-anlegen.ts";
import { ladePendelStand, ladePendelzeiten } from "./pendel-daten.ts";
import { ladeRankingZuordnungen, ladeListenKategorien } from "./rankings.ts";
import type { Abgleich } from "./cv-ergebnis.ts";

type Nutzer = { id: string; admin: boolean };
// Wird von der Seite übergeben (app/cv-abgleich.tsx nutzt den @-Alias, den node:test nicht auflöst).
type AbgleichLader = (sb: SupabaseClient, ziel: { job_id: string }, liste: unknown, hash: unknown) => Promise<Abgleich | null>;

export type Dublette = { id: string; ort: string | null; staedte: string[] | null; remote: boolean | null };

// Dubletten wertet die KI nicht aus (db.ki_kandidaten): es gilt der Haupteintrag; eine ältere eigene Auswertung nur, solange er keine hat.
type KiZeile = { id: string; ki: unknown; ki_modell: string | null };
function kiZeile(zeilen: KiZeile[] | null, id: string, haupt: string): KiZeile | null {
  const von = (x: string) => zeilen?.find((z) => z.id === x);
  return [von(haupt), von(id)].find((z) => z?.ki) ?? von(haupt) ?? von(id) ?? null;
}

// Rohdaten der Stellen-Detailseite in drei Runden (statt ~12 nacheinander): 1) Stelle + Pendelstand + Kategorien,
// 2) alles, was Firma/Haupteintrag braucht, parallel, 3) CV-Abgleich und ggf. Laufbericht-Rückfall. Fehlt die Stelle: null.
export async function ladeStellenDetail(sb: SupabaseClient, nutzer: Nutzer | null, id: string, ladeAbgleich: AbgleichLader) {
  // Ohne "text": Besucher dürfen ihn nicht lesen (Migration 007). dublette_von dürfen Gäste seit 047 lesen.
  const [{ data: j }, pendel, listenKategorien] = await Promise.all([
    sb.from("jobs")
      .select("id,unternehmen,titel,url,ort,staedte,remote,arbeitsmodell,vertragsart,erfahrungslevel,erstmals_gesehen,dublette_von,companies(groesse_klasse,kategorie)")
      .eq("id", id).maybeSingle(),
    nutzer ? ladePendelStand(sb) : null,
    ladeListenKategorien(sb, !!nutzer),
  ]);
  if (!j) return null;
  const ohne = ohneVolltext(j.url); // Kopierklausel: Anzeigentext wird gar nicht erst geladen
  const firma = j.unternehmen ?? "";
  const haupt: string = j.dublette_von ?? id;
  const leer = { data: null, error: null };
  const spalten = "id,ort,staedte,remote";
  const [pendelzeiten, standorte, firmaMeta, wunsch, ranglisten, tx, ab, sbr, wp, app, lf, schonBeworben, kr, se, al, zg, gk, gleiche, kopf] = await Promise.all([
    pendel?.start ? ladePendelzeiten(sb, [id]) : new Map(),
    nutzer && pendel?.verfuegbar && !pendel.fehler ? sb.from("firmen_standorte").select("stadt,adresse,lat,lon,quelle,quelle_url").eq("firma", firma).order("stadt") : { data: [], error: null },
    nutzer ? sb.from("companies").select("name,herkunft").eq("name", firma).maybeSingle() : leer,
    nutzer ? sb.from("wunschfirmen").select("unternehmen").eq("owner_id", nutzer.id).eq("unternehmen", firma).maybeSingle() : leer,
    // Alle Angemeldeten: die Datenbank liefert nur erlaubte Listen, die Anzeige zeigt Nicht-Admins nur Kategorien.
    ladeRankingZuordnungen(sb, !!nutzer, [firma]),
    nutzer && !ohne ? sb.from("jobs").select("text").eq("id", id).maybeSingle() : leer,
    nutzer && !ohne ? sb.from("jobs").select("abschnitte").eq("id", id).maybeSingle() : leer,
    sb.from("jobs").select("steckbrief").eq("id", id).maybeSingle(),
    nutzer ? sb.from("wichtige_punkte").select("begriff") : { data: [], error: null },
    nutzer ? sb.from("applications").select("id,status,snapshot_text,snapshot_abschnitte").eq("job_id", id).limit(1).maybeSingle() : leer,
    nutzer ? sb.rpc("firmen_verlauf", { p_firma: firma }) : { data: [], error: null },
    nutzer ? bewerbungenBei(sb, firma) : 0,
    // Gäste haben kein Leserecht auf ki (Migration 009); die Abfrage würde scheitern.
    nutzer ? sb.from("jobs").select("id,ki,ki_modell").in("id", [id, haupt]).then((r) => ({ ...r, data: kiZeile(r.data, id, haupt) })) : leer,
    // Fehlt die Tabelle (Migration 013), gilt der Standard: Admin aus, alle anderen an.
    nutzer ? sb.from("sprach_einstellung").select("zeigen").maybeSingle() : leer,
    // Fehlt Migration 018, scheitert nur diese Abfrage: dann kein CV-Abgleich.
    nutzer ? sb.from("jobs").select("anforderungsliste,anforderungs_hash").eq("id", id).maybeSingle() : leer,
    // Gäste dürfen zuletzt_gesehen nicht lesen (Migration 007) und sehen geschlossene Stellen ohnehin nicht.
    nutzer ? sb.from("jobs").select("status,zuletzt_gesehen").eq("id", id).maybeSingle() : leer,
    // shortcut: zweiter Select, bis 056 live ist; danach gekuerzt_am in den Hauptselect zurück
    nutzer ? sb.from("jobs").select("gekuerzt_am").eq("id", id).maybeSingle() : leer,
    // Weitere Einträge derselben Stelle (Dubletten, Migration 033): Haupteintrag und seine übrigen Dubletten.
    sb.from("jobs").select(spalten).eq("dublette_von", haupt).eq("status", "offen").neq("id", id).order("id"),
    haupt !== id ? sb.from("jobs").select(spalten).eq("id", haupt).eq("status", "offen").maybeSingle() : leer,
  ]);
  const dubletten = [...(kopf.data ? [kopf.data as Dublette] : []), ...((gleiche.error ? [] : gleiche.data ?? []) as Dublette[])];
  const [cv, laeufe] = await Promise.all([
    nutzer && al.data ? ladeAbgleich(sb, { job_id: id }, al.data.anforderungsliste, al.data.anforderungs_hash) : null,
    // bis 058 live: fehlt firmen_verlauf, der alte Weg (alle Laufberichte laden)
    lf.error ? sb.from("laeufe").select("datum,bericht").order("datum", { ascending: false }).limit(120).then((r) => r.data ?? []) : null,
  ]);
  return { j, ohne, firma, pendel, pendelzeiten, standorte, firmaMeta, wunsch, ranglisten, listenKategorien, tx, ab, sbr, wp, app, lf, schonBeworben, kr, se, al, zg, gk, dubletten, cv, laeufe };
}
