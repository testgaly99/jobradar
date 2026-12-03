import type {SupabaseClient} from '@supabase/supabase-js';
import {datumOk,istUuid} from './bewerbung.ts';
import {pruefeProfilwerte} from './unterlagen.ts';
import {offlineSeit} from './offline.ts';

export async function vorbereitungSpeichernMit(sb:SupabaseClient,owner:string,id:string,f:FormData):Promise<{fehler?:string}> {
  const fehler='Vorbereitung konnte nicht gespeichert werden. Bitte erneut versuchen.';
  if(!istUuid(owner)||!istUuid(id))return {fehler};
  const cv=String(f.get('cv')??''),anlagen=[...new Set(f.getAll('anlagen').map(String))];
  const frist=String(f.get('kuendigungsfrist')??'').trim(),start=String(f.get('starttermin')??'').trim();
  const profil=pruefeProfilwerte(f);
  if('fehler'in profil)return profil;
  if(!istUuid(cv)||anlagen.length>200||anlagen.some(x=>!istUuid(x))||frist.length>200||(start&&!datumOk(start)))return {fehler:'Bitte CV, Anlagen und Eckdaten prüfen.'};
  const [app,docs]=await Promise.all([
    sb.from('applications').select('id,status,job_id,anschreiben_dokument_id').eq('id',id).eq('owner_id',owner).maybeSingle(),
    sb.from('documents').select('id,art,anlage_art').eq('owner_id',owner),
  ]);
  if(app.error||docs.error||!app.data||!docs.data)return {fehler};
  if(app.data.status!=='gemerkt')return {fehler:'Der Bewerbungsstand wurde inzwischen geändert.'};
  if(app.data.job_id){
    const job=await sb.from('jobs').select('status,zuletzt_gesehen').eq('id',app.data.job_id).maybeSingle();
    if(job.error||!job.data||job.data.status==='geschlossen'||offlineSeit(job.data))return {fehler:'Anzeige offline: Bitte den Bewerbungsweg zuerst selbst prüfen.'};
  }
  const anschreiben=f.get('anschreiben')==='ja'?app.data.anschreiben_dokument_id:null;
  if(f.get('anschreiben')==='ja'&&!anschreiben)return {fehler:'Bitte zuerst eine Anschreiben-Vorlage übernehmen oder die Endfassung hochladen.'};
  const eigen=new Map(docs.data.map(d=>[d.id,d]));
  if(eigen.get(cv)?.art!=='cv'||anlagen.some(x=>eigen.get(x)?.art!=='anlage')||(anschreiben&&eigen.get(anschreiben)?.art!=='anschreiben'))return {fehler:'Bitte nur eigene Unterlagen auswählen.'};
  // Abwahl bewahrt das vorhandene Dokument in Unterlagen; nur die Verknüpfung entfällt.
  const patch={cv_dokument_id:cv,anschreiben_dokument_id:anschreiben,gehalt_wunsch:profil.daten.gehalt_wunsch==null?null:String(profil.daten.gehalt_wunsch),kuendigungsfrist:frist||null,starttermin:start||null};
  let q=sb.from('applications').update(patch).eq('id',id).eq('owner_id',owner).eq('status','gemerkt');
  q=app.data.anschreiben_dokument_id==null?q.is('anschreiben_dokument_id',null):q.eq('anschreiben_dokument_id',app.data.anschreiben_dokument_id);
  const gespeichert=await q.select('id').maybeSingle();
  if(gespeichert.error||!gespeichert.data)return {fehler};
  // shortcut: Auswahl besteht aus mehreren Schreibbefehlen; bei Fehler erneut speichern, bei gemeinsamer Transaktionspflicht SQL-RPC ergänzen.
  if(anlagen.length){
    const r=await sb.from('bewerbung_anlagen').upsert(anlagen.map(document_id=>({owner_id:owner,application_id:id,document_id})),{onConflict:'application_id,document_id'});
    if(r.error)return {fehler};
  }
  const alt=await sb.from('bewerbung_anlagen').select('document_id').eq('application_id',id).eq('owner_id',owner);
  if(alt.error)return {fehler};
  const weg=(alt.data??[]).map(x=>x.document_id).filter(x=>!anlagen.includes(x));
  if(weg.length){
    const r=await sb.from('bewerbung_anlagen').delete().eq('application_id',id).eq('owner_id',owner).in('document_id',weg);
    if(r.error)return {fehler};
  }
  return {};
}
