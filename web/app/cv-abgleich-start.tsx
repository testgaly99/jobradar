"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import type { Ziel } from "@/lib/cv-ausloeser";
import { abgleichen } from "@/lib/cv-worker-start";
import { abgleichSpeichern, abgleichVorbereiten, gemerkteZiele } from "./cv-abgleich-actions";

type Anzeige = { art: "ruhe" | "laeuft" | "fehler" } | { art: "text_fehlt"; name: string };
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

  const schluessel = ziel ? JSON.stringify(ziel) : "";
  useEffect(() => { if (schluessel) rechne([JSON.parse(schluessel) as Ziel]); }, [schluessel, rechne]);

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
