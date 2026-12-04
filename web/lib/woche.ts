// "Diese Woche": Schritte, Interviews und Aufgaben der nächsten 7 Tage (Schritte auch überfällig).
import type { Status } from "./bewerbung.ts";
import { tagePlus, lokal } from "./filter.ts";
import { tagVon } from "./karte.ts";
import { antwortfristFaellig, beworbenSeit, nachfassFaellig, type Einstellung } from "./erinnerungen.ts";

export type WochenEintrag = { id: string; firma: string; datum: string; zeit: string | null; text: string; art: "schritt" | "interview" | "aufgabe" | "nachfassen" | "antwortfrist"; ueberfaellig: boolean };
type B = { id: string; firma: string | null; status: Status; naechster_schritt: string | null; naechster_schritt_faellig: string | null; interviews: { datum: string | null; aufgabe: string | null; aufgabe_frist: string | null }[];
  // Felder aus Migration 032; fehlen sie, gibt es keine Erinnerungen.
  titel?: string | null; contacts?: { name: string | null; anrede: string | null; art: string | null }[];
  beworben_am?: string | null; ereignisse?: { datum: string; neuer_status: string | null }[]; nachfass_erledigt_am?: string | null; angebot_antwort_bis?: string | null };

export function wochenListe(bewerbungen: B[], heute: string, einstellung: Einstellung | null = null): WochenEintrag[] {
  const bis = tagePlus(heute, 7);
  const out: WochenEintrag[] = [];
  for (const b of bewerbungen) {
    if (b.status === "abgeschlossen") continue;
    const firma = b.firma ?? "";
    const imFenster = (d: string) => d >= heute && d <= bis;
    if (b.naechster_schritt_faellig) {
      const d = tagVon(b.naechster_schritt_faellig);
      if (d < heute || imFenster(d)) out.push({ id: b.id, firma, datum: d, zeit: null, text: b.naechster_schritt?.trim() || "Nächster Schritt", art: "schritt", ueberfaellig: d < heute });
    }
    const nf = nachfassFaellig({ status: b.status, beworben_seit: beworbenSeit(b.ereignisse ?? [], b.beworben_am ?? null), nachfass_erledigt_am: b.nachfass_erledigt_am ?? null }, einstellung, heute);
    if (nf) out.push({ id: b.id, firma, datum: nf.datum, zeit: null, text: `Nachfassen (${nf.tage} Tage ohne Antwort)`, art: "nachfassen", ueberfaellig: nf.datum < heute });
    const af = antwortfristFaellig({ status: b.status, angebot_antwort_bis: b.angebot_antwort_bis ?? null }, heute);
    if (af) out.push({ id: b.id, firma, datum: af.frist, zeit: null, text: `Antwort aufs Angebot bis ${af.frist.slice(8)}.${af.frist.slice(5, 7)}.`, art: "antwortfrist", ueberfaellig: af.frist < heute });
    for (const i of b.interviews) {
      if (i.datum) {
        const dt = new Date(i.datum), d = lokal(dt);
        if (imFenster(d)) out.push({ id: b.id, firma, datum: d, zeit: /^\d{4}-\d{2}-\d{2}$/.test(i.datum) ? null : `${String(dt.getHours()).padStart(2, "0")}:${String(dt.getMinutes()).padStart(2, "0")}`, text: "Interview", art: "interview", ueberfaellig: false });
      }
      if (i.aufgabe_frist) {
        const d = tagVon(i.aufgabe_frist);
        if (imFenster(d)) out.push({ id: b.id, firma, datum: d, zeit: null, text: i.aufgabe?.trim() || "Aufgabe", art: "aufgabe", ueberfaellig: false });
      }
    }
  }
  return out.sort((a, b) => a.datum.localeCompare(b.datum) || (a.zeit ?? "").localeCompare(b.zeit ?? ""));
}
