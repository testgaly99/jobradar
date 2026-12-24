"use server";
import { notFound, redirect } from "next/navigation";
import { createAdminClient } from "@/lib/supabase/admin";
import { whitelistEingabe } from "@/lib/whitelist";
import { revalidatePath } from "next/cache";
import { istUuid } from "@/lib/bewerbung";
import { createClient } from "@/lib/supabase/server";
import { aktuellerNutzer } from "@/lib/nutzer";
import { bestaetigt } from "@/lib/bestaetigung";
import { selbstLoeschenErlaubt, begriffPruefen } from "@/lib/nutzerliste";
import { FELDER } from "@/lib/steckbrief";
import { fehlerAdresse } from "@/lib/fehler-meldung";
import { spracheEingabe } from "@/lib/sprachniveau";
import { leseEinstellung } from "@/lib/erinnerungen";
import { loescheNutzer } from "@/lib/nutzer-loeschen";
import { fuegeZusatzfirmaHinzu } from '@/lib/zusatzfirma';
import { darfAbrufen } from '@/lib/seiten-abruf';
import { stichwortEingabe } from '@/lib/wunschfirmen';
import { abschlussSetzenMit, firmaEntsperrenMit, sucheLoeschenMit, sucheUmbenennenMit, synonymgruppeLoeschenMit, synonymgruppeSpeichernMit } from '@/lib/nutzerfilter';

export async function stichwortHinzufuegen(form:FormData){
  const n=await aktuellerNutzer();if(!n)redirect('/login');
  const begriff=stichwortEingabe(form.get('begriff'));if(!begriff)zurueck('Der Begriff muss 2 bis 60 Zeichen lang sein.');
  const r=await (await createClient()).from('abgleich_stichwoerter').insert({owner_id:n.id,begriff});
  if(r.error?.code==='23505')zurueck('Diesen Begriff hast du schon.');
  if(r.error?.message.includes('abgleich_stichwoerter_limit'))zurueck('Du kannst höchstens 50 Stichwörter speichern.');
  if(r.error)zurueck('Stichwörter sind nach Migration 017 verfügbar oder konnten nicht gespeichert werden.');
  revalidatePath('/konto');
}
export async function stichwortEntfernen(form:FormData){
  const n=await aktuellerNutzer();if(!n)redirect('/login');
  const id=String(form.get('id')??'');if(!/^[1-9][0-9]{0,18}$/.test(id))zurueck('Ungültige Stichwort-ID.');
  const r=await (await createClient()).from('abgleich_stichwoerter').delete().eq('id',id).eq('owner_id',n.id);
  if(r.error)zurueck('Stichwort konnte nicht entfernt werden.');
  revalidatePath('/konto');
}

export async function zusatzfirmaHinzufuegen(formData: FormData) {
  const result=await speichereEigeneFirma(String(formData.get('name')??''),String(formData.get('link')??''));
  if(result.fehler)zurueck(result.fehler);
  redirect('/konto?hinweis=Eigene%20Firma%20hinzugef%C3%BCgt.');
}

export async function speichereEigeneFirma(name:string,link:string) {
  const n=await aktuellerNutzer();if(!n)redirect('/login');
  if(!darfAbrufen(n.id))return {fehler:'Bitte warte eine Minute, bevor du weitere Firmen prüfst.'};
  const result=await fuegeZusatzfirmaHinzu(n.id,name,link,{
    speichern:async daten=>{
      const {data,error}=await createAdminClient().rpc('zusatzfirma_hinzufuegen',daten);
      if(error)throw new Error('Speichern fehlgeschlagen');
      return data as {status:string};
    },
  });
  if(!result.fehler){revalidatePath('/konto');revalidatePath('/stellen');}
  return result;
}

export async function zusatzfirmaEntfernen(formData:FormData) {
  const n=await aktuellerNutzer();if(!n)redirect('/login');
  const name=String(formData.get('unternehmen')??'');
  if(!name.trim()||name.length>200)zurueck('Ungültige Firma.');
  const {error}=await (await createClient()).from('firmen_sichtbar').delete().eq('unternehmen',name).eq('owner_id',n.id);
  if(error)zurueck('Die Firma konnte nicht entfernt werden.');
  revalidatePath('/konto');revalidatePath('/stellen');
}

function zurueck(m: string): never {
  redirect(fehlerAdresse("/konto", m));
}

export async function kontoLoeschen(formData: FormData) {
  const n = await aktuellerNutzer();
  if (!n) redirect("/login");
  const verboten = selbstLoeschenErlaubt({ istAdmin: n.admin, adminEnv: process.env.ADMIN_EMAIL });
  if (verboten) zurueck(verboten);
  if (!bestaetigt(String(formData.get("bestaetigung") ?? ""))) zurueck("Bitte tippe LÖSCHEN ein, um das Konto zu löschen.");
  let fehler = "";
  try {
    await loescheNutzer(n.id);
  } catch (e) {
    console.error("kontoLoeschen:", e);
    fehler = "Löschen fehlgeschlagen. Bitte später erneut versuchen.";
  }
  if (fehler) zurueck(fehler);
  await (await createClient()).auth.signOut().catch(() => {}); // Nutzer ist weg; Cookie trotzdem räumen
  redirect("/login?geloescht=1");
}

const MAX_BEGRIFFE = 50;

export async function begriffHinzufuegen(formData: FormData) {
  const n = await aktuellerNutzer();
  if (!n) redirect("/login");
  const begriff = begriffPruefen(String(formData.get("begriff") ?? ""));
  if (!begriff) zurueck("Der Begriff muss 2 bis 60 Zeichen lang sein.");
  const sb = await createClient();
  const { count, error: ez } = await sb.from("wichtige_punkte").select("id", { count: "exact", head: true });
  if (ez) zurueck("Wichtige Punkte sind erst nach Migration 005 verfügbar.");
  if ((count ?? 0) >= MAX_BEGRIFFE) zurueck(`Du kannst höchstens ${MAX_BEGRIFFE} Begriffe speichern.`);
  const { error } = await sb.from("wichtige_punkte").insert({ begriff });
  if (error?.code === "23505") zurueck("Diesen Begriff hast du schon.");
  if (error?.message.includes("wichtige_punkte_limit")) zurueck(`Du kannst höchstens ${MAX_BEGRIFFE} Begriffe speichern.`);
  if (error) zurueck("Speichern fehlgeschlagen. Bitte später erneut versuchen.");
  revalidatePath("/konto");
}

export async function begriffEntfernen(id: string) {
  const n = await aktuellerNutzer();
  if (!n) redirect("/login");
  if (!istUuid(id)) zurueck("Ungültige ID.");
  const { error } = await (await createClient()).from("wichtige_punkte").delete().eq("id", id);
  if (error) zurueck("Entfernen fehlgeschlagen. Bitte später erneut versuchen.");
  revalidatePath("/konto");
}

export async function felderSpeichern(formData: FormData) {
  const n = await aktuellerNutzer();
  if (!n) redirect("/login");
  // Nur erlaubte Namen, in fester Reihenfolge; alles andere aus dem Formular wird verworfen.
  const gewaehlt = formData.getAll("felder").map(String);
  const felder = FELDER.filter((f) => gewaehlt.includes(f));
  const { error } = await (await createClient()).from("listen_felder").upsert({ owner_id: n.id, felder }, { onConflict: "owner_id" });
  if (error) zurueck(["42P01", "PGRST205"].includes(error.code ?? "") ? "Die Kurzbeschreibung ist erst nach Migration 005 einstellbar." : "Speichern fehlgeschlagen. Bitte später erneut versuchen.");
  revalidatePath("/stellen");
  revalidatePath("/konto");
}

// Spracheinstellung: Sprachzeile in "Das bringst du mit" und gespeichertes Deutschniveau für den Stellenfilter (Migration 013).
export async function spracheSpeichern(formData: FormData) {
  const n = await aktuellerNutzer();
  if (!n) redirect("/login");
  const e = spracheEingabe(formData.get("zeigen"), formData.get("niveau"));
  if (!e) zurueck("Ungültiges Deutschniveau.");
  const { error } = await (await createClient()).from("sprach_einstellung").upsert({ owner_id: n.id, ...e }, { onConflict: "owner_id" });
  if (error) zurueck(["42P01", "PGRST205"].includes(error.code ?? "") ? "Die Spracheinstellung geht erst nach Migration 013." : "Speichern fehlgeschlagen. Bitte später erneut versuchen.");
  revalidatePath("/stellen");
  revalidatePath("/konto");
}

// Nachfass-Erinnerung (Q219/Q220, Migration 032): an/aus und 7–90 Tage.
export async function erinnerungSpeichern(formData: FormData) {
  const n = await aktuellerNutzer();
  if (!n) redirect("/login");
  const e = leseEinstellung(formData);
  if ("fehler" in e) zurueck(e.fehler);
  const { error } = await (await createClient()).from("erinnerung_einstellungen").upsert({ owner_id: n.id, ...e }, { onConflict: "owner_id" });
  if (error) zurueck(["42P01", "PGRST205"].includes(error.code ?? "") ? "Die Erinnerungen gehen erst nach Migration 032." : "Speichern fehlgeschlagen. Bitte später erneut versuchen.");
  revalidatePath("/bewerbungen");
  revalidatePath("/konto");
}

// Nur Admin: Firma auf die Whitelist setzen oder entfernen; wirkt sofort auf die "nein"-Stellen der Firma (Migration 011).
export async function whitelistSetzen(formData: FormData) {
  const n = await aktuellerNutzer();
  if (!n?.admin) notFound();
  const e = whitelistEingabe(formData.get("firma"), formData.get("wert"));
  if (!e) zurueck("Ungültige Eingabe.");
  const { error } = await createAdminClient().rpc("whitelist_setzen", { p_firma: e.firma, p_wert: e.wert });
  if (error?.code === "PGRST202") zurueck("Migration 011 fehlt: bitte im Supabase SQL Editor einspielen.");
  if (error) {
    console.error("whitelistSetzen:", error.code);
    zurueck("Speichern fehlgeschlagen.");
  }
  revalidatePath("/konto");
  redirect("/konto#whitelist");
}

// ---- Phase 5 (Migration 033): Sperrliste, Synonymgruppen, gespeicherte Suchen, Mein Abschluss ----
// Alle: nur angemeldet, Eigentümer aus der Sitzung, Meldung als Fehlerzeile auf /konto.
async function nutzerfilterAktion(lauf: (sb: Awaited<ReturnType<typeof createClient>>, owner: string) => Promise<string | null>) {
  const n = await aktuellerNutzer();
  if (!n) redirect("/login");
  const m = await lauf(await createClient(), n.id);
  revalidatePath("/stellen");
  revalidatePath("/konto");
  if (m) zurueck(m);
}
export async function firmaEntsperren(name: string) { await nutzerfilterAktion((sb, o) => firmaEntsperrenMit(sb, o, name)); }
export async function synonymgruppeSpeichern(id: string | null, begriffe: string) { await nutzerfilterAktion((sb, o) => synonymgruppeSpeichernMit(sb, o, id, begriffe)); }
export async function synonymgruppeLoeschen(id: string) { await nutzerfilterAktion((sb, o) => synonymgruppeLoeschenMit(sb, o, id)); }
export async function sucheLoeschen(id: string) { await nutzerfilterAktion((sb, o) => sucheLoeschenMit(sb, o, id)); }
export async function sucheUmbenennen(id: string, name: string) { await nutzerfilterAktion((sb, o) => sucheUmbenennenMit(sb, o, id, name)); }
export async function abschlussSetzen(stufe: string | null) { await nutzerfilterAktion((sb, o) => abschlussSetzenMit(sb, o, stufe)); }
