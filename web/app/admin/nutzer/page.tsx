import { notFound } from "next/navigation";
import { meldungAusAdresse } from "@/lib/fehler-meldung";
import { aktuellerNutzer } from "@/lib/nutzer";
import { createAdminClient } from "@/lib/supabase/admin";
import { istAdmin } from "@/lib/admin";
import { datumDe } from "@/lib/bewerbung";
import { adressZeilen, nutzerZeilen } from "@/lib/nutzerliste";
import { LoeschForm } from "../../bewerbungen/knoepfe";
import { adresseEntfernen, adresseErlauben, nutzerEntfernen } from "./actions";

type Einblicke = { pro_nutzer: { id: string; bewerbungen: number }[]; aktiv_7: number; aktiv_30: number; bewerbungen_pro_woche: { woche: string; anzahl: number }[] };

// Seitenweise (100 je Seite); ein Fehler wirft wie bisher.
async function alleNutzer(sb: ReturnType<typeof createAdminClient>) {
  const users = [];
  for (let page = 1; ; page++) {
    const { data, error } = await sb.auth.admin.listUsers({ page, perPage: 100 });
    if (error) throw new Error("Nutzerliste konnte nicht geladen werden.");
    users.push(...data.users);
    if (data.users.length < 100) return users;
  }
}

export default async function Seite({ searchParams }: { searchParams: Promise<{ fehler?: string }> }) {
  const n = await aktuellerNutzer();
  if (!n?.admin) notFound();
  const fehler = meldungAusAdresse((await searchParams).fehler);
  const sb = createAdminClient();
  // Nutzerliste, Einblicke (Zählung in der Datenbank; Fehler = Migration 005 fehlt), Registrierungsschalter und erlaubte Adressen
  // (Admin-Client, per RLS für alle anderen gesperrt; Fehler = Migration 039 fehlt) sind unabhängig: gleichzeitig laden.
  const [users, { data, error }, { data: offen, error: offenFehler }, { data: liste, error: listeFehler }] = await Promise.all([
    alleNutzer(sb),
    sb.rpc("admin_einblicke"),
    sb.rpc("registrierung_offen"),
    sb.from("erlaubte_adressen").select("email, erlaubt_am"),
  ]);
  const zeilen = nutzerZeilen(users);
  const e = error || !data ? null : (data as Einblicke);
  const proNutzer = new Map(e?.pro_nutzer.map((p) => [p.id, p.bewerbungen]));
  const adressen = adressZeilen(liste ?? [], users);
  const wochen = e?.bewerbungen_pro_woche ?? [];
  const summe = wochen.reduce((s, w) => s + w.anzahl, 0);
  const max = Math.max(1, ...wochen.map((w) => w.anzahl));
  return (
    <div className="stapel">
      <h1>Nutzer</h1>
      {e ? (
        <>
          <dl className="zahlen">
            <div><dt>Aktiv in 7 Tagen</dt><dd>{e.aktiv_7}</dd></div>
            <div><dt>Aktiv in 30 Tagen</dt><dd>{e.aktiv_30}</dd></div>
            <div><dt>Bewerbungen der letzten 8 Wochen</dt><dd>{summe}</dd></div>
          </dl>
          <table className="balkentabelle">
            <caption className="gedaempft klein">Bewerbungen pro Woche (Wochenbeginn)</caption>
            <tbody>
              {wochen.map((w) => (
                <tr key={w.woche}>
                  <th scope="row">{datumDe(w.woche)}</th>
                  <td><div className="balken" style={{ width: `${(w.anzahl / max) * 100}%` }} /></td>
                  <td className="num">{w.anzahl}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      ) : (
        <p className="gedaempft">Einblicke nach Migration 005</p>
      )}
      <h2>Erlaubte Adressen – wer sich neu anmelden darf</h2>
      <p>{offenFehler ? "Neuanmeldung: unbekannt (Migration 039 fehlt?)" : offen === true ? "Neuanmeldung: offen für alle" : "Neuanmeldung: nur erlaubte Adressen"}</p>
      <form action={adresseErlauben} className="formular">
        <label>E-Mail-Adresse des Google-Kontos <input type="email" name="email" required autoComplete="off" /></label>
        <button className="knopf" type="submit">Erlauben</button>
      </form>
      {listeFehler ? (
        <p className="gedaempft">Liste nach Migration 039</p>
      ) : (
        <div className="tabelle-rahmen">
          <table className="tabelle">
            <thead><tr><th>Adresse</th><th>Erlaubt am</th><th>Status</th><th></th></tr></thead>
            <tbody>
              {adressen.map((z) => (
                <tr key={z.email}>
                  <td>{z.email}</td>
                  <td>{z.erlaubtAm}</td>
                  <td>{z.status}</td>
                  <td>
                    <LoeschForm action={adresseEntfernen.bind(null, z.email)} frage={`${z.email} aus der Liste entfernen?`} text="Entfernen" />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <p className="gedaempft">„Entfernen“ sperrt nur künftige Neuanmeldungen; ein bestehendes Konto bleibt. Konten löschst du unten in der Nutzertabelle; dabei verschwindet auch ihre Freigabe in dieser Liste (Q637).</p>
      <p>Neue Freunde: 1. Adresse oben erlauben. 2. In der Google Cloud Console als Testnutzer eintragen. 3. Den Link zur Website schicken.</p>
      {fehler && <p className="meldung fehler" role="alert">{fehler}</p>}
      <div className="tabelle-rahmen">
        <table className="tabelle">
          <thead><tr><th>Name</th><th>E-Mail</th><th>Dabei seit</th><th>Letzte Anmeldung</th>{e && <th>Bewerbungen</th>}<th></th></tr></thead>
          <tbody>
            {zeilen.map((z) => (
              <tr key={z.id}>
                <td>{z.name}</td>
                <td>{z.email}</td>
                <td>{z.dabeiSeit}</td>
                <td>{z.letzteAnmeldung}</td>
                {e && <td className="num">{proNutzer.get(z.id) ?? 0}</td>}
                <td>
                  {istAdmin(z.email, process.env.ADMIN_EMAIL) || z.id === n.id ? "Admin" : (
                    <details className="menue">
                      <summary aria-label={`Aktionen für ${z.email}`}>…</summary>
                      <LoeschForm
                        action={nutzerEntfernen.bind(null, z.id)}
                        frage={`${z.name || z.email} entfernen? Bitte die Person vorher, ihre Daten zu exportieren. Alle Bewerbungen und Dateien werden endgültig gelöscht.`}
                        text="Entfernen"
                      />
                    </details>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
