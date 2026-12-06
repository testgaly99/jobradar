import { istAdmin } from "./admin.ts";

type U = {
  id: string; email?: string; created_at: string; last_sign_in_at?: string | null;
  app_metadata?: { provider?: string }; user_metadata?: { full_name?: string; name?: string };
};

const datum = new Intl.DateTimeFormat("de-DE", { timeZone: "Europe/Berlin", day: "2-digit", month: "2-digit", year: "numeric" });

export function nutzerZeilen(users: U[]) {
  return [...users]
    .sort((a, b) => a.created_at.localeCompare(b.created_at))
    .map((u) => {
      const istGoogle = u.app_metadata?.provider === "google";
      return {
        id: u.id,
        istGoogle,
        name: istGoogle ? u.user_metadata?.full_name || u.user_metadata?.name || "" : "", // Name nur bei Google
        email: u.email ?? "",
        dabeiSeit: datum.format(new Date(u.created_at)),
        letzteAnmeldung: u.last_sign_in_at ? datum.format(new Date(u.last_sign_in_at)) : "nie",
      };
    });
}

export function selbstLoeschenErlaubt(p: { istAdmin: boolean; adminEnv?: string }): string | null {
  if (!p.adminEnv?.trim()) return "Konto löschen ist gerade nicht möglich. Bitte den Betreiber kontaktieren.";
  return p.istAdmin ? "Das Admin-Konto kann nicht gelöscht werden." : null;
}

export function entfernenErlaubt(p: { zielId: string; zielEmail?: string | null; eigeneId: string; adminEnv?: string }): string | null {
  if (!p.zielEmail) return "Nutzer konnte nicht geprüft werden. Es wurde nichts gelöscht."; // fail closed
  return p.zielId === p.eigeneId || istAdmin(p.zielEmail, p.adminEnv) ? "Das Admin-Konto kann nicht gelöscht werden." : null;
}

// Begriff für "wichtige Punkte": getrimmt, 2-60 Zeichen, sonst null.
export function begriffPruefen(roh: string): string | null {
  const t = roh.trim();
  return t.length >= 2 && t.length <= 60 ? t : null;
}

// Erlaubte Adresse: getrimmt, kleingeschrieben, höchstens 254 Zeichen, grobes Format, sonst null. Keine Gmail-Sonderregeln.
export function adressePruefen(roh: string): string | null {
  const t = roh.trim().toLowerCase();
  return t.length <= 254 && /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(t) ? t : null;
}

export function adressZeilen(liste: { email: string; erlaubt_am: string }[], users: U[]) {
  const angemeldet = new Map(users.filter((u) => u.email).map((u) => [u.email!.toLowerCase(), u.created_at]));
  return [...liste]
    .sort((a, b) => a.erlaubt_am.localeCompare(b.erlaubt_am))
    .map((r) => {
      const seit = angemeldet.get(r.email.toLowerCase());
      return {
        email: r.email,
        erlaubtAm: datum.format(new Date(r.erlaubt_am)),
        status: seit ? `angemeldet am ${datum.format(new Date(seit))}` : "noch nicht angemeldet",
      };
    });
}
