import test from 'node:test';
import assert from 'node:assert/strict';
import { GOOGLE_SCOPES, startUrl, neuerZustand, pruefeState, leseZustand, normalisiereScopes, googleOrigin } from '../lib/google-oauth.ts';
import { verbindeGoogle } from '../lib/google-verbindung.ts';
import { googleStartAntwort, googleZurueckAntwort } from '../lib/google-http.ts';
import { googleSpeichernMit } from '../lib/google-speicher.ts';

const secret = 'nur-kuenstlicher-zustandsschluessel-fuer-tests';
const origin = 'https://app.example.invalid';
test('Google verlangt genau fünf Rechte, Offline-Zugang und PKCE', () => {
  const u = new URL(startUrl(origin, 'zufall', 'challenge', 'test-client'));
  assert.equal(u.origin, 'https://accounts.google.com');
  assert.deepEqual(u.searchParams.get('scope')?.split(' '), GOOGLE_SCOPES);
  for (const [k,v] of Object.entries({access_type:'offline',prompt:'consent',code_challenge_method:'S256',redirect_uri:origin+'/api/google/zurueck'})) assert.equal(u.searchParams.get(k),v);
  assert.equal(googleOrigin('http://localhost:3002'), 'http://localhost:3002');
  for (const falsch of ['http://example.com','https://user:pass@example.com','https://example.com/pfad']) assert.throws(()=>googleOrigin(falsch));
});
test('Zustand ist signiert, kurzlebig und an den angemeldeten Besitzer gebunden', async () => {
  const z = await neuerZustand('owner-a', origin, secret, 1000);
  assert.equal(z.challenge.length,43);
  assert.ok(await pruefeState(z.cookie,z.state,secret,'owner-a',1001));
  assert.equal(leseZustand(z.cookie).origin,origin);
  assert.equal(await pruefeState(z.cookie,z.state,secret,'owner-b',1001),false);
  assert.equal(await pruefeState(z.cookie,z.state,secret,'owner-a',601001),false);
  assert.equal(await pruefeState(z.cookie,'falsch',secret,'owner-a',1001),false);
  assert.equal(await pruefeState(z.cookie+'x',z.state,secret,'owner-a',1001),false);
  assert.equal(await pruefeState(undefined,z.state,secret,'owner-a',1001),false);
});
test('Googles E-Mail-Langform wird normalisiert; fehlende oder zusätzliche Rechte abgewiesen', () => {
  assert.deepEqual(normalisiereScopes(GOOGLE_SCOPES.join(' ').replace('openid email','openid https://www.googleapis.com/auth/userinfo.email')), GOOGLE_SCOPES);
  assert.throws(()=>normalisiereScopes('openid email'));
  assert.throws(()=>normalisiereScopes(GOOGLE_SCOPES.join(' ')+' https://www.googleapis.com/auth/calendar.calendarlist.readonly'));
});
test('Verbinden speichert nur verschlüsseltes Refresh-Token, legt eigenen Kalender an und erneuert vorhandenen', async () => {
  const aufrufe: string[]=[];
  const fetcher: typeof fetch = async(input,init) => {
    const url=String(input); aufrufe.push(url);
    if(url.endsWith('/token')) return Response.json({access_token:'access-nur-test',refresh_token:'refresh-nur-test',scope:GOOGLE_SCOPES.join(' ')});
    if(url.endsWith('/userinfo')) {assert.equal(new Headers(init?.headers).get('authorization'),'Bearer access-nur-test');return Response.json({email:'post@example.com',email_verified:true,sub:'synthetisch'});}
    assert.equal(url,'https://www.googleapis.com/calendar/v3/calendars');
    assert.deepEqual(JSON.parse(String(init?.body)),{summary:'Jobradar',timeZone:'Europe/Berlin'});
    return Response.json({id:'jobradar-test-calendar'});
  };
  const config={clientId:'client',clientSecret:'secret',publicKey:'public',fetcher,verschliessen:async(t:string)=>'verschlossen:'+t};
  const result=await verbindeGoogle({code:'code',verifier:'verifier',origin,vorher:null},config);
  assert.equal(result.token_verschluesselt,'verschlossen:refresh-nur-test');
  assert.equal(result.kalender_id,'jobradar-test-calendar');
  assert.ok(!('access_token' in result)); assert.ok(!('refresh_token' in result));
  const vorher={google_email:'post@example.com',kalender_id:'bestehender-kalender'};
  const neu=await verbindeGoogle({code:'code',verifier:'verifier',origin,vorher},config);
  assert.equal(neu.kalender_id,vorher.kalender_id);assert.equal(aufrufe.length,5);
  const anderes=await verbindeGoogle({code:'code',verifier:'verifier',origin,vorher:{google_email:'alt@example.com',google_sub:'altes-postfach',kalender_id:'alter-kalender'}},config);
  assert.equal(anderes.letzter_lauf,null);
});
test('Teilfreigabe, fehlendes Refresh-Token und nicht bestätigte E-Mail werden vor Speicherung abgelehnt', async () => {
  for(const tokens of [{access_token:'a',scope:GOOGLE_SCOPES.join(' ')},{access_token:'a',refresh_token:'r',scope:'openid email'}]) {
    await assert.rejects(verbindeGoogle({code:'code',verifier:'v',origin,vorher:null},{clientId:'c',clientSecret:'s',publicKey:'p',fetcher:async()=>Response.json(tokens)}));
  }
});
test('Eine Google-Verbindung benötigt die bestätigte stabile Postfachkennung',async()=>{
  let kalenderAufrufe=0;
  await assert.rejects(verbindeGoogle({code:'code',verifier:'v',origin,vorher:null},{clientId:'c',clientSecret:'s',publicKey:'p',verschliessen:async()=>'verschlossen',fetcher:async(input)=>{
    if(String(input).endsWith('/token'))return Response.json({access_token:'a',refresh_token:'r',scope:GOOGLE_SCOPES.join(' ')});
    if(String(input).endsWith('/userinfo'))return Response.json({email:'a@example.com',email_verified:true});
    kalenderAufrufe++;return Response.json({id:'synthetischer-kalender'});
  }}));
  assert.equal(kalenderAufrufe,0);
});
test('Start und Rückkehr weisen Gäste/Nicht-Admins ab und löschen Zustand bei Fehlern',async()=>{
  for(const n of [null,{id:'u',admin:false}])assert.equal((await googleStartAntwort(new Request(origin+'/api/google/start'),n,{clientId:'c',stateSecret:secret})).status,404);
  const start=await googleStartAntwort(new Request(origin+'/api/google/start'),{id:'owner-a',admin:true},{clientId:'c',stateSecret:secret});
  assert.equal(start.status,302);assert.match(start.headers.get('set-cookie')!,/HttpOnly; Secure; SameSite=Lax/);
  let gelesen=false;
  const r=await googleZurueckAntwort(new Request(origin+'/api/google/zurueck?state=falsch&code=x'),{id:'owner-a',admin:true},
    {clientId:'c',clientSecret:'s',publicKey:'p',stateSecret:secret},{lade:async()=>{gelesen=true;return null;},speichere:async()=>{throw new Error('darf nicht schreiben');}});
  assert.equal(r.headers.get('location'),origin+'/konto?google=fehler');assert.equal(gelesen,false);assert.match(r.headers.get('set-cookie')!,/Max-Age=0/);
});
test('Speichern vergleicht Besitzer, bisheriges Token und Status; veralteter Rücksprung wird abgelehnt',async()=>{
  const filter:unknown[]=[];let art='';
  const q={eq:(...e:unknown[])=>{filter.push(e);return q;},select:async()=>({data:[],error:null})};
  const sb={from:()=>({update:()=>{art='update';return q;},insert:()=>{art='insert';return q;}})};
  const daten={google_email:'a@example.com',google_sub:'synthetisch',token_verschluesselt:'neu',kalender_id:'k',scopes:[...GOOGLE_SCOPES],status:'ok',gemeldet:false};
  await assert.rejects(googleSpeichernMit(sb as never,'owner-a',daten,{google_email:'a@example.com',kalender_id:'k',token_verschluesselt:'alt',status:'ok'}));
  assert.equal(art,'update');assert.deepEqual(filter,[['owner_id','owner-a'],['token_verschluesselt','alt'],['status','ok']]);
  await assert.rejects(googleSpeichernMit(sb as never,'owner-a',daten,null));assert.equal(art,'insert');
});
test('Gültiger Callback speichert genau einmal; Speicherfehler bleibt bereinigt und Trennen gewinnt',async()=>{
  const n={id:'owner-a',admin:true},z=await neuerZustand(n.id,origin,secret);
  const request=()=>new Request(origin+'/api/google/zurueck?state='+z.state+'&code=code',{headers:{cookie:'google_state='+z.cookie}});
  let gespeichert=0,geladen=0;
  const vorher={google_email:'a@example.com',kalender_id:'k',token_verschluesselt:'alt',status:'ok'};
  const config={clientId:'c',clientSecret:'s',publicKey:'p',stateSecret:secret,verschliessen:async()=>'verschlossen',fetcher:async(input:RequestInfo|URL)=>String(input).endsWith('/token')?Response.json({access_token:'a',refresh_token:'r',scope:GOOGLE_SCOPES.join(' ')}):Response.json({email:'a@example.com',email_verified:true,sub:'synthetisch'})};
  const db={lade:async()=>{geladen++;return vorher;},speichere:async(_owner:string,_daten:unknown,alt:unknown)=>{assert.equal(alt,vorher);gespeichert++;}};
  assert.equal((await googleZurueckAntwort(request(),n,config,db)).headers.get('location'),origin+'/konto?google=ok');assert.equal(gespeichert,1);
  assert.equal((await googleZurueckAntwort(request(),n,config,{...db,speichere:async()=>{throw new Error('sensible Fehlerdetails');}})).headers.get('location'),origin+'/konto?google=fehler');
  vorher.status='trennen';assert.equal((await googleZurueckAntwort(request(),n,config,db)).headers.get('location'),origin+'/konto?google=fehler');assert.equal(gespeichert,1);assert.equal(geladen,3);
});
