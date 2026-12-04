// Nur künstliche Pendeldaten, keine Verbindung nach außen.
const staende = new Map();
const antwort = (daten, status = 200, headers = {}) => new Response(JSON.stringify(daten), { status, headers: { 'Content-Type': 'application/json', ...headers } });
const stop = { id: 'pendel-start', name: 'Beispiel Bahnhof', ort: 'Beispielstadt' };

exports.bearbeiten = ({ url, mode, claims, body, methode, jobs, loggen }) => {
  if (url.pathname === '/rest/v1/pendel_start' && !mode.startsWith('pendel-')) return antwort({ code: '42P01' }, 404);
  if (['/rest/v1/sperrliste', '/rest/v1/synonymgruppen', '/rest/v1/suchen'].includes(url.pathname) && !mode.startsWith('pendel-')) return antwort([]);
  if (url.pathname === '/rest/v1/such_einstellung' && !mode.startsWith('pendel-')) return antwort(null);
  if (!mode.startsWith('pendel-')) return null;
  if (!staende.has(mode)) staende.set(mode, { start: mode.startsWith('pendel-ohne-start-') ? null : { haltestelle_id: stop.id, haltestelle_name: stop.name, fussweg_min: 5 }, berechnet: true, hand: null });
  const s = staende.get(mode), p = url.pathname;
  const ohne = mode.startsWith('pendel-ohne036-');
  const alle = Array.from({ length: 65 }, (_, i) => ({ ...jobs[0], id: `Testfirma A:pendel${String(i).padStart(3, '0')}`, titel: `Pendelstelle ${i}`, staedte: ['Berlin', 'Garching'], remote: i === 64, f_abschluss: null, dublette_von: null, passung_sortwert: i }));
  const zeit = j => s.berechnet && !j.remote && !j.id.endsWith('063') ? { job_id: j.id, minuten: Number(j.id.slice(-3)) < 55 ? 60 : 20, umstiege: 1, stadt: 'Garching', ungefaehr: false } : null;
  if (p === '/auth/v1/user') return antwort({ id: claims.sub, email: claims.email, role: 'authenticated', aud: 'authenticated', created_at: new Date().toISOString(), app_metadata: {}, user_metadata: {} });
  if (p === '/rest/v1/pendel_start') return ohne ? antwort({ code: '42P01' }, 404) : antwort(s.start);
  if (p === '/rest/v1/pendel_haltestellen') return ohne ? antwort({ code: '42P01' }, 404) : antwort([stop, { id: 'pendel-zwei', name: 'Beispiel Mitte', ort: 'Beispielstadt' }]);
  if (p === '/rest/v1/rpc/pendel_start_setzen') {
    if (ohne) return antwort({ code: 'PGRST202' }, 404);
    if (body.p_haltestelle_id && ![stop.id, 'pendel-zwei'].includes(body.p_haltestelle_id)) return antwort({ code: 'P0001' }, 400);
    s.start = body.p_haltestelle_id ? { haltestelle_id: body.p_haltestelle_id, haltestelle_name: body.p_haltestelle_id === stop.id ? stop.name : 'Beispiel Mitte', fussweg_min: body.p_fussweg_min } : null;
    s.berechnet = false; loggen({ mode, ereignis: 'pendel-start-gespeichert', id: body.p_haltestelle_id, fussweg: body.p_fussweg_min }); return antwort(null);
  }
  if (p === '/rest/v1/pendelzeiten') return antwort(alle.map(zeit).filter(z => z && (url.searchParams.get('job_id') ?? '').includes(z.job_id)));
  if (p === '/rest/v1/firmen_standorte') return antwort(s.hand ? [s.hand] : []);
  if (p === '/rest/v1/rpc/pendel_standort_setzen') { s.hand = { stadt: body.p_stadt, adresse: body.p_adresse, quelle: 'hand', lat: null, lon: null, quelle_url: null }; s.berechnet = false; return antwort(null); }
  if (['/rest/v1/jobs', '/rest/v1/stellen_passung', '/rest/v1/rpc/pendel_stellen', '/rest/v1/rpc/ranking_pendel_stellen', '/rest/v1/rpc/ranking_stellen'].includes(p)) {
    if (p.includes('pendel_stellen') && mode.startsWith('pendel-rpcfehlt-')) return antwort({ code: 'PGRST202' }, 404);
    let rows = alle;
    if (p.includes('pendel_stellen')) rows = rows.filter(j => { const t = zeit(j); return t ? body.p_max === null || t.minuten <= body.p_max : !body.p_nur_bekannt; });
    const id = url.searchParams.get('id'); if (id?.startsWith('eq.')) rows = rows.filter(j => j.id === id.slice(3));
    if (id?.startsWith('neq.')) rows = rows.filter(j => j.id !== id.slice(4));
    if (url.searchParams.get('dublette_von')?.startsWith('eq.')) rows = [];
    const total = rows.length, offset = Number(url.searchParams.get('offset') ?? 0), limit = Number(url.searchParams.get('limit') ?? total);
    return antwort(rows.slice(offset, offset + limit), 200, { 'content-range': `${offset}-${Math.max(offset, total - 1)}/${total}` });
  }
  if (p === '/rest/v1/companies') return antwort([{ name: 'Testfirma A', logo_url: null, aktiv: true, herkunft: 'datei', groesse_rang: 2 }]);
  if (['/rest/v1/sperrliste', '/rest/v1/synonymgruppen', '/rest/v1/suchen', '/rest/v1/erinnerung_einstellungen'].includes(p)) return antwort([]);
  if (['/rest/v1/cv_einwilligung', '/rest/v1/such_einstellung'].includes(p)) return antwort(null);
  return null;
};
