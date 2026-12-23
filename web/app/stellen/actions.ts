"use server";
import { redirect } from "next/navigation";
import { revalidatePath } from "next/cache";
import { createClient } from "@/lib/supabase/server";
import { anlegenAusJob, aufBeworben } from "@/lib/bewerbung-anlegen";
import { fehlerText } from "@/lib/fehler";
import { heuteLokal, ID_FORM } from "@/lib/filter";
import { anzeigeHinweis, leseAbschnitte, waehleAnzeige, type Anzeigenteil } from "@/lib/anzeige";
import type { Spalte } from "@/lib/cv-ergebnis";
import { ladeAbgleich } from "../cv-abgleich";
import { ladeZugZeile } from "@/lib/tracker-daten";
import { bewerbenGesperrt, OFFLINE_GESPERRT } from "@/lib/offline";
import { entmerkenMit } from "@/lib/bewerbung-schutz";
import { aktuellerNutzer } from '@/lib/nutzer';
import { createAdminClient } from '@/lib/supabase/admin';
import { firmendatenIssue } from '@/lib/firmendaten-issue';
import { wunschfirmaMit } from '@/lib/wunschfirmen';
import { firmenStellenMit } from '@/lib/listen-ansicht';
import { ladeAbfrageOpt } from "@/lib/stellen";
import { createElement, type ReactNode } from "react";
import StellenKarten, { type Job } from "./stellen-karten";
import { adresseGueltig, firmaSperrenMit, sucheSpeichernMit } from "@/lib/nutzerfilter";
import { ladePendelStand } from '@/lib/pendel-daten';
import { ohneVolltext, zaehleAbgleich, type Zaehlung } from '@/lib/ohne-volltext';

export async function wunschfirmaUmschalten(form:FormData){
  const n=await aktuellerNutzer();if(!n)redirect('/login');
  const sb=await createClient();
  const fehler=await wunschfirmaMit(n.id,form.get('firma'),form.get('wert'),{
    sichtbar:async firma=>{const r=await sb.from('companies').select('name').eq('name',firma).maybeSingle();return !r.error&&!!r.data;},
    anlegen:async(owner,firma)=>{const r=await sb.from('wunschfirmen').upsert({owner_id:owner,unternehmen:firma},{onConflict:'owner_id,unternehmen',ignoreDuplicates:true});if(r.error)throw Error('Speichern fehlgeschlagen');},
    entfernen:async(owner,firma)=>{const r=await sb.from('wunschfirmen').delete().eq('owner_id',owner).eq('unternehmen',firma);if(r.error)throw Error('Entfernen fehlgeschlagen');},
  });
  revalidatePath('/konto');revalidatePath('/stellen');
  const id=String(form.get('job_id')??'');
  const ziel=id?'/stellen/'+encodeURIComponent(id):'/konto';
  if(fehler)redirect(ziel+'?fehler='+encodeURIComponent(fehler));
}

export async function firmendatenPruefen(_alt:{meldung:string;link:string|null},form:FormData):Promise<{meldung:string;link:string|null}>{
  const n=await aktuellerNutzer();if(!n?.admin)return {meldung:'Nicht berechtigt.',link:null};
  if(!process.env.GITHUB_ISSUE_TOKEN||!process.env.GITHUB_REPOSITORY)return {meldung:'Firmendaten-Prüfung ist noch nicht eingerichtet.',link:null};
  const sb=await createClient();const admin=await sb.rpc('ist_admin');
  if(admin.error||admin.data!==true)return {meldung:'Nicht berechtigt oder Admin-Einrichtung fehlt.',link:null};
  const firma=String(form.get('firma')??''),hinweis=String(form.get('hinweis')??'');
  const verboten:string[]=[];
  if(hinweis){
    try{
      const dienst=createAdminClient();
      for(let von=0;von<10000;von+=500){
        const r=await dienst.from('ranking_listen').select('name').order('id').range(von,von+499);
        if(r.error)return {meldung:'Öffentlicher Hinweis konnte nicht geprüft werden.',link:null};
        verboten.push(...(r.data??[]).map(z=>String(z.name)));
        if((r.data??[]).length<500)break;
        if(von===9500)return {meldung:'Öffentlicher Hinweis konnte nicht geprüft werden.',link:null};
      }
    }catch{return {meldung:'Öffentlicher Hinweis konnte nicht geprüft werden.',link:null};}
  }
  const r=await firmendatenIssue(firma,hinweis,{admin:true,verboteneBegriffe:verboten,ladeFirma:async name=>{
    const r=await sb.from('companies').select('name,herkunft,groesse_klasse,kategorie,hauptsitz,careers_url').eq('name',name).maybeSingle();
    return r.error?null:r.data;
  }});
  return 'link'in r?{meldung:'Firmendaten-Prüfung angefragt.',link:r.link}:{meldung:r.fehler,link:null};
}

// Merkt die Stelle (Status gemerkt) und bleibt auf der Liste. Doppelklick legt dank anlegenAusJob keine zweite Bewerbung an.
export async function merken(jobId: string) {
  const sb = await createClient();
  const { data: claims } = await sb.auth.getClaims();
  if (!claims?.claims) redirect("/login");
  const { data: job } = await sb.from("jobs")
    .select("id,unternehmen,titel,url,ort,arbeitsmodell,text,abschnitte").eq("id", jobId).maybeSingle();
  if (!job) redirect("/stellen");
  const r = await anlegenAusJob(sb, job, claims.claims.sub);
  if ("fehler" in r) redirect(`/stellen?fehler=${encodeURIComponent(fehlerText({}))}`);
  if (r.manuelleBewerbung) redirect(`/bewerbung/${r.id}`);
  revalidatePath("/stellen");
}

export async function bewerbungAnlegen(jobId:string){
  if(typeof jobId!=='string'||!ID_FORM.test(jobId))redirect('/stellen');
  const sb=await createClient(),{data,error}=await sb.auth.getClaims();
  if(error||!data?.claims)redirect('/login');
  const {data:job}=await sb.from('jobs').select('id,unternehmen,titel,url,ort,arbeitsmodell,text,abschnitte').eq('id',jobId).maybeSingle();
  if(!job)redirect('/stellen');
  const r=await anlegenAusJob(sb,job,data.claims.sub);
  if('fehler'in r)redirect('/stellen?fehler='+encodeURIComponent(fehlerText({})));
  revalidatePath('/stellen');
  redirect(`/bewerbung/${r.id}?vorbereiten=1`);
}

// "Ich habe mich beworben": Bewerbung anlegen oder finden, Status beworben und Datum setzen (der Trigger schreibt den Verlauf).
export async function beworben(jobId: string, trotzdem = false) {
  const sb = await createClient();
  const { data: claims } = await sb.auth.getClaims();
  if (!claims?.claims) redirect("/login");
  const { data: job } = await sb.from("jobs")
    .select("id,unternehmen,titel,url,ort,arbeitsmodell,text,abschnitte").eq("id", jobId).maybeSingle();
  if (!job) redirect("/stellen");
  const r = await anlegenAusJob(sb, job, claims.claims.sub);
  if ("fehler" in r) redirect(`/stellen/${encodeURIComponent(jobId)}?fehler=${encodeURIComponent(fehlerText({}))}`);
  if (!r.manuelleBewerbung) { // Sperre: gemerkt + Anzeige offline, außer "Trotzdem eintragen"
    const z = await ladeZugZeile(sb, r.id);
    if (z.fehler || !z.alt) redirect(`/stellen/${encodeURIComponent(jobId)}?fehler=${encodeURIComponent(fehlerText({}))}`);
    if (bewerbenGesperrt(z.alt.status, z.offline, trotzdem === true)) redirect(`/stellen/${encodeURIComponent(jobId)}?fehler=${encodeURIComponent(OFFLINE_GESPERRT)}`);
  }
  if (!r.manuelleBewerbung && !(await aufBeworben(sb, r.id, heuteLokal(),{quelle:'hand',start:null}))) {
    redirect(`/stellen/${encodeURIComponent(jobId)}?fehler=${encodeURIComponent("Der Status konnte nicht gespeichert werden. Bitte erneut versuchen.")}`);
  }
  revalidatePath("/stellen");
  redirect(`/bewerbung/${r.id}`);
}

// Merken zurücknehmen: löscht die Bewerbung nur im Status gemerkt (Kontakte, Interviews, Verlauf fallen per cascade mit weg).
export async function entmerken(jobId: string) {
  const sb = await createClient();
  const { data: claims } = await sb.auth.getClaims();
  if (!claims?.claims) redirect("/login");
  const r = await entmerkenMit(sb, jobId);
  if (r.art === "eigene_eingaben") {
    redirect(`/bewerbung/${r.id}?fehler=${encodeURIComponent("Diese gemerkte Stelle enthält schon deine Eingaben und wurde deshalb nicht gelöscht. Wenn du sie wirklich entfernen willst: unten „Bewerbung löschen“.")}`);
  }
  if (r.art === "fehler") redirect(`/stellen/${encodeURIComponent(jobId)}?fehler=${encodeURIComponent("Das Merken konnte nicht zurückgenommen werden. Bitte erneut versuchen.")}`);
  revalidatePath("/stellen");
  revalidatePath(`/stellen/${jobId}`);
}


// Lädt die gegliederte Anzeige für das Aufklappen in der Liste (nur Angemeldete; Gäste dürfen text/abschnitte nicht lesen).
// geschaetzt: das gezeigte Ergebnis ist die Nachtschätzung (weg = schaetzung). abgleich: es gibt einen Abgleich-Block (CvAbgleichStart wird eingebunden; der Server entscheidet, ob gerechnet wird).
export async function anzeigeLaden(jobId: string): Promise<{ abschnitte: Anzeigenteil[] | null; text: string | null; begriffe: string[]; spalten: Spalte[]; geschaetzt: boolean; abgleich: boolean; kuerzHinweis?: string | null; ohneVolltext?: { url: string | null; zaehlung: Zaehlung[] } } | { fehler: string }> {
  if (!(await aktuellerNutzer())) return { fehler: "Bitte anmelden." };
  if (typeof jobId !== "string" || !ID_FORM.test(jobId)) return { fehler: "Ungültige Stelle." };
  const sb = await createClient();
  const [j, wp, al, gk] = await Promise.all([
    sb.from("jobs").select("url,abschnitte,text").eq("id", jobId).maybeSingle(),
    sb.from("wichtige_punkte").select("begriff"),
    // Fehlt Migration 018, scheitert nur diese Abfrage: dann kein CV-Abgleich (wie auf der Detailseite).
    sb.from("jobs").select("anforderungsliste,anforderungs_hash").eq("id", jobId).maybeSingle(),
    // shortcut: zweiter Select, bis 056 live ist; danach gekuerzt_am in den Hauptselect zurück
    sb.from("jobs").select("gekuerzt_am").eq("id", jobId).maybeSingle(),
  ]);
  if (j.error || !j.data) return { fehler: "Anzeige konnte nicht geladen werden." };
  const cv = al.error || !al.data ? null : await ladeAbgleich(sb, { job_id: jobId }, al.data.anforderungsliste, al.data.anforderungs_hash);
  const ohne = ohneVolltext(j.data.url); // Kopierklausel: Text und Abschnitte verlassen den Server nicht
  const abgleich = !!cv && cv.zustand !== "kein_abschnitt";
  if (ohne) return { abschnitte: null, text: null, begriffe: [], spalten: [], geschaetzt: false, abgleich, ohneVolltext: { url: j.data.url ?? null, zaehlung: zaehleAbgleich(cv) } };
  return {
    abschnitte: leseAbschnitte(j.data.abschnitte), text: j.data.text ?? null, kuerzHinweis: anzeigeHinweis(gk.data?.gekuerzt_am ?? null, waehleAnzeige(j.data, {}).quelle),
    begriffe: wp.error ? [] : (wp.data ?? []).map((p: { begriff: string }) => p.begriff),
    spalten: cv?.zustand === "fertig" ? cv.spalten : [], geschaetzt: cv?.zustand === "fertig" && cv.geschaetzt === true, abgleich: !!cv && cv.zustand !== "kein_abschnitt",
  };
}

// Listenansicht: Stellen einer Firma unter den aktuellen Filtern, geladen erst beim Aufklappen (nur Angemeldete).
// Gibt die fertigen Stellenkarten zurück (dieselbe Server-Komponente wie bei „Empfohlen“, Q493).
export async function firmenStellen(firma: string, query: string): Promise<{ karten: ReactNode; anzahl: number; alle?: string } | { fehler: string }> {
  const sb = await createClient(); const nutzer = await aktuellerNutzer();
  const pendel = nutzer ? await ladePendelStand(sb) : null;
  const basis = await ladeAbfrageOpt(sb, !!nutzer); // dieselben Nutzerfilter wie die Zaehlung in der Listenansicht
  const opt = pendel?.start ? { ...(basis ?? { angemeldet: false, sperrliste: [], synonyme: [] }), pendel: true } : basis;
  const [r, erster] = await Promise.all([
    firmenStellenMit<Job>(sb, nutzer, firma, query, opt),
    sb.from("laeufe").select("datum").order("datum", { ascending: true }).limit(1).maybeSingle(), // fehlt die Tabelle: nur 3-Tage-Regel
  ]);
  if ("fehler" in r) return r;
  const liste = createElement(StellenKarten, { jobs: r.stellen, nutzer, f: r.f, deutsch: r.f.deutsch, ersterLauf: erster.data?.datum ?? null, ranking: true, pendel: r.pendel ?? !!pendel?.start, neu: !!basis, abschluss: basis?.abschluss ?? null });
  const karten = r.hinweis ? createElement('div', null, createElement('p', { className: 'meldung hinweis', role: 'status' }, r.hinweis), liste) : liste;
  return { karten, anzahl: r.stellen.length, ...(r.alle ? { alle: r.alle } : {}) };
}

// ---- Phase 5: Sperrliste und gespeicherte Suchen (Migration 033). Eigentümer immer aus der Sitzung, nie vom Client. ----
// „Firma nie mehr zeigen“: wirkt sofort in Liste und Facetten (revalidatePath).
export async function firmaSperren(name: string) {
  const n = await aktuellerNutzer(); if (!n) redirect("/login");
  const m = await firmaSperrenMit(await createClient(), n.id, name);
  revalidatePath("/stellen"); revalidatePath("/konto");
  if (m) redirect(`/stellen?fehler=${encodeURIComponent(m)}`);
}

// Speichert die aktuelle Suche; bei Fehler zurück auf dieselbe Suche (nur wenn die Adresse gültig ist) mit Meldung.
export async function sucheSpeichern(name: string, adresse: string) {
  const n = await aktuellerNutzer(); if (!n) redirect("/login");
  const m = await sucheSpeichernMit(await createClient(), n.id, name, adresse);
  revalidatePath("/stellen"); revalidatePath("/konto");
  if (m) redirect(`${adresseGueltig(adresse) ? adresse + (adresse.includes("?") ? "&" : "?") : "/stellen?"}fehler=${encodeURIComponent(m)}`);
}
