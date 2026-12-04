import Link from "next/link";
import { cookies } from "next/headers";
import { createClient } from "@/lib/supabase/server";
import { aktuellerNutzer } from "@/lib/nutzer";
import { datumDe } from "@/lib/bewerbung";
import { AUSGEBLENDET_BRANCHE, GRUPPEN, RANKING_KATEGORIEN, SORTIERUNG, facettenSortieren, filterZuUrl, heuteLokal, landNurMitFacette, leseFilter, levelText, sortCookie, standardSortierung, tagePlus, type Gruppe, type Sortierung } from "@/lib/filter";
import { PRO_SEITE, stellenAbfrage } from "@/lib/stellen";
import { ladeListenAnsicht } from "@/lib/listen-ansicht";
import { passungVerfuegbar } from "@/lib/passung";
import CvAbgleichStart from "../cv-abgleich-start";
import FilterBlock from "./filterblock";
import FilterClient from "./filter-client";
import SortierAuswahl from "./sortierung";
import ListenAnsicht from "./listen-ansicht";
import StellenKarten, { type Job } from "./stellen-karten";
import { ladeRankingKatalog, ladeStoebernLinks, rankingFilter, rankingHinweis } from "@/lib/rankings";
import { STUFEN, deutschWirksam } from "@/lib/sprachniveau";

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

export default async function Seite({ searchParams }: { searchParams: Promise<Record<string, string | string[] | undefined>> }) {
  const sp = await searchParams;
  let roh = leseFilter(sp);
  const sb = await createClient();
  const nutzer = await aktuellerNutzer();
  const passung = await passungVerfuegbar(sb, nutzer);
  // Gemerkte Sortierung (Cookie) gilt ohne gültiges sort in der Adresse (auch alte Adressen mit sort=firma/titel).
  const s0 = [sp.sort].flat()[0];
  if (!s0 || (s0 !== "rang" && !(SORTIERUNG as readonly string[]).includes(s0))) {
    const c = sortCookie((await cookies()).get("stellen_sort")?.value);
    roh = { ...roh, sort: standardSortierung(passung, c.sort), richtung: sp.dir ? roh.richtung : c.dir ?? "ab", rangliste: sp.rl ? roh.rangliste : c.rl ?? "alle" };
  }
  const fehler = typeof sp.fehler === "string" ? sp.fehler : null;
  // Facetten zuerst: ohne Migration 005 fehlt "land", dann wird ein ?land= ignoriert statt die Abfrage zu sprengen.
  const fac = await sb.rpc("facetten"); // fehlt die Funktion noch (002_facetten.sql), gibt es Filter ohne Zahlen
  const fa: Facetten = fac.error ? {} : (fac.data ?? {});
  // Besucher ohne Konto dürfen den Anzeigentext nicht lesen (Migration 007): Suche und Ausschluss nur im Titel.
  const katalog = await ladeRankingKatalog(sb, !!nutzer);
  const f = rankingFilter(landNurMitFacette(roh, !!fa.land), !!nutzer);
  // Nur angebotene Sortierungen gelten: ein nicht verfügbares ?sort=passung oder Cookie sortiert nie und zeigt kein falsches Feld.
  const sortOptionen: Sortierung[] = [...(passung ? ["passung" as const] : []), "neu", "groesse", ...(nutzer && katalog.verfuegbar ? ["rangliste" as const] : [])];
  if (!sortOptionen.includes(f.sort)) f.sort = "neu";
  if (f.rangliste !== "alle" && !katalog.listen.some((l) => l.id === f.rangliste)) f.rangliste = "alle";
  const listenHinweis = rankingHinweis(f, katalog);
  const listeGesperrt = !!listenHinweis && f.liste.length > 0;
  // Gespeicherte Spracheinstellung (Konto); fehlt die Tabelle (Migration 013), gilt nur die Adresse.
  const sprach = nutzer ? await sb.from("sprach_einstellung").select("zeigen,niveau").maybeSingle() : { data: null, error: null };
  let deutsch = deutschWirksam(f.deutsch, sprach.error ? null : sprach.data?.niveau, !!nutzer);
  // Listenansicht nur für Angemeldete (sortOptionen lässt "rangliste" für Gäste nie zu).
  const listenAnsicht = !!nutzer && katalog.verfuegbar && f.sort === "rangliste";
  let passungRueckfall = false;
  let [ergebnis, lauf, erster, listen] = await Promise.all([
    listeGesperrt || listenAnsicht ? { data: [], count: 0, error: null } : stellenAbfrage(sb, { ...f, deutsch }),
    sb.from("laeufe").select("datum").order("datum", { ascending: false }).limit(1).maybeSingle(),
    sb.from("laeufe").select("datum").order("datum", { ascending: true }).limit(1).maybeSingle(), // fehlt die Tabelle: nur 3-Tage-Regel
    listenAnsicht ? ladeListenAnsicht(sb, { ...f, deutsch }, f.liste.length===1?f.liste[0]:f.rangliste,!!nutzer?.admin) : null,
  ]);
  // View fehlt (Migration 027) oder nicht lesbar: Liste nach neu statt Fehlerseite.
  if (f.sort === "passung" && ergebnis.error && PASSUNG_FEHLT.includes(ergebnis.error.code ?? "")) {
    f.sort = "neu";
    passungRueckfall = true;
    ergebnis = await stellenAbfrage(sb, { ...f, deutsch });
  }
  const deutschFehlt = !!deutsch && OHNE_DEUTSCH_SPALTE.includes(ergebnis.error?.code ?? "");
  if (deutschFehlt) {
    deutsch = "";
    ergebnis = await stellenAbfrage(sb, { ...f, deutsch });
  }
  const ersterLauf: string | null = erster.data?.datum ?? null;
  const jobs = (ergebnis.data ?? []) as unknown as Job[];
  const gesamt = ergebnis.count ?? 0;
  const letzterLauf: string | null = lauf.data?.datum ?? null;
  const veraltet = letzterLauf !== null && letzterLauf < tagePlus(heuteLokal(), -2);
  const seiten = Math.max(1, Math.ceil(gesamt / PRO_SEITE));
  const aktiv = GRUPPEN.reduce((n, g) => n + f[g].length, 0) + (f.q ? 1 : 0) + (f.ohne ? 1 : 0) + (f.seit ? 1 : 0) + (deutsch ? 1 : 0);
  const stoebern = await ladeStoebernLinks(sb, !!nutzer);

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
      {fehler && <p className="meldung fehler" role="alert">{fehler}</p>}
      {nutzer && <CvAbgleichStart />}
      {listenHinweis && <p className="meldung hinweis" role="status">{listenHinweis} <Link href={filterZuUrl({ ...f, liste: [], sort: f.sort === "rangliste" ? "neu" : f.sort, seite: 1 })}>Listenfilter zurücksetzen</Link></p>}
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
            </FilterClient>
          </FilterBlock>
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
          {!listenAnsicht && <StellenKarten jobs={jobs} nutzer={nutzer} f={f} deutsch={deutsch} ersterLauf={ersterLauf} ranking={katalog.verfuegbar} listenId="stellenliste" />}
          {!listenAnsicht && <nav className="seiten" aria-label="Seiten">
            {f.seite > 1 ? <Link className="knopf knopf-rand" href={filterZuUrl({ ...f, seite: f.seite - 1 })}>Zurück</Link> : <span />}
            <span className="gedaempft">Seite {f.seite} von {seiten}</span>
            {f.seite < seiten ? <Link className="knopf knopf-rand" href={filterZuUrl({ ...f, seite: f.seite + 1 })}>Weiter</Link> : <span />}
          </nav>}
        </section>
      </div>
    </>
  );
}
