'use client';
import { useActionState, useState } from 'react';
import { listeAktion } from './actions';

export default function Formular({link}:{link:{id:number;titel:string}}) {
  const [state,aktion,pending]=useActionState(listeAktion,{meldung:'',eintraege:[],neu:[],zuordnung:[]});
  const [geaendert,setGeaendert]=useState(false);
  const [text,setText]=useState('');
  return <form action={aktion} className="stapel" onChange={()=>setGeaendert(true)}>
    <h2>{link.titel}</h2>
    <input type="hidden" name="link" value={link.id}/>
    <label>Listentext<textarea name="text" rows={12} required maxLength={200000} value={text} onChange={e=>setText(e.target.value)}/></label>
    <button className="knopf" name="absicht" value="vorschau" disabled={pending} onClick={()=>setGeaendert(false)}>Vorschau</button>
    {state.meldung&&<p role="status">{state.meldung}</p>}
    {!!state.zuordnung.length&&<>
      <table className="tabelle"><thead><tr><th>Rang</th><th>Firma</th><th>Zuordnung</th></tr></thead><tbody>{state.zuordnung.map(z=><tr key={z.unternehmen}><td>{z.rang??'ohne Rang (alphabetische Liste)'}</td><td>{z.unternehmen}</td><td>{state.neu.includes(z.unternehmen)?'neu':'vorhanden'}</td></tr>)}</tbody></table>
      <input type="hidden" name="vorschau" value={JSON.stringify(state.eintraege)}/>
      <input type="hidden" name="reihenfolge" value={state.reihenfolge?'ja':'nein'}/>
      {geaendert&&<p>Angaben geändert. Bitte erneut Vorschau wählen.</p>}
      <button className="knopf" name="absicht" value="speichern" disabled={pending||geaendert}>Speichern</button>
    </>}
  </form>;
}
