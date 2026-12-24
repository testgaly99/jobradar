"use server";
import { notFound, redirect } from "next/navigation";
import { aktuellerNutzer } from "@/lib/nutzer";
import { createAdminClient } from "@/lib/supabase/admin";
import { loescheNutzer } from "@/lib/nutzer-loeschen";
import { adressePruefen, entfernenErlaubt } from "@/lib/nutzerliste";
import { istUuid } from "@/lib/bewerbung";
import { fehlerAdresse } from "@/lib/fehler-meldung";

function zurueck(m: string): never {
  redirect(fehlerAdresse("/admin/nutzer", m));
}

export async function nutzerEntfernen(uid: string) {
  const n = await aktuellerNutzer();
  if (!n?.admin) notFound();
  if (!istUuid(uid)) zurueck("Ungültige Nutzer-ID.");
  let fehler = "";
  try {
    const { data, error } = await createAdminClient().auth.admin.getUserById(uid);
    // entfernenErlaubt schlägt bei fehlender E-Mail fehl (fail closed)
    fehler = entfernenErlaubt({ zielId: uid, zielEmail: error ? null : data.user?.email, eigeneId: n.id, adminEnv: process.env.ADMIN_EMAIL }) ?? "";
    if (!fehler) await loescheNutzer(uid);
  } catch (e) {
    console.error("nutzerEntfernen", e);
    fehler = "Entfernen fehlgeschlagen. Bitte später erneut versuchen.";
  }
  if (fehler) zurueck(fehler);
  redirect("/admin/nutzer");
}

export async function adresseErlauben(form: FormData) {
  const n = await aktuellerNutzer();
  if (!n?.admin) notFound();
  const email = adressePruefen(String(form.get("email") ?? ""));
  if (!email) zurueck("Bitte eine gültige E-Mail-Adresse eingeben.");
  const { error } = await createAdminClient().from("erlaubte_adressen").insert({ email });
  if (error?.code === "23505") zurueck("Diese Adresse ist schon erlaubt.");
  if (error) {
    console.error("adresseErlauben", error.code);
    zurueck("Speichern fehlgeschlagen. Bitte später erneut versuchen.");
  }
  redirect("/admin/nutzer");
}

export async function adresseEntfernen(adresse: string) {
  const n = await aktuellerNutzer();
  if (!n?.admin) notFound();
  const email = adressePruefen(adresse);
  if (!email) zurueck("Bitte eine gültige E-Mail-Adresse eingeben.");
  const { error } = await createAdminClient().from("erlaubte_adressen").delete().eq("email", email);
  if (error) {
    console.error("adresseEntfernen", error.code);
    zurueck("Entfernen fehlgeschlagen. Bitte später erneut versuchen.");
  }
  redirect("/admin/nutzer");
}
