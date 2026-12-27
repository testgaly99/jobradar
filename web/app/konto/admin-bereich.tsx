import { createAdminClient } from "@/lib/supabase/admin";
import { kiStand, ladeAlleNachId, sichererLink } from "@/lib/ki-stand";
import { WhitelistListe } from "./whitelist-liste";

// Nur für Admins (die Seite prüft das), nur serverseitig: der Service-Key verlässt diesen Code nie. Ohne "text" (zu groß, nicht nötig).
// Eigene Komponente, damit die Konto-Seite nicht auf den Scan aller offenen Stellen wartet (Suspense in page.tsx).
export default async function AdminBereich() {
  let ki: { stand: ReturnType<typeof kiStand>; weg: { id: string; unternehmen: string | null; titel: string | null; url: string | null }[]; wegAnzahl: number } | "fehler" = "fehler";
  // Whitelist (Migration 011): Fehler beim Lesen heißt meist, dass die Spalte noch fehlt.
  let whitelist: { name: string; whitelist: boolean | null }[] | "fehlt" = "fehlt";
  try {
    const a = createAdminClient();
    const [kiErgebnis, wl] = await Promise.all([
      (async () => {
        try {
          const [offen, weg, anzahl] = await Promise.all([
            ladeAlleNachId(async (nachId) => {
              let q = a.from("jobs").select("id,text_hash,ki_hash,ki_modell").eq("status", "offen").eq("sichtbar", true).is("dublette_von", null).or("abschnitte.neq.[],text.neq.").order("id").limit(1000);
              if (nachId !== null) q = q.gt("id", nachId);
              const r = await q;
              if (r.error) throw r.error;
              return r.data;
            }),
            // nur wirklich ausgeblendete: bei Whitelist-Firmen bleiben "nein"-Stellen sichtbar
            a.from("jobs").select("id,unternehmen,titel,url").eq("status", "offen").eq("studium", "nein").eq("sichtbar", false).order("unternehmen").limit(500),
            a.from("jobs").select("id", { count: "exact", head: true }).eq("status", "offen").eq("studium", "nein").eq("sichtbar", false),
          ]);
          return weg.error || anzahl.error ? "fehler" as const : { stand: kiStand(offen), weg: weg.data ?? [], wegAnzahl: anzahl.count ?? 0 };
        } catch { return "fehler" as const; }
      })(),
      a.from("companies").select("name, whitelist").order("name").then((r) => (r.error ? "fehlt" as const : (r.data ?? [])), () => "fehlt" as const),
    ]);
    ki = kiErgebnis; whitelist = wl;
  } catch { /* createAdminClient fehlt (kein Service-Key): beide Blöcke zeigen ihren Fehlerhinweis */ }
  return (
    <>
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
      <section className="abschnitt" id="whitelist">
        <h2>Stellen ohne Studium trotzdem zeigen</h2>
        <p>Bei angehakten Firmen blendet jobradar keine Stelle wegen „Studium: nein“ aus. Das wirkt sofort für alle.</p>
        {whitelist === "fehlt" ? <p className="gedaempft">Migration 011 fehlt: bitte im Supabase SQL Editor einspielen.</p> : (
          <WhitelistListe firmen={whitelist} />
        )}
      </section>
    </>
  );
}
