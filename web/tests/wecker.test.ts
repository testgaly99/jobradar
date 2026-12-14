import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { LAEUFE, wecken } from "../lib/wecker.ts";
import { GET } from "../app/api/wecker/[lauf]/route.ts";

type Aufruf = { url: string; init: RequestInit };
const fetchMit = (status: number, aufrufe: Aufruf[]) =>
  (async (url: string | URL | Request, init?: RequestInit) => { aufrufe.push({ url: String(url), init: init! }); return new Response(null, { status }); }) as typeof fetch;
const env = { CRON_SECRET: "geheim", GITHUB_DISPATCH_TOKEN: "t0ken" };
const kopf = (zeitplan?: string, auth: string | null = "Bearer geheim") => {
  const h = new Headers();
  if (auth !== null) h.set("authorization", auth);
  if (zeitplan) h.set("x-vercel-cron-schedule", zeitplan);
  return h;
};

test("503 ohne CRON_SECRET oder Token, kein Aufruf", async () => {
  for (const e of [{ GITHUB_DISPATCH_TOKEN: "t" }, { CRON_SECRET: "geheim" }, {}]) {
    const aufrufe: Aufruf[] = [];
    assert.equal(await wecken("taeglich", kopf("23 4 * * *"), { env: e, holen: fetchMit(204, aufrufe) }), 503);
    assert.equal(aufrufe.length, 0);
  }
});

test("401 bei falscher oder fehlender Autorisierung, kein Aufruf", async () => {
  for (const auth of ["Bearer falsch", "geheim", "bearer geheim", null]) {
    const aufrufe: Aufruf[] = [];
    assert.equal(await wecken("taeglich", kopf("23 4 * * *", auth), { env, holen: fetchMit(204, aufrufe) }), 401);
    assert.equal(aufrufe.length, 0);
  }
});

test("404 bei unbekanntem Lauf, kein Aufruf", async () => {
  const aufrufe: Aufruf[] = [];
  assert.equal(await wecken("gibt-es-nicht", kopf("23 4 * * *"), { env, holen: fetchMit(204, aufrufe) }), 404);
  assert.equal(await wecken("constructor", kopf("23 4 * * *"), { env, holen: fetchMit(204, aufrufe) }), 404);
  assert.equal(aufrufe.length, 0);
});

test("400 ohne x-vercel-cron-schedule, auch bei karriere-suche, kein Aufruf", async () => {
  for (const lauf of ["taeglich", "karriere-suche"]) {
    const aufrufe: Aufruf[] = [];
    assert.equal(await wecken(lauf, kopf(), { env, holen: fetchMit(204, aufrufe) }), 400);
    assert.equal(aufrufe.length, 0);
  }
});

test("204: cv-abgleich geht an das private Repo, zeitplan = Header", async () => {
  const aufrufe: Aufruf[] = [];
  assert.equal(await wecken("cv-abgleich", kopf("37 7 * * *"), { env, holen: fetchMit(204, aufrufe) }), 204);
  assert.equal(aufrufe.length, 1);
  assert.equal(aufrufe[0].url, "https://api.github.com/repos/testgaly99/jobradar-privat/actions/workflows/cv-abgleich.yml/dispatches");
  assert.equal(aufrufe[0].init.method, "POST");
  assert.deepEqual(JSON.parse(String(aufrufe[0].init.body)), { ref: "main", inputs: { zeitplan: "37 7 * * *" } });
  assert.equal((aufrufe[0].init.headers as Record<string, string>).Authorization, "Bearer t0ken");
  assert.ok(aufrufe[0].init.signal);
});

test("204: taeglich geht an das öffentliche Repo", async () => {
  const aufrufe: Aufruf[] = [];
  assert.equal(await wecken("taeglich", kopf("23 4 * * *"), { env, holen: fetchMit(204, aufrufe) }), 204);
  assert.equal(aufrufe[0].url, "https://api.github.com/repos/testgaly99/jobradar/actions/workflows/taeglich.yml/dispatches");
});

test("karriere-suche sendet den GitHub-Zeitplan statt der stündlichen Vercel-Zeit", async () => {
  const aufrufe: Aufruf[] = [];
  assert.equal(await wecken("karriere-suche", kopf("41 2 * * 0,2-6"), { env, holen: fetchMit(204, aufrufe) }), 204);
  assert.deepEqual(JSON.parse(String(aufrufe[0].init.body)), { ref: "main", inputs: { zeitplan: "41 0-3 * * 0,2-6" } });
});

test("502 bei GitHub-Fehler oder Netzfehler, Log ohne Geheimnisse", async () => {
  const logs: unknown[][] = [];
  const alt = console.error;
  console.error = (...a: unknown[]) => { logs.push(a); };
  try {
    assert.equal(await wecken("taeglich", kopf("23 4 * * *"), { env, holen: fetchMit(401, []) }), 502);
    const kaputt = (async () => { throw new Error("Netz t0ken geheim"); }) as typeof fetch;
    assert.equal(await wecken("taeglich", kopf("23 4 * * *"), { env, holen: kaputt }), 502);
  } finally { console.error = alt; }
  assert.equal(logs.length, 2);
  const text = JSON.stringify(logs);
  assert.ok(!text.includes("t0ken") && !text.includes("geheim"));
});

test("Route: GET reicht Parameter und Header an wecken weiter (ohne Secret: 503)", async () => {
  const alt = { s: process.env.CRON_SECRET, t: process.env.GITHUB_DISPATCH_TOKEN };
  delete process.env.CRON_SECRET; delete process.env.GITHUB_DISPATCH_TOKEN;
  try {
    const r = await GET(new Request("http://x/api/wecker/taeglich"), { params: Promise.resolve({ lauf: "taeglich" }) });
    assert.equal(r.status, 503);
  } finally {
    if (alt.s !== undefined) process.env.CRON_SECRET = alt.s;
    if (alt.t !== undefined) process.env.GITHUB_DISPATCH_TOKEN = alt.t;
  }
});

test("400 bei Cron-Ausdruck, der nicht zum Lauf gehört, kein Aufruf", async () => {
  for (const [lauf, zeit] of [["taeglich", "37 7 * * *"], ["karriere-suche", "41 0-3 * * 0,2-6"], ["backup", "11 5 * * *; rm -rf /"]]) {
    const aufrufe: Aufruf[] = [];
    assert.equal(await wecken(lauf, kopf(zeit), { env, holen: fetchMit(204, aufrufe) }), 400);
    assert.equal(aufrufe.length, 0);
  }
});

test("vercel.json: genau die zehn Paare aus dem Plan, jeder Zeitplan in LAEUFE[lauf].crons", () => {
  const { crons } = JSON.parse(readFileSync(new URL("../vercel.json", import.meta.url), "utf8")) as { crons: { path: string; schedule: string }[] };
  assert.deepEqual(crons.map((c) => [c.path, c.schedule]), [
    ["/api/wecker/taeglich", "23 4 * * *"],
    ["/api/wecker/einrichtung", "13 21 * * 1-6"],
    ["/api/wecker/einrichtung", "13 21 * * 0"],
    ["/api/wecker/backup", "11 5 * * *"],
    ["/api/wecker/cv-abgleich", "37 6 * * *"],
    ["/api/wecker/cv-abgleich", "37 7 * * *"],
    ["/api/wecker/karriere-suche", "41 0 * * 0,2-6"],
    ["/api/wecker/karriere-suche", "41 1 * * 0,2-6"],
    ["/api/wecker/karriere-suche", "41 2 * * 0,2-6"],
    ["/api/wecker/karriere-suche", "41 3 * * 0,2-6"],
  ]);
  for (const c of crons) assert.ok(LAEUFE[c.path.slice("/api/wecker/".length)].crons.includes(c.schedule), c.schedule);
});
