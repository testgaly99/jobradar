// "Wecker": Vercel-Cron ruft GET /api/wecker/<lauf> und stößt den GitHub-Workflow per workflow_dispatch an,
// weil geplante GitHub-Läufe oft Stunden zu spät starten. Der Doppellauf-Schutz im Workflow verhindert doppelte Läufe.
import { timingSafeEqual } from "node:crypto";
import { USER_AGENT } from "./ats-abruf.ts";

type Env = Record<string, string | undefined>;

// zeitplan: nur wenn der GitHub-Cron des Workflows vom Vercel-Cron abweicht (GitHub: ein Eintrag, Vercel: stündlich).
export const LAEUFE: Record<string, { repo: string; datei: string; zeitplan?: string }> = {
  taeglich: { repo: "testgaly99/jobradar", datei: "taeglich.yml" },
  einrichtung: { repo: "testgaly99/jobradar", datei: "einrichtung.yml" },
  backup: { repo: "testgaly99/jobradar-privat", datei: "backup.yml" },
  "cv-abgleich": { repo: "testgaly99/jobradar-privat", datei: "cv-abgleich.yml" },
  "karriere-suche": { repo: "testgaly99/jobradar-privat", datei: "karriere-suche.yml", zeitplan: "41 0-3 * * 0,2-6" },
};

const gleich = (a: string, b: string) => a.length === b.length && timingSafeEqual(Buffer.from(a), Buffer.from(b));

export async function wecken(lauf: string, kopf: Headers, dep: { env?: Env; holen?: typeof fetch } = {}): Promise<number> {
  const env = dep.env ?? process.env;
  const secret = env.CRON_SECRET;
  const token = env.GITHUB_DISPATCH_TOKEN;
  if (!secret || !token) return 503;
  if (!gleich(kopf.get("authorization") ?? "", `Bearer ${secret}`)) return 401;
  const eintrag = Object.hasOwn(LAEUFE, lauf) ? LAEUFE[lauf] : undefined;
  if (!eintrag) return 404;
  const zeit = kopf.get("x-vercel-cron-schedule");
  if (!zeit) return 400;
  try {
    const r = await (dep.holen ?? fetch)(`https://api.github.com/repos/${eintrag.repo}/actions/workflows/${eintrag.datei}/dispatches`, {
      method: "POST",
      headers: { Authorization: `Bearer ${token}`, Accept: "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28", "User-Agent": USER_AGENT },
      body: JSON.stringify({ ref: "main", inputs: { zeitplan: eintrag.zeitplan ?? zeit } }),
      signal: AbortSignal.timeout(5_000),
    });
    if (r.ok) return 204;
    console.error("wecken: GitHub", lauf, r.status);
  } catch {
    console.error("wecken: nicht erreichbar", lauf);
  }
  return 502;
}
