"use client";
import { useEffect, useState } from "react";
import { wichtigNachBedeutung } from "@/lib/cv-worker-start";
import { anzeigePunkte, type Anzeigenteil } from "@/lib/anzeige";
import { wichtigeAnzahl, type WichtigTreffer } from "@/lib/wichtig-bedeutung";
import Abschnitte from "./abschnitte";

// Fragt einmal je Anzeige den Browser-Worker; ohne JS, bei Fehler oder leerer Begriffsliste bleibt es bei [] (nur Wortanfang-Treffer).
function useAehnlich(begriffe: string[], abschnitte: Anzeigenteil[] | null, text: string | null): WichtigTreffer[] {
  const [treffer, setTreffer] = useState<WichtigTreffer[]>([]);
  const schluessel = JSON.stringify([begriffe, anzeigePunkte(abschnitte, text)]);
  useEffect(() => {
    let aktuell = true;
    const [b, p] = JSON.parse(schluessel) as [string[], string[]];
    void wichtigNachBedeutung(b, p).then((t) => { if (aktuell) setTreffer(t); });
    return () => { aktuell = false; };
  }, [schluessel]);
  return treffer;
}

type Props = { abschnitte: Anzeigenteil[] | null; text: string | null; begriffe: string[] };

export function AbschnitteMitBedeutung(props: Props & React.ComponentProps<typeof Abschnitte>) {
  return <Abschnitte {...props} aehnlich={useAehnlich(props.begriffe, props.abschnitte, props.text)} />;
}

// Zähler: wörtliche Treffer (vom Server gezählt, gilt ohne JS) plus Treffer nach Bedeutung.
export function WichtigZaehler({ begriffe, abschnitte, text, anfang }: Props & { anfang: number }) {
  const treffer = useAehnlich(begriffe, abschnitte, text);
  const alleText = abschnitte ? abschnitte.flatMap((a) => [a.titel, ...a.punkte]).join("\n") : (text ?? "");
  const n = treffer.length ? wichtigeAnzahl(alleText, begriffe, treffer) : anfang;
  return <p className="meldung hinweis">{n} deiner wichtigen Punkte kommen vor</p>;
}
