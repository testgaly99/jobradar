'use client';
import {useEffect,useRef,useState} from 'react';
import {useRouter} from 'next/navigation';
import type {Briefkopf} from '@/lib/brief-datei';
import {nachfrageNoetig,vorauswahl,vorbereitungBereit,helferLink,profilFuerHelfer,unterlagenUebersicht} from '@/lib/bewerben';
import {istPortal} from '@/lib/jobportale';
import {ANLAGE_ARTEN} from '@/lib/dokumente';
import CvAbgleichStart from '@/app/cv-abgleich-start';
import {AnschreibenBlock} from './anschreiben';
import {vorbereitungSpeichern} from './vorbereiten-actions';

type Dokument={id:string;name:string|null;art:string|null;anlage_art?:string|null};
type Props={id:string;app:{firma:string|null;titel:string|null;quelle:string|null;link:string|null;job_id?:string|null;status:string;helfer_geoeffnet_am?:string|null;abgeschickt_quelle?:string|null;cv_dokument_id?:string|null;anschreiben_dokument_id?:string|null;gehalt_wunsch?:string|null;kuendigungsfrist?:string|null;starttermin?:string|null};
  docs:Dokument[];angehakt:string[];kopf:Briefkopf|null;vorlagen:{id:string;name:string;betreff:string;text:string}[];anzeige:string;kontakt:{name:string|null;anrede:string|null}|null;empfohlen:string[]|null;sofort?:boolean;offline:boolean};

export default function Vorbereiten(p:Props){
  const router=useRouter(),dialog=useRef<HTMLDialogElement>(null),knopf=useRef<HTMLButtonElement>(null);
  const [offen,setOffen]=useState(!!p.sofort),[laeuft,setLaeuft]=useState(false),[meldung,setMeldung]=useState(''),[fallback,setFallback]=useState<ReturnType<typeof unterlagenUebersicht>|null>(null);
  const cvs=p.docs.filter(d=>d.art==='cv'),anlagen=p.docs.filter(d=>d.art==='anlage');
  const auswahl=vorauswahl(p.empfohlen,cvs.map(d=>d.id),anlagen);
  const [cv,setCv]=useState(p.app.cv_dokument_id??auswahl.cv??''),[selbst,setSelbst]=useState(!!p.app.cv_dokument_id);
  const [mitAnschreiben,setMitAnschreiben]=useState(!!p.app.anschreiben_dokument_id);
  const profil=profilFuerHelfer(p.kopf??{},p.app);
  const link=helferLink(p.app.link),portal=!!link&&istPortal(new URL(link).hostname);
  const wartet=auswahl.mussAbgleichen&&!selbst;
  useEffect(()=>{if(!selbst&&auswahl.cv)setCv(auswahl.cv);},[auswahl.cv,selbst]);
  useEffect(()=>{if(offen&&!dialog.current?.open)dialog.current?.showModal();},[offen]);
  const schliessen=()=>{dialog.current?.close();setOffen(false);knopf.current?.focus();};
  async function bestaetigen(art:'abgeschickt'|'nachfrage-nein'|'rueckgaengig'){
    setLaeuft(true);setMeldung('');
    try{const r=await fetch(`/api/bewerben/${p.id}/${art}`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({quelle:'nachfrage'})});
      const d=await r.json();if(!r.ok)throw Error(d.fehler||'Speichern fehlgeschlagen.');router.refresh();
    }catch(e){setMeldung(e instanceof Error?e.message:'Speichern fehlgeschlagen.');}finally{setLaeuft(false);}
  }
  async function bewerben(f:FormData){
    if(!vorbereitungBereit(cv,wartet,link)||p.offline)return;
    setLaeuft(true);setMeldung('');setFallback(null);
    try{
      const gespeichert=await vorbereitungSpeichern(p.id,f);if(gespeichert.fehler)throw Error(gespeichert.fehler);
      const r=await fetch(`/api/bewerben/${p.id}`,{headers:{'X-Jobradar':'bewerben'}}),paket=await r.json();
      if(!r.ok)throw Error(paket.fehler||'Vorbereitung konnte nicht geladen werden.');
      const gefunden=await new Promise<{ok:boolean;fehler?:string}>(resolve=>{
        const fertig=(wert:{ok:boolean;fehler?:string})=>{clearTimeout(timer);window.removeEventListener('message',antwort);resolve(wert);};
        const antwort=(e:MessageEvent)=>{if(e.source!==window||e.origin!==location.origin||e.data?.id!==p.id)return;
          if(e.data.jobradar==='bewerben-ok')fertig({ok:true});
          if(e.data.jobradar==='bewerben-abgelehnt')fertig({ok:false,fehler:typeof e.data.fehler==='string'?e.data.fehler:'Ausfüllhilfe hier nicht freigegeben.'});};
        const timer=setTimeout(()=>fertig({ok:false}),1000);
        window.addEventListener('message',antwort);window.postMessage({jobradar:'bewerben',paket},location.origin);
      });
      if(!gefunden.ok){window.open(paket.bewerbung.link,'_blank','noopener,noreferrer');setFallback(unterlagenUebersicht(paket));setMeldung(gefunden.fehler??'Jobradar-Erweiterung nicht gefunden. Bitte die Karriereseite selbst ausfüllen.');}
      else setMeldung('Karriereseite geöffnet. Bitte prüfen und selbst absenden.');
      router.refresh();
    }catch(e){setMeldung(e instanceof Error?e.message:'Vorbereitung hat nicht geklappt.');}finally{setLaeuft(false);}
  }
  const frage=nachfrageNoetig({status:p.app.status,helfer_geoeffnet_am:p.app.helfer_geoeffnet_am??null},new Date());
  return <section className="kein-druck">
    {frage&&<div className="meldung hinweis"><p>Hast du bei {p.app.firma??'dieser Firma'} abgeschickt?</p><button className="knopf knopf-schmal" disabled={laeuft} onClick={()=>bestaetigen('abgeschickt')}>Ja</button>{' '}<button className="knopf knopf-rand knopf-schmal" disabled={laeuft} onClick={()=>bestaetigen('nachfrage-nein')}>Nein</button></div>}
    {p.app.status==='beworben'&&p.app.abgeschickt_quelle==='erkannt'&&<p className="meldung">Als beworben gespeichert (automatisch erkannt) · <button disabled={laeuft} onClick={()=>bestaetigen('rueckgaengig')}>Rückgängig</button></p>}
    {p.app.status==='gemerkt'&&<button ref={knopf} className="knopf knopf-schmal" type="button" onClick={()=>setOffen(true)}>Bewerbung vorbereiten</button>}
    <dialog className="vorbereiten-dialog" ref={dialog} aria-labelledby="vorbereiten-titel" onCancel={()=>{setOffen(false);}} onClose={()=>setOffen(false)}>
      <h2 id="vorbereiten-titel">Bewerbung vorbereiten</h2><p>{p.app.firma} · {p.app.titel}</p>
      <button className="knopf knopf-leise" type="button" onClick={schliessen}>Schließen</button>
      {offen&&<>
        {p.offline&&<p className="meldung hinweis">Anzeige offline: Bitte den Bewerbungsweg zuerst selbst prüfen.</p>}
        {portal&&<p className="meldung hinweis">Auf Jobportalen füllt Jobradar nicht aus.</p>}
        {!link&&<p className="meldung hinweis">Bitte zuerst einen offiziellen HTTPS-Karrierelink an der Bewerbung hinterlegen.</p>}
        {auswahl.mussAbgleichen&&<CvAbgleichStart ziel={p.app.job_id?{job_id:p.app.job_id}:{application_id:p.id}} />}
        <form onSubmit={e=>{e.preventDefault();void bewerben(new FormData(e.currentTarget));}} className="formular">
          <label>CV<select aria-label="CV" name="cv" value={cv} onChange={e=>{setCv(e.target.value);setSelbst(true);}} required><option value="">Bitte auswählen</option>{cvs.map(d=><option key={d.id} value={d.id}>{d.name??'CV'}{d.id===auswahl.cv?' (empfohlen)':''}</option>)}</select></label>
          {!cvs.length&&<p>Bitte zuerst unter <a href="/unterlagen">Unterlagen</a> einen CV hochladen.</p>}
          {wartet&&cvs.length>0&&<p role="status">Wird abgeglichen … Du kannst den CV auch selbst auswählen.</p>}
          {auswahl.alternative&&<p className="klein">Alternative: {cvs.find(d=>d.id===auswahl.alternative)?.name??'CV'}</p>}
          <fieldset className="formular"><legend>Anlagen</legend>{Object.entries(ANLAGE_ARTEN).map(([art,name])=>{
            const gruppe=anlagen.filter(d=>(d.anlage_art??'sonstiges')===art);
            return gruppe.length?<div key={art}><h3>{name}</h3>{gruppe.map(d=><label key={d.id}><input name="anlagen" type="checkbox" value={d.id} defaultChecked={!p.app.helfer_geoeffnet_am||p.angehakt.includes(d.id)} /> {d.name??name}</label>)}</div>:null;
          })}</fieldset>
          <fieldset className="formular"><legend>Anschreiben?</legend><label><input type="radio" name="anschreiben" value="nein" checked={!mitAnschreiben} onChange={()=>setMitAnschreiben(false)} /> Ohne</label><label><input type="radio" name="anschreiben" value="ja" checked={mitAnschreiben} onChange={()=>setMitAnschreiben(true)} /> Mit Anschreiben</label>
            {mitAnschreiben&&<><AnschreibenBlock applicationId={p.id} vorlagen={p.vorlagen} kopf={p.kopf} anzeige={p.anzeige} app={p.app} kontakt={p.kontakt} />{p.app.anschreiben_dokument_id?<p role="status">Anschreiben gespeichert und ausgewählt.</p>:<p className="klein">Bitte die Vorlage übernehmen oder eine Endfassung hochladen.</p>}</>}
          </fieldset>
          <details><summary>Eckdaten</summary><label>Gehaltswunsch (Euro brutto pro Jahr)<input name="gehalt_wunsch" defaultValue={String(profil.gehalt_wunsch??'')} inputMode="numeric" /></label><label>Kündigungsfrist<input name="kuendigungsfrist" defaultValue={String(profil.kuendigungsfrist_text??'')} maxLength={200} /></label><label>Frühester Start heute gerechnet<input type="date" name="starttermin" defaultValue={String(profil.fruehester_start??'')} /></label></details>
          <button className="knopf" disabled={laeuft||p.offline||!vorbereitungBereit(cv,wartet,link)||(mitAnschreiben&&!p.app.anschreiben_dokument_id)}>{laeuft?'Bereite vor …':'Bewerben'}</button>
        </form>
        {fallback&&link&&<p><a href={link} target="_blank" rel="noopener noreferrer">Karriereseite öffnen</a> · <a href="/konto#browser-erweiterung">Anleitung zur Erweiterung</a></p>}
        {fallback&&(fallback.dateien.length>0||fallback.eckdaten.length>0)&&<div className="meldung hinweis"><p><strong>Für diese Bewerbung selbst verwenden:</strong></p>
          <ul>{fallback.dateien.map(d=><li key={d.url}>{d.art}: <a href={d.url} target="_blank" rel="noopener noreferrer">{d.name}</a></li>)}{fallback.eckdaten.map(e=><li key={e}>{e}</li>)}</ul>
          {fallback.dateien.length>0&&<p className="klein">Die Links zum Herunterladen gelten 10 Minuten.</p>}</div>}
        {meldung&&<p className="meldung" role="status">{meldung}</p>}
      </>}
    </dialog>
    {!offen&&meldung&&<p className="meldung" role="status">{meldung}</p>}
  </section>;
}
