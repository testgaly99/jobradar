// Bestehende strukturierte Stellenwerte, ohne Anzeige-, Netzwerk- oder Next.js-Abhängigkeiten.
export type Gehalt = { min: number; max: number; waehrung: "EUR" | "CHF"; zeitraum: "Jahr" | "Monat" | "Stunde" };
export type Steckbrief = {
  erfahrungJahre: number | null; sprachen: { sprache: string; niveau: string }[];
  gehalt: Gehalt | null; sicherheit: boolean;
};
const leererSteckbrief = (): Steckbrief => ({ erfahrungJahre: null, sprachen: [], gehalt: null, sicherheit: false });
// Kompatibler Vergleichswert für bestehende Importe; Leser liefern eigene Objekte.
export const LEERER_STECKBRIEF: Steckbrief = leererSteckbrief();

const zahl = (x: unknown): x is number => typeof x === "number" && Number.isFinite(x) && x > 0;
const objekt = (x: unknown): x is Record<string, unknown> => !!x && typeof x === "object" && !Array.isArray(x);

// Nur das vorhandene Format prüfen. Keine Einheiten erraten oder Beträge umrechnen.
export function leseGehalt(x: unknown): Gehalt | null {
  if (!objekt(x) || !zahl(x.min) || !zahl(x.max) || x.min > x.max
    || (x.waehrung !== "EUR" && x.waehrung !== "CHF")
    || (x.zeitraum !== "Jahr" && x.zeitraum !== "Monat" && x.zeitraum !== "Stunde")) return null;
  return { min: x.min, max: x.max, waehrung: x.waehrung, zeitraum: x.zeitraum };
}

export function leseSteckbrief(x: unknown): Steckbrief {
  if (!objekt(x)) return leererSteckbrief();
  const jahre = x.erfahrung_jahre;
  return {
    erfahrungJahre: typeof jahre === "number" && Number.isFinite(jahre) && jahre >= 0 ? jahre : null,
    sprachen: Array.isArray(x.sprachen)
      ? x.sprachen.filter((s): s is { sprache: string; niveau: string } => objekt(s) && typeof s.sprache === "string" && typeof s.niveau === "string")
        .map(s => ({ sprache: s.sprache, niveau: s.niveau }))
      : [],
    gehalt: leseGehalt(x.gehalt),
    // false bedeutet weiterhin auch „nicht erkannt“, kein belegtes „nicht nötig“.
    sicherheit: x.sicherheitsueberpruefung === true,
  };
}

// ---- Phase 5: Oberfläche (nur Angemeldete). Reine Texte und Zähler, getestet in tests/stellendaten.test.ts ----
import type { Filter } from "./filter.ts";

// Neue Spalten einer Stelle (Migration 033); alles optional, damit die Liste auch ohne 033 läuft.
export type NeueJobFelder = {
  f_gehalt_min?: number | null; f_gehalt_max?: number | null; f_erfahrung?: number | null; f_abschluss?: number | null;
  f_fuehrung?: boolean | null; f_vertrieb?: string | null; f_buerotage?: number | null; f_remote_gebiet?: string | null;
  f_workation?: boolean | null; f_befristet?: boolean | null; f_urlaubstage?: number | null; f_variabel?: boolean | null;
  f_vermittler?: boolean | null; f_kundenbranche?: string[] | null; f_ghost?: string[] | null;
  f_schaetz_min?: number | null; f_schaetz_max?: number | null; f_schaetz_quelle?: string | null; f_schaetz_anzahl?: number | null;
  gruppe_staedte?: string[] | null;
  companies?: { mitarbeitende_ca?: number | null; eigentuemer?: string[] | null; geschaeftsmodell?: string | null } | null;
};

// Fehlende Spalte/Funktion/Tabelle: Migration 033 ist noch nicht eingespielt, die Seite fällt auf die alte Abfrage zurück.
const OHNE_033 = ["42703", "PGRST204", "PGRST202", "42P01", "PGRST205"];
export const neueSpaltenFehlen = (code: string | null | undefined): boolean => !!code && OHNE_033.includes(code);

const tage = (von: string, jetzt: Date) => Math.floor((jetzt.getTime() - new Date(von).getTime()) / 86400000);
export function ghostText(grund: string, erstmalsGesehen: string | null, jetzt: Date): string | null {
  if (grund === "wieder_neu") return "schon einmal ausgeschrieben, wieder neu";
  if (grund !== "lange_online") return null;
  return erstmalsGesehen ? `seit ${tage(erstmalsGesehen, jetzt)} Tagen online` : "lange online";
}

const de = (n: number) => String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g, ".");
export const gehaltSpanneText = (min: number, max: number): string => `${de(min)}–${de(max)} €`;
// Text exakt wie in den Global Constraints; unbekannte Quelle = keine Schätzung zeigen.
export function schaetzText(min: number, max: number, quelle: string, n: number): string | null {
  const wer = quelle === "firma" ? "derselben Firma" : quelle === "aehnlich" ? "ähnlicher Stellen" : null;
  return wer ? `≈ ${gehaltSpanneText(min, max)} (geschätzt aus ${n} Anzeigen ${wer})` : null;
}
export const weitereOrte = (staedte: string[] | null, gruppe: string[] | null): number =>
  Math.max(0, (gruppe?.length ?? 0) - (staedte?.length ?? 0));

// „<Feld>: nicht angegeben“ für jeden aktiven Filter, dessen Angabe an der Stelle fehlt (Q121; Kundenbranche null = Q491).
// abschlussGespeichert = „Mein Abschluss“ aus dem Konto; gilt nur ohne abschluss in der Adresse.
export function fehlendeAngaben(f: Filter, j: NeueJobFelder, abschlussGespeichert: number | null = null): string[] {
  const c = j.companies ?? {};
  const abschlussAktiv = f.abschluss === "alle" ? false : f.abschluss !== "" || abschlussGespeichert !== null;
  const leer = (x: unknown) => x === null || x === undefined;
  const leerListe = (x: string[] | null | undefined) => !x || x.length === 0;
  const regeln: [boolean, string, boolean][] = [
    [f.ma_von !== null || f.ma_bis !== null, "Mitarbeitende", leer(c.mitarbeitende_ca)],
    [f.eigentuemer.length > 0, "Eigentümer", leerListe(c.eigentuemer)],
    [f.geschaeft.length > 0, "Geschäftsmodell", leer(c.geschaeftsmodell)],
    [f.kunde.length > 0, "Kundenbranche", leerListe(j.f_kundenbranche)],
    [f.erf_max !== null, "Erfahrung", leer(j.f_erfahrung)],
    [f.fuehrung !== "", "Personalverantwortung", leer(j.f_fuehrung)],
    [f.vertrieb.length > 0, "Vertriebsanteil", leer(j.f_vertrieb)],
    [abschlussAktiv, "Abschluss", leer(j.f_abschluss)],
    [f.gehalt_min !== null, "Gehalt", leer(j.f_gehalt_max) && !(f.schaetzung && !leer(j.f_schaetz_max))],
    [f.befristet !== "", "Befristung", leer(j.f_befristet)],
    [f.urlaub_min !== null, "Urlaubstage", leer(j.f_urlaubstage)],
    [f.variabel, "Variable Vergütung", leer(j.f_variabel)],
    [f.buero_max !== null, "Bürotage", leer(j.f_buerotage)],
    [f.remote_gebiet.length > 0, "Remote-Gebiet", leer(j.f_remote_gebiet)],
    [f.workation, "Workation", leer(j.f_workation)],
    [f.ohne_vermittler, "Vermittler", leer(j.f_vermittler)],
  ];
  return regeln.filter(([aktiv, , fehlt]) => aktiv && fehlt).map(([, name]) => `${name}: nicht angegeben`);
}

// Zahl der aktiven neuen Filter für „Filter (n aktiv)“: Mehrfachwerte einzeln, Zahlen/Schalter je eins; "alle" bei Abschluss = aus.
export function zaehleNeueFilter(f: Filter): number {
  const eins = (b: boolean) => (b ? 1 : 0);
  return eins(f.ma_von !== null) + eins(f.ma_bis !== null) + f.eigentuemer.length + f.geschaeft.length + f.kunde.length + eins(f.erf_max !== null)
    + eins(f.fuehrung !== "") + f.vertrieb.length + eins(f.abschluss !== "" && f.abschluss !== "alle") + eins(f.gehalt_min !== null)
    + eins(f.befristet !== "") + eins(f.urlaub_min !== null) + eins(f.variabel) + eins(f.buero_max !== null) + f.remote_gebiet.length
    + eins(f.workation) + eins(f.ohne_ghost) + eins(f.ohne_vermittler) + f.ohne_firma.length + eins(f.nur_angabe) + eins(f.schaetzung);
}

// Rückfall-Entscheidung nach einem Abfragefehler: "neu" = Spalte/Funktion von Migration 033 fehlt (neue Filter verwerfen),
// "deutsch" = nur jobs.deutsch_stufe (Migration 013) fehlt (nur den Deutsch-Filter verwerfen), "keiner" = echter Fehler, Filter bleiben.
export type Rueckfall = "neu" | "deutsch" | "keiner";
export function rueckfall(e: { code?: string | null; message?: string | null } | null | undefined): Rueckfall {
  if (!e || !neueSpaltenFehlen(e.code)) return "keiner";
  return (e.message ?? "").includes("deutsch_stufe") ? "deutsch" : "neu";
}
