import { verschliesse } from './google-token.ts';
import { googleOrigin, normalisiereScopes } from './google-oauth.ts';
type Vorher = {google_email: string; google_sub?:string; kalender_id: string | null} | null;
type Config = {clientId: string; clientSecret: string; publicKey: string; fetcher?: typeof fetch; verschliessen?: (token: string,key: string)=>Promise<string>};
export async function verbindeGoogle(e: {code: string; verifier: string; origin: string; vorher: Vorher}, c: Config) {
  const fetcher=c.fetcher??fetch;
  const json=async(url:string,init:RequestInit)=>{
    const r=await fetcher(url,{...init,cache:'no-store',redirect:'error',signal:AbortSignal.timeout(15000)});
    if(!r.ok)throw new Error('Google-Verbindung fehlgeschlagen.');
    return await r.json() as Record<string,unknown>;
  };
  const t=await json('https://oauth2.googleapis.com/token',{method:'POST',body:new URLSearchParams({code:e.code,client_id:c.clientId,client_secret:c.clientSecret,redirect_uri:googleOrigin(e.origin)+'/api/google/zurueck',grant_type:'authorization_code',code_verifier:e.verifier})});
  if(typeof t.access_token!=='string'||!t.access_token||typeof t.refresh_token!=='string'||!t.refresh_token)throw new Error('Token fehlt.');
  const scopes=normalisiereScopes(t.scope);
  const headers={Authorization:'Bearer '+t.access_token};
  const u=await json('https://openidconnect.googleapis.com/v1/userinfo',{headers});
  if(u.email_verified!==true || typeof u.email!=='string' || u.email.length>254 || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(u.email) ||
    typeof u.sub!=='string'||!/^[A-Za-z0-9_-]{1,255}$/.test(u.sub))throw new Error('Google-Konto nicht bestätigt.');
  // Erst verschließen: bei ungültiger Konfiguration entsteht kein verwaister Kalender.
  const token_verschluesselt=await (c.verschliessen??verschliesse)(t.refresh_token,c.publicKey);
  const gleichesKonto=e.vorher?.google_sub?e.vorher.google_sub===u.sub:e.vorher?.google_email.toLowerCase()===u.email.toLowerCase();
  let kalender_id=gleichesKonto?e.vorher!.kalender_id:null;
  if(!kalender_id){
    const k=await json('https://www.googleapis.com/calendar/v3/calendars',{method:'POST',headers:{...headers,'Content-Type':'application/json'},body:JSON.stringify({summary:'Jobradar',timeZone:'Europe/Berlin'})});
    if(typeof k.id!=='string'||!k.id||k.id.length>1024)throw new Error('Kalender fehlt.');
    kalender_id=k.id;
  }
  return {google_email:u.email,google_sub:u.sub,token_verschluesselt,kalender_id,scopes,status:'ok',gemeldet:false,
    ...(!gleichesKonto?{letzter_lauf:null}:{})};
}
