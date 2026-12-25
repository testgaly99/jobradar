import type { SupabaseClient } from "@supabase/supabase-js";
import { stufenRang } from "./sprachniveau.ts";
import { ausschlussBedingungen, ausschlussWoerter, onlineSeitGrenze, seitenBereich, suchBedingung, type Filter } from "./filter.ts";

// Postgres-Array-Literal mit Anführungszeichen, damit Kommas in Werten ("Luft- & Raumfahrt, Verteidigung") nicht trennen.
const anf = (s: string) => `"${s.replace(/[\\"]/g, "\\$&")}"`;
const arr = (l: string[]) => `{${l.map(anf).join(",")}}`;
const liste = (l: string[]) => `(${l.map(anf).join(",")})`;

export { PRO_SEITE } from "./filter.ts";
// groesse_sort (Migration 028) wird nur bei sort=groesse mitgelesen, damit alle anderen Sortierungen und Gäste ohne 028 laufen.
export const SPALTEN =
  "id,unternehmen,titel,ort,staedte,remote,arbeitsmodell,vertragsart,abteilung,erfahrungslevel,url,erstmals_gesehen,gruppe_staedte,companies!inner(groesse_klasse,groesse_rang,kategorie,aktiv)";

// Angemeldete (Phase 5, Migration 033): neue Spalten in jobs bzw. ranking_stellen; Firmenangaben im Embed.
// Migration 033 ist live. Nur die Auswahl der Spalten ist auf Angemeldete beschränkt; Gäste dürfen per 047 dublette_von, gruppe_staedte und gruppe_remote lesen (Q869/Q953/Q972): Haupteinträge, Stadt-Filter über die Gruppe; gruppe_staedte steht in SPALTEN, damit die Karte weitere Orte zeigt.
const NEUE_SPALTEN = "f_gehalt_min,f_gehalt_max,f_erfahrung,f_abschluss,f_fuehrung,f_vertrieb,f_buerotage,f_remote_gebiet,f_workation,f_befristet,f_urlaubstage,f_variabel,f_vermittler,f_kundenbranche,f_ghost,f_schaetz_min,f_schaetz_max,f_schaetz_quelle,f_schaetz_anzahl,dublette_von,gruppe_remote";
export const SPALTEN_ANGEMELDET = SPALTEN.replace(",companies!inner(", `,${NEUE_SPALTEN},companies!inner(mitarbeitende_ca,eigentuemer,geschaeftsmodell,`);

// Nutzerdaten für die Abfrage. abschluss = gespeichertes "Mein Abschluss" (such_einstellung), gilt nur ohne abschluss in der Adresse.
export type AbfrageOpt = { angemeldet: boolean; sperrliste: string[]; synonyme: string[][]; abschluss?: number | null; pendel?: boolean };
const GAST: AbfrageOpt = { angemeldet: false, sperrliste: [], synonyme: [] };

// Nutzerdaten der Angemeldeten (Phase 5), einmal geladen fuer Stellenliste und aufgeklappte Firmen. undefined = Gast.
// owner: nur der Nachtlauf (Generalschlüssel, keine Zeilenrechte) filtert die drei Nutzertabellen selbst auf ein Konto.
export async function ladeAbfrageOpt(sb: SupabaseClient, angemeldet: boolean, owner?: string): Promise<AbfrageOpt | undefined> {
  if (!angemeldet) return undefined;
  const von = <T,>(q: T): T => (owner ? (q as unknown as { eq: (c: string, v: string) => T }).eq("owner_id", owner) : q);
  const [sperr, syn, such] = await Promise.all([von(sb.from("sperrliste").select("unternehmen")), von(sb.from("synonymgruppen").select("begriffe")), von(sb.from("such_einstellung").select("abschluss")).maybeSingle()]);
  if (owner && (sperr.error || syn.error || such.error)) return undefined; // Nachtlauf: kein Rückfall auf Standardwerte
  return { angemeldet: true, sperrliste: (sperr.data ?? []).map((s: { unternehmen: string }) => s.unternehmen), synonyme: syn.error ? [] : (syn.data ?? []).map((g: { begriffe: string[] }) => g.begriffe), abschluss: such.error ? null : such.data?.abschluss ?? null };
}

// Logos nur der Firmen auf der Seite. Gäste dürfen logo_url nicht lesen (Migration 007): keine Abfrage, nur Buchstaben-Kreise.
export async function ladeLogos(sb: SupabaseClient, angemeldet: boolean, firmen: string[]): Promise<{ data: { name: string; logo_url: string }[] | null; error: unknown }> {
  if (!angemeldet) return { data: [], error: null };
  return sb.from("companies").select("name,logo_url").not("logo_url", "is", null).in("name", [...new Set(firmen)]);
}

// Suchbegriff plus alle Begriffe seiner Synonymgruppen (ODER).
const begriffe = (q: string, gruppen: string[][]) => [q, ...gruppen.filter((g) => g.some((b) => b.toLowerCase() === q.toLowerCase())).flat().filter((b) => b.toLowerCase() !== q.toLowerCase())];

// Eine Abfrage aus dem Filter. companies!inner + aktiv=true blendet Stellen inaktiver Firmen aus.
// spalten: tabelle/rpc ersetzen die Auswahl (Listenansicht), fehlen sie, gelten die Standardspalten; die Filter bleiben dieselben.
// ohneZaehlung: kein count (Seiten werden nur durchgeblättert). nurZaehlung: nur die Zahl, keine Zeilen (head). geschaetzt: Planer-Schätzung (count=planned) statt exakt.
export function stellenFilter(sb: SupabaseClient, f: Filter, spalten?: { tabelle?: string; rpc?: string; ohneZaehlung?: boolean; nurZaehlung?: boolean; geschaetzt?: boolean }, opt: AbfrageOpt = GAST) {
  const count = spalten?.geschaetzt ? "planned" as const : "exact" as const;
  const zaehlung = spalten?.nurZaehlung ? { count, head: true as const } : spalten?.ohneZaehlung ? undefined : { count };
  const basis = opt.angemeldet ? SPALTEN_ANGEMELDET : SPALTEN;
  const mitListe = f.liste.length > 0 || f.rangkategorie.length > 0;
  const pendel = opt.pendel && (f.pendel_max !== null || f.pendel_bekannt);
  // Die Funktion liefert eine Zeile je Stelle. PostgREST filtert, zählt und sortiert global, erst dann folgt range().
  // count exact: estimated (#162) zeigte über 1000 Treffern die Planer-Schätzung (live ~1.100 statt ~22.400, Seiten endeten bei 23).
  let q = mitListe
    ? sb.rpc(pendel ? 'ranking_pendel_stellen' : 'ranking_stellen', { p_listen: f.liste, ...(f.rangkategorie.length || pendel ? { p_kategorien: f.rangkategorie } : {}), ...(pendel ? { p_max: f.pendel_max, p_nur_bekannt: f.pendel_bekannt } : {}), ...(f.volltext && (f.q || ausschlussWoerter(f.ohne).length) ? { p_volltext: true } : {}) }, zaehlung)
      .select(spalten?.rpc ?? basis.slice(0, basis.indexOf("companies!inner")) + "companies")
    // Die View gibt es nur für Angemeldete; die Seite lässt sort=passung nur für Konten mit Passung zu.
    : (pendel ? sb.rpc('pendel_stellen', { p_max: f.pendel_max, p_nur_bekannt: f.pendel_bekannt }, zaehlung) : sb.from(f.sort === "passung" ? "stellen_passung" : "jobs")).select(spalten?.tabelle ?? (f.sort === "groesse" ? basis.replace("groesse_rang,", "groesse_rang,groesse_sort,") : basis), zaehlung)
      .eq("status", "offen").eq("sichtbar", true).eq("companies.aktiv", true);
  q = q.is("dublette_von", null); // auch Gäste: nur Haupteinträge (Q869, Migration 047 gibt anon die Spalte frei)
  if (f.groesse.length) q = q.in(mitListe ? "groesse_klasse" : "companies.groesse_klasse", f.groesse);
  if (f.kategorie.length) q = q.overlaps(mitListe ? "kategorie" : "companies.kategorie", arr(f.kategorie));
  if (f.level.length) q = q.in("erfahrungslevel", f.level);
  if (f.modell.length) q = q.in("arbeitsmodell", f.modell);
  if (f.vertrag.length) q = q.in("vertragsart", f.vertrag);
  if (f.bereich.length) q = q.in("abteilung", f.bereich);
  if (f.firma.length) q = q.in("unternehmen", f.firma);
  if (f.stadt.length) {
    const orte = f.stadt.filter((s) => s !== "Remote");
    const teile = orte.length ? [`staedte.ov.${arr(orte)}`] : [];
    if (orte.length) teile.push(`gruppe_staedte.ov.${arr(orte)}`); // Dublettengruppe: auch Orte der zusammengeführten Einträge
    teile.push("remote.eq.true"); // Remote-Stellen bleiben bei jedem Stadt-Filter sichtbar, wie beim Pendelfilter (Q872)
    teile.push("gruppe_remote.eq.true");
    q = q.or(teile.join(","));
  }
  if (f.land.length) q = q.in("land", f.land); // Spalte erst nach Migration 005; ohne sie gibt es in der Oberfläche keinen Land-Filter
  const feld = mitListe ? "text" : "volltext"; // Ranking-Funktionen (anonymer Rückgabetyp) haben kein volltext(); ihre Spalte text enthält seit Migration 052 den Volltext (Text oder Abschnitte)
  if (f.q) {
    const suchwort = f.q.trimEnd();
    q = q.or(suchBedingung(begriffe(suchwort, opt.angemeldet ? opt.synonyme : []), f.volltext, suchwort !== f.q, feld));
  }
  for (const b of ausschlussBedingungen(ausschlussWoerter(f.ohne), f.volltext, feld)) q = q.or(b);
  // Stellen ohne Pflicht-Stufe (kein Deutsch, nur von Vorteil, ohne Niveau, noch nicht nachgerüstet) bleiben sichtbar.
  const de = stufenRang(f.deutsch);
  if (de !== null) q = q.or(`deutsch_stufe.is.null,deutsch_stufe.lte.${de}`);
  if (f.seit) q = q.gte("erstmals_gesehen", onlineSeitGrenze(f.seit, new Date()));
  return opt.angemeldet ? neueFilter(q, f, opt, mitListe) : q;
}

// Phase 5, nur Angemeldete. Ohne Angabe sichtbar: Bedingung als or(<spalte>.is.null, <bedingung>); nur_angabe lässt is.null weg.
// Firmenspalten: im Tabellenpfad or() mit referencedTable "companies" (Spalten ohne Präfix; companies!inner entfernt die Stelle), in ranking_stellen top-level.
function neueFilter<T extends { or: (s: string, o?: { referencedTable: string }) => T; is: (c: string, v: null) => T; not: (c: string, o: string, v: string) => T }>(q: T, f: Filter, opt: AbfrageOpt, mitListe: boolean): T {
  const gesperrt = [...new Set([...opt.sperrliste, ...f.ohne_firma])];
  if (gesperrt.length) q = q.not("unternehmen", "in", liste(gesperrt));
  const bed = (spalte: string, b: string, firma = false) => { q = q.or(f.nur_angabe ? b : `${spalte}.is.null,${b}`, firma && !mitListe ? { referencedTable: "companies" } : undefined); };
  if (f.ma_von !== null) bed("mitarbeitende_ca", `mitarbeitende_ca.gte.${f.ma_von}`, true);
  if (f.ma_bis !== null) bed("mitarbeitende_ca", `mitarbeitende_ca.lte.${f.ma_bis}`, true);
  if (f.eigentuemer.length) bed("eigentuemer", `eigentuemer.ov.${arr(f.eigentuemer)}`, true);
  if (f.geschaeft.length) bed("geschaeftsmodell", `geschaeftsmodell.in.${liste(f.geschaeft)}`, true);
  if (f.kunde.length) bed("f_kundenbranche", `f_kundenbranche.ov.${arr(f.kunde)}`);
  if (f.erf_max !== null) bed("f_erfahrung", `f_erfahrung.lte.${f.erf_max}`);
  if (f.fuehrung) bed("f_fuehrung", `f_fuehrung.eq.${f.fuehrung === "mit"}`);
  if (f.vertrieb.length) bed("f_vertrieb", `f_vertrieb.in.${liste(f.vertrieb)}`);
  const abschluss = f.abschluss === "alle" ? null : f.abschluss ? Number(f.abschluss) : opt.abschluss ?? null;
  if (abschluss !== null) bed("f_abschluss", `f_abschluss.lte.${abschluss}`);
  if (f.gehalt_min !== null) {
    const n = f.gehalt_min;
    // Schätzung zählt nur mit schaetzung=1 und nur ohne eigene Angabe: coalesce(f_gehalt_max, f_schaetz_max)
    const ohneNull = f.schaetzung ? `f_gehalt_max.gte.${n},and(f_gehalt_max.is.null,f_schaetz_max.gte.${n})` : `f_gehalt_max.gte.${n}`;
    q = q.or(f.nur_angabe ? ohneNull : f.schaetzung ? `and(f_gehalt_max.is.null,f_schaetz_max.is.null),${ohneNull}` : `f_gehalt_max.is.null,${ohneNull}`);
  }
  if (f.befristet) bed("f_befristet", `f_befristet.eq.${f.befristet === "ja"}`);
  if (f.urlaub_min !== null) bed("f_urlaubstage", `f_urlaubstage.gte.${f.urlaub_min}`);
  if (f.variabel) bed("f_variabel", "f_variabel.eq.true");
  if (f.buero_max !== null) bed("f_buerotage", `f_buerotage.lte.${f.buero_max}`);
  if (f.remote_gebiet.length) bed("f_remote_gebiet", `f_remote_gebiet.in.${liste(f.remote_gebiet)}`);
  if (f.workation) bed("f_workation", "f_workation.eq.true");
  if (f.ohne_ghost) bed("f_ghost", "f_ghost.eq.{}");
  if (f.ohne_vermittler) bed("f_vermittler", "f_vermittler.eq.false");
  return q;
}

// Nur die Planer-Schätzung, ohne Treffer zu lesen: ohne limit 0 rechnet PostgREST für page_total die Abfrage bis db-max-rows (1000) aus.
export const schaetzung = (sb: SupabaseClient, f: Filter, opt: AbfrageOpt | undefined) => stellenFilter(sb, f, { nurZaehlung: true, geschaetzt: true }, opt).limit(0);

// opt fehlt = Gast (alte Aufrufer und Tests unverändert). spalten wie bei stellenFilter (Auswahl, Zählung).
export function stellenAbfrage(sb: SupabaseClient, f: Filter, opt: AbfrageOpt = GAST, spalten: Parameters<typeof stellenFilter>[2] = {}) {
  const mitListe = f.liste.length > 0 || f.rangkategorie.length > 0;
  const q = stellenFilter(sb, f, spalten, opt);
  const { von, bis } = seitenBereich(f.seite);
  // Standardrichtung: passung kleinster Sortwert zuerst, groesse größte zuerst, neu/rangliste neueste zuerst
  // (rangliste sortiert bis zur Listenansicht wie neu); "auf" kehrt um. Ohne Ergebnis/Größenangabe immer am Ende (nullsFirst: false).
  const um = f.richtung === "auf";
  const gr = (spalte: string, aufsteigend = !um) => q.order(spalte, { ascending: aufsteigend, nullsFirst: false });
  const o = f.sort === "passung" ? q.order("passung_sortwert", { ascending: !um, nullsFirst: false }).order("erstmals_gesehen", { ascending: false }).order("id")
    : f.sort === "groesse" ? (mitListe
      // rpc: groesse_rang immer aufsteigend, damit 99 (unbekannt) auch bei "größte zuerst" nicht vorn steht.
      ? gr("companies->groesse_sort", um).order("companies->groesse_rang", { ascending: true }) : gr("companies(groesse_sort)", um))
    .order("erstmals_gesehen", { ascending: false }).order("id")
    : q.order("erstmals_gesehen", { ascending: um }).order("id");
  return o.range(von, bis);
}
