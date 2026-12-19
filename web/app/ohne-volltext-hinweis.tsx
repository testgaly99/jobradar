import type { Zaehlung } from "@/lib/ohne-volltext";

// Ersatz für den Anzeigentext bei Firmen mit Kopierklausel (lib/ohne-volltext.ts): Satz, Link und nur die Ergebnis-Zählung des CV-Abgleichs.
export default function OhneVolltextHinweis({ url, zaehlung }: { url: string | null; zaehlung: Zaehlung[] }) {
  const link = url && /^https?:\/\//i.test(url) ? url : null;
  return (
    <div className="ohne-volltext">
      <p>Diese Firma erlaubt keine Wiedergabe der Anzeige hier.</p>
      {zaehlung.map((z) => (
        <p key={z.name} className="gedaempft">Lebenslauf-Abgleich ({z.name}): {z.gruen} belegt, {z.gelb} teilweise oder noch offen, {z.rot} nicht erfüllt.</p>
      ))}
      {link && <a className="knopf knopf-rand knopf-schmal" href={link} target="_blank" rel="noopener noreferrer">Original-Anzeige öffnen</a>}
    </div>
  );
}
