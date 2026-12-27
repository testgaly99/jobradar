'use client';
import {useState} from 'react';
import {useRouter} from 'next/navigation';
import {datumDe} from '@/lib/bewerbung';

export type KontoMerker={host:string;email:string|null;angelegt_am:string};
export function Konten({konten,fehler}:{konten:KontoMerker[];fehler:boolean}){
  const router=useRouter(),[meldung,setMeldung]=useState(''),[laeuft,setLaeuft]=useState(false);
  async function senden(host:string,email?:string){
    setLaeuft(true);setMeldung('');
    try{
      const r=await fetch('/api/bewerberkonten'+(email===undefined?'?host='+encodeURIComponent(host):''),{
        method:email===undefined?'DELETE':'POST',headers:{'Content-Type':'application/json'},
        ...(email===undefined?{}:{body:JSON.stringify({host,email,quelle:'hand'})}),
      });
      const d=await r.json();if(!r.ok)throw Error(d.fehler||'Konto-Merker konnte nicht gespeichert werden.');
      router.refresh();setMeldung(email===undefined?'Konto-Merker gelöscht.':'Konto-Merker gespeichert.');
    }catch(e){setMeldung(e instanceof Error?e.message:'Das hat nicht geklappt.');}finally{setLaeuft(false);}
  }
  return <section aria-labelledby="konten-titel">
    <h2 id="konten-titel">Konten auf Karriereseiten</h2>
    <p className="gedaempft klein">Merkt nur Hostname und E-Mail. Passwörter bleiben in deinem Passwort-Manager.</p>
    {fehler?<p className="meldung fehler" role="alert">Konto-Merker konnten nicht geladen werden.</p>:<ul className="eintraege">{konten.map(k=><li key={k.host}><div><strong>{k.host}</strong><p>{k.email??'Keine E-Mail hinterlegt'} · seit {datumDe(k.angelegt_am)}</p></div><button type="button" disabled={laeuft} className="knopf knopf-rand knopf-schmal" onClick={()=>{if(confirm(`Konto-Merker für ${k.host} löschen?`))void senden(k.host);}}>Konto-Merker für {k.host} löschen</button></li>)}</ul>}
    {!fehler&&!konten.length&&<p className="gedaempft">Noch keine Konto-Merker.</p>}
    <form className="formular" onSubmit={e=>{e.preventDefault();const f=new FormData(e.currentTarget);void senden(String(f.get('host')??''),String(f.get('email')??''));}}>
      <label>Hostname der Karriereseite<input name="host" required maxLength={253} placeholder="karriere.beispiel.de" /></label>
      <label>E-Mail für dieses Konto<input name="email" type="email" maxLength={254} /></label>
      <button className="knopf knopf-rand" disabled={laeuft}>Konto hinzufügen</button>
    </form>
    {meldung&&<p className="meldung" role="status">{meldung}</p>}
  </section>;
}
