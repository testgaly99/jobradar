import Link from "next/link";
import { createClient } from "@/lib/supabase/server";
import { datumDe } from "@/lib/bewerbung";
import { heuteLokal } from "@/lib/filter";
import { ladeWoche } from "@/lib/tracker-daten";
import { wochenListe } from "@/lib/woche";
import { beworbenSeit, nachfassAuftrag } from "@/lib/erinnerungen";
import ErledigtForm from "./erledigt-form";
import ClaudeKnopf from "../claude-knopf";

// Seiten starten ladeWoche früh (ohne await) und reichen das Versprechen herein; ladeWoche wirft nie, fängt jeden Fehler.
export default async function Woche({ daten }: { daten?: Promise<Awaited<ReturnType<typeof ladeWoche>>> }) {
  const { zeilen, einstellung, fehler } = await (daten ?? ladeWoche(await createClient()));
  const liste = wochenListe(zeilen, heuteLokal(), einstellung);
  const nachBewerbung = new Map(zeilen.map((z) => [z.id, z]));
  // Q218: Nachfass-Mail im eigenen claude.ai; Anrede vom Ansprechpartner (sonst „Sehr geehrte Damen und Herren“).
  const claudeLink = (id: string) => {
    const z = nachBewerbung.get(id);
    return nachfassAuftrag({ firma: z?.firma ?? "", stelle: z?.titel ?? "", beworben_seit: beworbenSeit(z?.ereignisse ?? [], z?.beworben_am ?? null),
      kontakt: z?.contacts?.find((k) => k.art === "ansprechpartner") ?? null });
  };
  return (
    // Eingeklappt (Wunsch 2026-11-12); die Zahl im Titel zeigt, ob sich das Aufklappen lohnt.
    <details className="karte block woche">
      <summary><h2>Diese Woche fällig{!fehler && ` (${liste.length})`}</h2></summary>
      {fehler ? <p className="meldung fehler" role="alert">{fehler}</p>
        : liste.length === 0 ? <p className="leer">Nichts Fälliges in den nächsten 7 Tagen.</p>
        : (
          <ul className="wochenliste">
            {liste.map((e) => (
              <li key={`${e.id}-${e.art}-${e.datum}-${e.text}`} className={e.ueberfaellig ? "ueberfaellig" : undefined}>
                <span className="num">{datumDe(e.datum)}</span>
                <span className="num">{e.zeit ?? ""}</span>
                <Link href={`/bewerbung/${e.id}`}>{e.firma || "(ohne Firma)"}</Link>
                <span>{e.text}{e.ueberfaellig && " (überfällig)"}</span>
                {e.art === "schritt" && (
                  <ErledigtForm id={e.id} label={`Erledigt: ${e.text} bei ${e.firma || "(ohne Firma)"}`} />
                )}
                {e.art === "nachfassen" && <>
                  <ClaudeKnopf text={claudeLink(e.id)} label="Mail mit Claude" />
                  <ErledigtForm id={e.id} nachfassen label={`Nachfassen erledigt bei ${e.firma || "(ohne Firma)"}`} />
                </>}
              </li>
            ))}
          </ul>
        )}
    </details>
  );
}
