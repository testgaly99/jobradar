"use client";
import { useEffect, useMemo, useRef, useState } from "react";
import { passt, sortiereFirmen, type Firma } from "@/lib/whitelist-liste";
import { whitelistSetzen } from "./actions";

// Ausklappbare, durchsuchbare Firmenliste. Ohne JS bleibt sie bedienbar (Formulare), nur ohne Suche.
export function WhitelistListe({ firmen }: { firmen: Firma[] }) {
  const [suche, setSuche] = useState("");
  const el = useRef<HTMLDetailsElement>(null);
  // Nach dem Speichern (Weiterleitung auf /konto#whitelist) offen bleiben, damit man nicht den Platz verliert.
  useEffect(() => { if (location.hash === "#whitelist" && el.current) el.current.open = true; }, []);
  const sortiert = useMemo(() => sortiereFirmen(firmen), [firmen]);
  const treffer = sortiert.filter((f) => passt(f.name, suche)).length;
  const angehakt = firmen.filter((f) => f.whitelist).length;
  return (
    <details ref={el} className="whitelist-box">
      <summary>Firmen auswählen ({angehakt} angehakt von {firmen.length})</summary>
      <label className="whitelist-suche">Firma suchen
        <input type="search" value={suche} onChange={(e) => setSuche(e.target.value)} autoComplete="off" />
      </label>
      <p className="gedaempft klein" role="status" aria-live="polite">{suche.trim() ? (treffer ? `${treffer} Treffer` : "Keine Treffer.") : ""}</p>
      <ul className="whitelist">
        {sortiert.map((f) => (
          <li key={f.name} hidden={!passt(f.name, suche)}>
            <form action={whitelistSetzen}>
              <input type="hidden" name="firma" value={f.name} />
              <input type="hidden" name="wert" value={f.whitelist ? "aus" : "an"} />
              <button className="knopf knopf-leise" type="submit" aria-pressed={!!f.whitelist}
                aria-label={`${f.name}: ${f.whitelist ? "von der Whitelist nehmen" : "auf die Whitelist setzen"}`}>
                <span aria-hidden="true">{f.whitelist ? "☑" : "☐"}</span> {f.name}
              </button>
            </form>
          </li>
        ))}
      </ul>
    </details>
  );
}
