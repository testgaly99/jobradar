import { headers } from "next/headers";
import { meldungAusAdresse } from "@/lib/fehler-meldung";
import { createClient } from "@/lib/supabase/server";
import { aktualisieren, anleitung, browserAus } from "@/lib/erweiterung-anleitung";
import erweiterung from "@/lib/erweiterung-version.json";
import { AdresseKopieren } from "./erweiterung";
import { WhitelistListe } from "./whitelist-liste";
import { createAdminClient } from "@/lib/supabase/admin";
import { kiStand, ladeAlle, sichererLink } from "@/lib/ki-stand";
import { aktuellerNutzer } from "@/lib/nutzer";
import { SendeKnopf } from "../bewerbungen/knoepfe";
import { selbstLoeschenErlaubt, nutzerZeilen } from "@/lib/nutzerliste";
import { STATUS, STATUS_LABEL } from "@/lib/bewerbung";
import { FELDER, FELD_TITEL, waehleFelder } from "@/lib/steckbrief";
import { STUFEN, sprachenZeigen } from "@/lib/sprachniveau";
import { begriffHinzufuegen, spracheSpeichern, erinnerungSpeichern,felderSpeichern, begriffEntfernen, kontoLoeschen, zusatzfirmaHinzufuegen, zusatzfirmaEntfernen, stichwortHinzufuegen, stichwortEntfernen } from "./actions";
import { wunschfirmaUmschalten } from '../stellen/actions';
import { firmaEntsperren, synonymgruppeLoeschen, synonymgruppeSpeichern, sucheLoeschen, sucheUmbenennen, abschlussSetzen } from "./actions";
import { neueSpaltenFehlen } from "@/lib/stellendaten";
import { ZUSATZFIRMA_HINWEIS } from '@/lib/zusatzfirma';
import { ladePendelStand, OHNE_PENDEL } from '@/lib/pendel-daten';
import Pendeln from './pendeln';
import GoogleKonto from './google';

export default async function Seite({ searchParams }: { searchParams: Promise<{ fehler?: string;hinweis?:string;google?:string }> }) {
  const { fehler: fehlerCode,hinweis,google } = await searchParams; const fehler = meldungAusAdresse(fehlerCode);
  // Eigene Adresse aus der Anfrage: so steht keine Website-Adresse im Code (CLAUDE.md 4.6).
  const h = await headers();
  const adresse = `${h.get("x-forwarded-proto") ?? "http"}://${h.get("x-forwarded-host") ?? h.get("host") ?? "localhost:3002"}`;
  const browser = browserAus(h.get("user-agent"));
  const n = await aktuellerNutzer();
  const verboten = selbstLoeschenErlaubt({ istAdmin: !!n?.admin, adminEnv: process.env.ADMIN_EMAIL });
  const sb = await createClient();
  // Alle Abfragen sind voneinander unabhängig: gemeinsam warten statt nacheinander (M4). getUser bleibt: created_at/last_sign_in_at stehen nicht in den Claims.
  const [pendel, wunsch, stichwoerter, eigene, { data: u }, zahlen, { data: punkte, error: punkteFehler }, fz, se, er, [kSperr, kSyn, kSuch, kAbs]] = await Promise.all([
    n ? ladePendelStand(sb) : null,
    n ? sb.from('wunschfirmen').select('unternehmen').eq('owner_id',n.id).order('unternehmen') : { data: [], error: null },
    n ? sb.from('abgleich_stichwoerter').select('id,begriff').eq('owner_id',n.id).order('begriff') : { data: [], error: null },
    n ? sb.from('firmen_sichtbar').select('unternehmen,companies(ats_typ)').eq('owner_id',n.id).order('unternehmen') : { data: [], error: null },
    sb.auth.getUser(),
    // RLS-Client: zählt nur eigene Bewerbungen. Pro Status eine Zählabfrage (6 kleine Kopf-Abfragen).
    Promise.all(STATUS.map(async (s) => {
      const { count } = await sb.from("applications").select("id", { count: "exact", head: true }).eq("status", s);
      return [s, count ?? 0] as const;
    })),
    sb.from("wichtige_punkte").select("id,begriff").order("erstellt_am"),
    sb.from("listen_felder").select("felder").maybeSingle(),
    sb.from("sprach_einstellung").select("zeigen,niveau").maybeSingle(),
    sb.from("erinnerung_einstellungen").select("nachfass_an,nachfass_tage").maybeSingle(),
    // Phase 5 (Migration 033): Sperrliste, Synonymgruppen, gespeicherte Suchen, Mein Abschluss. Fehlt 033, zeigt die Seite nur einen Hinweis.
    n ? Promise.all([sb.from("sperrliste").select("unternehmen").order("unternehmen"), sb.from("synonymgruppen").select("id,begriffe").order("id"), sb.from("suchen").select("id,name,adresse").order("name"), sb.from("such_einstellung").select("abschluss").maybeSingle()]) : [null, null, null, null] as const,
  ]);
  const z = u.user ? nutzerZeilen([u.user])[0] : null;
  const gewaehlt = waehleFelder(fz.error ? null : fz.data?.felder);
  const seFehlt = !!se.error && ["42P01", "PGRST205"].includes(se.error.code);
  const erFehlt = !!er.error && ["42P01", "PGRST205"].includes(er.error.code);
  const nfFehlt = !!kSperr?.error && neueSpaltenFehlen(kSperr.error.code);
  const nfGeht = !!n && !kSperr?.error && !kSyn?.error && !kSuch?.error && !kAbs?.error;
  // Nur für Admins, nur serverseitig: der Service-Key verlässt diesen Code nie. Ohne "text" (zu groß, nicht nötig).
  let ki: { stand: ReturnType<typeof kiStand>; weg: { id: string; unternehmen: string | null; titel: string | null; url: string | null }[]; wegAnzahl: number } | "fehler" | null = null;
  if (n?.admin) {
    try {
      const a = createAdminClient();
      const [offen, weg, anzahl] = await Promise.all([
        ladeAlle(async (von, bis) => {
          const r = await a.from("jobs").select("text_hash,ki_hash,ki_modell").eq("status", "offen").eq("sichtbar", true).neq("text", "").order("id").range(von, bis);
          if (r.error) throw r.error;
          return r.data;
        }),
        // nur wirklich ausgeblendete: bei Whitelist-Firmen bleiben "nein"-Stellen sichtbar
        a.from("jobs").select("id,unternehmen,titel,url").eq("status", "offen").eq("studium", "nein").eq("sichtbar", false).order("unternehmen").limit(500),
        a.from("jobs").select("id", { count: "exact", head: true }).eq("status", "offen").eq("studium", "nein").eq("sichtbar", false),
      ]);
      ki = weg.error || anzahl.error ? "fehler" : { stand: kiStand(offen), weg: weg.data ?? [], wegAnzahl: anzahl.count ?? 0 };
    } catch { ki = "fehler"; }
  }
  // Whitelist (Migration 011): Fehler beim Lesen heißt meist, dass die Spalte noch fehlt.
  let whitelist: { name: string; whitelist: boolean | null }[] | "fehlt" | null = null;
  if (n?.admin) {
    try {
      const r = await createAdminClient().from("companies").select("name, whitelist").order("name");
      whitelist = r.error ? "fehlt" : (r.data ?? []);
    } catch { whitelist = "fehlt"; }
  }
  return (
    <div className="karte">
      <h1>Konto</h1>
      {fehler && <p className="meldung fehler" role="alert">{fehler}</p>}
      {hinweis&&<p className="meldung" role="status">{hinweis}</p>}
      {n?.admin&&<GoogleKonto ergebnis={google}/>}
      {pendel && (pendel.verfuegbar && !pendel.fehler ? <Pendeln start={pendel.start} /> : <section className="abschnitt"><h2>Pendeln</h2><p>{pendel.fehler ? 'Pendeln konnte gerade nicht geladen werden.' : OHNE_PENDEL}</p></section>)}
      {n&&<section className="abschnitt"><h2>Wunscharbeitgeber</h2>
        {wunsch.error?<p>Wunscharbeitgeber sind nach Migration 017 verfügbar.</p>:<ul>{(wunsch.data??[]).map(f=><li key={f.unternehmen}>{f.unternehmen}<form action={wunschfirmaUmschalten}><input type="hidden" name="firma" value={f.unternehmen}/><input type="hidden" name="wert" value="aus"/><button className="knopf knopf-leise">Entfernen</button></form></li>)}</ul>}
        <p className="gedaempft klein">Den Stern setzt du auf der Stellenseite im Abschnitt über die Firma.</p>
      </section>}
      {n&&<section className="abschnitt"><h2>Automatisch abgleichen bei</h2>
        <p>Titel-Stichwörter für den täglichen Digest. Der spätere CV-Abgleich verwendet dieselbe Liste.</p>
        {stichwoerter.error?<p>Stichwörter sind nach Migration 017 verfügbar.</p>:<ul>{(stichwoerter.data??[]).map(w=><li key={w.id}>{w.begriff}<form action={stichwortEntfernen}><input type="hidden" name="id" value={w.id}/><button className="knopf knopf-leise">Entfernen</button></form></li>)}</ul>}
        <form action={stichwortHinzufuegen} className="formular"><label>Titel-Stichwort<input name="begriff" required minLength={2} maxLength={60}/></label><SendeKnopf text="Stichwort hinzufügen"/></form>
        <p className="gedaempft klein">Bis zu 50 Stichwörter. Ganze Wörter und Wortanfänge zählen.</p>
      </section>}
      {n&&<section className="abschnitt"><h2>Eigene Firmen</h2>
        <p>{ZUSATZFIRMA_HINWEIS}</p>
        {eigene.error?<p>Eigene Firmen sind nach Migration 016 verfügbar.</p>:<ul>{(eigene.data??[]).map(f=><li key={f.unternehmen}>
          {f.unternehmen} <span className="gedaempft">{(f.companies as unknown as {ats_typ?:string}|null)?.ats_typ??''}</span>
          <form action={zusatzfirmaEntfernen}><input type="hidden" name="unternehmen" value={f.unternehmen}/><button className="knopf knopf-leise">Entfernen</button></form>
        </li>)}</ul>}
        <form action={zusatzfirmaHinzufuegen} className="formular">
          <label>Firmenname<input name="name" required minLength={2} maxLength={80}/></label>
          <label>Link zur Karriereseite oder Stellenanzeige<input name="link" type="url" required maxLength={4096}/></label>
          <SendeKnopf text="Eigene Firma hinzufügen"/>
        </form>
        <p className="gedaempft klein">Unterstützt werden Greenhouse, Ashby, Personio und Recruitee. Bis zu 50 eigene Firmen; für Admin-Konten gilt kein Limit.</p>
      </section>}
      {n && !nfGeht && (
        <section className="abschnitt">
          <h2>Gesperrte Firmen, Synonyme, Suchen</h2>
          <p className="gedaempft">{nfFehlt ? "Gesperrte Firmen, Synonymgruppen, gespeicherte Suchen und „Mein Abschluss“ gehen erst nach Migration 033." : "Diese Einstellungen konnten gerade nicht geladen werden."}</p>
        </section>
      )}
      {nfGeht && (
        <>
          <section className="abschnitt">
            <h2>Gesperrte Firmen</h2>
            {kSperr?.data?.length ? (
              <ul className="nutzerliste">{kSperr.data.map((s: { unternehmen: string }) => (
                <li key={s.unternehmen}>{s.unternehmen}
                  <form action={firmaEntsperren.bind(null, s.unternehmen)}><button className="knopf knopf-leise knopf-schmal" type="submit">Wieder zeigen</button></form>
                </li>
              ))}</ul>
            ) : <p className="gedaempft">Keine Firma gesperrt. In der Stellenliste sperrst du eine Firma im „…“-Menü einer Stelle.</p>}
            <p className="gedaempft klein">Bis zu 200 Firmen. Gesperrte Firmen fehlen in Liste und Trefferzahlen.</p>
          </section>
          <section className="abschnitt">
            <h2>Synonymgruppen</h2>
            <p>Wer nach einem Begriff sucht, findet auch die anderen der Gruppe (z. B. „Controller, Finance Analyst“).</p>
            <ul className="nutzerliste">{(kSyn?.data ?? []).map((g: { id: number; begriffe: string[] }) => (
              <li key={g.id}>
                <form action={async (fd: FormData) => { "use server"; await synonymgruppeSpeichern(String(g.id), String(fd.get("begriffe") ?? "")); }}>
                  <input aria-label="Begriffe der Gruppe" name="begriffe" defaultValue={g.begriffe.join(", ")} required maxLength={700} />
                  <button className="knopf knopf-rand knopf-schmal" type="submit">Speichern</button>
                </form>
                <form action={synonymgruppeLoeschen.bind(null, String(g.id))}><button className="knopf knopf-leise knopf-schmal" type="submit">Löschen</button></form>
              </li>
            ))}</ul>
            <form className="formular" action={async (fd: FormData) => { "use server"; await synonymgruppeSpeichern(null, String(fd.get("begriffe") ?? "")); }}>
              <label>Neue Gruppe (2 bis 10 Begriffe, durch Komma getrennt)<input name="begriffe" required maxLength={700} placeholder="z. B. Controller, Finance Analyst" /></label>
              <SendeKnopf text="Gruppe hinzufügen" klasse="knopf knopf-rand knopf-schmal" />
            </form>
            <p className="gedaempft klein">Bis zu 50 Gruppen. Gilt für das Stichwort in der Stellenliste.</p>
          </section>
          <section className="abschnitt">
            <h2>Meine Suchen</h2>
            {kSuch?.data?.length ? (
              <ul className="nutzerliste">{kSuch.data.map((x: { id: number; name: string; adresse: string }) => (
                <li key={x.id}>
                  <a href={x.adresse}>{x.name}</a>
                  <form action={async (fd: FormData) => { "use server"; await sucheUmbenennen(String(x.id), String(fd.get("name") ?? "")); }}>
                    <input aria-label={"Neuer Name für " + x.name} name="name" defaultValue={x.name} required maxLength={60} />
                    <button className="knopf knopf-rand knopf-schmal" type="submit">Umbenennen</button>
                  </form>
                  <form action={sucheLoeschen.bind(null, String(x.id))}><button className="knopf knopf-leise knopf-schmal" type="submit">Löschen</button></form>
                </li>
              ))}</ul>
            ) : <p className="gedaempft">Noch keine Suche gespeichert. In der Stellenliste speicherst du die aktuellen Filter mit „Suche speichern“.</p>}
            <p className="gedaempft klein">Bis zu 30 Suchen.</p>
            {n?.admin && <p className="gedaempft">Neue Treffer deiner Suchen kommen mit der täglichen Telegram-Zusammenfassung. Endet der Name auf „(still)“, bleibt die Suche stumm. Suchen mit Rangliste oder Rangkategorie werden noch nicht gemeldet.</p>}
          </section>
          <section className="abschnitt">
            <h2>Mein Abschluss</h2>
            <form className="formular" action={async (fd: FormData) => { "use server"; await abschlussSetzen(String(fd.get("abschluss") ?? "") || null); }}>
              <label>Mein höchster Abschluss (Filter in der Stellenliste)
                <select name="abschluss" defaultValue={kAbs?.data?.abschluss ? String(kAbs.data.abschluss) : ""}>
                  <option value="">Kein Filter</option>
                  {["Ausbildung", "Bachelor", "Master", "Promotion"].map((t, i) => <option key={t} value={String(i + 1)}>{t}</option>)}
                </select>
              </label>
              <p className="gedaempft klein">Zeigt Stellen, deren niedrigste akzeptierte Alternative höchstens diesem Abschluss entspricht, dazu Stellen ohne Angabe. In der Stellenliste lässt sich die Wahl jederzeit ändern.</p>
              <SendeKnopf text="Speichern" klasse="knopf knopf-rand knopf-schmal" />
            </form>
          </section>
        </>
      )}
      {z && (
        <dl className="angaben">
          {z.name && <><dt>Name</dt><dd>{z.name}</dd></>}
          <dt>E-Mail</dt><dd>{z.email}</dd>
          <dt>Anmeldeart</dt><dd>{z.istGoogle ? "Google" : "E-Mail"}</dd>
          <dt>Dabei seit</dt><dd>{z.dabeiSeit}</dd>
        </dl>
      )}
      <section className="abschnitt">
        <h2>Meine Bewerbungen nach Status</h2>
        <dl className="zahlen">{zahlen.map(([s, c]) => <div key={s}><dt>{STATUS_LABEL[s]}</dt><dd>{c}</dd></div>)}</dl>
      </section>
      <section className="abschnitt">
        <h2>Was mir bei einer Stelle wichtig ist</h2>
        {punkteFehler ? <p className="gedaempft">{["42P01", "PGRST205"].includes(punkteFehler.code) ? "Verfügbar nach Migration 005" : "Die Begriffe konnten gerade nicht geladen werden."}</p> : (
          <>
            {punkte?.length ? (
              <ul className="chips begriffe">
                {punkte.map((p) => (
                  <li key={p.id}>{p.begriff}
                    <form action={begriffEntfernen.bind(null, p.id)}><button className="knopf knopf-leise" type="submit" aria-label={`${p.begriff} entfernen`}>×</button></form>
                  </li>
                ))}
              </ul>
            ) : <p className="gedaempft">Noch keine Begriffe.</p>}
            <form action={begriffHinzufuegen} className="formular">
              <label>Begriff hinzufügen
                <input name="begriff" required minLength={2} maxLength={60} autoComplete="off" />
              </label>
              <SendeKnopf text="Hinzufügen" klasse="knopf knopf-rand knopf-schmal" />
            </form>
          </>
        )}
      </section>
      <section className="abschnitt">
        <h2>Kurz<wbr />beschreibung in der Stellenliste</h2>
        {fz.error && !["42P01", "PGRST205"].includes(fz.error.code) ? <p className="gedaempft">Die Auswahl konnte gerade nicht geladen werden.</p> : (
          <form action={felderSpeichern} className="formular">
            <fieldset className="felderwahl">
              <legend>Welche Angaben stehen unter jeder Stelle?</legend>
              {FELDER.map((f) => (
                <label key={f} className="option">
                  <input type="checkbox" name="felder" value={f} defaultChecked={gewaehlt.includes(f)} />
                  <span>{FELD_TITEL[f]}</span>
                </label>
              ))}
            </fieldset>
            {fz.error && <p className="gedaempft klein">Speichern geht erst nach Migration 005. Bis dahin gilt die Standardauswahl.</p>}
            <SendeKnopf text="Auswahl speichern" klasse="knopf knopf-rand knopf-schmal" />
          </form>
        )}
      </section>
      <section className="abschnitt">
        <h2>Sprach<wbr />kenntnisse</h2>
        {se.error && !seFehlt ? <p className="gedaempft">Die Einstellung konnte gerade nicht geladen werden.</p> : (
          <form action={spracheSpeichern} className="formular">
            <label className="option">
              <input type="checkbox" name="zeigen" value="1" defaultChecked={sprachenZeigen(se.data?.zeigen, !!n?.admin)} />
              <span>Sprachkenntnisse in „Das bringst du mit“ zeigen</span>
            </label>
            <label>Mein Deutschniveau (Filter in der Stellenliste)
              <select name="niveau" defaultValue={se.data?.niveau ?? ""}>
                <option value="">Kein Filter</option>
                {STUFEN.map((s) => <option key={s} value={s}>{s}</option>)}
              </select>
            </label>
            <p className="gedaempft klein">Gezeigt werden dann Stellen bis zu diesem Niveau, dazu Stellen ohne Deutsch-Pflicht oder ohne Angabe; diese tragen einen Hinweis. In der Stellenliste lässt sich die Wahl jederzeit ändern.</p>
            {seFehlt && <p className="gedaempft klein">Geht erst nach Migration 013.</p>}
            <SendeKnopf text="Speichern" klasse="knopf knopf-rand knopf-schmal" />
          </form>
        )}
      </section>
      <section className="abschnitt">
        <h2>Erinnerungen</h2>
        {er.error && !erFehlt ? <p className="gedaempft">Die Einstellung konnte gerade nicht geladen werden.</p> : (
          <form action={erinnerungSpeichern} className="formular">
            <label className="option">
              <input type="checkbox" name="nachfass_an" defaultChecked={er.data?.nachfass_an ?? true} />
              <span>Ans Nachfassen erinnern, wenn auf eine Bewerbung keine Antwort kam</span>
            </label>
            <label>Nach wie vielen Tagen (7 bis 90)
              <input type="number" name="nachfass_tage" min={7} max={90} required defaultValue={er.data?.nachfass_tage ?? 30} />
            </label>
            <p className="gedaempft klein">Die Erinnerung erscheint in „Meine Bewerbungen“ unter „Diese Woche fällig“, bis du sie als erledigt markierst. Antwortfristen bei Angeboten werden immer 2 Tage vorher angezeigt.</p>
            {erFehlt && <p className="gedaempft klein">Geht erst nach Migration 032.</p>}
            <SendeKnopf text="Speichern" klasse="knopf knopf-rand knopf-schmal" />
          </form>
        )}
      </section>
      {ki && (
        <section className="abschnitt">
          <h2>KI-Auswertung</h2>
          {ki === "fehler" ? <p className="gedaempft">Der Stand konnte gerade nicht geladen werden.</p> : (
            <>
              <p>Noch {ki.stand.wartend} Anzeigen warten auf Auswertung.</p>
              {ki.stand.fehler > 0 && <p>{ki.stand.fehler} Anzeigen nicht auswertbar.</p>}
              <details className="klein">
                <summary>Ausgeblendet wegen Studium: nein ({ki.wegAnzahl})</summary>
                {ki.wegAnzahl > ki.weg.length && <p className="gedaempft klein">(die ersten {ki.weg.length})</p>}
                {ki.weg.length ? (
                  <ul className="ausgeblendet">
                    {ki.weg.map((j) => (
                      <li key={j.id}>{j.unternehmen}: {sichererLink(j.url)
                        ? <a href={sichererLink(j.url)!} target="_blank" rel="noopener noreferrer">{j.titel ?? j.url}</a> : j.titel}</li>
                    ))}
                  </ul>
                ) : <p className="gedaempft">Keine.</p>}
              </details>
            </>
          )}
        </section>
      )}
      {whitelist && (
        <section className="abschnitt" id="whitelist">
          <h2>Stellen ohne Studium trotzdem zeigen</h2>
          <p>Bei angehakten Firmen blendet jobradar keine Stelle wegen „Studium: nein“ aus. Das wirkt sofort für alle.</p>
          {whitelist === "fehlt" ? <p className="gedaempft">Migration 011 fehlt: bitte im Supabase SQL Editor einspielen.</p> : (
            <WhitelistListe firmen={whitelist} />
          )}
        </section>
      )}
      <section className="abschnitt">
        <h2 id="browser-erweiterung">Browser-Erweiterung</h2>
        <p>Mit dem Knopf „Anzeige merken“ übernimmst du eine geöffnete Stellenanzeige mit einem Klick in deine Bewerbungen.</p>
        {browser === "mobil" ? <p className="gedaempft">{anleitung("mobil")[0]}</p> : (
          <>
            <p><a className="knopf knopf-schmal" href="/downloads/jobradar-erweiterung.zip" download>Erweiterung herunterladen (Version {erweiterung.version})</a></p>
            <ol>{anleitung(browser).map((s) => <li key={s}>{s}</li>)}</ol>
            <AdresseKopieren adresse={adresse} />
            <details>
              <summary>Aktualisieren</summary>
              <ol>{aktualisieren(browser).map((s) => <li key={s}>{s}</li>)}</ol>
            </details>
          </>
        )}
        <p className="gedaempft klein">Auf LinkedIn, StepStone und XING übernimmt die Erweiterung nichts.</p>
      </section>
      <section className="abschnitt">
        <h2>Meine Daten exportieren</h2>
        <p>Wir empfehlen dir, deine Bewerbungen vorher zu exportieren. Nach dem Löschen sind sie nicht wiederherstellbar.</p>
        <p className="knopfreihe"><a className="knopf knopf-rand knopf-schmal" href="/export">Als Excel-Tabelle herunterladen</a> <a className="knopf knopf-rand knopf-schmal" href="/export/cv">CV-Daten exportieren</a></p>
        <p><a className="knopf knopf-rand knopf-schmal" href="/export/bewerben">Profilwerte und Konto-Merker exportieren</a></p>
        {n?.admin&&<p><a className="knopf knopf-rand knopf-schmal" href="/export/google">Google-Mails und Automatik exportieren</a></p>}
        {nfGeht && <p><a className="knopf knopf-rand knopf-schmal" href="/export/filter">Gesperrte Firmen, Synonyme und Suchen exportieren</a></p>}
        {verboten ? (
          <p className="klein gedaempft">{verboten}{n?.admin && " Es endet erst, wenn die Website und die Datenbank entfernt werden."}</p>
        ) : (
          <details className="klein">
            <summary>Konto löschen</summary>
            <p>Dabei wird alles gelöscht:</p>
            <ul>
              <li>Bewerbungen</li>
              <li>Kontakte</li>
              <li>Interviews</li>
              <li>Verlauf</li>
              <li>Dokumente samt Dateien</li>
              <li>Wichtige Begriffe</li>
              <li>Filter-Einstellungen (gesperrte Firmen, Synonymgruppen, gespeicherte Suchen, Mein Abschluss)</li>
            </ul>
            <form action={kontoLoeschen} className="formular">
              <label>Tippe LÖSCHEN ein
                <input name="bestaetigung" required autoComplete="off" />
              </label>
              <SendeKnopf text="Konto endgültig löschen" klasse="knopf knopf-gefahr" />
            </form>
          </details>
        )}
      </section>
    </div>
  );
}
