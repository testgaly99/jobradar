import { createClient } from "@/lib/supabase/server";
import { aktuellerNutzer } from "@/lib/nutzer";
import { rankingQuellUrl } from "@/lib/rankings";

export const metadata = { title: "Quellen – Jobradar" };
export const dynamic = "force-dynamic";

type Ausgabe = { id: string; jahr: number; quelle_url: string; lizenz: string; ranking_listen: { name: string; herausgeber: string } | null };

// Quelle und Lizenz offener Listen (CLAUDE.md 4.8, Namensnennung bei CC BY). Hand-Listen bleiben außen vor.
// Gäste dürfen die Ranglisten-Tabellen nicht lesen (Migration 010) und sehen deshalb nur den Hinweis.
export default async function Seite() {
  const nutzer = await aktuellerNutzer();
  const { data, error } = nutzer
    ? await (await createClient()).from("ranking_ausgaben").select("id,jahr,quelle_url,lizenz,ranking_listen(name,herausgeber)")
        .not("liste_id", "like", "hand-%").order("liste_id")
    : { data: [], error: null };
  const ausgaben = (data ?? []) as unknown as Ausgabe[];
  return (
    <div className="karte prosa">
      <h1>Quellen</h1>
      <p>Jobradar wählt Firmen aus offenen Ranglisten und Datenbanken aus. Hier stehen ihre Herausgeber und Lizenzen.</p>
      {!nutzer ? <p>Die Quellen der Ranglisten sind nach der Anmeldung sichtbar.</p>
        : error ? <p className="meldung fehler" role="alert">Quellen konnten nicht geladen werden.</p>
        : !ausgaben.length ? <p>Noch keine Quellen eingetragen.</p>
        : <ul>
            {ausgaben.map((a) => {
              const url = rankingQuellUrl(a.quelle_url);
              const titel = `${a.ranking_listen?.name ?? a.id} ${a.jahr}`;
              return <li key={a.id}>
                {url ? <a href={url} target="_blank" rel="noopener noreferrer">{titel}</a> : titel}
                {a.ranking_listen?.herausgeber && <> · {a.ranking_listen.herausgeber}</>} · Lizenz: {a.lizenz}
              </li>;
            })}
          </ul>}
      <h2>Pendelzeiten</h2>
      <p>Fahrplandaten: DELFI e.V. via <a href="https://gtfs.de/de/feeds/de_nv/">gtfs.de</a> / <a href="https://opendata-oepnv.de/">opendata-oepnv.de</a>, <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>. Jobradar erstellt regionale Auszüge und berechnet daraus Pendelzeiten.</p>
      <p>Kartendaten © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap-Mitwirkende (ODbL)</a>. Büroadressen stammen außerdem aus öffentlichen Stellenanzeigen, Firmen-Impressen und Wikidata oder einer manuellen Korrektur.</p>
      <p>Gerechnet für Dienstag, Ankunft bis 9:00; neue Werte ab der nächsten Nacht. Die Werte berücksichtigen keine aktuellen Verspätungen und ersetzen keine Verbindungsauskunft.</p>
    </div>
  );
}
