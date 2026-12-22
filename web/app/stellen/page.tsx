import Link from "next/link";
import { cookies } from "next/headers";
import { createClient } from "@/lib/supabase/server";
import { aktuellerNutzer } from "@/lib/nutzer";
import type { Filter } from "@/lib/filter";
import { datumDe } from "@/lib/bewerbung";
import { AUSGEBLENDET_BRANCHE, GRUPPEN, RANKING_KATEGORIEN, SORTIERUNG, facettenSortieren, filterZuUrl, heuteLokal, landNurMitFacette, leseFilter, levelText, sortCookie, standardSortierung, tagePlus, type Gruppe, type Sortierung } from "@/lib/filter";
import { PRO_SEITE, ladeAbfrageOpt, stellenAbfrage } from "@/lib/stellen";
import { stellenMitRueckfall, trefferOhneFilter } from "@/lib/stellen-rueckfall";
import { rueckfall, zaehleNeueFilter } from "@/lib/stellendaten";
import { sucheSpeichern } from "./actions";
import { sucheLoeschen } from "../konto/actions";
import { ladeListenAnsicht } from "@/lib/listen-ansicht";
import { passungVerfuegbar } from "@/lib/passung";
import CvAbgleichStart from "../cv-abgleich-start";
import SuchLink from "./such-link";
import FilterBlock from "./filterblock";
import FilterClient from "./filter-client";
import SortierAuswahl from "./sortierung";
import ListenAnsicht from "./listen-ansicht";
import StellenKarten, { type Job } from "./stellen-karten";
import { ladeRankingKatalog, ladeStoebernLinks, rankingFilter, rankingHinweis } from "@/lib/rankings";
import { STUFEN, deutschWirksam } from "@/lib/sprachniveau";
import { ladePendelStand, pendelFehlt } from '@/lib/pendel-daten';

// Spalte jobs.deutsch_stufe fehlt (Migration 013 offen): Postgres 42703, PostgREST PGRST204
const OHNE_DEUTSCH_SPALTE = ["42703", "PGRST204"];

// Postgres 42P01/42501/42703, PostgREST PGRST200/201/205: View fehlt, nicht lesbar oder Einbettung nicht erkannt
const PASSUNG_FEHLT = ["42P01", "42501", "42703", "PGRST200", "PGRST201", "PGRST205"];

const TITEL: Record<Gruppe, string> = {
  liste: "Liste",
  rangkategorie: "Kategorie",
  groesse: "Größe", kategorie: "Branche", level: "Erfahrungslevel", modell: "Arbeitsmodell",
  vertrag: "Vertragsart", bereich: "Funktion", firma: "Unternehmen", stadt: "Stadt", land: "Land",
};
type Facetten = Partial<Record<Gruppe, Record<string, number>>>;

// Phase 5: Werte der neuen Auswahlfilter (Schlüssel wie in der Adresse); Kundenbranche kommt aus den Facetten.
const EIGENTUEMER: [string, string][] = [["boersennotiert", "Börsennotiert"], ["konzerntochter", "Konzerntochter"], ["oeffentlich", "Öffentliche Hand"], ["familie", "Familienunternehmen"]];
const GESCHAEFT: [string, string][] = [["hersteller", "Hersteller"], ["zulieferer", "Zulieferer"], ["dienstleister", "Dienstleister"], ["beratung", "Beratung"], ["handel", "Handel"], ["software", "Software/Plattform"], ["finanz", "Finanzdienstleister"]];
const VERTRIEB: [string, string][] = [["kein", "Kein Vertrieb"], ["etwas", "Etwas Vertrieb"], ["ueberwiegend", "Überwiegend Vertrieb"]];
const REMOTE_GEBIET: [string, string][] = [["de", "Deutschland"], ["eu", "EU"], ["welt", "Weltweit"]];
const ABSCHLUSS = ["Ausbildung", "Bachelor", "Master", "Promotion"];
const NEU_KEYS = ["ma_von", "ma_bis", "eigentuemer", "geschaeft", "kunde", "erf_max", "fuehrung", "vertrieb", "abschluss", "gehalt_min", "befristet", "urlaub_min", "variabel", "buero_max", "remote_gebiet", "workation", "ohne_ghost", "ohne_vermittler", "ohne_firma", "nur_angabe", "schaetzung"] as const;
// Filter ohne die neuen Felder (Gäste, Migration 033 fehlt): Werte aus der Adresse wirken dann nicht.
const ohneNeue = (f: Filter): Filter => { const leer = leseFilter({}); return { ...f, ...Object.fromEntries(NEU_KEYS.map((k) => [k, leer[k]])) } as Filter; };

const Haken = ({ name, wert, an, text }: { name: string; wert: string; an: boolean; text: string }) => (
  <label className="option"><input type="checkbox" name={name} value={wert} defaultChecked={an} /><span>{text}</span></label>
);
const Zahl = ({ name, titel, wert, max }: { name: string; titel: string; wert: number | null; max?: number }) => (
  <label>{titel}<input type="number" inputMode="numeric" name={name} min={0} max={max} defaultValue={wert ?? ""} /></label>
);

export default async function Seite({ searchParams }: { searchParams: Promise<Record<string, string | string[] | undefined>> }) {
  const sp = await searchParams;
  let roh = leseFilter(sp);
  const sb = await createClient();
  const nutzer = await aktuellerNutzer();
  // Alle voneinander unabhängigen Ladevorgänge gleichzeitig: jede Supabase-Anfrage kostet eine Netzrunde (Ladezeit 15.12.).
  const [pendel0, passung, fac, katalog, [opt0, suchen], sprach, stoebern] = await Promise.all([
    nutzer ? ladePendelStand(sb) : null,
    passungVerfuegbar(sb, nutzer),
    // Facetten: ohne Migration 005 fehlt "land", dann wird ein ?land= ignoriert statt die Abfrage zu sprengen;
    // fehlt die Funktion noch (002_facetten.sql), gibt es Filter ohne Zahlen.
    sb.rpc("facetten"),
    // Besucher ohne Konto dürfen den Anzeigentext nicht lesen (Migration 007): Suche und Ausschluss nur im Titel.
    ladeRankingKatalog(sb, !!nutzer),
    // Phase 5 (nur Angemeldete): Nutzerdaten laden. Ohne Migration 033 ist opt undefined und Liste und Filter laufen wie früher.
    nutzer ? Promise.all([ladeAbfrageOpt(sb, true), sb.from("suchen").select("id,name,adresse").order("name")]) : [undefined, null] as const,
    // Gespeicherte Spracheinstellung (Konto); fehlt die Tabelle (Migration 013), gilt nur die Adresse.
    nutzer ? sb.from("sprach_einstellung").select("zeigen,niveau").maybeSingle() : { data: null, error: null },
    ladeStoebernLinks(sb, !!nutzer),
  ]);
  let pendel = pendel0;
  // Gemerkte Sortierung (Cookie) gilt ohne gültiges sort in der Adresse (auch alte Adressen mit sort=firma/titel).
  const s0 = [sp.sort].flat()[0];
  if (!s0 || (s0 !== "rang" && !(SORTIERUNG as readonly string[]).includes(s0))) {
    const c = sortCookie((await cookies()).get("stellen_sort")?.value);
    roh = { ...roh, sort: standardSortierung(passung, c.sort), richtung: sp.dir ? roh.richtung : c.dir ?? "ab", rangliste: sp.rl ? roh.rangliste : c.rl ?? "alle" };
  }
  const fehler = typeof sp.fehler === "string" ? sp.fehler : null;
  const fa: Facetten = fac.error ? {} : (fac.data ?? {});
  let opt = opt0;
  let neu = !!opt;
  const neueAngefragt = zaehleNeueFilter(roh) > 0;
  if (pendel?.start) opt = { ...(opt ?? { angemeldet: false, sperrliste: [], synonyme: [] }), pendel: true };
  const f = rankingFilter(landNurMitFacette(neu ? roh : ohneNeue(roh), !!fa.land), !!nutzer);
  if (!pendel?.start) { f.pendel_max = null; f.pendel_bekannt = false; }
  // Nur angebotene Sortierungen gelten: ein nicht verfügbares ?sort=passung oder Cookie sortiert nie und zeigt kein falsches Feld.
  const sortOptionen: Sortierung[] = [...(passung ? ["passung" as const] : []), "neu", "groesse", ...(nutzer && katalog.verfuegbar ? ["rangliste" as const] : [])];
  if (!sortOptionen.includes(f.sort)) f.sort = "neu";
  if (f.rangliste !== "alle" && !katalog.listen.some((l) => l.id === f.rangliste)) f.rangliste = "alle";
  const listenHinweis = rankingHinweis(f, katalog);
  const listeGesperrt = !!listenHinweis && f.liste.length > 0;
  let deutsch = deutschWirksam(f.deutsch, sprach.error ? null : sprach.data?.niveau, !!nutzer);
  // Listenansicht nur für Angemeldete (sortOptionen lässt "rangliste" für Gäste nie zu).
  const listenAnsicht = !!nutzer && katalog.verfuegbar && f.sort === "rangliste";
  let passungRueckfall = false;
  let [ergebnis, lauf, erster, listen] = await Promise.all([
    listeGesperrt || listenAnsicht ? { data: [], count: 0, error: null } : stellenAbfrage(sb, { ...f, deutsch }, opt),
    sb.from("laeufe").select("datum").order("datum", { ascending: false }).limit(1).maybeSingle(),
    sb.from("laeufe").select("datum").order("datum", { ascending: true }).limit(1).maybeSingle(), // fehlt die Tabelle: nur 3-Tage-Regel
    listenAnsicht ? ladeListenAnsicht(sb, { ...f, deutsch }, f.liste.length===1?f.liste[0]:f.rangliste,!!nutzer?.admin, opt) : null,
  ]);
  let pendelRueckfall = false;
  if (opt?.pendel && (f.pendel_max !== null || f.pendel_bekannt) && pendelFehlt(ergebnis.error?.code ?? listen?.quelle?.code)) {
    pendelRueckfall = true; pendel = null; opt = { ...opt, pendel: false };
    f.pendel_max = null; f.pendel_bekannt = false;
    if (listenAnsicht) listen = await ladeListenAnsicht(sb, { ...f, deutsch }, f.liste.length === 1 ? f.liste[0] : f.rangliste, !!nutzer?.admin, opt);
    else ergebnis = await stellenAbfrage(sb, { ...f, deutsch }, opt);
  }
  // Neue Spalten fehlen doch (033 nur teilweise live): alte Abfrage ohne neue Filter, keine neuen Gruppen, kein Absturz.
  if (neu && (rueckfall(ergebnis.error) === "neu" || (listenAnsicht && rueckfall(listen?.quelle) === "neu"))) {
    neu = false; opt = pendel?.start ? { angemeldet: false, sperrliste: [], synonyme: [], pendel: true } : undefined;
    Object.assign(f, ohneNeue(f));
    if (listenAnsicht) listen = await ladeListenAnsicht(sb, { ...f, deutsch }, f.liste.length===1?f.liste[0]:f.rangliste,!!nutzer?.admin, opt);
    else ergebnis = await stellenAbfrage(sb, { ...f, deutsch }, opt);
  }
  // View fehlt (Migration 027) oder nicht lesbar: Liste nach neu statt Fehlerseite.
  if (f.sort === "passung" && ergebnis.error && PASSUNG_FEHLT.includes(ergebnis.error.code ?? "")) {
    f.sort = "neu";
    passungRueckfall = true;
    ergebnis = await stellenAbfrage(sb, { ...f, deutsch }, opt);
  }
  const deutschFehlt = !!deutsch && OHNE_DEUTSCH_SPALTE.includes(ergebnis.error?.code ?? "");
  if (deutschFehlt) {
    deutsch = "";
    ergebnis = await stellenAbfrage(sb, { ...f, deutsch }, opt);
  }
  // Zeitüberschreitung (57014): einmal günstig nach „Neu“ mit geschätzter Trefferzahl wiederholen, Listenansicht hat ihren eigenen Weg.
  // Ohne wirksamen Filter ist die Zahl trotzdem exakt (Firmen-Facetten); „Weiter“ folgt im Rückfall der vollen Seite, nie der Schätzung.
  let zeitRueckfall = false;
  if (!listenAnsicht) ({ ergebnis, rueckfall: zeitRueckfall } = await stellenMitRueckfall(sb, { ...f, deutsch }, opt, ergebnis));
  const ersterLauf: string | null = erster.data?.datum ?? null;
  const jobs = (ergebnis.data ?? []) as unknown as Job[];
  const facettenZahl = zeitRueckfall && !ergebnis.error ? trefferOhneFilter({ ...f, deutsch }, opt, fa.firma) : null;
  const geschaetzt = zeitRueckfall && facettenZahl === null;
  const gesamt = facettenZahl ?? ergebnis.count ?? 0;
  const letzterLauf: string | null = lauf.data?.datum ?? null;
  const veraltet = letzterLauf !== null && letzterLauf < tagePlus(heuteLokal(), -2);
  const seiten = Math.max(1, Math.ceil(gesamt / PRO_SEITE));
  const aktiv = GRUPPEN.reduce((n, g) => n + f[g].length, 0) + (f.q ? 1 : 0) + (f.ohne ? 1 : 0) + (f.seit ? 1 : 0) + (deutsch && deutsch !== sprach.data?.niveau ? 1 : 0) + (neu ? zaehleNeueFilter(f) : 0) + Number(f.pendel_max !== null) + Number(f.pendel_bekannt);
  const adresseSpeichern = filterZuUrl({ ...f, seite: 1 });

  return (
    <>
      {veraltet && letzterLauf && (
        <p className="meldung fehler" role="alert">Letzter Lauf am {datumDe(letzterLauf)}. Automatischen Abruf prüfen.</p>
      )}
      <div className="seitenkopf">
        <h1>Stellen</h1>
        <p className="gedaempft">
          {listenAnsicht ? (letzterLauf && `Stand ${datumDe(letzterLauf)}`) : <><span className="num">{gesamt}</span> Treffer{letzterLauf && `, Stand ${datumDe(letzterLauf)}`}</>}
        </p>
      </div>
      {passungRueckfall && <p className="meldung">Sortierung „Empfohlen“ ist gerade nicht verfügbar, die Liste ist nach „Neu“ sortiert.</p>}
      {zeitRueckfall && !ergebnis.error && <p className="meldung hinweis" role="status">Die Datenbank antwortet gerade langsam. Die Liste ist nach „Neu“ sortiert{geschaetzt && ", die Trefferzahl ist geschätzt"}.</p>}
      {pendelRueckfall && <p className="meldung hinweis" role="status">Der Pendelfilter ist erst nach vollständiger Migration 036 verfügbar. Die Auswahl wird ohne Pendelfilter angezeigt.</p>}
      {pendel?.fehler && <p className="meldung hinweis" role="status">Pendeln konnte gerade nicht geladen werden.</p>}
      {fehler && <p className="meldung fehler" role="alert">{fehler}</p>}
      {nutzer && <CvAbgleichStart />}
      {listenHinweis && <p className="meldung hinweis" role="status">{listenHinweis} <Link href={filterZuUrl({ ...f, liste: [], sort: f.sort === "rangliste" ? "neu" : f.sort, seite: 1 })}>Listenfilter zurücksetzen</Link></p>}
      {nutzer && !neu && neueAngefragt && <p className="meldung hinweis" role="status">Die neuen Filter gehen erst nach Migration 033.</p>}
      {deutschFehlt && <p className="meldung hinweis" role="status">Deutsch-Filter geht erst nach Migration 013.</p>}
      {listen?.fehler && <p className="meldung fehler" role="alert">{listen.fehler}</p>}
      {ergebnis.error && ergebnis.error.code !== "PGRST103" && <p className="meldung fehler">Stellen konnten nicht geladen werden.</p>}
      <div className="stellen-layout">
        <aside className="filterleiste">
          <FilterBlock titel={aktiv ? `Filter (${aktiv} aktiv)` : "Filter"}>
            <FilterClient aktion="/stellen" listeId="stellenliste">
              <div className="suchzeile">
                <label>Stichwort (im Titel)
                  <input type="search" name="q" defaultValue={f.q} />
                </label>
                <button className="knopf" type="submit">Suchen</button>
              </div>
              <details className="gruppe ausschluss" open={!!f.ohne}>
                <summary>Wörter ausschließen{f.ohne && " (aktiv)"}</summary>
                <label>Stellen ohne diese Wörter
                  <input type="search" name="ohne" defaultValue={f.ohne} placeholder="z. B. Praktikum, Sales…" />
                </label>
                <p className="gedaempft klein">Mehrere durch Komma trennen. Gilt für den Titel{nutzer && ", mit Häkchen unten auch für den Anzeigentext"}. Enter oder „Suchen“ wendet an.</p>
              </details>
              {nutzer && (
                <label className="option">
                  <input type="checkbox" name="volltext" value="1" defaultChecked={f.volltext} />
                  <span>Auch im Anzeigentext suchen</span>
                </label>
              )}
              <input type="hidden" name="sort" value={passungRueckfall ? "passung" : f.sort} />
              {f.richtung === "auf" && <input type="hidden" name="dir" value="auf" />}
              {f.rangliste !== "alle" && <input type="hidden" name="rl" value={f.rangliste} />}
              {nutzer && (
                <label>Mein Deutschniveau
                  {/* "egal" muss eine gespeicherte Wahl für diesen Aufruf überstimmen ("alle"), sonst entfällt der Parameter */}
                  <select key={deutsch} name="deutsch" defaultValue={deutsch || (sprach.data?.niveau ? "alle" : "")}>
                    <option value={sprach.data?.niveau ? "alle" : ""}>Egal</option>
                    {STUFEN.map((s) => <option key={s} value={s}>{s}</option>)}
                  </select>
                  <span className="gedaempft klein">Zeigt Stellen bis zu diesem Niveau, dazu solche ohne Deutsch-Pflicht oder ohne Angabe. Dauerhaft unter Konto.</span>
                </label>
              )}
              {pendel?.start && <fieldset className="gruppe">
                <legend>Pendeln</legend>
                <label>Pendelzeit höchstens<select aria-label="Pendelzeit höchstens" name="pendel_max" defaultValue={f.pendel_max ?? ''}>
                  <option value="">Egal</option>
                  {[15, 30, 45, 60, 90].map(m => <option key={m} value={m}>{m} Min.</option>)}
                </select></label>
                <label className="option"><input type="checkbox" name="pendel_bekannt" value="1" defaultChecked={f.pendel_bekannt} /><span>nur mit bekannter Pendelzeit</span></label>
                <p className="gedaempft klein">Ab {pendel.start.haltestelle_name}. Unbekannte Zeiten bleiben ohne Häkchen sichtbar.</p>
              </fieldset>}
              <fieldset className="gruppe">
                <legend>Online seit</legend>
                <div className="optionen">
                  {([["", "Egal"], ["heute", "Heute"], ["3", "3 Tage"], ["7", "7 Tage"], ["30", "30 Tage"]] as const).map(([w, t]) => (
                    <label key={w} className="option">
                      <input type="radio" name="seit" value={w} defaultChecked={f.seit === w} />
                      <span>{t}</span>
                    </label>
                  ))}
                </div>
              </fieldset>
              <div className="filteraktionen">
                <Link className="knopf knopf-rand" href="/stellen">Filter zurücksetzen</Link>
              </div>
              {nutzer && (
                <details className="gruppe" open>
                  <summary>Kategorie{f.rangkategorie.length > 0 && ` (${f.rangkategorie.length})`}</summary>
                  <div className="optionen">
                    {[...new Set([...RANKING_KATEGORIEN, ...f.rangkategorie])].map((k) => (
                      <label key={k} className="option">
                        <input type="checkbox" name="rangkategorie" value={k} defaultChecked={f.rangkategorie.includes(k)} />
                        <span>{k}</span>
                      </label>
                    ))}
                  </div>
                  {(katalog.listen.length>0||f.liste.length>0)&&<details open={f.liste.length>0}>
                    <summary>Einzelne Liste{f.liste.length>0&&` (${f.liste.length})`}</summary>
                    <div className="optionen">{[...new Set([...katalog.listen.map(l=>l.id),...f.liste])].map(id=>{
                      const l=katalog.listen.find(l=>l.id===id);
                      return <label key={id} className="option"><input type="checkbox" name="liste" value={id} defaultChecked={f.liste.includes(id)}/><span>{l?`${l.name} (${l.anzahl})`:`Nicht mehr verfügbar: ${id}`}</span></label>;
                    })}</div>
                  </details>}
                </details>
              )}
              {GRUPPEN.filter((g) => g !== "liste" && g !== "rangkategorie").map((g) => {
                const werte = fa[g] ?? {};
                // Gewählte Werte bleiben sichtbar, auch wenn sie in den Zahlen fehlen
                const namen = facettenSortieren(g, [...new Set([...Object.keys(werte), ...f[g]])]
                  .filter((n) => !(g === "kategorie" && n === AUSGEBLENDET_BRANCHE))
                );
                if (!namen.length) return null;
                return (
                  <details key={g} className="gruppe" open={g === "groesse" || g === "kategorie" || f[g].length > 0}>
                    <summary>{TITEL[g]}{f[g].length > 0 && ` (${f[g].length})`}</summary>
                    <div className="optionen">
                      {namen.map((n) => (
                        <label key={n} className="option">
                          <input type="checkbox" name={g} value={n} defaultChecked={f[g].includes(n)} />
                          <span>{g === "level" ? levelText(n) : g === "groesse" ? n + " Mitarbeitende" : n}</span>
                        </label>
                      ))}
                    </div>
                  </details>
                );
              })}
              {neu && (() => {
                // Auswahlfilter mit Trefferzahlen aus facetten() (soweit geliefert); feste Werte immer, gewählte bleiben sichtbar.
                const fb = fa as Record<string, Record<string, number> | undefined>;
                const zeile = (g: string, name: string, feste: [string, string][], gewaehlt: string[]) => {
                  const n = (k: string) => (fb[g]?.[k] !== undefined ? ` (${fb[g]![k]})` : "");
                  return feste.map(([k, t]) => <Haken key={k} name={name} wert={k} an={gewaehlt.includes(k)} text={t + n(k)} />);
                };
                const kunden = [...new Set([...Object.keys(fb.kundenbranche ?? {}), ...f.kunde])].sort((a, b) => a.localeCompare(b, "de"));
                const firmen = Object.keys(fb.firma ?? {}).sort((a, b) => a.localeCompare(b, "de"));
                const so = (n: number) => (n > 0 ? ` (${n})` : "");
                return (
                  <>
                    <label className="option">
                      <input type="checkbox" name="nur_angabe" value="1" defaultChecked={f.nur_angabe} />
                      <span>nur Stellen mit Angabe</span>
                    </label>
                    <p className="gedaempft klein">Ohne Häkchen bleiben Stellen ohne die gefilterte Angabe sichtbar („nicht angegeben“).</p>
                    <details className="gruppe neue-gruppe" open={f.ma_von !== null || f.ma_bis !== null || f.eigentuemer.length + f.geschaeft.length + f.kunde.length + f.ohne_firma.length > 0}>
                      <summary>Unternehmen{so(+(f.ma_von !== null) + +(f.ma_bis !== null) + f.eigentuemer.length + f.geschaeft.length + f.kunde.length + f.ohne_firma.length)}</summary>
                      <div className="zahlenpaar"><Zahl name="ma_von" titel="Mitarbeitende von" wert={f.ma_von} /><Zahl name="ma_bis" titel="bis" wert={f.ma_bis} /></div>
                      <fieldset className="untergruppe"><legend>Eigentümer</legend><div className="optionen">{zeile("eigentuemer", "eigentuemer", EIGENTUEMER, f.eigentuemer)}</div></fieldset>
                      <fieldset className="untergruppe"><legend>Geschäftsmodell</legend><div className="optionen">{zeile("geschaeftsmodell", "geschaeft", GESCHAEFT, f.geschaeft)}</div></fieldset>
                      {kunden.length > 0 && <fieldset className="untergruppe"><legend>Kundenbranche</legend><div className="optionen">{kunden.map((k) => <Haken key={k} name="kunde" wert={k} an={f.kunde.includes(k)} text={k + (fb.kundenbranche?.[k] !== undefined ? ` (${fb.kundenbranche[k]})` : "")} />)}</div></fieldset>}
                      <fieldset className="untergruppe"><legend>Firmen ausschließen</legend>
                        <div className="optionen">{f.ohne_firma.map((k) => <Haken key={k} name="ohne_firma" wert={k} an text={`${k} (ausgeschlossen)`} />)}</div>
                        <label>Firma hinzufügen
                          <input type="search" name="ohne_firma" list="firmenliste" placeholder="Name wie in der Liste" />
                        </label>
                        <datalist id="firmenliste">{firmen.map((k) => <option key={k} value={k} />)}</datalist>
                        <p className="gedaempft klein">Enter wendet an. Dauerhaft sperren geht unter Konto.</p>
                      </fieldset>
                    </details>
                    <details className="gruppe neue-gruppe" open={f.erf_max !== null || f.fuehrung !== "" || f.vertrieb.length > 0 || (f.abschluss !== "" && f.abschluss !== "alle")}>
                      <summary>Rolle</summary>
                      <Zahl name="erf_max" titel="Höchstens … Jahre Erfahrung gefordert" wert={f.erf_max} />
                      <fieldset className="untergruppe"><legend>Personalverantwortung</legend>
                        <div className="optionen">
                          {([["", "Egal"], ["mit", "Mit"], ["ohne", "Ohne"]] as const).map(([w, t]) => (
                            <label key={w} className="option"><input type="radio" name="fuehrung" value={w} defaultChecked={f.fuehrung === w} /><span>{t}{w && fb.fuehrung?.[w] !== undefined ? ` (${fb.fuehrung[w]})` : ""}</span></label>
                          ))}
                        </div>
                      </fieldset>
                      <fieldset className="untergruppe"><legend>Vertriebsanteil</legend><div className="optionen">{zeile("vertrieb", "vertrieb", VERTRIEB, f.vertrieb)}</div></fieldset>
                      <label>Mein Abschluss
                        {/* "alle" überstimmt die gespeicherte Wahl nur für diesen Aufruf (wie beim Deutschniveau) */}
                        <select name="abschluss" defaultValue={f.abschluss}>
                          <option value="">{opt?.abschluss ? `Gespeichert: ${ABSCHLUSS[opt.abschluss - 1]}` : "Egal"}</option>
                          {opt?.abschluss ? <option value="alle">Egal</option> : null}
                          {ABSCHLUSS.map((t, i) => <option key={t} value={String(i + 1)}>{t}</option>)}
                        </select>
                        <span className="gedaempft klein">Zeigt Stellen, deren niedrigste akzeptierte Alternative höchstens diesem Abschluss entspricht.</span>
                      </label>
                    </details>
                    <details className="gruppe neue-gruppe" open={f.gehalt_min !== null || f.befristet !== "" || f.urlaub_min !== null || f.variabel || f.buero_max !== null || f.remote_gebiet.length > 0 || f.workation || f.schaetzung}>
                      <summary>Gehalt &amp; Vertrag</summary>
                      <Zahl name="gehalt_min" titel="Mindestgehalt (Jahresbrutto, €)" wert={f.gehalt_min} />
                      <label className="option"><input type="checkbox" name="schaetzung" value="1" defaultChecked={f.schaetzung} /><span>Schätzung beim Filtern mitzählen</span></label>
                      <fieldset className="untergruppe"><legend>Befristung</legend>
                        <div className="optionen">
                          {([["", "Egal"], ["nein", "Unbefristet"], ["ja", "Befristet"]] as const).map(([w, t]) => (
                            <label key={w} className="option"><input type="radio" name="befristet" value={w} defaultChecked={f.befristet === w} /><span>{t}</span></label>
                          ))}
                        </div>
                      </fieldset>
                      <Zahl name="urlaub_min" titel="Urlaubstage ab" wert={f.urlaub_min} />
                      <label className="option"><input type="checkbox" name="variabel" value="1" defaultChecked={f.variabel} /><span>Variable Vergütung</span></label>
                      <Zahl name="buero_max" titel="Bürotage höchstens (pro Woche)" wert={f.buero_max} max={5} />
                      <fieldset className="untergruppe"><legend>Remote-Gebiet</legend><div className="optionen">{zeile("remote_gebiet", "remote_gebiet", REMOTE_GEBIET, f.remote_gebiet)}</div></fieldset>
                      <label className="option"><input type="checkbox" name="workation" value="1" defaultChecked={f.workation} /><span>Workation möglich</span></label>
                    </details>
                    <details className="gruppe neue-gruppe" open={f.ohne_ghost || f.ohne_vermittler}>
                      <summary>Qualität</summary>
                      <label className="option"><input type="checkbox" name="ohne_ghost" value="1" defaultChecked={f.ohne_ghost} /><span>Verdächtige ausblenden</span></label>
                      <label className="option"><input type="checkbox" name="ohne_vermittler" value="1" defaultChecked={f.ohne_vermittler} /><span>Vermittler ausblenden</span></label>
                    </details>
                  </>
                );
              })()}
            </FilterClient>
          </FilterBlock>
          {neu && !suchen?.error && ((suchen?.data ?? []).length > 0 || aktiv > 0) && (
            <details className="gruppe meine-suchen">
              <summary>Meine Suchen</summary>
              {(suchen?.data ?? []).length > 0 && (
                <ul>{(suchen?.data ?? []).map((x: { id: number; name: string; adresse: string }) => <li key={x.id}><SuchLink href={x.adresse} name={x.name} /><form action={sucheLoeschen.bind(null, String(x.id))}><button className="knopf knopf-leise knopf-schmal" type="submit">Löschen</button></form></li>)}</ul>
              )}
              {aktiv > 0 && (
                /* Name abfragen; die Adresse bleibt auf dem Server und wird in sucheSpeichern erneut geprüft */
                <form className="suche-speichern" action={async (fd: FormData) => { "use server"; await sucheSpeichern(String(fd.get("name") ?? ""), adresseSpeichern); }}>
                  <label>Name für diese Suche<input name="name" required maxLength={60} autoComplete="off" /></label>
                  <button className="knopf knopf-rand knopf-schmal" type="submit">Suche speichern</button>
                </form>
              )}
            </details>
          )}
          {stoebern.length > 0 && (
            <details className="gruppe">
              <summary>Rankings zum Stöbern</summary>
              <ul>
                {stoebern.map((l) => <li key={l.id}>
                  <a href={l.url} target="_blank" rel="noopener noreferrer">{l.titel}</a>
                  <p className="gedaempft klein">Stand: {datumDe(l.geprueft_am)}</p>
                </li>)}
              </ul>
            </details>
          )}
        </aside>

        <section aria-label="Stellen">
          {!listeGesperrt && !listenAnsicht && (!ergebnis.error || ergebnis.error.code === "PGRST103") && jobs.length === 0 && <p className="leer">Keine Stellen für diese Auswahl.</p>}
          <SortierAuswahl filter={f} optionen={sortOptionen} listen={katalog.listen} />
          {listen && <ListenAnsicht bloecke={listen.bloecke} query={filterZuUrl({ ...f, deutsch, seite: 1 }).split("?")[1] ?? ""} />}
          {!listenAnsicht && <StellenKarten jobs={jobs} nutzer={nutzer} f={f} deutsch={deutsch} ersterLauf={ersterLauf} ranking={katalog.verfuegbar} listenId="stellenliste" neu={neu} abschluss={opt?.abschluss ?? null} pendel={!!pendel?.start} />}
          {!listenAnsicht && <nav className="seiten" aria-label="Seiten">
            {f.seite > 1 ? <Link className="knopf knopf-rand" href={filterZuUrl({ ...f, seite: f.seite - 1 })}>Zurück</Link> : <span />}
            <span className="gedaempft">Seite {f.seite}{!geschaetzt && ` von ${seiten}`}</span>
            {f.seite < seiten || (zeitRueckfall && jobs.length === PRO_SEITE) ? <Link className="knopf knopf-rand" href={filterZuUrl({ ...f, seite: f.seite + 1 })}>Weiter</Link> : <span />}
          </nav>}
        </section>
      </div>
    </>
  );
}
