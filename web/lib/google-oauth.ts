export const GOOGLE_SCOPES = ['openid', 'email', 'https://www.googleapis.com/auth/gmail.readonly',
  'https://www.googleapis.com/auth/calendar.events.owned.readonly', 'https://www.googleapis.com/auth/calendar.app.created'];
const enc = new TextEncoder();
const b64 = (bytes: Uint8Array) => Buffer.from(bytes).toString('base64url');
type Zustand = { state: string; owner: string; origin: string; verifier: string; ende: number };
export function googleOrigin(wert: string): string {
  const u = new URL(wert);
  if (u.username || u.password || u.search || u.hash || u.pathname !== '/' ||
    (u.protocol !== 'https:' && !(u.protocol === 'http:' && ['localhost','127.0.0.1'].includes(u.hostname) && u.port === '3002'))) throw new Error('Ungültige Adresse.');
  return u.origin;
}
export function startUrl(origin: string, state: string, challenge: string, clientId = process.env.GOOGLE_CLIENT_ID): string {
  if (!clientId) throw new Error('Google nicht eingerichtet.');
  const u = new URL('https://accounts.google.com/o/oauth2/v2/auth');
  u.search = new URLSearchParams({client_id:clientId,redirect_uri:googleOrigin(origin)+'/api/google/zurueck',response_type:'code',scope:GOOGLE_SCOPES.join(' '),access_type:'offline',prompt:'consent',state,code_challenge:challenge,code_challenge_method:'S256'}).toString();
  return u.href;
}
async function hmac(secret: string) {
  if (secret.length < 32) throw new Error('Google nicht eingerichtet.');
  return crypto.subtle.importKey('raw',enc.encode(secret),{name:'HMAC',hash:'SHA-256'},false,['sign','verify']);
}
export async function neuerZustand(owner: string, origin: string, secret: string, jetzt = Date.now()) {
  const z: Zustand = {owner,origin:googleOrigin(origin),state:b64(crypto.getRandomValues(new Uint8Array(32))),verifier:b64(crypto.getRandomValues(new Uint8Array(32))),ende:jetzt+600000};
  const payload = b64(enc.encode(JSON.stringify(z)));
  const signatur = b64(new Uint8Array(await crypto.subtle.sign('HMAC',await hmac(secret),enc.encode(payload))));
  const challenge = b64(new Uint8Array(await crypto.subtle.digest('SHA-256',enc.encode(z.verifier))));
  return {cookie:payload+'.'+signatur,state:z.state,challenge};
}
// Nur nach erfolgreicher Signatur-/Besitzerprüfung verwenden.
export function leseZustand(cookie: string): Zustand { return JSON.parse(Buffer.from(cookie.split('.')[0],'base64url').toString('utf8')); }
export async function pruefeState(cookie: string | undefined, wert: string | null, secret: string, owner?: string, jetzt=Date.now()): Promise<boolean> {
  try {
    if (!cookie || cookie.length > 4096 || !wert || !/^[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$/.test(cookie)) return false;
    const [payload,signatur] = cookie.split('.');
    if (!await crypto.subtle.verify('HMAC',await hmac(secret),Buffer.from(signatur,'base64url'),enc.encode(payload))) return false;
    const z=leseZustand(cookie);
    return z.state===wert && !!owner && z.owner===owner && z.ende>jetzt && z.ende<=jetzt+600000 &&
      typeof z.verifier==='string' && /^[A-Za-z0-9_-]{43}$/.test(z.verifier) && googleOrigin(z.origin)===z.origin;
  } catch { return false; }
}
export function normalisiereScopes(wert: unknown): string[] {
  if (typeof wert!=='string') throw new Error('Berechtigungen fehlen.');
  const s=new Set(wert.split(/\s+/).filter(Boolean).map(s=>s==='https://www.googleapis.com/auth/userinfo.email'?'email':s));
  if(s.size!==GOOGLE_SCOPES.length || GOOGLE_SCOPES.some(scp=>!s.has(scp))) throw new Error('Berechtigungen unvollständig.');
  return [...GOOGLE_SCOPES];
}
