import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createClient } from '@supabase/supabase-js';
import { escapeIlike, filterZuUrl, leseFilter } from '../lib/filter.ts';
import { stellenAbfrage } from '../lib/stellen.ts';
import { haltestellenAntwort, ladePendelStand, pendelStartSpeichernMit, pendelStandortSpeichernMit } from '../lib/pendel-daten.ts';
import { firmenStellenMit, ladeListenAnsicht } from '../lib/listen-ansicht.ts';

function daten(antwort: (u: URL, init: RequestInit) => unknown) {
  return createClient('https://pendel.example.invalid', 'synthetisch', {
    auth: { persistSession: false, autoRefreshToken: false, detectSessionInUrl: false },
    global: { fetch: async (url, init) => new Response(JSON.stringify(antwort(new URL(String(url)), init ?? {})), { headers: { 'Content-Type': 'application/json' } }) },
  });
}
test('Pendel-URL erlaubt nur feste Minutenwerte und bewahrt die Auswahl', () => {
  const f = leseFilter({ pendel_max: '45', pendel_bekannt: '1' });
  assert.equal(f.pendel_max, 45); assert.equal(f.pendel_bekannt, true);
  assert.match(filterZuUrl(f), /pendel_max=45/); assert.match(filterZuUrl(f), /pendel_bekannt=1/);
  for (const wert of ['0', '16', '-5', 'Infinity', '45,60']) assert.equal(leseFilter({ pendel_max: wert }).pendel_max, null);
});
test('Pendel-RPC filtert global vor Pagination, auch bei Ranking und Passung', async () => {
  for (const ranking of [false, true]) {
    let url: URL | undefined; let body: Record<string, unknown> = {};
    const sb = daten((u, init) => { url = u; body = JSON.parse(String(init.body ?? '{}')); return []; });
    await stellenAbfrage(sb, leseFilter({ liste: ranking ? 'test-a' : undefined, sort: 'passung', pendel_max: '30', pendel_bekannt: '1', seite: '2' }), { angemeldet: true, sperrliste: [], synonyme: [], pendel: true });
    assert.equal(url?.pathname, '/rest/v1/rpc/' + (ranking ? 'ranking_pendel_stellen' : 'pendel_stellen'));
    assert.equal(body.p_max, 30); assert.equal(body.p_nur_bekannt, true);
    assert.equal(url?.searchParams.get('offset'), '50'); assert.equal(url?.searchParams.get('limit'), '50');
    assert.match(url?.searchParams.get('order') ?? '', /passung_sortwert/);
  }
});
test('ohne eigenen Start bleibt ein gefälschter Pendelfilter wirkungslos', async () => {
  let pfad = '';
  await stellenAbfrage(daten(u => { pfad = u.pathname; return []; }), leseFilter({ pendel_max: '15' }));
  assert.equal(pfad, '/rest/v1/jobs');
});
test('Haltestellensuche verlangt Anmeldung und begrenzt/maskiert die Suche', async () => {
  let gelesen = false;
  const sb = daten(u => { gelesen = true; assert.equal(u.searchParams.get('limit'), '1000'); assert.equal(u.searchParams.get('select'), 'id,name,ort,lat,lon'); const m = escapeIlike('Ab%,"('); assert.equal(u.searchParams.get('or'), `(name.ilike.${m})`); return [{ id: 's:1', name: 'Beispiel Bahnhof', ort: 'Beispielstadt', lat: 48, lon: 11 }]; });
  const client = Object.assign(Object.create(sb), { auth: { getUser: async () => ({ data: { user: { id: 'synthetisch' } } }) } }) as never;
  const r = await haltestellenAntwort(new Request('https://app.example.invalid/api/haltestellen?q=' + encodeURIComponent('Ab%,"(')), async () => client);
  assert.equal(r.status, 200); assert.equal(gelesen, true); assert.match(r.headers.get('cache-control') ?? '', /no-store/);
  const gast = { auth: { getUser: async () => ({ data: { user: null } }) } } as never;
  assert.equal((await haltestellenAntwort(new Request('https://app.example.invalid/api/haltestellen?q=Ab'), async () => gast)).status, 401);
  for (const q of ['', 'a', 'a'.repeat(81), 'Ab\u0001']) assert.equal((await haltestellenAntwort(new Request('https://app.example.invalid/api/haltestellen?q=' + encodeURIComponent(q)), async () => client)).status, 400);
});
test('Haltestellensuche bündelt nahe gleiche Namen, ohne entfernte oder anders benannte Halte zu verlieren', async () => {
  const halt = { name: 'Beispiel Bahnhof', ort: 'Beispielstadt', lat: 48, lon: 11 };
  const rows = [
    { ...halt, id: 'a' },
    { ...halt, id: 'b', lat: 48.003 }, // ~334 m, über vorhandenen Fußweg ab a erreichbar
    { ...halt, id: 'c', lat: 48.006 }, // nahe b, aber ~667 m von a: keine Kettenbildung
    { ...halt, id: 'd', lat: 53 },
    { ...halt, id: 'e', name: 'Beispiel Markt' },
    { ...halt, id: 'f', ort: 'Anderer Ort' },
    { ...halt, id: 'g', lon: 11.004 }, // ~298 m auch in Ost-West-Richtung
    { ...halt, id: 'h', lon: 11.006 }, // ~446 m: bleibt eine eigene Auswahl
  ];
  const sb = daten(() => rows);
  const client = Object.assign(Object.create(sb), { auth: { getUser: async () => ({ data: { user: { id: 'synthetisch' } } }) } }) as never;
  const r = await haltestellenAntwort(new Request('https://app.example.invalid/api/haltestellen?q=Beispiel'), async () => client);
  assert.deepEqual(await r.json(), rows.filter(row => !['b', 'g'].includes(row.id)).map(({ id, name, ort }) => ({ id, name, ort })));
});
test('Haltestellensuche begrenzt erst nach dem Bündeln auf 20 wählbare Haltestellen', async () => {
  const rows = [
    ...Array.from({ length: 25 }, (_, i) => ({ id: `a-${i}`, name: 'Beispiel Bahnhof', ort: null, lat: 48, lon: 11 })),
    ...Array.from({ length: 25 }, (_, i) => ({ id: `b-${i}`, name: `Beispiel Halt ${i}`, ort: null, lat: 48, lon: 11 })),
  ];
  const sb = daten(u => rows.slice(0, Number(u.searchParams.get('limit'))));
  const client = Object.assign(Object.create(sb), { auth: { getUser: async () => ({ data: { user: { id: 'synthetisch' } } }) } }) as never;
  const r = await haltestellenAntwort(new Request('https://app.example.invalid/api/haltestellen?q=Beispiel'), async () => client);
  const result = await r.json();
  assert.equal(result.length, 20);
  assert.equal(result[0].id, 'a-0');
  assert.equal(new Set(result.map((row: { name: string }) => row.name)).size, 20);
});
test('Haltestellensuche meldet Datenbankfehler weiterhin statt leerer Treffer', async () => {
  for (const [code, text] of [['42P01', 'Pendeln geht erst nach Migration 036.'], ['XX000', 'Haltestellen konnten nicht geladen werden.']]) {
    const sb = { auth: { getUser: async () => ({ data: { user: { id: 'synthetisch' } } }) }, from: () => ({ select: () => ({ or: () => ({ order: () => ({ order: () => ({ limit: async () => ({ error: { code } }) }) }) }) }) }) } as never;
    const r = await haltestellenAntwort(new Request('https://app.example.invalid/api/haltestellen?q=Beispiel'), async () => sb);
    assert.equal(r.status, 503);
    assert.deepEqual(await r.json(), { fehler: text });
  }
});
test('Start speichern verwendet nur Kennung und Fußweg, keine Browserkoordinaten', async () => {
  const calls: unknown[] = [];
  const sb = { rpc: async (name: string, args: unknown) => { calls.push([name, args]); return { error: null }; } } as never;
  assert.equal(await pendelStartSpeichernMit(sb, 'test-stop', '5'), null);
  assert.deepEqual(calls, [['pendel_start_setzen', { p_haltestelle_id: 'test-stop', p_fussweg_min: 5 }]]);
  assert.ok(await pendelStartSpeichernMit(sb, 'test-stop', '61')); assert.equal(calls.length, 1);
  assert.equal(await pendelStartSpeichernMit(sb, null, '0'), null);
});
test('fehlende 036 wird als nicht verfügbar erkannt', async () => {
  const sb = { from: () => ({ select: () => ({ maybeSingle: async () => ({ data: null, error: { code: '42P01' } }) }) }) } as never;
  assert.deepEqual(await ladePendelStand(sb), { verfuegbar: false, start: null, fehler: false });
});
test('Handadresse bleibt auf300 Zeichen begrenzt und sendet weder Koordinaten noch Eigentümer', async () => {
  const calls: unknown[] = [];
  const sb = { rpc: async (name: string, args: unknown) => { calls.push([name, args]); return { error: null }; } } as never;
  assert.ok(await pendelStandortSpeichernMit(sb, 'Testfirma:1', 'Beispielstadt', 'a'.repeat(301))); assert.equal(calls.length, 0);
  assert.equal(await pendelStandortSpeichernMit(sb, 'Testfirma:1', ' Beispielstadt ', ' Beispielweg 5 '), null);
  assert.deepEqual(calls, [['pendel_standort_setzen', { p_job_id: 'Testfirma:1', p_stadt: 'Beispielstadt', p_adresse: 'Beispielweg 5' }]]);
});

test('Firmenzähler und aufgeklappte Ranglisten-Karten verwenden denselben globalen Pendelfilter', async () => {
  const calls: URL[] = [];
  const sb = daten(u => { calls.push(u); return []; });
  const f = leseFilter({ liste: 'test-a', pendel_max: '30', pendel_bekannt: '1' });
  const opt = { angemeldet: true, sperrliste: [], synonyme: [], pendel: true };
  await ladeListenAnsicht(sb, f, 'alle', false, opt);
  assert.ok(calls.some(u => u.pathname.endsWith('/ranking_pendel_stellen') && u.searchParams.get('select') === 'unternehmen,anzahl:id.count()'));
  calls.length = 0;
  await firmenStellenMit(sb, { admin: false }, 'Testfirma A', filterZuUrl(f).split('?')[1], opt);
  const u = calls.find(u => u.pathname.endsWith('/ranking_pendel_stellen'));
  assert.ok(u); assert.equal(u.searchParams.get('limit'), '101'); assert.equal(u.searchParams.get('unternehmen'), 'eq.Testfirma A');
});

test('aufgeklappte Firma wiederholt bei fehlendem Pendel-RPC genau einmal ohne Pendelfilter', async () => {
  let anzahl = 0;
  const sb = createClient('https://pendel.example.invalid', 'synthetisch', { auth: { persistSession: false, autoRefreshToken: false, detectSessionInUrl: false }, global: { fetch: async input => {
    const u = new URL(String(input)); anzahl++;
    return new Response(JSON.stringify(u.pathname.endsWith('/pendel_stellen') ? { code: 'PGRST202' } : []), { status: u.pathname.endsWith('/pendel_stellen') ? 404 : 200, headers: { 'Content-Type': 'application/json' } });
  } } });
  const r = await firmenStellenMit(sb, { admin: false }, 'Testfirma A', 'pendel_max=30', { angemeldet: false, sperrliste: [], synonyme: [], pendel: true });
  assert.ok('stellen' in r && r.pendel === false && r.hinweis); assert.equal(anzahl, 2);
});
test('Haltestellenauswahl nennt die Quelle der Orte (BKG, dl-de/by-2-0, Veränderungshinweis)', () => {
  const quelle = readFileSync(new URL('../app/konto/pendeln.tsx', import.meta.url), 'utf8');
  for (const teil of ['href="https://www.bkg.bund.de"', 'href="https://www.govdata.de/dl-de/by-2-0"', 'dl-de/by-2-0', 'Daten geändert', 'Datenquellen: <a href="https://sgx.geodatenzentrum.de/web_public/gdz/datenquellen/datenquellen_vg_nuts.pdf"']) assert.ok(quelle.includes(teil), teil);
});
