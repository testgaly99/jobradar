import Link from "next/link";
import { notFound } from "next/navigation";
import { createClient } from "@/lib/supabase/server";
import {
  ERGEBNIS_LABEL, KONTAKT_ART_LABEL, STATUS, STATUS_LABEL, datumDe, istUuid, zeitDe, type Abschnitt, type Status,
} from "@/lib/bewerbung";
import {
  abschnittSpeichern, bewerbungLoeschen, eintragLoeschen, interviewAnlegen, notizAnlegen, personAnlegen, personSpeichern,
} from "@/app/bewerbungen/detail-actions";
import Abschnitte from "../../abschnitte";
import { leseAbschnitte, waehleAnzeige } from "@/lib/anzeige";
import { AbgleichKopf, ladeAbgleich } from "../../cv-abgleich";
import CvAbgleichStart from "../../cv-abgleich-start";
import { hatAbgleich } from "@/lib/cv-ergebnis";
import { STATUS_RANG, zurueckZuGemerkt } from "@/lib/zug";
import { offlineSeit } from "@/lib/offline";
import { bewerbungenBei, bewerbungenLink } from "@/lib/bewerbung-anlegen";
import { DruckKnopf, LoeschForm, SendeKnopf, TrotzdemForm } from "@/app/bewerbungen/knoepfe";
import Ungespeichert from "./ungespeichert";
import { AnlagenHaken, AnschreibenBlock } from "./anschreiben";
import { ANLAGE_ARTEN } from "@/lib/dokumente";
import { anzeigeText } from "@/lib/anschreiben";
import type { Briefkopf } from "@/lib/brief-datei";
import { dokumentHerunterladen } from "@/app/unterlagen/actions";
import { SteckbriefKarte, Ueberblick } from "../../anzeige-bloecke";
import { kurzzeile, leseSteckbrief } from "@/lib/steckbrief";
import { leseKi } from "@/lib/zusammenfassung";
import { firmaBereitsBekannt, originalPortal } from "@/lib/original-daten";
import OriginalKnopf from "./original-knopf";
import AnzeigeKnopf from "./anzeige-knopf";
import { ohneVolltext, zaehleAbgleich } from "@/lib/ohne-volltext";
import OhneVolltextHinweis from "../../ohne-volltext-hinweis";
import Vorbereiten from './vorbereiten';
import KaestenUmschalter from "./kaesten-umschalter";
import Stellenkopf from "./stellenkopf";
import { ergebnisFelder, sichtbareKaesten, stelleAlsText, type Kasten } from "@/lib/kaesten";
import GoogleBewerbung from './google';
import { aktuellerNutzer } from '@/lib/nutzer';

type Row = Record<string, string | number | string[] | null>;
type Dok = { id: string; name: string | null; version_datum: string | null };
type Ereignis = { id: string; datum: string; alter_status: Status | null; neuer_status: Status | null; notiz: string | null };
type Person = { id: string; firma: string | null; name: string | null; rolle: string | null; email: string | null; telefon: string | null; linkedin: string | null; art: string | null; anrede?: string | null };
type Interview = { id: string; datum: string | null; format: string | null; teilnehmer: string | null; fragen_gestellt: string | null; eigene_fragen: string | null; eindruck: string | null; aufgabe: string | null; aufgabe_frist: string | null };

const v = (x: unknown) => (x === null || x === undefined ? "" : String(x));
const sicher = (u: string | null) => (u && /^https?:\/\//i.test(u) ? u : null);

function Text({ a, name, label, type = "text", gross }: { a: Row; name: string; label: string; type?: string; gross?: boolean }) {
  return (
    <label>{label}
      {gross ? <textarea name={name} rows={4} defaultValue={v(a[name])} /> : <input name={name} type={type} defaultValue={v(a[name])} />}
    </label>
  );
}

// Gleiche Felder für "Person hinzufügen" und "Bearbeiten"; p = vorhandene Person oder leer.
function PersonFelder({ p }: { p?: Person }) {
  return (
    <>
      <label>Name (Pflicht)<input autoComplete="off" name="name" required defaultValue={p?.name ?? ""} /></label>
      <label>Art
        <select name="art" defaultValue={p?.art ?? "ansprechpartner"}>
          {Object.entries(KONTAKT_ART_LABEL).map(([k, n]) => <option key={k} value={k}>{n}</option>)}
        </select>
      </label>
      <label>Anrede
        <select name="anrede" defaultValue={p?.anrede ?? "ohne"}>
          <option value="frau">Frau</option>
          <option value="herr">Herr</option>
          <option value="ohne">ohne</option>
        </select>
      </label>
      <label>Rolle<input autoComplete="off" name="rolle" defaultValue={p?.rolle ?? ""} /></label>
      <label>Firma<input autoComplete="off" name="firma" defaultValue={p?.firma ?? ""} /></label>
      <label>E-Mail<input autoComplete="off" name="email" type="email" defaultValue={p?.email ?? ""} /></label>
      <label>Telefon<input autoComplete="off" name="telefon" type="tel" defaultValue={p?.telefon ?? ""} /></label>
      <label>LinkedIn<input autoComplete="off" name="linkedin" defaultValue={p?.linkedin ?? ""} /></label>
    </>
  );
}

// Gemeinsamer Inhalt der ganzen Seite ([id]/page.tsx) und des Seitenfensters (@fenster/(.)[id]).
export default async function BewerbungInhalt({ id, fehler, vorbereiten=false }: { id: string; fehler?: string; vorbereiten?:boolean }) {
  if (!istUuid(id)) notFound();
  const sb = await createClient();
  const googleAdmin=(await aktuellerNutzer())?.admin===true;
  const { data: a } = await sb.from("applications").select("*").eq("id", id).maybeSingle();
  if (!a) notFound();
  const [ev, pe, iv, dok, weitere, vl, bk, ba, jb] = await Promise.all([
    sb.from("application_events").select("id,datum,alter_status,neuer_status,notiz").eq("application_id", id).order("datum", { ascending: false }),
    sb.from("contacts").select("*").eq("application_id", id).order("name"),
    sb.from("interviews").select("*").eq("application_id", id).order("datum", { ascending: false }),
    sb.from("documents").select("*").order("version_datum", { ascending: false }),
    bewerbungenBei(sb, a.firma as string | null, id),
    sb.from("anschreiben_vorlagen").select("id,name,betreff,text").order("name"),
    sb.from("briefkopf").select("*").maybeSingle(),
    sb.from("bewerbung_anlagen").select("document_id").eq("application_id", id),
    // Verknüpfte Stelle: geschlossen = Anzeige offline (ohne Stelle nie offline).
    a.job_id ? sb.from("jobs").select("status,zuletzt_gesehen,url,text,abschnitte,anforderungsliste,anforderungs_hash").eq("id", a.job_id as string).maybeSingle() : null,
  ]);
  // Den Mailblock vor dem HTML abwarten: „Anzeige lesen“ braucht sein bereits vorhandenes Ziel.
  const googleInhalt=googleAdmin?await GoogleBewerbung({id,bewerbung:a,interviews:iv.data??[]}):null;
  const row = a as Row;
  const offline = offlineSeit(jb?.data);
  const gesperrt = offline !== null && row.status === "gemerkt"; // Bewerben nur über „Trotzdem eintragen“
  // CV-Abgleich: mit Stelle der der Stelle (wie auf der Stellenseite), ohne Stelle der eigene der Bewerbung (Q111).
  const anf = a as { job_id?: string | null; anforderungsliste?: unknown; anforderungs_hash?: unknown; snapshot_text?: unknown; snapshot_abschnitte?: unknown };
  const jobZeile = jb?.data as { text?: unknown; abschnitte?: unknown; anforderungsliste?: unknown; anforderungs_hash?: unknown } | null | undefined;
  const cv = anf.job_id
    ? (jobZeile ? await ladeAbgleich(sb, { job_id: anf.job_id }, jobZeile.anforderungsliste, jobZeile.anforderungs_hash) : null)
    : "anforderungsliste" in anf ? await ladeAbgleich(sb, { application_id: id }, anf.anforderungsliste, anf.anforderungs_hash) : null;
  const ohne = ohneVolltext((jobZeile as { url?: string | null } | null | undefined)?.url) || ohneVolltext(a.link as string | null); // Kopierklausel: weder Stellentext noch Snapshot anzeigen
  const anzeige = ohne ? { abschnitte: null, text: "", quelle: "leer" as const } : waehleAnzeige(jobZeile, { text: anf.snapshot_text, abschnitte: anf.snapshot_abschnitte });
  const events = (ev.data ?? []) as Ereignis[];
  const personen = (pe.data ?? []) as Person[];
  const interviews = (iv.data ?? []) as Interview[];
  const docs = (dok.data ?? []) as (Dok & { art: string | null; anlage_art?: string | null })[];
  const anschreiben = docs.find((d) => d.id === row.anschreiben_dokument_id) ?? null;
  const vorlagen = (vl.data ?? []) as { id: string; name: string; betreff: string; text: string }[];
  const kopf = (bk.data ?? null) as Briefkopf | null;
  const ansprechpartner = personen.find((p) => p.art === "ansprechpartner") ?? null;
  const abschnitte = leseAbschnitte((a as { snapshot_abschnitte?: unknown }).snapshot_abschnitte);
  // Link-Schnellstart (Migration 012): vom Nachtlauf nachgerüstete Zusammenfassung und Steckbrief der Firmenseite.
  const nach = a as { nachruesten?: boolean; snapshot_ki?: unknown; snapshot_steckbrief?: unknown };
  const kiSnap = leseKi(nach.snapshot_ki);
  const steckSnap = nach.snapshot_steckbrief ? kurzzeile({
    groesse: null, level: null, modell: null, vertrag: null, ort: null, erstmalsGesehen: null, branchen: [],
    steckbrief: leseSteckbrief(nach.snapshot_steckbrief),
  }, ["erfahrung", "gehalt", "sprachen", "sicherheit"]) : [];
  // B1: Kästen mit Inhalt sind offen, leere zugeklappt (eine Zeile statt eines leeren Formulars)
  const hat = (...felder: string[]) => felder.some((f) => { const x = row[f]; return x !== null && x !== undefined && x !== "" && !(Array.isArray(x) && x.length === 0); });
  const interesse = typeof row.interesse === "number" ? row.interesse : null;
  const blick: [string, React.ReactNode][] = [
    ...(row.naechster_schritt ? [["Nächster Schritt", `${v(row.naechster_schritt)}${row.naechster_schritt_faellig ? ` (bis ${datumDe(v(row.naechster_schritt_faellig))})` : ""}`] as [string, React.ReactNode]] : []),
    ...(row.beworben_am ? [["Beworben am", datumDe(v(row.beworben_am))] as [string, React.ReactNode]] : []),
    ...(interesse ? [["Interesse", <span key="i" className="sterne" role="img" aria-label={`${interesse} von 5`}>{"★".repeat(interesse)}{"☆".repeat(5 - interesse)}</span>] as [string, React.ReactNode]] : []),
    ...(row.gehalt_spanne_anzeige ? [["Gehalt laut Anzeige", v(row.gehalt_spanne_anzeige)] as [string, React.ReactNode]] : []),
    ...(personen.length ? [["Personen", String(personen.length)] as [string, React.ReactNode]] : []),
    ...(interviews.length ? [["Interviews", String(interviews.length)] as [string, React.ReactNode]] : []),
  ];
  const sicht = sichtbareKaesten(v(row.status), v(row.ergebnis) || null, row, false, { kontakte: personen.length, interviews: interviews.length, anlagen: (ba.data ?? []).length });
  const extra = (...k: Kasten[]) => (k.some((x) => sicht.includes(x)) ? "" : " kasten-extra");
  const efelder = ergebnisFelder(v(row.ergebnis) || null, row);
  const speichern = (ab: Abschnitt) => abschnittSpeichern.bind(null, id, ab);
  const link = sicher(row.link as string | null);
  const portal = a.original_suche === "gefunden" ? originalPortal(a.original_portal) : null;
  const beobachtbar = portal && a.firma && link && !(await firmaBereitsBekannt(sb, a.firma, portal));
  const vorschlaege: { titel?: unknown; ort?: unknown; firma?: unknown }[] =
    Array.isArray(a.original_vorschlaege) ? a.original_vorschlaege.slice(0, 5) : [];
  const originalVorschlaege = vorschlaege.flatMap((v, index) => v && typeof v.titel === "string"
      ? [{ index, titel: v.titel, ort: typeof v.ort === "string" ? v.ort : null, firma: typeof v.firma === "string" ? v.firma : null }]
      : []);
  const dokOptionen = (art: string) => (
    <>
      <option value="">keins</option>
      {docs.filter((d) => d.art === art).map((d) => (
        <option key={d.id} value={d.id}>{d.name || "Dokument"}{d.version_datum ? ` (${datumDe(d.version_datum)})` : ""}</option>
      ))}
    </>
  );

  return (
    <div className="bewerbung-seite" id="bewerbung-formulare">
      <Ungespeichert bereich="bewerbung-formulare" />
      <Vorbereiten id={id} sofort={vorbereiten&&row.status==='gemerkt'} offline={gesperrt}
        app={{firma:a.firma,titel:a.titel,quelle:a.quelle,link:a.link,job_id:a.job_id,status:a.status,helfer_geoeffnet_am:a.helfer_geoeffnet_am,abgeschickt_quelle:a.abgeschickt_quelle,cv_dokument_id:a.cv_dokument_id,anschreiben_dokument_id:a.anschreiben_dokument_id,gehalt_wunsch:a.gehalt_wunsch,kuendigungsfrist:a.kuendigungsfrist,starttermin:a.starttermin}}
        docs={docs} angehakt={(ba.data??[]).map(x=>x.document_id)} kopf={kopf} vorlagen={vorlagen} kontakt={ansprechpartner?{name:ansprechpartner.name,anrede:ansprechpartner.anrede??null}:null} anzeige={anzeigeText(abschnitte,a.anforderungen,a.link)} empfohlen={cv?.zustand==='fertig'?cv.spalten.map(s=>s.cv.id):null} />
      <p className="kein-druck"><Link href="/bewerbungen">Alle Bewerbungen</Link></p>
      <h1 id="bewerbung-titel">{v(row.firma) || "(ohne Firma)"}: {v(row.titel)}</h1>
      <p className="chips kein-druck">
        <span className="chip" data-status={v(row.status)}>{STATUS_LABEL[row.status as Status]}</span>
        {offline && <span className="chip chip-offline">Offline seit {datumDe(offline)}</span>}
        {row.ergebnis && <span className="chip">{ERGEBNIS_LABEL[row.ergebnis as string]}</span>}
        <AnzeigeKnopf ziel="anzeige" />
        {link && <a href={link} target="_blank" rel="noopener noreferrer">Original-Anzeige öffnen</a>}
      </p>
      {fehler && <p className="meldung fehler" role="alert">{fehler}</p>}
      {a.original_suche === "offen" && <p className="meldung hinweis kein-druck">Original wird heute Nacht auf der Karriereseite der Firma gesucht.</p>}
      {a.original_suche === "auswahl" && (
        <section className="karte kein-druck" aria-labelledby="original-frage">
          <h2 id="original-frage">Welche dieser Stellen ist es?</h2>
          <ul>{originalVorschlaege.map(v => (
            <li key={v.index}>
              <span>{[v.titel, v.firma, v.ort].filter(Boolean).join(" · ")}</span>{" "}
              <OriginalKnopf appId={id} wahl={v.index} text="Diese Stelle wählen" />
            </li>
          ))}</ul>
          <OriginalKnopf appId={id} wahl="keine" text="Keine davon" />
        </section>
      )}
      {a.original_suche === "nicht_gefunden" && (
        <p className="meldung hinweis kein-druck">{istUuid(a.original_dublette ?? "")
          ? <Link href={`/bewerbung/${a.original_dublette}`}>Diese Stelle hast du schon</Link>
          : "Original nicht gefunden."}</p>
      )}
      {beobachtbar && <OriginalKnopf appId={id} wahl="beobachten" text="Firma dauerhaft beobachten" />}
      {weitere > 0 && (
        <p className="meldung hinweis kein-druck">Bei {v(row.firma)} hast du dich noch {weitere}× beworben. <Link href={bewerbungenLink(v(row.firma))}>Alle ansehen</Link></p>
      )}
      {blick.length > 0 && (
        <section className="steckbrief karte kein-druck" aria-labelledby="blick-titel">
          <h2 id="blick-titel">Auf einen Blick</h2>
          <dl>{blick.map(([t, w]) => <div key={t}><dt>{t}</dt><dd>{w}</dd></div>)}</dl>
        </section>
      )}

      {/* Nur im Druck sichtbar: Stelle als Text, der Snapshot folgt darunter */}
      <section className="nur-druck">
        <p><strong>{v(row.firma)}</strong>: {v(row.titel)}</p>
        <p>{[row.standort, row.praesenzmodell, row.quelle, row.link].filter(Boolean).join(", ")}</p>
        {row.anforderungen && <pre className="snapshot">{v(row.anforderungen)}</pre>}
      </section>

      <KaestenUmschalter>
      <div className="detail">
        {(() => {
          const stelleForm = (
          <form action={speichern("stelle")} className="formular">
          <Text a={row} name="firma" label="Firma (Pflicht)" />
          <Text a={row} name="titel" label="Titel (Pflicht)" />
          <Text a={row} name="link" label="Link" type="url" />
          <Text a={row} name="quelle" label="Quelle" />
          <Text a={row} name="standort" label="Standort" />
          <Text a={row} name="praesenzmodell" label="Präsenzmodell" />
          <Text a={row} name="anforderungen" label="Anforderungen und Aufgaben (Auszug)" gross />
          <SendeKnopf text="Stelle speichern" />
        </form>
          );
          return stelleAlsText({ job_id: (row.job_id as string | null) ?? null }) ? (
            <section className="karte kein-druck" aria-labelledby="stelle-titel">
              <h2 id="stelle-titel">Stelle</h2>
              <Stellenkopf zeile1={[v(row.titel), v(row.firma)].filter(Boolean).join(" · ")}
                zeile2={[row.standort, row.praesenzmodell, row.gehalt_spanne_anzeige ? `Gehalt laut Anzeige: ${v(row.gehalt_spanne_anzeige)}` : ""].filter(Boolean).join(" · ")}
                link={link}>{stelleForm}</Stellenkopf>
            </section>
          ) : (
            <details className="karte kein-druck" open>
              <summary><h2>Stelle</h2></summary>
              {stelleForm}
            </details>
          );
        })()}

        <details className="karte kein-druck" open>
          <summary><h2>Ablauf</h2></summary>
          <form action={speichern("ablauf")} className="formular">
          <label>Status
            <select key={v(row.status)} name="status" defaultValue={v(row.status)} aria-describedby={gesperrt ? "status-gesperrt" : undefined}>
              {STATUS.map((s) => <option key={s} value={s} disabled={zurueckZuGemerkt(row.status as Status, s) || (gesperrt && STATUS_RANG[s] >= STATUS_RANG.beworben)}>{STATUS_LABEL[s]}</option>)}
            </select>
          </label>
          {gesperrt && <small id="status-gesperrt">Anzeige offline: „Beworben“ und spätere Stufen sind gesperrt. Darunter kannst du es trotzdem eintragen.</small>}
          <Text a={row} name="naechster_schritt" label="Nächster Schritt" />
          <Text a={row} name="naechster_schritt_faellig" label="Fällig am" type="date" />
          <SendeKnopf text="Ablauf speichern" />
        </form>
        {gesperrt && <TrotzdemForm action={speichern("ablauf")} felder={{ status: "beworben", trotzdem: "1", naechster_schritt: v(row.naechster_schritt), naechster_schritt_faellig: v(row.naechster_schritt_faellig) }} />}
        </details>

        <details className={`karte kein-druck${extra("bewerbung")}`} open={hat("beworben_am", "bewerbungsweg", "referenznummer", "cv_dokument_id", "anschreiben_dokument_id")}>
          <summary><h2>Bewerbung</h2></summary>
          <form action={speichern("bewerbung")} className="formular">
          <Text a={row} name="beworben_am" label="Beworben am" type="date" />
          <Text a={row} name="bewerbungsweg" label="Bewerbungsweg" />
          <Text a={row} name="referenznummer" label="Referenznummer" />
          <label>CV
            <select name="cv_dokument_id" defaultValue={v(row.cv_dokument_id)}>{dokOptionen("cv")}</select>
            <a href="/unterlagen" className="klein">Dokument hochladen</a>
          </label>
          {docs.length === 0 && <p className="gedaempft klein">Noch keine Dokumente. <a href="/unterlagen">Jetzt hochladen</a>.</p>}
          <SendeKnopf text="Bewerbung speichern" />
        </form>
          {anschreiben && (
            <div className="aktionsreihe">
              <p className="klein">Anschreiben: <strong>{anschreiben.name || "Dokument"}</strong></p>
              <form action={dokumentHerunterladen.bind(null, anschreiben.id)}><button className="knopf knopf-rand knopf-schmal" type="submit">Herunterladen</button></form>
            </div>
          )}
          <AnschreibenBlock applicationId={id} vorlagen={vorlagen} kopf={kopf} anzeige={anzeigeText(abschnitte, row.anforderungen as string | null, link)}
              app={{ firma: row.firma as string | null, titel: row.titel as string | null, quelle: row.quelle as string | null }}
              kontakt={ansprechpartner ? { name: ansprechpartner.name, anrede: ansprechpartner.anrede ?? null } : null} />
          <AnlagenHaken applicationId={id} angehakt={(ba.data ?? []).map((x) => x.document_id as string)}
            anlagen={docs.filter((d) => d.art === "anlage").map((d) => ({ id: d.id, name: d.name, art: (d.anlage_art && Object.hasOwn(ANLAGE_ARTEN, d.anlage_art) ? ANLAGE_ARTEN[d.anlage_art] : "") }))} />
        </details>

        <details className={`karte kein-druck${extra("bewerbung", "angebot")}`} open={hat("gehalt_spanne_anzeige", "gehalt_wunsch", "angebot_fix", "angebot_variabel", "angebot_urlaub", "angebot_benefits", "angebot_antwort_bis")}>
          <summary><h2>Gehalt</h2></summary>
          <form action={speichern("gehalt")} className="formular">
          <Text a={row} name="gehalt_spanne_anzeige" label="Spanne laut Anzeige" />
          <Text a={row} name="gehalt_wunsch" label="Eigener Wunsch" />
          <Text a={row} name="angebot_fix" label="Angebot: fix" />
          <Text a={row} name="angebot_variabel" label="Angebot: variabel" />
          <Text a={row} name="angebot_urlaub" label="Angebot: Urlaub" />
          <Text a={row} name="angebot_benefits" label="Angebot: Benefits" />
          <Text a={row} name="angebot_antwort_bis" label="Antwort bis" type="date" />
          <SendeKnopf text="Gehalt speichern" />
        </form>
        </details>

        <details className={`karte kein-druck${extra("angebot")}`} open={hat("starttermin", "kuendigungsfrist", "referenzen")}>
          <summary><h2>Rahmen</h2></summary>
          <form action={speichern("rahmen")} className="formular">
          <Text a={row} name="starttermin" label="Starttermin" type="date" />
          <Text a={row} name="kuendigungsfrist" label="Kündigungsfrist" />
          <Text a={row} name="referenzen" label="Referenzen" gross />
          <SendeKnopf text="Rahmen speichern" />
        </form>
        </details>

        <details className={`karte kein-druck${extra("ergebnis")}`} open={hat("ergebnis", "absagegrund", "feedback", "rueckzug_grund")}>
          <summary><h2>Ergebnis</h2></summary>
          <form action={speichern("ergebnis")} className="formular">
          <label>Ergebnis
            <select name="ergebnis" defaultValue={v(row.ergebnis)}>
              <option value="">offen</option>
              {Object.entries(ERGEBNIS_LABEL).map(([k, n]) => <option key={k} value={k}>{n}</option>)}
            </select>
          </label>
          {efelder.includes("absagegrund") && <Text a={row} name="absagegrund" label="Absagegrund" />}
          {efelder.includes("feedback") && <Text a={row} name="feedback" label="Feedback" gross />}
          {efelder.includes("rueckzug_grund") && <Text a={row} name="rueckzug_grund" label="Grund für das Zurückziehen" />}
          <SendeKnopf text="Ergebnis speichern" />
        </form>
        </details>

        <details className="karte kein-druck" open={hat("interesse", "tags", "notizen")}>
          <summary><h2>Einschätzung</h2></summary>
          <form action={speichern("einschaetzung")} className="formular">
          <label>Interesse
            <select name="interesse" defaultValue={v(row.interesse)}>
              <option value="">keine Angabe</option>
              {[1, 2, 3, 4, 5].map((n) => <option key={n} value={n}>{n}</option>)}
            </select>
          </label>
          <label>Tags (mit Komma getrennt)
            <input name="tags" defaultValue={Array.isArray(row.tags) ? row.tags.join(", ") : ""} />
          </label>
          <Text a={row} name="notizen" label="Notizen" gross />
          <SendeKnopf text="Einschätzung speichern" />
        </form>
        </details>
      </div>

      <details className="karte block kein-druck" open={personen.length > 0}>
        <summary><h2>Personen</h2></summary>
        <ul className="eintraege">
          {personen.map((p) => (
            <li key={p.id}>
              <div>
                <strong>{p.anrede === "frau" ? "Frau " : p.anrede === "herr" ? "Herr " : ""}{p.name}</strong> {p.art && <span className="chip">{KONTAKT_ART_LABEL[p.art]}</span>}
                <p className="klein">{[p.rolle, p.firma, p.email, p.telefon, p.linkedin].filter(Boolean).join(", ")}</p>
                <details className="hinzufuegen">
                  <summary className="knopf knopf-rand knopf-schmal">Bearbeiten</summary>
                  <form action={personSpeichern.bind(null, id, p.id)} className="formular">
                    <PersonFelder p={p} />
                    <SendeKnopf text="Änderungen speichern" />
                  </form>
                </details>
              </div>
              <LoeschForm action={eintragLoeschen.bind(null, id, "contacts", p.id)} frage="Person löschen?" />
            </li>
          ))}
          {personen.length === 0 && <li className="gedaempft">Noch keine Personen.</li>}
        </ul>
        <details className="hinzufuegen">
        <summary className="knopf knopf-rand knopf-schmal">+ Person hinzufügen</summary>
        <form action={personAnlegen.bind(null, id)} className="formular">
          <PersonFelder />
          <SendeKnopf text="Person speichern" />
        </form>
        </details>
      </details>

      <details className={`karte block kein-druck${extra("interviews")}`} open={interviews.length > 0}>
        <summary><h2>Interviews und Aufgaben</h2></summary>
        <ul className="eintraege">
          {interviews.map((i) => (
            <li key={i.id}>
              <div>
                <strong>{i.datum ? zeitDe(i.datum) : "Ohne Datum"}</strong> {i.format && <span className="chip">{i.format}</span>}
                {i.teilnehmer && <p className="klein">Teilnehmer: {i.teilnehmer}</p>}
                {googleAdmin&&<p><Link href={`/bewerbung/${id}/briefing/${i.id}`}>Briefing öffnen</Link></p>}
                {i.fragen_gestellt && <p className="klein">Fragen: {i.fragen_gestellt}</p>}
                {i.eigene_fragen && <p className="klein">Eigene Fragen: {i.eigene_fragen}</p>}
                {i.eindruck && <p className="klein">Eindruck: {i.eindruck}</p>}
                {i.aufgabe && <p className="klein">Aufgabe: {i.aufgabe}{i.aufgabe_frist && ` (Frist ${datumDe(i.aufgabe_frist)})`}</p>}
              </div>
              <LoeschForm action={eintragLoeschen.bind(null, id, "interviews", i.id)} frage="Interview löschen?" />
            </li>
          ))}
          {interviews.length === 0 && <li className="gedaempft">Noch keine Interviews.</li>}
        </ul>
        <details className="hinzufuegen">
        <summary className="knopf knopf-rand knopf-schmal">+ Interview hinzufügen</summary>
        <form action={interviewAnlegen.bind(null, id)} className="formular">
          <label>Datum und Uhrzeit<input name="datum" type="datetime-local" /></label>
          <label>Format<input name="format" placeholder="z. B. Video oder vor Ort…" /></label>
          <label>Teilnehmer<input name="teilnehmer" /></label>
          <label>Gestellte Fragen<textarea name="fragen_gestellt" rows={3} /></label>
          <label>Eigene Fragen<textarea name="eigene_fragen" rows={3} /></label>
          <label>Eindruck<textarea name="eindruck" rows={3} /></label>
          <label>Case- oder Testaufgabe<input name="aufgabe" /></label>
          <label>Frist der Aufgabe<input name="aufgabe_frist" type="date" /></label>
          <SendeKnopf text="Interview speichern" />
        </form>
        </details>
      </details>

      {googleInhalt}
      <details className="karte block kein-druck" open>
        <summary><h2>Verlauf</h2></summary>
        <ul className="eintraege">
          {events.map((e) => (
            <li key={e.id}>
              <div>
                <strong>{zeitDe(e.datum)}</strong>
                {e.neuer_status && <p className="klein">{e.alter_status ? `${STATUS_LABEL[e.alter_status]} → ` : ""}{STATUS_LABEL[e.neuer_status]}</p>}
                {e.notiz && <p className="klein umbruch">{e.notiz}</p>}
              </div>
            </li>
          ))}
          {events.length === 0 && <li className="gedaempft">Noch kein Verlauf.</li>}
        </ul>
        <form action={notizAnlegen.bind(null, id)} className="formular">
          <label>Notiz zum Verlauf<textarea name="notiz" rows={3} required /></label>
          <SendeKnopf text="Notiz hinzufügen" />
        </form>
      </details>
      </KaestenUmschalter>

      {nach.nachruesten && <p className="meldung hinweis">Die Anzeige wird gerade gelesen. Das dauert meist 2–5 Minuten, spätestens bis zum nächsten Morgen. Danach die Seite neu laden.</p>}
      {kiSnap && <Ueberblick ki={kiSnap} ohne="" />}
      <SteckbriefKarte eintraege={steckSnap} />
      {hatAbgleich(cv) && <CvAbgleichStart ziel={anf.job_id ? { job_id: anf.job_id } : { application_id: id }} />}
      <details id="anzeige" className="karte block cv-abgleich" open={cv?.zustand === "fertig"}>
        <summary><h2>{ohne || anzeige.quelle === "stelle" ? "Anzeige" : "Snapshot der Anzeige"}</h2></summary>
        <div className="kopfzeile"><DruckKnopf /></div>
        {ohne ? <OhneVolltextHinweis url={link} zaehlung={zaehleAbgleich(cv)} /> : <>
        {cv && <AbgleichKopf a={cv} />}
        {anzeige.quelle !== "leer"
          ? <Abschnitte abschnitte={anzeige.abschnitte} text={anzeige.text} spalten={cv?.zustand === "fertig" ? cv.spalten : []} geschaetzt={cv?.zustand === "fertig" && cv.geschaetzt === true} />
          : <p className="gedaempft">Kein Snapshot gespeichert.</p>}</>}
      </details>

      <section className="block kein-druck">
        <LoeschForm action={bewerbungLoeschen.bind(null, id)} frage="Diese Bewerbung mit allem Zubehör endgültig löschen?" text="Bewerbung löschen" />
      </section>
    </div>
  );
}
