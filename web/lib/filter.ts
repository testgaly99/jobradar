import { stufenRang } from "./sprachniveau.ts";

// Reine Funktionen: URL <-> Filter. Mehrfachwerte stehen als wiederholte Parameter (?stadt=A&stadt=B).
export const GRUPPEN = ["liste", "rangkategorie", "groesse", "kategorie", "level", "modell", "vertrag", "bereich", "firma", "stadt", "land"] as const;
export const RANKING_KATEGORIEN = ["Top-Arbeitgeber", "Beliebt bei Studierenden", "Große Unternehmen", "Börsennotiert", "Innovation", "Wachstum & Startups", "Top-Gehalt Tech", "Bayern"] as const;
export type Gruppe = (typeof GRUPPEN)[number];
export const SEIT_WERTE = ["heute", "3", "7", "30"] as const;
export type Seit = (typeof SEIT_WERTE)[number];
export const SORTIERUNG = ["passung", "neu", "groesse", "rangliste"] as const;
export type Sortierung = (typeof SORTIERUNG)[number];
export type Filter = Record<Gruppe, string[]> & { q: string; ohne: string; volltext: boolean; seit: Seit | ""; seite: number; sort: Sortierung; richtung: Richtung; deutsch: string; rangliste: string } & NeuerFilter;
// Phase 5 (nur Angemeldete): Zahlen = null ohne Wert; "" = aus. abschluss "" = gespeicherte Wahl, "alle" = aus.
export type NeuerFilter = {
  ma_von: number | null; ma_bis: number | null; eigentuemer: string[]; geschaeft: string[]; kunde: string[]; erf_max: number | null;
  fuehrung: "" | "mit" | "ohne"; vertrieb: string[]; abschluss: string; gehalt_min: number | null; befristet: "" | "ja" | "nein";
  urlaub_min: number | null; variabel: boolean; buero_max: number | null; remote_gebiet: string[]; workation: boolean;
  ohne_ghost: boolean; ohne_vermittler: boolean; ohne_firma: string[]; nur_angabe: boolean; schaetzung: boolean;
  pendel_max: number | null; pendel_bekannt: boolean;
};
const EIGENTUEMER = ["boersennotiert", "konzerntochter", "oeffentlich", "familie"];
const GESCHAEFT = ["hersteller", "zulieferer", "dienstleister", "beratung", "handel", "software", "finanz"];
const VERTRIEB = ["kein", "etwas", "ueberwiegend"];
const REMOTE_GEBIET = ["de", "eu", "welt"];
// "ab" = Standardrichtung der Sortierung (beste/neueste/größte zuerst, Platz 1 zuerst), "auf" = umgekehrt.
export type Richtung = "auf" | "ab";
type Params = Record<string, string | string[] | undefined>;

export const PRO_SEITE = 50;

// Nur vollständig sicher darstellbare Bereiche verwenden; ungültig bleibt wie bisher Seite 1.
export function seitenBereich(seite: number): { seite: number; von: number; bis: number } {
  const von = (seite - 1) * PRO_SEITE;
  const bis = von + (PRO_SEITE - 1);
  return Number.isSafeInteger(seite) && seite >= 1 && Number.isSafeInteger(von) && Number.isSafeInteger(bis)
    ? { seite, von, bis } : { seite: 1, von: 0, bis: PRO_SEITE - 1 };
}

const liste = (v: string | string[] | undefined, bereinigen = (s: string) => s.trim()) =>
  [...new Set((Array.isArray(v) ? v : v === undefined ? [] : [v]).map(bereinigen).filter(Boolean))];

function suchtext(s: string): string {
  const text = s.trim();
  return text && s.endsWith(" ") ? text + " " : text;
}

const zahl = (v: string | string[] | undefined, max = Number.MAX_SAFE_INTEGER): number | null => {
  const t = liste(v)[0];
  return t !== undefined && /^\d+$/.test(t) && Number(t) <= max ? Number(t) : null;
};
const nur = (v: string | string[] | undefined, erlaubt: string[]) => liste(v).filter((x) => erlaubt.includes(x));

export function leseFilter(p: Params): Filter {
  const f = { q: liste(p.q, suchtext)[0] ?? "", ohne: liste(p.ohne)[0] ?? "", volltext: liste(p.volltext)[0] === "1", seit: "", seite: 1, sort: "neu", richtung: liste(p.dir)[0] === "auf" ? "auf" : "ab", deutsch: "", rangliste: liste(p.rl)[0] || "alle" } as Filter;
  for (const g of GRUPPEN) f[g] = liste(p[g]);
  const seit = liste(p.seit)[0] as Seit;
  if (SEIT_WERTE.includes(seit)) f.seit = seit;
  const so = (liste(p.sort)[0] === "rang" ? "rangliste" : liste(p.sort)[0]) as Sortierung; // alte Adressen
  if (SORTIERUNG.includes(so)) f.sort = so;
  f.seite = seitenBereich(Number(liste(p.seite)[0])).seite;
  // Stufe oder "alle" (= gespeicherte Wahl für diesen Aufruf aus); Unsinn wird verworfen
  const de = liste(p.deutsch)[0] ?? "";
  if (de === "alle" || stufenRang(de) !== null) f.deutsch = de;
  const a = liste(p.abschluss)[0] ?? "";
  f.abschluss = a === "alle" || /^[1-4]$/.test(a) ? a : "";
  f.ma_von = zahl(p.ma_von); f.ma_bis = zahl(p.ma_bis); f.erf_max = zahl(p.erf_max); f.gehalt_min = zahl(p.gehalt_min);
  f.urlaub_min = zahl(p.urlaub_min); f.buero_max = zahl(p.buero_max, 5);
  f.eigentuemer = nur(p.eigentuemer, EIGENTUEMER); f.geschaeft = nur(p.geschaeft, GESCHAEFT); f.vertrieb = nur(p.vertrieb, VERTRIEB);
  f.remote_gebiet = nur(p.remote_gebiet, REMOTE_GEBIET);
  f.kunde = liste(p.kunde).filter((x) => x.length <= 100); f.ohne_firma = liste(p.ohne_firma).filter((x) => x.length <= 100);
  const fu = liste(p.fuehrung)[0]; f.fuehrung = fu === "mit" || fu === "ohne" ? fu : "";
  const be = liste(p.befristet)[0]; f.befristet = be === "ja" || be === "nein" ? be : "";
  const an = (k: string) => liste(p[k])[0] === "1";
  f.variabel = an("variabel"); f.workation = an("workation"); f.ohne_ghost = an("ohne_ghost"); f.ohne_vermittler = an("ohne_vermittler");
  f.nur_angabe = an("nur_angabe"); f.schaetzung = an("schaetzung");
  const pendel = zahl(p.pendel_max);
  f.pendel_max = pendel !== null && [15, 30, 45, 60, 90].includes(pendel) ? pendel : null;
  f.pendel_bekannt = an('pendel_bekannt');
  return f;
}

export function filterZuUrl(f: Filter): string {
  const u = new URLSearchParams();
  for (const g of GRUPPEN) for (const v of f[g]) u.append(g, v);
  if (f.q) u.set("q", f.q);
  if (f.ohne) u.set("ohne", f.ohne);
  if (f.volltext) u.set("volltext", "1");
  if (f.seit) u.set("seit", f.seit);
  if (f.sort !== "neu") u.set("sort", f.sort);
  if (f.deutsch) u.set("deutsch", f.deutsch);
  if (f.richtung === "auf") u.set("dir", "auf");
  if (f.rangliste !== "alle") u.set("rl", f.rangliste);
  for (const [k, v] of [["ma_von", f.ma_von], ["ma_bis", f.ma_bis]] as const) if (v !== null) u.set(k, String(v));
  for (const v of f.eigentuemer) u.append("eigentuemer", v);
  for (const v of f.geschaeft) u.append("geschaeft", v);
  for (const v of f.kunde) u.append("kunde", v);
  if (f.erf_max !== null) u.set("erf_max", String(f.erf_max));
  if (f.fuehrung) u.set("fuehrung", f.fuehrung);
  for (const v of f.vertrieb) u.append("vertrieb", v);
  if (f.abschluss) u.set("abschluss", f.abschluss);
  if (f.gehalt_min !== null) u.set("gehalt_min", String(f.gehalt_min));
  if (f.befristet) u.set("befristet", f.befristet);
  if (f.urlaub_min !== null) u.set("urlaub_min", String(f.urlaub_min));
  if (f.variabel) u.set("variabel", "1");
  if (f.buero_max !== null) u.set("buero_max", String(f.buero_max));
  for (const v of f.remote_gebiet) u.append("remote_gebiet", v);
  for (const k of ["workation", "ohne_ghost", "ohne_vermittler"] as const) if (f[k]) u.set(k, "1");
  for (const v of f.ohne_firma) u.append("ohne_firma", v);
  if (f.nur_angabe) u.set("nur_angabe", "1");
  if (f.schaetzung) u.set("schaetzung", "1");
  if (f.pendel_max !== null) u.set('pendel_max', String(f.pendel_max));
  if (f.pendel_bekannt) u.set('pendel_bekannt', '1');
  const { seite } = seitenBereich(f.seite);
  if (seite > 1) u.set("seite", String(seite));
  const s = u.toString();
  return s ? `/stellen?${s}` : "/stellen";
}

// Macht aus Nutzereingabe ein Muster fuer PostgREST `ilike` innerhalb von .or(): %, _ und \ werden
// ilike-maskiert, danach wird das Ganze in "..." gesetzt, damit , ( ) den Filter nicht aufbrechen.
export function escapeIlike(s: string): string {
  const m = s.replace(/[\\%_]/g, "\\$&");
  return `"%${m.replace(/[\\"]/g, "\\$&")}%"`;
}

// Datum (YYYY-MM-DD) plus n Tage, ohne Zeitzonen-Fallen.
export function tagePlus(iso: string, n: number): string {
  const d = new Date(`${iso}T00:00:00Z`);
  d.setUTCDate(d.getUTCDate() + n);
  return d.toISOString().slice(0, 10);
}

export function heuteLokal(): string {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

// Größenklassen in fester Reihenfolge (alphabetisch wäre "1.000+" vor "<50").
export const GROESSEN_REIHENFOLGE = ["<50", "50–249", "250–999", "1.000+"];

export const LEVEL_REIHENFOLGE = ["Junior", "Mid", "Senior", "Lead"];

// Facettenwerte: Größe und Level in fester Reihenfolge (Unbekanntes ans Ende), sonst alphabetisch.
export function facettenSortieren(g: Gruppe, namen: string[]): string[] {
  const reihe = g === "groesse" ? GROESSEN_REIHENFOLGE : g === "level" ? LEVEL_REIHENFOLGE : [];
  const rang = (n: string) => { const i = reihe.indexOf(n); return i < 0 ? 99 : i; };
  return [...namen].sort((a, b) => rang(a) - rang(b) || a.localeCompare(b, "de"));
}

const LEVEL: Record<string, string> = {
  Junior: "Junior (0–2 Jahre)", Mid: "Mid (2–5 Jahre)", Senior: "Senior (5–8 Jahre)", Lead: "Lead (8+ Jahre)",
};
export const levelText = (level: string): string => LEVEL[level] ?? level;

export const lokal = (d: Date) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;

// Frühestes Datum (YYYY-MM-DD, lokal) für "Online seit".
export function onlineSeitGrenze(wahl: Seit, jetzt: Date): string {
  return wahl === "heute" ? lokal(jetzt) : tagePlus(lokal(jetzt), -Number(wahl));
}

// "Neu" = seit höchstens 3 Tagen online.
// shortcut: echte Veröffentlichungsdaten aus dem ATS (Ashby publishedAt, Greenhouse first_published, Recruitee published_at,
// JSON-LD datePosted) kommen mit Phase 4 als Spalte veroeffentlicht_am; bis dahin gilt "erstmals gesehen".
// Stellen des allerersten Laufs tragen nur dessen Datum, sind also nicht wirklich neu.
export const istNeu = (erstmals: string, jetzt: Date, ersterLauf: string | null = null): boolean =>
  erstmals >= tagePlus(lokal(jetzt), -3) && !(ersterLauf && erstmals <= ersterLauf);

export function stadtAnzeige(staedte: string[], gefiltert: string[], gruppe: string[] = []): string {
  const orte = [...new Set([...staedte, ...gruppe])];
  const ort = orte.find((s) => gefiltert.includes(s)) ?? orte[0];
  if (!ort) return "";
  const weitere = orte.length - 1;
  return weitere ? `${ort} +${weitere} ${weitere === 1 ? "weiterer Ort" : "weitere Orte"}` : ort;
}

// Zwei Schichten in einem Durchgang: POSIX-Regex-Escape, dann PostgREST-Quoting (\ und " im "…"-Wert).
// stern: * bleibt Platzhalter wie bisher bei ilike (PostgREST liest * als %), nur bei der Teilwort-Suche (Nachprüfung N1).
const regexWort = (q: string, stern = false) => q.replace(/[.*+?^{}$()|[\]\\"]/g, (c) => (c === "*" && stern ? ".*" : c === "\\" ? "\\\\\\\\" : c === '"' ? '\\"' : "\\\\" + c));
const ganzesWort = (rx: string) => `"(^|[^[:alnum:]_])${rx}($|[^[:alnum:]_])"`;
// Alle Wörter als EIN Regex (w1|w2|…): volltext() baut den Abschnittstext je Prädikat neu, mehrere Prädikate kosten je Zeile mehrfach (Final-Review I1).
const regexGruppe = (woerter: string[], stern = false) => `(${woerter.map((w) => regexWort(w, stern)).join("|")})`;

// Baustein für PostgREST .or(): Suchwort samt Synonymen (ODER); Standard nur Titel, mit Volltext auch der Anzeigentext.
// feld: "volltext" = berechnetes Feld (Migration 052); die Ranking-Funktionen haben es nicht, ihre Spalte "text" enthält seit 052 denselben Volltext.
export function suchBedingung(woerter: string[], volltext: boolean, ganzerBegriff = false, feld: "volltext" | "text" = "volltext"): string {
  const titel = woerter.map((w) => (ganzerBegriff ? `titel.imatch.${ganzesWort(regexWort(w))}` : `titel.ilike.${escapeIlike(w)}`));
  if (!volltext) return titel.join(",");
  const gruppe = regexGruppe(woerter, !ganzerBegriff);
  return [...titel, `${feld}.imatch.${ganzerBegriff ? ganzesWort(gruppe) : `"${gruppe}"`}`].join(",");
}

// Ausschluss-Suche: Wörter durch Komma oder Leerzeichen getrennt; Einzelzeichen und Doppelte fallen weg, höchstens 10.
export function ausschlussWoerter(ohne: string): string[] {
  const gesehen = new Set<string>();
  return ohne.split(/[\s,;]+/).filter((w) => w.length > 1 && !gesehen.has(w.toLowerCase()) && gesehen.add(w.toLowerCase())).slice(0, 10);
}

// Je Bedingung ein .or()-Baustein (mehrere .or() werden UND-verknüpft): je Wort einer für den Titel, einer für alle Wörter im Anzeigentext.
// "is.null" behält Stellen ohne Titel/Text, sonst würde "not imatch" auf NULL sie stillschweigend wegfiltern; volltext() ist nie NULL, text (Ranking-Funktionen) schon.
export function ausschlussBedingungen(woerter: string[], volltext: boolean, feld: "volltext" | "text" = "volltext"): string[] {
  const titel = woerter.map((w) => `titel.is.null,titel.not.ilike.${escapeIlike(w)}`);
  if (!volltext || !woerter.length) return titel;
  const muster = `"${regexGruppe(woerter, true)}"`;
  return [...titel, feld === "volltext" ? `volltext.not.imatch.${muster}` : `text.is.null,text.not.imatch.${muster}`];
}

export const AUSGEBLENDET_BRANCHE = "Startup / Venture-finanziert";

// Ohne Land-Facette (Migration 005 fehlt) gibt es keine Spalte jobs.land: Land-Filter wird ignoriert.
export const landNurMitFacette = (f: Filter, hatLand: boolean): Filter => (hatLand ? f : { ...f, land: [] });

// Job-ids sind "<firma>:<ext>"; Firmenname darf Leerzeichen enthalten.
export const ID_FORM = /^[^:]{1,100}:\S{1,200}$/;

// Formular -> Adresse. Leere Werte und seite entfallen; sort=neu bleibt, weil es ein ausdrücklich gewählter Wunsch ist.
// Suchfeld (q, volltext) kommt nur beim Absenden der Suche aus dem Formular, sonst bleibt der Stand aus der aktuellen Adresse.
export function formZuUrl(aktion: string, form: URLSearchParams, aktuell: URLSearchParams, mitSuche: boolean, textFelder: string[] = ["q", "ohne", "volltext"]): string {
  const u = new URLSearchParams();
  const suche = (k: string) => textFelder.includes(k);
  const wert = (k: string, v: string) => aktion === "/stellen" && k === "q" ? suchtext(v) : v.trim();
  for (const [k, v] of form) if (v.trim() !== "" && k !== "seite" && (mitSuche || !suche(k))) u.append(k, wert(k, v));
  if (!mitSuche) for (const [k, v] of aktuell) if (suche(k) && v.trim() !== "") u.append(k, wert(k, v));
  const s = u.toString();
  return s ? `${aktion}?${s}` : aktion;
}

// Start-Sortierung ohne sort in der Adresse: gemerkte Wahl (Cookie), sofern bekannt und verfügbar, sonst Passung bzw. neu.
export function standardSortierung(passungVerfuegbar: boolean, cookie: string | undefined): Sortierung {
  const c = SORTIERUNG.find((s) => s === cookie);
  return c && (c !== "passung" || passungVerfuegbar) ? c : passungVerfuegbar ? "passung" : "neu";
}

// Gemerkte Sortierung aus dem Cookie; jedes Feld wird einzeln geprüft (rl gegen den Katalog prüft die Seite).
export function sortCookie(roh: string | undefined): { sort?: string; dir?: Richtung; rl?: string } {
  let c: { sort?: unknown; dir?: unknown; rl?: unknown } = {};
  try { c = JSON.parse(roh ?? "{}") ?? {}; } catch { /* kaputtes Cookie: Standard */ }
  return {
    sort: typeof c.sort === "string" && SORTIERUNG.some((x) => x === c.sort) ? c.sort : undefined,
    dir: c.dir === "auf" || c.dir === "ab" ? c.dir : undefined,
    rl: typeof c.rl === "string" && c.rl.length > 0 && c.rl.length < 100 ? c.rl : undefined,
  };
}
