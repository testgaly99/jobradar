import Link from "next/link";
import { meldungAusAdresse } from "@/lib/fehler-meldung";
import { notFound } from "next/navigation";
import { createClient } from "@/lib/supabase/server";
import { aktuellerNutzer } from "@/lib/nutzer";
import { AUSGEBLENDET_BRANCHE, ID_FORM, heuteLokal, tagePlus } from "@/lib/filter";
import { datumDe } from "@/lib/bewerbung";
import { bewerbungenLink } from "@/lib/bewerbung-anlegen";
import { firmenTrend, verlaufAlsLaeufe } from "@/lib/firmentrend";
import { modellText, FELDER, kurzzeile, leseSteckbrief } from "@/lib/steckbrief";
import { firmenFarbe } from "@/lib/farbe";
import { anzeigeHinweis, waehleAnzeige, zaehleTreffer } from "@/lib/anzeige";
import { leseKi } from "@/lib/zusammenfassung";
import { SteckbriefKarte, Ueberblick } from "../../anzeige-bloecke";
import { sprachenZeigen, sprachzeilen } from "@/lib/sprachniveau";
import { merken, beworben, entmerken, wunschfirmaUmschalten, bewerbungAnlegen } from "../actions";
import FirmendatenForm from '../firmendaten-form';
import { SendeKnopf, TrotzdemForm } from "../../bewerbungen/knoepfe";
import { offlineSeit } from "@/lib/offline";
import { AbschnitteMitBedeutung, WichtigZaehler } from "../../wichtig-bedeutung";
import Ranglisten from "../../ranglisten";
import { ladeStellenDetail } from "@/lib/stellen-detail";
import { AbgleichKopf, ladeAbgleich } from "../../cv-abgleich";
import CvAbgleichStart from "../../cv-abgleich-start";
import { hatAbgleich } from "@/lib/cv-ergebnis";

import { pendelText } from '@/lib/pendeln';
import { pendelStandortSpeichern } from '../pendel-actions';
import { zaehleAbgleich } from "@/lib/ohne-volltext";
import OhneVolltextHinweis from "../../ohne-volltext-hinweis";

const sicher = (u: string | null) => (u && /^https?:\/\//i.test(u) ? u : null);

export default async function Seite({ params, searchParams }: { params: Promise<{ id: string }>; searchParams: Promise<{ fehler?: string; hinweis?: string }> }) {
  const { id: roh } = await params;
  const { fehler: fehlerCode, hinweis } = await searchParams; const fehler = meldungAusAdresse(fehlerCode);
  let id: string;
  try { id = decodeURIComponent(roh); } catch { notFound(); }
  if (!ID_FORM.test(id)) notFound();
  const sb = await createClient();
  const nutzer = await aktuellerNutzer();
  const d = await ladeStellenDetail(sb, nutzer, id, ladeAbgleich);
  if (!d) notFound();
  // Alles Folgende toleriert fehlende Migration 005: Fehler ergibt leere Daten statt Absturz.
  // Anzeigentext, wichtige Punkte, Merk-Status und "Über <Firma>" nur für Angemeldete.
  const { j, ohne, firma, pendel, pendelzeiten, standorte, firmaMeta, wunsch, ranglisten, listenKategorien, tx, ab, sbr, wp, app, lf, schonBeworben, kr, se, zg, gk, dubletten, cv } = d;
  const staedte = [...new Set<string>((j.staedte?.length ? j.staedte : j.ort ? [j.ort] : []).filter((s: unknown): s is string => typeof s === 'string' && !!s.trim()))];
  const passendeStandorte = (standorte.data ?? []).filter(s => staedte.includes(s.stadt));
  const zeit = pendelzeiten.get(id) ?? null;
  const mehrereStaedte = new Set([...staedte, ...dubletten.flatMap(d => d.staedte ?? [])]).size > 1;
  const pendelZeile = pendel?.start ? pendelText(zeit ? { ...zeit, stadt: mehrereStaedte ? zeit.stadt : null } : null, !!j.remote) : null;
  // Stelle vor eigener Bewerbungs-Fassung; gekürzte Stellen zeigen den Snapshot (Design 6.7).
  const anzeige = ohne ? { abschnitte: null, text: "", quelle: "leer" as const } : waehleAnzeige({ text: tx.data?.text, abschnitte: ab.data?.abschnitte }, { text: app.data?.snapshot_text, abschnitte: app.data?.snapshot_abschnitte }); // Kopierklausel: auch kein Snapshot
  const text: string | null = anzeige.text || null;
  const kuerzHinweis = anzeigeHinweis(gk.data?.gekuerzt_am ?? null, anzeige.quelle); // Fehler (056 fehlt): data null, kein Hinweis
  const heute = heuteLokal();
  const laeufe = d.laeufe ?? verlaufAlsLaeufe(lf.data ?? []);
  const trend = firmenTrend(laeufe, firma, heute);
  const maxOffen = Math.max(1, ...trend.punkte.map((p) => p.offen));
  const q = encodeURIComponent(firma);
  const abschnitte = anzeige.abschnitte;
  const begriffe = wp.error ? [] : (wp.data ?? []).map((p: { begriff: string }) => p.begriff);
  const alleText = abschnitte ? abschnitte.flatMap((a) => [a.titel, ...a.punkte]).join("\n") : (text ?? "");
  const n = zaehleTreffer(alleText, begriffe);
  const co = j.companies as unknown as { groesse_klasse: string | null; kategorie: string[] | null } | null;
  const eintraege = kurzzeile({
    groesse: co?.groesse_klasse ?? null, level: j.erfahrungslevel, modell: modellText(j.arbeitsmodell, j.remote), vertrag: j.vertragsart, ort: j.ort,
    erstmalsGesehen: j.erstmals_gesehen, branchen: (co?.kategorie ?? []).filter((k) => k !== AUSGEBLENDET_BRANCHE),
    steckbrief: leseSteckbrief(sbr.error ? null : sbr.data?.steckbrief),
  }, [...FELDER]);
  const link = sicher(j.url);
  const offline = offlineSeit(zg.data);
  const ki = leseKi(kr.data?.ki);
  const sprachen = nutzer && sprachenZeigen(se.error ? null : se.data?.zeigen, nutzer.admin) ? sprachzeilen(sbr.error ? null : sbr.data?.steckbrief) : [];

  return (
    <>
      <p><Link href="/stellen">Alle Stellen</Link></p>
      <h1>{j.titel}</h1>
      <p className="firma" style={{ "--firma-h": firmenFarbe(j.unternehmen) } as React.CSSProperties}>{j.unternehmen}</p>
      {offline && <p><span className="chip chip-offline">Offline seit {datumDe(offline)}</span></p>}
      <Ranglisten admin={!!nutzer?.admin} kategorien={listenKategorien} zuordnungen={ranglisten.zuordnungen} />
      {ranglisten.fehler && <p className="meldung hinweis" role="status">{ranglisten.fehler}</p>}
      {nutzer && (
        <Ueberblick ki={ki} ohne={kr.data?.ki_modell === "fehler" ? "Für diese Anzeige gibt es keine Zusammenfassung." : "Zusammenfassung folgt."} sprachen={sprachen} />
      )}
      <SteckbriefKarte eintraege={eintraege} />
      {pendelZeile && <p className="pendelzeit">{pendelZeile}</p>}
      {hinweis && <p className="meldung" role="status">{hinweis}</p>}
      {pendel?.verfuegbar && !pendel.fehler && !j.remote && <section className="karte block" aria-labelledby="pendel-buero-titel">
        <h2 id="pendel-buero-titel">Bürostandort</h2>
        {passendeStandorte.length ? <ul>{passendeStandorte.map(s => <li key={s.stadt + s.adresse}>
          {s.adresse} · {s.stadt}{s.lat === null || s.lon === null ? ' – wird heute Nacht verortet' : ''}
          {s.quelle_url && /^https:\/\//.test(s.quelle_url) && <> · <a href={s.quelle_url} target="_blank" rel="noopener noreferrer">Quelle</a></>}
        </li>)}</ul> : <p>Büroadresse unbekannt.</p>}
        {nutzer?.admin && staedte.length > 0 && <form className="formular" action={pendelStandortSpeichern.bind(null, id)}>
          <label>Stadt des Büros<select aria-label="Stadt des Büros" name="stadt" required>{staedte.map(s => <option key={s} value={s}>{s}</option>)}</select></label>
          <label>Büroadresse<input name="adresse" required maxLength={300} autoComplete="off" /></label>
          <SendeKnopf text="Büroadresse eintragen/ändern" klasse="knopf knopf-rand" />
          <p className="gedaempft klein">Die Adresse wird heute Nacht verortet; Pendelzeiten werden dann neu gerechnet.</p>
        </form>}
      </section>}
      {nutzer && firma && (
        <section className="karte block" aria-labelledby="firma-titel">
          <h2 id="firma-titel">Über {firma}</h2>
          <form action={wunschfirmaUmschalten}>
            <input type="hidden" name="firma" value={firma}/><input type="hidden" name="job_id" value={j.id}/>
            <input type="hidden" name="wert" value={wunsch.data?'aus':'an'}/>
            <SendeKnopf text={wunsch.data?'★ Wunscharbeitgeber':'☆ Wunscharbeitgeber'} klasse="knopf knopf-rand" gedrueckt={!!wunsch.data}/>
          </form>
          {nutzer.admin&&firmaMeta.data?.herkunft==='datei'&&<FirmendatenForm firma={firma}/>}
          {schonBeworben > 0 && (
            <p className="meldung hinweis">Du hast dich bei {firma} schon {schonBeworben}× beworben. <Link href={bewerbungenLink(firma)}>Bewerbungen ansehen</Link></p>
          )}
          <p>Bewertungen suchen:{" "}
            <a href={`https://www.kununu.com/de/search?q=${q}`} target="_blank" rel="noopener noreferrer">kununu</a>{" · "}
            <a href={`https://www.glassdoor.de/Search/results.htm?keyword=${q}`} target="_blank" rel="noopener noreferrer">Glassdoor</a>
          </p>
          {trend.punkte.length > 0 && (
            <p>Gerade offen: <strong>{trend.punkte.at(-1)!.offen} passende Stellen</strong> bei {firma}.</p>
          )}
          {trend.punkte.length >= 2 ? (
            <>
              <h3>Offene Stellen pro Woche</h3>
              <ul className="wochenbalken">
                {trend.punkte.map((p) => (
                  <li key={p.datum} aria-label={`Woche bis ${datumDe(p.datum)}: ${p.offen} offene Stellen`}>
                    <span className="num">{datumDe(p.datum).slice(0, 6)}</span>
                    <span className="balkenfeld"><span className="balkenfuell" style={{ width: `${(p.offen / maxOffen) * 100}%` }} /></span>
                    <span className="num">{p.offen}</span>
                  </li>
                ))}
              </ul>
              <p className="gedaempft">{trend.seit && trend.seit > tagePlus(heute, -30) ? `Seit ${datumDe(trend.seit)}` : "In den letzten 30 Tagen"}: {trend.neu} neu ausgeschrieben, {trend.geschlossen} geschlossen. Zeigt, ob die Firma gerade mehr oder weniger sucht. Gezählt werden nur Stellen, die zu den Jobradar-Regeln passen.</p>
            </>
          ) : trend.punkte.length === 1 && (
            <p className="gedaempft">Jobradar sammelt seit {datumDe(trend.punkte[0].datum)}. Ab der zweiten Woche siehst du hier, ob die Firma mehr oder weniger Stellen ausschreibt.</p>
          )}
        </section>
      )}
      {dubletten.length > 0 && (
        <section className="karte block" aria-labelledby="dubletten-titel">
          <h2 id="dubletten-titel">Weitere Einträge dieser Stelle</h2>
          <ul>
            {dubletten.map((d) => (
              <li key={d.id}><Link href={"/stellen/" + encodeURIComponent(d.id)}>{d.staedte?.length ? d.staedte.join(", ") : d.ort ?? (d.remote ? "Remote" : "Weiterer Eintrag")}</Link></li>
            ))}
          </ul>
        </section>
      )}
      {fehler && <p className="meldung fehler" role="alert">{fehler}</p>}
      <div className="knopfreihe">
        {!nutzer ? (
          <Link className="knopf knopf-rand knopf-schmal" href="/login">Anmelden zum Merken</Link>
        ) : app.data?.status === "gemerkt" ? (
          <>
            <form action={entmerken.bind(null, j.id)}>
              <SendeKnopf text="Gemerkt ✓" klasse="knopf knopf-zustand knopf-schmal ist-gemerkt" gedrueckt title="Klicken, um nicht mehr zu merken" />
            </form>
            <Link className="knopf knopf-rand knopf-schmal" href={`/bewerbung/${app.data.id}`}>Zur Bewerbung</Link>
          </>
        ) : app.data ? (
          <Link className="knopf knopf-zustand knopf-schmal" href={`/bewerbung/${app.data.id}`}>Beworben ✓ · Zur Bewerbung</Link>
        ) : (
          <form action={merken.bind(null, j.id)}><SendeKnopf text="Merken" klasse="knopf knopf-rand knopf-schmal" /></form>
        )}
        {nutzer&&(!app.data||app.data.status==='gemerkt')&&<form action={bewerbungAnlegen.bind(null,j.id)}><SendeKnopf text="Bewerbung anlegen" klasse="knopf knopf-rand knopf-schmal" /></form>}
        {link && <a className="knopf knopf-rand knopf-schmal" href={link} target="_blank" rel="noopener noreferrer">Original-Anzeige öffnen</a>}
        {nutzer && (!app.data || app.data.status === "gemerkt") && (
          offline ? <TrotzdemForm action={beworben.bind(null, j.id, true)} /> : <form action={beworben.bind(null, j.id, false)}><SendeKnopf text="Ich habe mich beworben" klasse="knopf knopf-schmal" /></form>
        )}
      </div>
      {begriffe.length > 0 && !ohne && <WichtigZaehler begriffe={begriffe} abschnitte={abschnitte} text={text} anfang={n} />}
      {nutzer ? (
        <div className="cv-abgleich">
          {hatAbgleich(cv) && <CvAbgleichStart ziel={{ job_id: id }} />}
          {ohne ? <OhneVolltextHinweis url={link} zaehlung={zaehleAbgleich(cv)} /> : <>
          {kuerzHinweis && <p className="meldung hinweis" role="status">{kuerzHinweis}</p>}
          {cv && <AbgleichKopf a={cv} />}
          <details className="karte" open={cv?.zustand === "fertig"}>
            <summary>Ganze Anzeige lesen</summary>
            <AbschnitteMitBedeutung abschnitte={abschnitte} text={text} begriffe={begriffe} ebene={2} spalten={cv?.zustand === "fertig" ? cv.spalten : []} geschaetzt={cv?.zustand === "fertig" && cv.geschaetzt === true} />
          </details></>}
        </div>
      ) : (
        ohne ? <OhneVolltextHinweis url={link} zaehlung={[]} /> : <p className="gedaempft">Melde dich an, um die ganze Anzeige hier zu lesen.</p>
      )}
    </>
  );
}
