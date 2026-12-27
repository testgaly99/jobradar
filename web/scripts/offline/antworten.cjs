// Ausschließlich synthetische Antworten; keine Anfrage verlässt den Testprozess.
require('./netz-sperre.cjs');
const fs = require('node:fs');
const path = require('node:path');
const log = path.join(process.cwd(), 'anfragen.jsonl');
const bewerbungen = new Map();
let handlisteAktiv=false;
let handlisteModus='';
let adressenAktiv=false;
let adressenModus=null;
const adressenListen=new Map(); // Modus -> erlaubte Adressen (Seite /admin/nutzer, Migration 039)
// Phase 5 (Migration 033): nur Modus "filter-mit033-*" hat die vier Tabellen und die f_*-Spalten, jeder andere Modus verhält sich wie live vor 033.
const f033 = new Map();
const NEU_TABELLEN = ['/rest/v1/sperrliste', '/rest/v1/synonymgruppen', '/rest/v1/suchen', '/rest/v1/such_einstellung'];
const persoenlich = require('./persoenlich.cjs');
const pendeln = require('./pendeln.cjs');
const google = require('./google.cjs');
const heute = new Date().toISOString().slice(0, 10);
const jobs = [
  ['Testfirma A:1', 'Testfirma A', 'Datenanalyse'],
  ['Testfirma A:2', 'Testfirma A', 'Entwicklung'],
  ['Testfirma B:1', 'Testfirma B', 'Beratung'],
].map(([id, unternehmen, titel]) => ({
  id, unternehmen, titel, ort: 'Berlin', staedte: ['Berlin'], remote: false,
  arbeitsmodell: 'Hybrid', vertragsart: 'Vollzeit', abteilung: 'Technik', erfahrungslevel: 'Senior',
  url: 'https://karriere.example.invalid/test', erstmals_gesehen: heute, land: 'Deutschland',
  groesse_klasse: '250–999', kategorie: ['Technik'],
  companies: { groesse_klasse: '250–999', kategorie: ['Technik'], aktiv: true },
  steckbrief: { erfahrung_jahre: 0, sprachen: [], gehalt: { min: 70000, max: 85000, waehrung: 'EUR', zeitraum: 'Jahr' }, sicherheitsueberpruefung: false },
}));
const antwort = (daten, status = 200, headers = {}) => new Response(JSON.stringify(daten), {
  status, headers: { 'Content-Type': 'application/json', ...headers },
});
// Bewusst mehr als zwei Seiten; unbekannte Größe bleibt am Ende.
const groessenJobs = [[57, '<50', 0], [52, '50–249', 1], [1, '250–999', 2], [1, '1.000+', 3], [1, null, 99]]
  .flatMap(([anzahl, klasse, rang]) => Array.from({ length: anzahl }, (_, i) => ({
    ...jobs[0], id: `groesse:${rang}:${i}`, titel: `Größentest ${rang}:${i}`,
    groesse_klasse: klasse, companies: { ...jobs[0].companies, groesse_klasse: klasse, groesse_rang: rang },
  })));
globalThis.fetch = async (input, init = {}) => {
  const url = new URL(typeof input === 'string' ? input : input instanceof URL ? input.href : input.url);
  const headers = new Headers(init.headers ?? (input instanceof Request ? input.headers : {}));
  // Nexts internen Redirect-Vorabruf rein synthetisch beantworten: Client lädt das Ziel regulär neu.
  // Keine echte Loopback-Verbindung und keine gelockerte Socket-/Domainsperre.
  if (['http://localhost:3002', 'http://127.0.0.1:3002'].includes(url.origin)
      && (url.pathname === '/stellen' || url.pathname.startsWith('/stellen/')
        || url.pathname.startsWith('/bewerbung/') || url.pathname === '/bewerbungen'
        || ['/konto', '/unterlagen', '/login'].includes(url.pathname))
      && init.method === 'GET' && init.next?.internal === 1 && headers.get('rsc') === '1') {
    return new Response(null, { status: 204 });
  }
  if (url.hostname !== 'offline.example.invalid') throw new Error('Externer Testzugriff gesperrt');
  const token = headers.get('authorization')?.replace(/^Bearer /, '');
  let mode = 'gast';
  let claims = {};
  try { claims = JSON.parse(Buffer.from(token.split('.')[1], 'base64url')); mode = claims.mode ?? 'normal'; } catch {}
  const body = typeof init.body === 'string' && init.body ? JSON.parse(init.body) : {};
  const methode = init.method ?? 'GET';
  const googleAntwort=google.bearbeiten({url,headers,claims,mode,body,methode});
  if(googleAntwort)return googleAntwort;
  if(url.pathname==='/rest/v1/rpc/google_status')return antwort([]);
  const pendel = pendeln.bearbeiten({ url, mode, claims, body, methode, jobs, loggen: wert => fs.appendFileSync(log, JSON.stringify(wert) + '\n') });
  if (pendel) return pendel;
  if(claims.mode) {handlisteAktiv=mode.startsWith('handliste-');if(handlisteAktiv)handlisteModus=mode;}
  if(mode.startsWith('handliste-') || (handlisteAktiv && headers.get('authorization')==='Bearer synthetischer-offline-service-schluessel' && ['/rest/v1/companies','/rest/v1/ranking_firmen','/rest/v1/firmen_diagnose','/rest/v1/rpc/speichere_handliste'].includes(url.pathname))) {
    if(url.pathname==='/auth/v1/user') return antwort({id:claims.sub,email:claims.email,aud:'authenticated',role:'authenticated',created_at:heute});
    if(url.pathname==='/rest/v1/rpc/ist_admin') return antwort(true);
    if(url.pathname==='/rest/v1/cv_einwilligung') return antwort(null);
    if(url.pathname==='/rest/v1/stoebern_links') {
      if(mode.startsWith('handliste-ohne-035-') && url.searchParams.get('select')?.includes('neue_ausgabe_seit')) return antwort({code:'42703'},400);
      const links=[{id:7,titel:'Beispiel-Liste 2026',url:'https://quelle.example.invalid/neu',kategorie:'Innovation',herausgeber:'Beispiel-Herausgeber',geprueft_am:heute},
        {id:8,titel:'Ohne Metadaten',url:'https://quelle.example.invalid/offen',kategorie:null,herausgeber:null,geprueft_am:heute},
        {id:9,titel:'Eingetragene Beispiel-Liste',url:'https://quelle.example.invalid/alt',kategorie:'Innovation',herausgeber:null,geprueft_am:heute},
        ...(!mode.startsWith('handliste-ohne-035-')?[
          {id:10,titel:'Neue Beispiel-Liste 2027',url:'https://quelle.example.invalid/neu-2027',kategorie:'Innovation',herausgeber:null,geprueft_am:heute,neue_ausgabe_seit:heute,neue_ausgabe_jahr:2027},
          {id:11,titel:'Unsichere Beispiel-Liste',url:'https://quelle.example.invalid/unsicher',kategorie:'Innovation',herausgeber:null,geprueft_am:heute,neue_ausgabe_seit:heute,neue_ausgabe_jahr:null},
          {id:12,titel:'Schon aktualisierte Beispiel-Liste',url:'https://quelle.example.invalid/erledigt',kategorie:'Innovation',herausgeber:null,geprueft_am:heute,neue_ausgabe_seit:heute,neue_ausgabe_jahr:2027}]:[])];
      const id=url.searchParams.get('id'); return antwort(id?links.find(l=>id==='eq.'+l.id):links);
    }
    if(url.pathname==='/rest/v1/ranking_ausgaben') return antwort([
      {id:'ausgabe-a',jahr:2026,quelle_url:'https://quelle.example.invalid/alt',liste_id:'hand-link-9',veroeffentlicht_am:'2026-11-20'},
      {id:'ausgabe-b',jahr:2026,quelle_url:'https://quelle.example.invalid/neu-2027',liste_id:'hand-link-10',veroeffentlicht_am:'2026-11-20'},
      {id:'ausgabe-c',jahr:2027,quelle_url:'https://quelle.example.invalid/erledigt',liste_id:'hand-link-12',veroeffentlicht_am:heute}]);
    if(url.pathname==='/rest/v1/ranking_listen'&&url.searchParams.get('select')==='id,name') return antwort([{id:'hand-link-9',name:'Beispiel-Liste A'}]);
    if(url.pathname==='/rest/v1/ranking_firmen') return antwort([
      {ausgabe_id:'ausgabe-a',unternehmen:'Testfirma A'},{ausgabe_id:'ausgabe-a',unternehmen:'Testfirma B'}]);
    if(url.pathname==='/rest/v1/firmen_diagnose'&&handlisteModus.startsWith('handliste-diagnose-fehler-')) return antwort({code:'42501'},403);
    if(url.pathname==='/rest/v1/firmen_diagnose') return handlisteModus.startsWith('handliste-ohne-035-')
      ?antwort({code:'PGRST205'},404):antwort([{name:'Testfirma B',diagnose:'anbieter_avature'}]);
    if(url.pathname==='/rest/v1/companies') return antwort(url.searchParams.get('select')?.includes('status_grund')?[
      {name:'Testfirma A',status:'aktiv',aktiv:true,status_grund:'',careers_url:'https://beispiel.example/jobs'},
      {name:'Testfirma B',status:'offen',aktiv:false,status_grund:'Karriereseite nicht gefunden',careers_url:''}]:[]);
    if(url.pathname==='/rest/v1/rpc/speichere_handliste') {
      fs.appendFileSync(log,JSON.stringify({mode:'handliste-synthetisch',ereignis:'handliste-gespeichert',daten:body.p_daten})+'\n');
      return antwort(null);
    }
  }
  if(claims.mode) { adressenAktiv=mode.startsWith('adressen-'); if(adressenAktiv) adressenModus=mode; }
  const dienst=headers.get('authorization')==='Bearer synthetischer-offline-service-schluessel';
  if(mode.startsWith('adressen-') || (adressenAktiv && dienst)) {
    const m=mode.startsWith('adressen-')?mode:adressenModus;
    const zeilen=adressenListen.get(m)??adressenListen.set(m,[]).get(m);
    const p=url.pathname;
    if(!dienst) {
      if(p==='/auth/v1/user') return antwort({id:claims.sub,email:claims.email,aud:'authenticated',role:'authenticated',created_at:heute});
      if(p==='/rest/v1/rpc/ist_admin') return antwort(true);
      if(p==='/rest/v1/cv_einwilligung') return antwort(null);
    } else {
      if(p==='/auth/v1/admin/users') return antwort({users:[{id:'00000000-0000-4000-8000-000000000001',email:'offline-admin@example.invalid',created_at:heute+'T08:00:00Z',last_sign_in_at:null,app_metadata:{},user_metadata:{}}],aud:'authenticated'});
      if(p==='/rest/v1/rpc/admin_einblicke') return antwort({code:'PGRST202',message:'synthetisch: Migration 005 fehlt'},404);
      if(p==='/rest/v1/rpc/registrierung_offen') return antwort(false);
      if(p==='/rest/v1/erlaubte_adressen') {
        fs.appendFileSync(log,JSON.stringify({mode:m,ereignis:'adressen',methode,pfad:p,email:body.email??url.searchParams.get('email')?.replace(/^eq\./,'')})+'\n');
        if(methode==='POST') {
          if(zeilen.some(z=>z.email===body.email)) return antwort({code:'23505',message:'synthetisch: doppelt'},409);
          zeilen.push({email:body.email,erlaubt_am:new Date().toISOString()});
          return new Response(null,{status:201});
        }
        if(methode==='DELETE') { const e=url.searchParams.get('email'); adressenListen.set(m,zeilen.filter(z=>'eq.'+z.email!==e)); return new Response(null,{status:204}); }
        return antwort(zeilen);
      }
    }
  }
  fs.appendFileSync(log, JSON.stringify({ pfad: url.pathname, mode, methode, listen: body.p_listen, suche: decodeURIComponent(url.search) }) + '\n');
  const privat = persoenlich.bearbeiten({ url, init, headers, claims, mode, body, methode,
    loggen: wert => fs.appendFileSync(log, JSON.stringify(wert) + '\n') });
  if (privat) return privat;
  const hat033 = mode.startsWith('filter-mit033-');
  if (!hat033) {
    if (NEU_TABELLEN.includes(url.pathname)) return antwort({ code: 'PGRST205', message: 'synthetisch: Tabelle fehlt (Migration 033)' }, 404);
  } else {
    if (!f033.has(mode)) f033.set(mode, { sperr: [], syn: [], suchen: [{ id: 1, name: 'Testsuche Alt', adresse: '/stellen?seit=7' }], abschluss: null, naechste: 10 });
    const z = f033.get(mode);
    if (NEU_TABELLEN.includes(url.pathname)) {
      const t = url.pathname.split('/').pop();
      const id = Number(url.searchParams.get('id')?.replace(/^eq\./, ''));
      fs.appendFileSync(log, JSON.stringify({ mode, ereignis: '033-tabelle', tabelle: t, methode, body, suche: decodeURIComponent(url.search) }) + '\n');
      if (methode === 'GET') return antwort(t === 'sperrliste' ? z.sperr.map(unternehmen => ({ unternehmen })) : t === 'synonymgruppen' ? z.syn : t === 'suchen' ? z.suchen : z.abschluss === null ? [] : [{ abschluss: z.abschluss }]);
      if (methode === 'POST') {
        if (t === 'sperrliste') z.sperr.push(body.unternehmen);
        else if (t === 'synonymgruppen') z.syn.push({ id: z.naechste++, begriffe: body.begriffe });
        else if (t === 'suchen') z.suchen.push({ id: z.naechste++, name: body.name, adresse: body.adresse });
        else z.abschluss = body.abschluss;
      } else if (methode === 'DELETE') {
        if (t === 'sperrliste') z.sperr = z.sperr.filter(n => `eq.${n}` !== url.searchParams.get('unternehmen'));
        else if (t === 'synonymgruppen') z.syn = z.syn.filter(g => g.id !== id);
        else z.suchen = z.suchen.filter(x => x.id !== id);
      } else if (methode === 'PATCH') {
        Object.assign((t === 'suchen' ? z.suchen : z.syn).find(x => x.id === id) ?? {}, body);
      }
      return new Response(null, { status: 204 });
    }
    if (['/rest/v1/jobs', '/rest/v1/rpc/ranking_stellen'].includes(url.pathname))
      fs.appendFileSync(log, JSON.stringify({ mode, ereignis: '033-stellen', pfad: url.pathname, suche: decodeURIComponent(url.search) }) + '\n');
  }
  const aktionsprobe = /^(merken-fehler|merken-leer|beworben-konflikt)-/.test(mode);
  if (aktionsprobe && !bewerbungen.has(mode)) bewerbungen.set(mode, {
    id: '00000000-0000-4000-8000-000000000015', job_id: 'Testfirma A:1', status: 'gemerkt', beworben_am: null,
  });
  if (aktionsprobe && methode === 'HEAD' && ['/rest/v1/contacts', '/rest/v1/interviews', '/rest/v1/application_events'].includes(url.pathname)) {
    return mode.startsWith('merken-fehler-') && url.pathname.endsWith('/contacts')
      ? antwort({ code: 'XX000' }, 500) : antwort([], 200, { 'content-range': '*/0' });
  }
  if (aktionsprobe && url.pathname === '/rest/v1/applications') {
    const a = bewerbungen.get(mode);
    if (methode === 'DELETE') {
      if (a?.status === 'gemerkt' && url.searchParams.get('status') === 'eq.gemerkt') bewerbungen.set(mode, null);
      return antwort(null);
    }
    if (methode === 'PATCH') {
      if (mode.startsWith('beworben-konflikt-')) a.status = 'im_gespraech';
      const passt = a && url.searchParams.get('status') === `eq.${a.status}`
        && (url.searchParams.get('beworben_am') === 'is.null' ? a.beworben_am === null
          : url.searchParams.get('beworben_am') === `eq.${a.beworben_am}`);
      if (passt) Object.assign(a, body);
      fs.appendFileSync(log, JSON.stringify({ mode, ereignis: 'statusupdate', status: a?.status, passend: !!passt }) + '\n');
      return antwort(passt ? [{ id: a.id }] : []);
    }
    return antwort(a ? [a] : []);
  }
  if (url.pathname === '/auth/v1/user') return antwort({ id: '00000000-0000-4000-8000-000000000001', aud: 'authenticated', role: 'authenticated', email: 'ranking@example.com', app_metadata: {}, user_metadata: {}, created_at: heute });
  if (url.pathname === '/rest/v1/rpc/facetten') return antwort({ groesse: { '250–999': 3 }, kategorie: { Technik: 3 }, land: { Deutschland: 3 } });
  // Die neuen 4d-Abfragen gehören zur Stellenliste, auch ohne vorhandene Kategorien/Links.
  // Eine leere synthetische Antwort verhindert Supabase-Wiederholungen für unbekannte Endpunkte.
  if (['/rest/v1/rpc/ranking_kategorien', '/rest/v1/stoebern_links', '/rest/v1/firmen_sichtbar', '/rest/v1/wunschfirmen', '/rest/v1/abgleich_stichwoerter'].includes(url.pathname)) return antwort([]);
  if (url.pathname === '/rest/v1/rpc/ranking_katalog') {
    if (mode === 'missing') return antwort({ code: 'PGRST202', message: 'synthetisch fehlende Migration' }, 404);
    if (mode === 'error') return antwort({ code: 'XX000', message: 'interne Testdetails' }, 500);
    return antwort(mode === 'empty' ? [] : [
      { id: 'test-a', name: 'Test-Rangliste A', anzahl: 2 }, { id: 'test-b', name: 'Test-Rangliste B', anzahl: 3 },
    ]);
  }
  if (url.pathname === '/rest/v1/rpc/ranking_zuordnungen') return antwort((body.p_firmen ?? []).flatMap(unternehmen => [
    { unternehmen, liste_id: 'test-b', name: 'Test-Rangliste B', jahr: 2026, rang: unternehmen === 'Testfirma A' ? 2 : null, quelle_url: 'https://quelle.example.invalid/b', lizenz: 'Nur künstliche Testdaten' },
    ...(unternehmen === 'Testfirma A' ? [{ unternehmen, liste_id: 'test-a', name: 'Test-Rangliste A', jahr: 2026, rang: 12, quelle_url: 'https://quelle.example.invalid/a', lizenz: 'Nur künstliche Testdaten' }] : []),
  ]));
  if(url.pathname==='/rest/v1/ranking_listen') return antwort([{id:'test-a',kategorie:'Innovation'},{id:'test-b',kategorie:'Innovation'}]);
  // Zeitüberschreitung der Datenbank: exaktes Zählen und Sortieren nach Größe brechen mit 57014 ab; die günstige Wiederholung
  // (neueste zuerst ohne Zählung, Zahl als eigene count=planned-Abfrage, P172) klappt.
  if (mode.startsWith('zeit-') && url.pathname === '/rest/v1/jobs'
    && ((headers.get('prefer') ?? '').includes('count=exact') || url.searchParams.get('order')?.startsWith('companies')))
    return antwort({ code: '57014', message: 'synthetisch: statement timeout' }, 500);
  if (url.pathname === '/rest/v1/rpc/ranking_stellen' || url.pathname === '/rest/v1/jobs') {
    let daten = jobs;
    if (hat033) {
      daten = daten.filter(j => !f033.get(mode).sperr.includes(j.unternehmen));
      daten = daten.map(j => j.id === 'Testfirma A:1' ? { ...j, gruppe_staedte: ['Berlin', 'Hamburg'], f_ghost: ['wieder_neu'] } : j);
    }
    if (url.searchParams.get('order')?.startsWith('companies')) daten = groessenJobs;
    const reihe = url.searchParams.get('id')?.match(/^in\.\((.*)\)$/)?.[1].split(',').map(i => i.replace(/^"|"$/g, '')); // Schritt 2 der Stellenliste
    if (reihe) daten = [...new Map([...groessenJobs, ...daten].map(j => [j.id, j])).values()].filter(j => reihe.includes(j.id));
    if (body.p_listen?.length === 1 && body.p_listen[0] === 'test-a') daten = daten.filter(j => j.unternehmen === 'Testfirma A');
    if (url.searchParams.get('id')?.startsWith('eq.')) daten = daten.filter(j => j.id === url.searchParams.get('id').slice(3));
    if (mode === 'gast' && url.searchParams.get('dublette_von')?.startsWith('eq.')) daten = [{ ...jobs[0], id: 'Testfirma A:dubl', ort: 'Hamburg', staedte: ['Hamburg'], remote: false }]; // weiterer Eintrag derselben Stelle (Q973)
    if (url.searchParams.get('order')?.startsWith('rang.')) daten = [...daten].sort((a, b) => a.id.localeCompare(b.id));
    daten = pendeln.jeFirma(url, daten) ?? daten;
    const total = daten.length;
    const offset = Number(url.searchParams.get('offset') ?? 0);
    const limit = Number(url.searchParams.get('limit') ?? total);
    return antwort(daten.slice(offset, offset + limit), 200, { 'content-range': `${offset}-${Math.max(offset, total - 1)}/${total}` });
  }
  if (url.pathname === '/rest/v1/laeufe') return antwort([{ datum: heute, bericht: {} }]);
  if (['/rest/v1/companies', '/rest/v1/applications', '/rest/v1/listen_felder', '/rest/v1/sprach_einstellung', '/rest/v1/wichtige_punkte', '/rest/v1/erinnerung_einstellungen'].includes(url.pathname)) return antwort([]);
  throw new Error('Nicht vorbereitete Testanfrage: ' + url.pathname);
};
const denied = () => { throw new Error('HTTP-Zugriff außerhalb der Testdaten gesperrt'); };
require('node:http').request = denied;
require('node:https').request = denied;
require('node:http').get = denied;
require('node:https').get = denied;
