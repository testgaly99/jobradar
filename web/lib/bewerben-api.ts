import type {SupabaseClient} from '@supabase/supabase-js';
import {istUuid} from './bewerbung.ts';
import {aufBeworben} from './bewerbung-schutz.ts';
import {darfRueckgaengig,helferLink,kontoHost,profilFuerHelfer} from './bewerben.ts';
import {istPortal} from './jobportale.ts';
import {heuteLokal} from './filter.ts';

type Aktion='paket'|'abgeschickt'|'rueckgaengig'|'nachfrage-nein'|'konto';
const antwort=(daten:object,status=200)=>Response.json(daten,{status,headers:{'Cache-Control':'no-store'}});
const fehler=(text:string,status=503)=>antwort({fehler:text},status);
const FEHLER='Das konnte nicht gespeichert oder geladen werden. Bitte erneut versuchen.';
async function json(request:Request):Promise<Record<string,unknown>|null> {
  if(request.headers.get('content-type')?.split(';')[0].trim().toLowerCase()!=='application/json')return null;
  const reader=request.body?.getReader();if(!reader)return null;
  let text='',laenge=0;const decoder=new TextDecoder('utf-8',{fatal:true});
  try {for(;;){const {done,value}=await reader.read();if(done)break;laenge+=value.byteLength;if(laenge>32000){await reader.cancel();return null;}text+=decoder.decode(value,{stream:true});}
    const daten=JSON.parse(text+decoder.decode());return daten&&typeof daten==='object'&&!Array.isArray(daten)?daten:null;
  }catch{return null;}
}

// Alle Wege prüfen selbst Sitzung und Origin; GET verändert den Helferzeitpunkt und braucht ebenfalls die App-Brücke.
export async function bewerbenAnfrage(request:Request,client:()=>Promise<SupabaseClient>,aktion:Aktion,id?:string):Promise<Response> {
  const methode=aktion==='paket'||aktion==='konto'&&request.method==='GET'?'GET':aktion==='konto'&&request.method==='DELETE'?'DELETE':'POST';
  if(request.method!==methode)return fehler('Diese Methode ist nicht möglich.',405);
  const origin=request.headers.get('origin');
  if(origin!==new URL(request.url).origin&&!(methode==='GET'&&!origin&&request.headers.get('sec-fetch-site')==='same-origin'&&request.headers.get('x-jobradar')==='bewerben'))
    return fehler('Diese Anfrage ist nur aus Jobradar möglich.',403);
  if(aktion!=='konto'&&(!id||!istUuid(id)))return fehler('Bewerbung nicht gefunden.',404);
  const body=methode==='POST'?await json(request):{};
  if(!body)return fehler('Ungültige Eingabe.',400);
  try {
    const sb=await client(),{data:auth,error:authFehler}=await sb.auth.getClaims(),owner=auth?.claims?.sub;
    if(authFehler||typeof owner!=='string'||!istUuid(owner))return fehler('Bitte melde dich an.',401);
    if(aktion==='konto'){
      const host=kontoHost(methode==='DELETE'||methode==='GET'?new URL(request.url).searchParams.get('host'):body.host);
      if(!host)return fehler('Bitte nur den Hostnamen der Karriereseite eingeben.',400);
      if(methode==='GET'){
        const r=await sb.from('bewerberkonten').select('email,angelegt_am').eq('owner_id',owner).eq('host',host).maybeSingle();
        return r.error?fehler(FEHLER):antwort({konto:r.data});
      }
      if(methode==='DELETE'){
        const r=await sb.from('bewerberkonten').delete().eq('owner_id',owner).eq('host',host);
        return r.error?fehler(FEHLER):antwort({ok:true});
      }
      const email=body.email==null?null:typeof body.email==='string'?(body.email.trim()||null):false;
      if(email===false||(email&&(email.length>254||!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)))||!['hand','helfer'].includes(String(body.quelle)))return fehler('Ungültige Kontoangaben.',400);
      const r=await sb.from('bewerberkonten').upsert({owner_id:owner,host,email,quelle:body.quelle},{onConflict:'owner_id,host',ignoreDuplicates:true});
      return r.error?fehler(FEHLER):antwort({ok:true});
    }
    const {data:a,error}=await sb.from('applications').select('*').eq('id',id!).eq('owner_id',owner).maybeSingle();
    if(error)return fehler(FEHLER);if(!a)return fehler('Bewerbung nicht gefunden.',404);
    if(aktion==='rueckgaengig'){
      if(!darfRueckgaengig(a))return fehler('Der Bewerbungsstand wurde inzwischen geändert.',409);
      const patch:Record<string,null|string>={status:'gemerkt',beworben_am:null,abgeschickt_quelle:null,helfer_geoeffnet_am:null};
      // Nur Werte leeren, die exakt dem automatisch eingesetzten Wert entsprechen; geänderte Felder bleiben.
      // shortcut: ein schon vorher identisch von Hand eingetragener Wert wird mitgeleert; Upgrade: Spalte für Auto-Felder.
      if(a.bewerbungsweg==='Karriereseite')patch.bewerbungsweg=null;
      if(a.starttermin&&typeof a.beworben_am==='string'){
        const kopf=await sb.from('briefkopf').select('*').eq('owner_id',owner).maybeSingle();
        if(kopf.error)return fehler(FEHLER);
        if(profilFuerHelfer(kopf.data??{},{},new Date(a.beworben_am+'T12:00:00')).fruehester_start===a.starttermin)patch.starttermin=null;
      }
      let q=sb.from('applications').update(patch).eq('id',id!).eq('owner_id',owner).eq('status','beworben').eq('abgeschickt_quelle','erkannt');
      q=a.beworben_am==null?q.is('beworben_am',null):q.eq('beworben_am',a.beworben_am);
      for(const feld of ['bewerbungsweg','starttermin'] as const)if(feld in patch)q=q.eq(feld,a[feld]);
      const r=await q.select('id').maybeSingle();return r.error?fehler(FEHLER):r.data?antwort({ok:true,status:'gemerkt'}):fehler('Der Bewerbungsstand wurde inzwischen geändert.',409);
    }
    if(aktion==='nachfrage-nein'){
      const r=await sb.from('applications').update({helfer_geoeffnet_am:null}).eq('id',id!).eq('owner_id',owner).eq('status','gemerkt').select('id').maybeSingle();
      return r.error?fehler(FEHLER):r.data?antwort({ok:true}):fehler('Der Bewerbungsstand wurde inzwischen geändert.',409);
    }
    if(aktion==='abgeschickt'){
      if(!['knopf','erkannt','nachfrage'].includes(String(body.quelle)))return fehler('Ungültige Bestätigungsquelle.',400);
      if(a.status!=='gemerkt')return antwort({ok:true,status:a.status});
      let start=a.starttermin??null;
      if(!start){
        const kopf=await sb.from('briefkopf').select('*').eq('owner_id',owner).maybeSingle();
        if(kopf.error)return fehler(FEHLER);
        start=profilFuerHelfer(kopf.data??{},a).fruehester_start;
      }
      if(!await aufBeworben(sb,id!,heuteLokal(),{quelle:body.quelle as 'knopf'|'erkannt'|'nachfrage',start:typeof start==='string'?start:null}))return fehler('Der Bewerbungsstand wurde inzwischen geändert. Bitte manuell prüfen und bestätigen.',409);
      const r=await sb.from('applications').select('status').eq('id',id!).eq('owner_id',owner).maybeSingle();
      return r.error||!r.data?fehler(FEHLER):antwort({ok:true,status:r.data.status});
    }
    const link=helferLink(a.link);if(!link||istPortal(new URL(link).hostname))return fehler('Auf Jobportalen füllt Jobradar nicht aus. Bitte eine offizielle HTTPS-Karriereseite wählen.',400);
    if(a.status!=='gemerkt')return fehler('Diese Bewerbung ist bereits weiter als „Gemerkt“.',409);
    if(a.job_id){
      const job=await sb.from('jobs').select('status').eq('id',a.job_id).maybeSingle();
      if(job.error)return fehler(FEHLER);
      if(!job.data||job.data.status==='geschlossen')return fehler('Anzeige offline: Bitte den Bewerbungsweg zuerst selbst prüfen.',409);
    }
    const [kopf,anlagen,konto]=await Promise.all([
      sb.from('briefkopf').select('*').eq('owner_id',owner).maybeSingle(),
      sb.from('bewerbung_anlagen').select('document_id').eq('application_id',id!).eq('owner_id',owner),
      sb.from('bewerberkonten').select('email,angelegt_am').eq('owner_id',owner).eq('host',new URL(link).hostname).maybeSingle(),
    ]);
    if(kopf.error||anlagen.error||konto.error)return fehler(FEHLER);
    const ids=[...new Set([a.cv_dokument_id,a.anschreiben_dokument_id,...(anlagen.data??[]).map(x=>x.document_id)].filter(Boolean))] as string[];
    const docs=ids.length?await sb.from('documents').select('id,art,anlage_art,name,storage_pfad').eq('owner_id',owner).in('id',ids):{data:[],error:null};
    if(docs.error||!docs.data||docs.data.length!==ids.length)return fehler('Ausgewählte Unterlagen sind nicht mehr verfügbar.',409);
    const dateien=[];
    for(const d of docs.data){
      const art=d.id===a.cv_dokument_id&&d.art==='cv'?'cv':d.id===a.anschreiben_dokument_id&&d.art==='anschreiben'?'anschreiben':d.art==='anlage'&&['zeugnis','zertifikat','sonstiges'].includes(d.anlage_art)?d.anlage_art:null;
      if(!art||typeof d.storage_pfad!=='string'||!d.storage_pfad.startsWith(owner+'/')||d.storage_pfad.includes('..'))return fehler('Bitte die ausgewählten Unterlagen prüfen.',409);
      const r=await sb.storage.from('dokumente').createSignedUrl(d.storage_pfad,600);
      if(r.error||!r.data)return fehler(FEHLER);
      dateien.push({art,name:d.name||'Dokument',url:r.data.signedUrl});
    }
    const r=await sb.from('applications').update({helfer_geoeffnet_am:new Date().toISOString()}).eq('id',id!).eq('owner_id',owner).eq('status','gemerkt').select('id').maybeSingle();
    if(r.error||!r.data)return fehler('Der Bewerbungsstand wurde inzwischen geändert.',409);
    return antwort({bewerbung:{id:a.id,firma:a.firma,titel:a.titel,link},profil:profilFuerHelfer(kopf.data??{},a),dateien,konto:konto.data});
  }catch{return fehler(FEHLER);}
}
