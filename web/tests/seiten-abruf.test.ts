import { test, mock } from "node:test";
import assert from "node:assert/strict";
import https from "node:https";
import { Readable } from "node:stream";
import { EventEmitter } from "node:events";
import { darfAbrufen, holeFirmenseite, istOeffentlicheIp } from "../lib/seiten-abruf.ts";

const HTML = "<html><body>Stelle</body></html>";
const html = (body = HTML, status = 200) => new Response(body, { status, headers: { "content-type": "text/html; charset=utf-8" } });
const weiter = (ziel: string) => new Response(null, { status: 301, headers: { location: ziel } });

// Ersatz für fetch und DNS: zählt Abrufe, nie echtes Netz.
function netz(antworten: Record<string, () => Response>, ips: Record<string, string[]> = {}) {
  const abrufe: string[] = [];
  const holen = (async (url: string | URL | Request, optionen?: RequestInit) => {
    const u = String(url);
    abrufe.push(u);
    assert.equal(optionen?.redirect, "manual");
    assert.match(String((optionen?.headers as Record<string, string>)["User-Agent"]), /^jobradar\//);
    return (antworten[u] ?? (() => new Response("", { status: 404 })))();
  }) as typeof fetch;
  const aufloesen = async (host: string) => ips[host] ?? ["93.184.216.34"];
  return { abrufe, dep: { holen, aufloesen } };
}

test("istOeffentlicheIp: öffentliche ja, interne nein", () => {
  assert.equal(istOeffentlicheIp("8.8.8.8"), true);
  assert.equal(istOeffentlicheIp("2a00:1450:4001:80b::200e"), true);
  for (const ip of ["10.0.0.1", "127.0.0.1", "169.254.169.254", "192.168.1.1", "172.16.5.4", "100.64.0.1", "0.0.0.0", "224.0.0.1",
    "::", "::1", "fd00::1", "fe80::1", "::ffff:127.0.0.1", "::ffff:7f00:1", "2002:7f00:1::", "2001:0000::1", "2001:db8::1", "kein-ip"]) {
    assert.equal(istOeffentlicheIp(ip), false, ip);
  }
});

test("unzulässige Adressen werden ohne Abruf abgelehnt", async () => {
  for (const url of ["http://firma.example/job", "https://firma.example:8443/job", "https://user:pw@firma.example/job",
    "https://www.linkedin.com/jobs/view/1/", "https://de.indeed.com/viewjob?jk=1", "https://127.0.0.1/job"]) {
    const n = netz({});
    await assert.rejects(holeFirmenseite(url, n.dep), url);
    assert.equal(n.abrufe.length, 0, url);
  }
  const n = netz({}, { "intern.example": ["10.0.0.5"] });
  await assert.rejects(holeFirmenseite("https://intern.example/job", n.dep), /intern/i);
  assert.equal(n.abrufe.length, 0);
  const gemischt = netz({}, { "halb.example": ["8.8.8.8", "192.168.0.2"] });
  await assert.rejects(holeFirmenseite("https://halb.example/job", gemischt.dep));
  assert.equal(gemischt.abrufe.length, 0);
});

test("Weiterleitungen: interne Ziele und mehr als drei werden abgelehnt", async () => {
  const intern = netz({ "https://firma.example/job": () => weiter("http://169.254.169.254/") });
  await assert.rejects(holeFirmenseite("https://firma.example/job", intern.dep));
  assert.ok(!intern.abrufe.some((u) => u.includes("169.254")));
  const portal = netz({ "https://firma.example/job": () => weiter("https://de.indeed.com/viewjob?jk=1") });
  await assert.rejects(holeFirmenseite("https://firma.example/job", portal.dep), /Jobportale/);
  assert.deepEqual(portal.abrufe, ["https://firma.example/robots.txt", "https://firma.example/job"]);

  const vier = netz({
    "https://firma.example/a": () => weiter("/b"), "https://firma.example/b": () => weiter("/c"),
    "https://firma.example/c": () => weiter("/d"), "https://firma.example/d": () => weiter("/e"), "https://firma.example/e": () => html(),
  });
  await assert.rejects(holeFirmenseite("https://firma.example/a", vier.dep), /zu viele Weiterleitungen/);

  const eine = netz({ "https://firma.example/alt": () => weiter("https://karriere.example/neu"), "https://karriere.example/neu": () => html() });
  assert.equal(await holeFirmenseite("https://firma.example/alt", eine.dep), HTML);
});

test("robots.txt wird beachtet, 404 erlaubt alles", async () => {
  const verboten = netz({ "https://firma.example/robots.txt": () => new Response("User-agent: *\nDisallow: /jobs", { status: 200 }) });
  await assert.rejects(holeFirmenseite("https://firma.example/jobs/1", verboten.dep), /robots/);
  assert.deepEqual(verboten.abrufe, ["https://firma.example/robots.txt"]);

  const frei = netz({ "https://firma.example/jobs/1": () => html() });
  assert.equal(await holeFirmenseite("https://firma.example/jobs/1", frei.dep), HTML);
});

test("nur HTML, höchstens 2 MB, Fehlerstatus wirft", async () => {
  const pdf = netz({ "https://firma.example/job": () => new Response("%PDF", { headers: { "content-type": "application/pdf" } }) });
  await assert.rejects(holeFirmenseite("https://firma.example/job", pdf.dep), /HTML/);
  const gross = netz({ "https://firma.example/job": () => html("x".repeat(2_097_153)) });
  await assert.rejects(holeFirmenseite("https://firma.example/job", gross.dep), /groß/);
  const genau = netz({ "https://firma.example/job": () => html("x".repeat(2_097_152)) });
  assert.equal((await holeFirmenseite("https://firma.example/job", genau.dep)).length, 2_097_152);
  const weg = netz({ "https://firma.example/job": () => html("", 404) });
  await assert.rejects(holeFirmenseite("https://firma.example/job", weg.dep), /404/);
});

test("darfAbrufen: 10 je Minute und Nutzer", () => {
  const t = 1_000_000;
  for (let i = 0; i < 10; i++) assert.equal(darfAbrufen("u1", t + i), true);
  assert.equal(darfAbrufen("u1", t + 10), false);
  assert.equal(darfAbrufen("u2", t + 10), true);
  assert.equal(darfAbrufen("u1", t + 60_001), true);
});

test("Produktionsabruf bindet die Verbindung an die geprüfte IP und prüft das Zertifikat für den ursprünglichen Host", async () => {
  const aufrufe: https.RequestOptions[] = [];
  const ersatz = mock.method(https, "request", (o: https.RequestOptions, antwort: (s: Readable) => void) => {
    aufrufe.push(o);
    const req = new EventEmitter();
    Object.assign(req, { end: () => {
      const body = Object.assign(Readable.from([Buffer.from(o.path === "/robots.txt" ? "" : HTML)]), { statusCode: 200, headers: { "content-type": "text/html" } });
      antwort(body);
    } });
    return req;
  });
  try {
    const text = await holeFirmenseite("https://firma.example/job", { aufloesen: async () => ["93.184.216.34"] });
    assert.equal(text, HTML);
    assert.equal(aufrufe.length, 2);
    assert.ok(aufrufe.every(o => o.hostname === "93.184.216.34" && o.servername === "firma.example"));
    assert.ok(aufrufe.every(o => (o.headers as Record<string, string>).Host === "firma.example"));
  } finally { ersatz.mock.restore(); }
});

test("robots.txt unterliegt ebenfalls der gestreamten Größenobergrenze", async () => {
  const n = netz({ "https://firma.example/robots.txt": () => new Response("x".repeat(2_097_153)) });
  await assert.rejects(holeFirmenseite("https://firma.example/job", n.dep), /groß/);
  assert.deepEqual(n.abrufe, ["https://firma.example/robots.txt"]);
});

test("ungültiger HTTP-Status im asynchronen HTTPS-Callback wird als Fehler abgefangen", { timeout: 2000 }, async () => {
  const ersatz = mock.method(https, "request", (_o: https.RequestOptions, antwort: (s: Readable) => void) => {
    const req = new EventEmitter();
    Object.assign(req, { end: () => queueMicrotask(() => antwort(Object.assign(Readable.from([]), { statusCode: 600, headers: {} }))) });
    return req;
  });
  try { await assert.rejects(holeFirmenseite("https://firma.example/job", { aufloesen: async () => ["93.184.216.34"] }), /Status/); }
  finally { ersatz.mock.restore(); }
});

test("verworfene Bodies werden auch bei frühen Fehlern und übergroßem Content-Length abgebrochen", async () => {
  for (const [status, typ, laenge] of [[500, "text/html", "0"], [200, "application/pdf", "0"], [200, "text/html", "2097153"]] as const) {
    let beendet = false;
    const body = () => new ReadableStream<Uint8Array>({ cancel: () => { beendet = true; } });
    const n = netz({
      "https://firma.example/robots.txt": () => status === 500 ? new Response(body(), { status }) : new Response(""),
      "https://firma.example/job": () => new Response(body(), { status, headers: { "content-type": typ, "content-length": laenge } }),
    });
    await assert.rejects(holeFirmenseite("https://firma.example/job", n.dep));
    assert.equal(beendet, true);
  }
});

test("komprimierte robots.txt trotz identity-Anfrage wird sicher abgewiesen", async () => {
  const ersatz = mock.method(https, "request", (_o: https.RequestOptions, antwort: (s: Readable) => void) => {
    const req = new EventEmitter();
    Object.assign(req, { end: () => antwort(Object.assign(Readable.from([]), { statusCode: 200, headers: { "content-encoding": "gzip" } })) });
    return req;
  });
  try { await assert.rejects(holeFirmenseite("https://firma.example/job", { aufloesen: async () => ["93.184.216.34"] }), /kodierung/); }
  finally { ersatz.mock.restore(); }
});

test("robots.txt-Zugriffssperre wird niemals als Freigabe behandelt", async () => {
  for (const status of [401, 403, 429]) {
    const n = netz({ "https://firma.example/robots.txt": () => new Response(null, { status, headers: { location: "/robots-current.txt" } }) });
    await assert.rejects(holeFirmenseite("https://firma.example/job", n.dep), /robots/);
    assert.deepEqual(n.abrufe, ["https://firma.example/robots.txt"]);
  }
});

test("robots.txt-Weiterleitung (z. B. auf www) wird verfolgt; die Regeln gelten für den ursprünglichen Ursprung", async () => {
  const n = netz({
    "https://firma.example/robots.txt": () => weiter("https://www.firma.example/robots.txt"),
    "https://www.firma.example/robots.txt": () => new Response("User-agent: *\nDisallow: /privat", { status: 200 }),
    "https://firma.example/job": () => html(),
  });
  assert.equal(await holeFirmenseite("https://firma.example/job", n.dep), HTML);
  const v = netz({
    "https://firma.example/robots.txt": () => weiter("/neu.txt"),
    "https://firma.example/neu.txt": () => new Response("User-agent: *\nDisallow: /job", { status: 200 }),
  });
  await assert.rejects(holeFirmenseite("https://firma.example/job", v.dep), /robots/);
});

test("robots.txt-Weiterleitung: Ziele werden geprüft, mehr als fünf Schritte brechen ab", async () => {
  const intern = netz({ "https://firma.example/robots.txt": () => weiter("http://169.254.169.254/robots.txt") });
  await assert.rejects(holeFirmenseite("https://firma.example/job", intern.dep));
  assert.deepEqual(intern.abrufe, ["https://firma.example/robots.txt"]);
  const portal = netz({ "https://firma.example/robots.txt": () => weiter("https://de.indeed.com/robots.txt") });
  await assert.rejects(holeFirmenseite("https://firma.example/job", portal.dep), /Jobportale/);
  const antworten: Record<string, () => Response> = { "https://firma.example/robots.txt": () => weiter("/r1") };
  for (let i = 1; i <= 6; i++) antworten[`https://firma.example/r${i}`] = () => weiter(`/r${i + 1}`);
  const zuviele = netz(antworten);
  await assert.rejects(holeFirmenseite("https://firma.example/job", zuviele.dep), /robots/);
  assert.equal(zuviele.abrufe.length, 6); // robots.txt + 5 Weiterleitungen
  const fuenf = netz({ ...antworten, "https://firma.example/r5": () => new Response(""), "https://firma.example/job": () => html() });
  assert.equal(await holeFirmenseite("https://firma.example/job", fuenf.dep), HTML);
});

// Ersatz für https.request: je IP ein Verhalten ("ok" oder Fehlercode vor Antwortbeginn).
async function mitIps(aufloesen: string[], verhalten: Record<string, string>, pruefe: (text: string, versuche: string[]) => void | Promise<void>) {
  const versuche: string[] = [];
  const ersatz = mock.method(https, "request", (o: https.RequestOptions, antwort: (s: Readable) => void) => {
    const ip = String(o.hostname);
    versuche.push(ip);
    const req = new EventEmitter();
    Object.assign(req, { end: () => {
      const v = verhalten[ip];
      if (v === "ok") antwort(Object.assign(Readable.from([Buffer.from(o.path === "/robots.txt" ? "" : HTML)]), { statusCode: 200, headers: { "content-type": "text/html" } }));
      else setImmediate(() => req.emit("error", Object.assign(new Error(v), { code: v })));
    } });
    return req;
  });
  try { await pruefe(await holeFirmenseite("https://firma.example/job", { aufloesen: async () => aufloesen }).catch((e) => String(e)), versuche); }
  finally { ersatz.mock.restore(); }
}

test("Produktionsabruf: IPv4 zuerst, bei Verbindungsfehler nächste IP", async () => {
  await mitIps(["2a00:1450:4001:80b::200e", "93.184.216.34"], { "93.184.216.34": "ok", "2a00:1450:4001:80b::200e": "ENETUNREACH" },
    (text, versuche) => { assert.equal(text, HTML); assert.equal(versuche[0], "93.184.216.34"); });
  await mitIps(["93.184.216.34", "2a00:1450:4001:80b::200e"], { "93.184.216.34": "ECONNREFUSED", "2a00:1450:4001:80b::200e": "ok" },
    (text, versuche) => { assert.equal(text, HTML); assert.deepEqual(versuche.slice(0, 2), ["93.184.216.34", "2a00:1450:4001:80b::200e"]); });
  await mitIps(["93.184.216.34", "8.8.8.8"], { "93.184.216.34": "ECONNRESET", "8.8.8.8": "ok" },
    (text, versuche) => { assert.match(text, /ECONNRESET/); assert.deepEqual(versuche, ["93.184.216.34"]); }); // kein Wiederholen bei anderen Fehlern
  await mitIps(["93.184.216.34", "8.8.8.8"], { "93.184.216.34": "ETIMEDOUT", "8.8.8.8": "EHOSTUNREACH" },
    (text) => assert.match(text, /EHOSTUNREACH/));
});
