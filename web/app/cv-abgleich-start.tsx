"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import type { Ziel } from "@/lib/cv-ausloeser";
import { abgleichen } from "@/lib/cv-worker-start";
import { chromeLaden } from "@/lib/cv-chrome";
import { chromeAngebot, genauerPruefen, type GrenzDaten } from "@/lib/cv-genauer";
import { abgleichGrenzfaelle, abgleichSpeichern, abgleichVerbessern, abgleichVorbereiten, gemerkteZiele } from "./cv-abgleich-actions";

type Anzeige = { art: "ruhe" | "laeuft" | "fehler" | "angebot" | "genau" } | { art: "laedt"; anteil: number } | { art: "text_fehlt"; name: string };
const GRENZE = 20; // höchstens 20 Rechnungen je Seitenbesuch

// Mit ziel: rechnet beim Öffnen dieses Ziels. Ohne ziel: hört auf Merken und CV-Änderungen (eine Instanz je Seite).
// Ob gerechnet wird (angemeldet, Einwilligung, CV mit Text, kein gültiges Ergebnis), entscheidet der Server.
export default function CvAbgleichStart({ ziel, nachher }: { ziel?: Ziel; nachher?: () => void }) {
  const router = useRouter();
  const [anzeige, setAnzeige] = useState<Anzeige>({ art: "ruhe" });
  const rest = useRef(GRENZE);
  const kette = useRef(Promise.resolve());
  const nachherRef = useRef(nachher);
  useEffect(() => { nachherRef.current = nachher; });

  const rechne = useCallback((ziele: Ziel[]) => {
    kette.current = kette.current.then(async () => {
      let fehler = false, fertig = false, fehlt: string | null = null;
      for (const z of ziele) {
        if (rest.current <= 0) break;
        rest.current--;
        const r = await abgleichen(z, { vorbereiten: abgleichVorbereiten, speichern: abgleichSpeichern, beginnt: () => setAnzeige({ art: "laeuft" }) });
        if (r.art === "fertig") fertig = true;
        if (r.art === "fehler") fehler = true;
        if (r.art === "text_fehlt") fehlt = r.name;
      }
      setAnzeige(fehler ? { art: "fehler" } : fehlt ? { art: "text_fehlt", name: fehlt } : { art: "ruhe" });
      if (fertig) { router.refresh(); nachherRef.current?.(); }
    });
  }, [router]);

  const grenz = useRef<GrenzDaten | null>(null);
  const genauer = async () => {
    const d = grenz.current;
    if (!d || !ziel) return;
    setAnzeige({ art: "genau" });
    const r = await genauerPruefen(d, (daten) => abgleichVerbessern(ziel, daten));
    grenz.current = null;
    setAnzeige(r === "fehler" ? { art: "fehler" } : { art: "ruhe" });
    if (r === "fertig") { router.refresh(); nachherRef.current?.(); }
  };
  // chromeLaden steht bewusst als Erstes im Klick (Nutzeraktion nötig); danach werden die Grenzfälle geprüft.
  const laden = async () => {
    setAnzeige({ art: "laedt", anteil: 0 });
    if (await chromeLaden((anteil) => setAnzeige({ art: "laedt", anteil }))) await genauer();
    else setAnzeige({ art: "fehler" });
  };

  const schluessel = ziel ? JSON.stringify(ziel) : "";
  useEffect(() => { if (schluessel) rechne([JSON.parse(schluessel) as Ziel]); }, [schluessel, rechne]);

  // Nach dem Rechnen: Freunde mit ladbarer Chrome-KI und offenen Grenzfällen sehen den Knopf (Admin: Server liefert nichts).
  useEffect(() => {
    if (!schluessel) return;
    kette.current = kette.current.then(async () => {
      const a = await chromeAngebot(() => abgleichGrenzfaelle(JSON.parse(schluessel))).catch(() => null);
      grenz.current = a?.daten ?? null;
      if (a?.stufe === "ladbar") setAnzeige({ art: "angebot" });
      else if (a) await genauer(); // Modell schon da: ohne Klick und ohne Download nachprüfen
    });
  }, [schluessel]);

  useEffect(() => {
    if (schluessel) return;
    const cvGeaendert = () => { gemerkteZiele().then(rechne, () => setAnzeige({ art: "fehler" })); };
    const gemerkt = (e: Event) => { const id = (e as CustomEvent<unknown>).detail; if (typeof id === "string") rechne([{ job_id: id }]); };
    window.addEventListener("jobradar:cv-geaendert", cvGeaendert);
    window.addEventListener("jobradar:gemerkt", gemerkt);
    return () => {
      window.removeEventListener("jobradar:cv-geaendert", cvGeaendert);
      window.removeEventListener("jobradar:gemerkt", gemerkt);
    };
  }, [schluessel, rechne]);

  if (anzeige.art === "angebot") {
    return <p className="gedaempft"><button type="button" onClick={laden}>Genauer prüfen: Chrome-KI einmalig laden (mehrere GB, etwa 22 GB freier Speicher nötig)</button></p>;
  }
  if (anzeige.art === "laedt") return <p className="gedaempft" role="status">Chrome-KI wird geladen … {Math.round(anzeige.anteil * 100)} %</p>;
  if (anzeige.art === "genau") return <p className="gedaempft" role="status">Wird genauer geprüft …</p>;
  if (anzeige.art === "laeuft") return <p className="gedaempft" role="status">Wird abgeglichen …</p>;
  if (anzeige.art === "fehler") return <p className="meldung hinweis" role="status">Abgleich nicht möglich.</p>;
  if (anzeige.art === "text_fehlt") {
    return <p className="meldung hinweis" role="status">Für „{anzeige.name}“ fehlt noch der Text. Ergänze ihn unter <Link href="/unterlagen">Unterlagen</Link>, dann wird abgeglichen.</p>;
  }
  return null;
}

// Merken-Formular der Liste: meldet die Stelle an CvAbgleichStart (ohne ziel), das Merken selbst bleibt die Server-Aktion.
export function MerkenForm({ action, jobId, children }: { action: () => Promise<void>; jobId: string; children: React.ReactNode }) {
  return <form action={action} onSubmit={() => window.dispatchEvent(new CustomEvent("jobradar:gemerkt", { detail: jobId }))}>{children}</form>;
}
