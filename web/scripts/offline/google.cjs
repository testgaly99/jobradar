// Ausschließlich erfundene Google-Daten; kein Zugriff auf Google oder eine echte Datenbank.
const staende=new Map();let aktiv=null;
const APP='00000000-0000-4000-8000-000000003951',IV='00000000-0000-4000-8000-000000003952';
const MAIL='00000000-0000-4000-8000-000000003953',OFFEN='00000000-0000-4000-8000-000000003954';
const antwort=(daten,status=200)=>new Response(status===204?null:JSON.stringify(daten),{status,headers:{'Content-Type':'application/json'}});
function bearbeiten({url,headers,claims,mode,body,methode}){
  const service=headers.get('authorization')==='Bearer synthetischer-offline-service-schluessel';
  if(!service){aktiv=mode.startsWith('google-')?mode:null;}
  if(service)mode=aktiv;
  if(!mode?.startsWith('google-'))return null;
  if(!staende.has(mode)){
    const owner=claims.sub;
    const app={id:APP,owner_id:owner,firma:'Prüffirma Google',titel:'Künstliche Analyse',status:'im_gespraech',ergebnis:null,beworben_am:null,abgeschickt_quelle:null,job_id:null,firma_domains:['firma.example'],erstellt_am:'2026-12-01T10:00:00Z',geaendert_am:'2026-12-06T10:00:00Z'};
    staende.set(mode,{app,status:'ok',mails:[{id:MAIL,application_id:APP,google_sub:'synthetisch',gmail_id:'abc1',thread_id:'abc1',von:'hr@firma.example',betreff:'Einladung zur Analyse',datum:'2026-12-06T10:00:00Z',text:'Nur künstlicher Mailtext <img data-google-xss onerror="alert(1)">',kandidaten:[APP]},
      {id:OFFEN,application_id:null,google_sub:'synthetisch',gmail_id:'abc2',thread_id:'abc2',betreff:'Mehrdeutige Bewerbungsmail',datum:'2026-12-06T11:00:00Z',text:'Bitte selbst zuordnen.',kandidaten:[APP]}],
      aenderungen:[{id:3951,owner_id:owner,application_id:APP,quelle:'mail',mail_id:MAIL,feld:'status',erstellt:'2026-12-06T10:00:00Z',rueckgaengig_am:null,vorher:{status:'beworben',ergebnis:null,beworben_am:null,abgeschickt_quelle:null},nachher:{status:'im_gespraech',ergebnis:null,beworben_am:null,abgeschickt_quelle:null}}]});
  }
  const s=staende.get(mode),p=url.pathname;
  if(p==='/auth/v1/user')return antwort({id:claims.sub,email:claims.email,aud:'authenticated',role:'authenticated',created_at:'2026-12-01T10:00:00Z'});
  if(p==='/rest/v1/rpc/google_status')return mode.includes('fehlt')?antwort({code:'PGRST202'},404):antwort(mode.includes('leer')?[]:[{google_email:'post@example.com',status:mode.includes('unterbrochen')?'unterbrochen':mode.includes('trennen')?'trennen':s.status,letzter_lauf:'2026-12-06T10:00:00Z'}]);
  if(p==='/rest/v1/google_verbindung'&&methode==='PATCH'){s.status=body.status;return antwort(null,204);}
  if(p==='/rest/v1/rpc/google_rueckgaengig'){s.app.status='beworben';s.aenderungen[0].rueckgaengig_am='2026-12-06T12:00:00Z';return antwort(true);}
  if(p==='/rest/v1/rpc/google_mail_zuordnen'){s.mails.find(m=>m.id===body.p_mail).application_id=body.p_application;return antwort(true);}
  if(p==='/rest/v1/rpc/google_mails_loeschen'){const n=s.mails.length;s.mails=[];return antwort(n);}
  if(p==='/rest/v1/bewerbung_mails')return antwort(s.mails);
  if(p==='/rest/v1/automatik_aenderungen')return antwort(s.aenderungen);
  if(p==='/rest/v1/applications'){
    if(url.searchParams.get('id')&&url.searchParams.get('id')!=='eq.'+APP)return antwort(null);
    if(methode==='PATCH'){Object.assign(s.app,body);return antwort([{id:APP}]);}
    return antwort(url.searchParams.get('id')?s.app:[s.app]);
  }
  if(p==='/rest/v1/interviews')return antwort(url.searchParams.get('id')?{id:IV,application_id:APP,datum:'2026-12-07T10:00:00Z',teilnehmer:'Künstliche Gesprächspartner',format:'video'}:[{id:IV,application_id:APP,datum:'2026-12-07T10:00:00Z',format:'video'}]);
  if(p==='/rest/v1/briefings')return antwort(url.searchParams.get('interview_id')?{fragen:{fragen:['Künstliche Vorbereitungsfrage'],eigene:['Eigene Prüffrage']}}:[]);
  if(p==='/rest/v1/rpc/ist_admin')return antwort(true);
  if(['/rest/v1/briefkopf','/rest/v1/abgleich_konto'].includes(p))return antwort(null);
  if(p.startsWith('/rest/v1/'))return antwort([]);
  return null;
}
module.exports={bearbeiten};
