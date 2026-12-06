"use client";
import { useId, useState, type ReactNode } from "react";

// Bekannte Stelle: Stellendaten als Text, ✎ klappt die Eingabefelder (children) auf.
export default function Stellenkopf({ zeile1, zeile2, link, children }: { zeile1: string; zeile2: string; link: string | null; children: ReactNode }) {
  const [offen, setOffen] = useState(false);
  const id = useId();
  return (
    <>
      <p><strong>{zeile1}</strong></p>
      {zeile2 && <p className="klein">{zeile2}</p>}
      <p className="klein">
        {link && <a href={link} target="_blank" rel="noopener noreferrer">Karriereseite ↗</a>}{" "}
        <button type="button" className="knopf knopf-leise knopf-schmal" aria-expanded={offen} aria-controls={id}
          aria-label="Stellendaten bearbeiten" onClick={() => setOffen(!offen)}>✎</button>
      </p>
      <div id={id} hidden={!offen}>{children}</div>
    </>
  );
}
