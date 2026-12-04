"use client";
import { useState, type ReactNode } from "react";
import Link from "next/link";
import { firmenStellen } from "./actions";

// Lädt die Stellen der Firma erst beim ersten Öffnen; mehrere Firmen dürfen gleichzeitig offen sein.
export default function FirmaAufklappen({ firma, query, kopf }: { firma: string; query: string; kopf: React.ReactNode }) {
  const [stellen, setStellen] = useState<{ karten: ReactNode; anzahl: number } | null>(null);
  const [fehler, setFehler] = useState<string | null>(null);
  const [alle, setAlle] = useState<string | null>(null);
  const [laedt, setLaedt] = useState(false);
  const beiToggle = async (e: React.SyntheticEvent<HTMLDetailsElement>) => {
    if (!e.currentTarget.open || stellen || laedt) return;
    setLaedt(true); setFehler(null);
    try {
      const r = await firmenStellen(firma, query);
      if ("fehler" in r) setFehler(r.fehler); else { setStellen({ karten: r.karten, anzahl: r.anzahl }); setAlle(r.alle ?? null); }
    } catch { setFehler("Stellen konnten nicht geladen werden."); }
    setLaedt(false);
  };
  return (
    <details className="kachel" onToggle={beiToggle}>
      <summary>{kopf}</summary>
      {laedt && <p className="gedaempft" role="status">Lädt …</p>}
      {fehler && <p className="meldung fehler" role="alert">{fehler}</p>}
      {stellen && (stellen.anzahl ? stellen.karten : <p className="gedaempft">Keine Stellen gefunden.</p>)}
      {alle && <p className="gedaempft klein">Erste 100 – <Link href={alle}>alle ansehen</Link></p>}
    </details>
  );
}
