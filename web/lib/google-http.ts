import { neuerZustand, pruefeState, leseZustand, startUrl, googleOrigin } from './google-oauth.ts';
import { verbindeGoogle } from './google-verbindung.ts';
type Nutzer = {id:string;admin:boolean}|null;
type Config = {clientId:string;clientSecret?:string;publicKey?:string;stateSecret:string;fetcher?:typeof fetch;verschliessen?:(t:string,k:string)=>Promise<string>};
type Verbindung = Awaited<ReturnType<typeof verbindeGoogle>>;
export type GoogleVorher = {google_email:string;google_sub?:string;kalender_id:string|null;token_verschluesselt:string;status:string}|null;
type Speicher = {lade:(owner:string)=>Promise<GoogleVorher>;speichere:(owner:string,daten:Verbindung,vorher:GoogleVorher)=>Promise<void>};
const cookie=(wert:string,secure:boolean,alter=600)=>`google_state=${wert}; Path=/api/google; Max-Age=${alter}; HttpOnly${secure?'; Secure':''}; SameSite=Lax`;
const unbekannt=()=>new Response('Nicht gefunden',{status:404,headers:{'Cache-Control':'no-store'}});
export async function googleStartAntwort(request:Request,n:Nutzer,c:Config):Promise<Response> {
  if(!n?.admin)return unbekannt();
  try{
    const origin=googleOrigin(new URL(request.url).origin);
    const z=await neuerZustand(n.id,origin,c.stateSecret);
    return new Response(null,{status:302,headers:{Location:startUrl(origin,z.state,z.challenge,c.clientId),'Set-Cookie':cookie(z.cookie,origin.startsWith('https:')),'Cache-Control':'no-store'}});
  }catch{return new Response(null,{status:302,headers:{Location:'/konto?google=fehler','Cache-Control':'no-store'}});}
}
export async function googleZurueckAntwort(request:Request,n:Nutzer,c:Config,db:Speicher):Promise<Response> {
  if(!n?.admin)return unbekannt();
  const url=new URL(request.url),secure=url.protocol==='https:';
  let ergebnis='fehler';
  try{
    const roh=request.headers.get('cookie')?.split(';').map(s=>s.trim()).find(s=>s.startsWith('google_state='))?.slice(13);
    if(url.searchParams.has('error')||!await pruefeState(roh,url.searchParams.get('state'),c.stateSecret,n.id))throw new Error('Zustand ungültig.');
    const z=leseZustand(roh!);
    if(z.origin!==googleOrigin(url.origin))throw new Error('Adresse ungültig.');
    const code=url.searchParams.get('code');
    if(!code||code.length>8192||!c.clientSecret||!c.publicKey)throw new Error('Google nicht eingerichtet.');
    const vorher=await db.lade(n.id);
    if(vorher?.status==='trennen')throw new Error('Verbindung wird getrennt.');
    const daten=await verbindeGoogle({code,verifier:z.verifier,origin:z.origin,vorher},{clientId:c.clientId,clientSecret:c.clientSecret,publicKey:c.publicKey,fetcher:c.fetcher,verschliessen:c.verschliessen});
    await db.speichere(n.id,daten,vorher);
    ergebnis='ok';
  }catch{ /* Keine Provider-Antworten, Tokens oder Adressen protokollieren. */ }
  return new Response(null,{status:302,headers:{Location:url.origin+'/konto?google='+ergebnis,'Set-Cookie':cookie('',secure,0),'Cache-Control':'no-store'}});
}
