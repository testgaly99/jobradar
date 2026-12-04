"use client";
import { useState, type ReactNode } from "react";

// „Alle Felder zeigen“ gilt nur für diese Ansicht (nicht gespeichert); die Kästen sind schon gerendert, nur ausgeblendet.
export default function KaestenUmschalter({ children }: { children: ReactNode }) {
  const [alle, setAlle] = useState(false);
  return (
    <div className="kaesten" data-alle={alle}>
      <p className="kein-druck"><button type="button" className="knopf knopf-leise knopf-schmal" aria-expanded={alle} onClick={() => setAlle(!alle)}>
        {alle ? "Weniger Felder zeigen" : "Alle Felder zeigen"}
      </button></p>
      {children}
    </div>
  );
}
