"use client";

// Klappt die Anzeige im Fenster/auf der Seite auf und springt hin (kein neuer Tab).
export default function AnzeigeKnopf({ ziel }: { ziel: string }) {
  return (
    <button type="button" className="knopf knopf-rand knopf-schmal" onClick={() => {
      const d = document.getElementById(ziel) as HTMLDetailsElement | null;
      if (!d) return;
      d.open = true;
      d.scrollIntoView({ behavior: "smooth", block: "start" });
    }}>Anzeige lesen</button>
  );
}
