import Link from "next/link";
import { createClient } from "@/lib/supabase/server";
import { firmenFarbe } from "@/lib/farbe";
import { AUSGEBLENDET_BRANCHE, istNeu, stadtAnzeige, type Filter } from "@/lib/filter";
import { istUmgerechnet, UMGERECHNET_HINWEIS, kurzzeile, modellText, leseSteckbrief, waehleFelder } from "@/lib/steckbrief";
import { ladeListenKategorien, ladeRankingKategorien, ladeRankingZuordnungen } from "@/lib/rankings";
import { deutschText, leseDeutsch } from "@/lib/sprachniveau";
import { merken, entmerken, bewerbungAnlegen } from "./actions";
import AnzeigeAufklappen from "./anzeige-aufklappen";
import { MerkenForm } from "../cv-abgleich-start";
import { SendeKnopf } from "../bewerbungen/knoepfe";
import FirmenLogo from "../firmenlogo";
import Ranglisten from "../ranglisten";

export type Job = {
  id: string; unternehmen: string; titel: string; ort: string | null; staedte: string[] | null; remote: boolean | null;
  arbeitsmodell: string | null; vertragsart: string | null; abteilung: string | null; erfahrungslevel: string | null;
  url: string | null; erstmals_gesehen: string | null;
  companies: { groesse_klasse: string | null; kategorie: string[] | null };
};

const bekannt = (s: string | null) => (s && s.toLowerCase() !== "unbekannt" ? s : null);

// Stellenkarten wie bei „Empfohlen“; auch für die aufgeklappte Firma in der Ranglisten-Ansicht (Q493: exakt gleich).
// listenId nur auf der Stellenseite: in der Ranglisten-Ansicht können mehrere Firmen gleichzeitig offen sein (keine doppelten IDs).
export default async function StellenKarten({ jobs, nutzer, f, deutsch, ersterLauf, ranking, listenId }: {
  jobs: Job[]; nutzer: { admin: boolean } | null; f: Filter; deutsch: string; ersterLauf: string | null; ranking: boolean; listenId?: string;
}) {
  const sb = await createClient();
  const jetzt = new Date();
  const status = new Map<string, { status: string; id: string }>();
  const steckbriefe = new Map<string, unknown>();
  const logos = new Map<string, string>();
  // Steckbrief-Spalte und Felder-Tabelle gibt es erst nach Migration 005: Fehler ergibt leeren Steckbrief bzw. Standardfelder.
  const felderZeile = nutzer ? await sb.from("listen_felder").select("felder").maybeSingle() : { data: null, error: null };
  const felder = waehleFelder(felderZeile.error ? null : felderZeile.data?.felder);
  const firmen = jobs.map((j) => j.unternehmen);
  const [ranglisten, rankingKategorien, listenKategorien] = await Promise.all([
    ladeRankingZuordnungen(sb, !!nutzer?.admin && ranking, firmen),
    ladeRankingKategorien(sb, !!nutzer, firmen),
    ladeListenKategorien(sb, !!nutzer?.admin),
  ]);
  if (jobs.length) {
    const ids = jobs.map((j) => j.id);
    // Eine Abfrage für alle angezeigten Stellen: welche sind schon gemerkt oder beworben? (RLS liefert nur eigene Zeilen)
    const [apps, sbr, lg] = await Promise.all([
      nutzer ? sb.from("applications").select("id,job_id,status").in("job_id", ids) : { data: [] },
      sb.from("jobs").select("id,steckbrief").in("id", ids),
      // Besucher ohne Konto dürfen logo_url nicht lesen (Migration 007): dann Fehler, also nur Buchstaben-Kreise.
      sb.from("companies").select("name,logo_url").not("logo_url", "is", null),
    ]);
    for (const c of lg.error ? [] : (lg.data ?? [])) logos.set(c.name, c.logo_url);
    for (const a of apps.data ?? []) status.set(a.job_id, { status: a.status, id: a.id });
    for (const s of sbr.error ? [] : (sbr.data ?? [])) steckbriefe.set(s.id, s.steckbrief);
  }
  return (
    <>
      {ranglisten.fehler && <p className="meldung hinweis" role="status">{ranglisten.fehler}</p>}
      {rankingKategorien.fehler && <p className="meldung hinweis" role="status">{rankingKategorien.fehler}</p>}
      <ul className="stellenliste" id={listenId}>
        {jobs.map((j) => {
          const ort = j.staedte?.length ? stadtAnzeige(j.staedte, f.stadt) : j.ort;
          const neu = !!(j.erstmals_gesehen && istNeu(j.erstmals_gesehen, jetzt, ersterLauf));
          const kurz = kurzzeile({
            groesse: j.companies?.groesse_klasse ?? null, level: j.erfahrungslevel,
            modell: modellText(j.arbeitsmodell, j.remote), vertrag: j.vertragsart, ort,
            erstmalsGesehen: j.erstmals_gesehen, steckbrief: leseSteckbrief(steckbriefe.get(j.id)),
            branchen: (j.companies?.kategorie ?? []).filter((k) => k !== AUSGEBLENDET_BRANCHE),
          }, felder);
          const app = status.get(j.id);
          const st = app?.status;
          // Bei aktivem Deutsch-Filter ausdrücklich sagen, warum eine Stelle trotz Filter erscheint
          const de = deutsch ? leseDeutsch((steckbriefe.get(j.id) as { deutsch?: unknown } | null)?.deutsch) : null;
          const deHinweis = de && (de.status === "vorteil" || de.status === "ohne_niveau") ? deutschText(de) : null;
          return (
            <li key={j.id} className="stelle" style={{ "--firma-h": firmenFarbe(j.unternehmen) } as React.CSSProperties}>
              <FirmenLogo firma={j.unternehmen} url={logos.get(j.unternehmen)} gross />
              <div className="stelle-text">
                <h2><Link href={"/stellen/" + encodeURIComponent(j.id)}>{j.titel}</Link></h2>
                <p className="meta">
                  <span className="firma">{j.unternehmen}</span>
                  {bekannt(j.abteilung) && <span className="gedaempft">{j.abteilung}</span>}
                  {neu && <span className="chip chip-neu" title="Seit höchstens 3 Tagen online">Neu</span>}
                </p>
                <Ranglisten admin={!!nutzer?.admin} kategorien={listenKategorien} bereich={f.rangkategorie} einzelliste={f.liste.length===1?f.liste[0]:undefined} zuordnungen={ranglisten.zuordnungen.filter((z) => z.unternehmen === j.unternehmen)} />
                {(!nutzer?.admin||!listenKategorien.size)&&rankingKategorien.kategorien.filter((z) => z.unternehmen === j.unternehmen).map((z) =>
                  <span className="chip" key={z.kategorie}>{z.kategorie}</span>)}
                {kurz.length > 0 && (
                  <ul className="kurz" aria-label="Kurzbeschreibung">
                    {kurz.map((e) => <li key={e.feld} title={e.feld === "gehalt" && istUmgerechnet(e.text) ? UMGERECHNET_HINWEIS : undefined}>{e.text}</li>)}
                  </ul>
                )}
                {deHinweis && <p className="gedaempft klein">{deHinweis}</p>}
                {nutzer && <AnzeigeAufklappen jobId={j.id} />}
              </div>
              <div className="stellen-aktionen">{!nutzer ? (
                <Link className="knopf knopf-rand knopf-schmal" href="/login">Anmelden zum Merken</Link>
              ) : st === "gemerkt" ? (
                <form action={entmerken.bind(null, j.id)}>
                  <SendeKnopf text="Gemerkt ✓" klasse="knopf knopf-zustand knopf-schmal ist-gemerkt" gedrueckt title="Klicken, um nicht mehr zu merken" />
                </form>
              ) : app ? (
                // Ab "beworben" kein Umschalter mehr: ein Klick würde Status zurücksetzen, ein zweiter die Bewerbung samt Eingaben löschen.
                <Link className="knopf knopf-zustand knopf-schmal" href={`/bewerbung/${app.id}`} title="Zur Bewerbung">Beworben ✓</Link>
              ) : (
                <MerkenForm action={merken.bind(null, j.id)} jobId={j.id}>
                  <SendeKnopf text="Merken" klasse="knopf knopf-rand knopf-schmal" />
                </MerkenForm>
              )}
              {nutzer&&(!app||st==='gemerkt')&&<form action={bewerbungAnlegen.bind(null,j.id)}><SendeKnopf text="Bewerbung anlegen" klasse="knopf knopf-rand knopf-schmal" /></form>}
              </div>
            </li>
          );
        })}
      </ul>
    </>
  );
}
