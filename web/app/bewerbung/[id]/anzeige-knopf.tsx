"use client";
import { useEffect, useState } from 'react';

// Klappt die Anzeige im Fenster/auf der Seite auf und springt hin (kein neuer Tab).
export default function AnzeigeKnopf({ ziel }: { ziel: string }) {
  const [bereit,setBereit]=useState(false);
  useEffect(()=>setBereit(true),[]);
  return (
    <button type="button" disabled={!bereit} className="knopf knopf-rand knopf-schmal" onClick={() => {
      const d = document.getElementById(ziel) as HTMLDetailsElement | null;
      if (!d) return;
      d.open = true;
      d.scrollIntoView({ behavior: "smooth", block: "start" });
    }}>Anzeige lesen</button>
  );
}
