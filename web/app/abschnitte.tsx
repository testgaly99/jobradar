import { markiere, type Anzeigenteil } from "@/lib/anzeige";
import type { WichtigTreffer } from "@/lib/wichtig-bedeutung";
import type { Spalte } from "@/lib/cv-ergebnis";
import { CvMarke } from "./cv-marke";

// Text mit hervorgehobenen Treffern; <mark> als Element, nie als HTML-String.
function Markiert({ text, begriffe, aehnlich = [] }: { text: string; begriffe: string[]; aehnlich?: WichtigTreffer[] }) {
  const bedeutung = aehnlich.filter((t) => t.punkt === text).map((t) => t.begriff);
  if (bedeutung.length) return <><mark>{text}</mark> <small className="gedaempft">ähnlich: {bedeutung.join(", ")}</small></>;
  return <>{markiere(text, begriffe).map((s, i) => (s.treffer ? <mark key={i}>{s.text}</mark> : s.text))}</>;
}

// Gegliederte Anzeige. Ohne Abschnitte: Fließtext als Absätze unter "Beschreibung". Alles als Text.
// ebene: Überschriftenstufe der Abschnitte, passend zur Seite (direkt unter h1: 2, unter einem h2: 3).
// spalten: CV-Abgleich je empfohlener CV; Markierung am Punkt mit exakt gleichem Text.
export default function Abschnitte({ abschnitte, text, begriffe = [], ebene = 3, spalten = [], geschaetzt = false, aehnlich = [] }: { abschnitte: Anzeigenteil[] | null; text: string | null; begriffe?: string[]; ebene?: 2 | 3; spalten?: Spalte[]; geschaetzt?: boolean; aehnlich?: WichtigTreffer[] }) {
  const H = ebene === 2 ? "h2" : "h3";
  if (abschnitte?.length) {
    // Das Wort "geschätzt" steht an der Überschrift des Abschnitts, in dem Markierungen sitzen (dem Anforderungsabschnitt)
    const mitMarke = geschaetzt ? abschnitte.findIndex((a) => a.punkte.some((p) => spalten.some((s) => s.markierungen[p]))) : -1;
    return (
      <div className={geschaetzt ? "anzeige geschaetzt" : "anzeige"}>
        {abschnitte.map((a, i) => (
          <section key={i}>
            <H><Markiert text={a.titel} begriffe={begriffe} />{i === mitMarke && <span className="geschaetzt-wort"> geschätzt</span>}</H>
            <ul>{a.punkte.map((p, j) => <li key={j}><Markiert text={p} begriffe={begriffe} aehnlich={aehnlich} />{spalten.map((s, k) => s.markierungen[p] && <CvMarke key={k} m={s.markierungen[p]} spalte={k} />)}</li>)}</ul>
          </section>
        ))}
      </div>
    );
  }
  const absaetze = (text ?? "").split(/\n\s*\n|\n/).map((s) => s.trim()).filter(Boolean);
  if (!absaetze.length) return <p className="gedaempft">Kein Anzeigentext gespeichert.</p>;
  return (
    <div className="anzeige">
      <H>Beschreibung</H>
      {absaetze.map((p, i) => <p key={i}><Markiert text={p} begriffe={begriffe} aehnlich={aehnlich} /></p>)}
    </div>
  );
}
