import { createClient } from '@/lib/supabase/server';
import { aktuellerNutzer } from '@/lib/nutzer';
import { STATUS_LABEL, datumDe, zeitDe, type Status } from '@/lib/bewerbung';
import { aktuellerAutomatikWert, kannRueckgaengig, gmailLink, type Automatik } from '@/lib/automatik';
import { ladeAlle } from '@/lib/ki-stand';
import { domainsSpeichern, mailZuordnen, rueckgaengig } from './google-actions';
import { SendeKnopf } from '../../bewerbungen/knoepfe';
type Mail = {id:string;application_id:string|null;thread_id:string|null;von:string|null;betreff:string|null;datum:string|null;text:string|null};
type Aenderung = Automatik & {id:number;feld:string;quelle:string;erstellt:string;mail_id:string|null;nachher:Record<string,unknown>};
export default async function GoogleBewerbung({id,bewerbung,interviews}:{id:string;bewerbung:Record<string,unknown>;interviews:Record<string,unknown>[]}) {
  const n=await aktuellerNutzer();if(!n?.admin)return null;
  const sb=await createClient();
  let mails:Mail[],aenderungen:Aenderung[];
  try{
    [mails,aenderungen]=await Promise.all([
      ladeAlle<Mail>(async(von,bis)=>{const r=await sb.from('bewerbung_mails').select('id,application_id,thread_id,von,betreff,datum,text').eq('owner_id',n.id)
        .or(`application_id.eq.${id},and(application_id.is.null,kandidaten.cs.{${id}})`).order('datum',{ascending:false}).order('id').range(von,bis);if(r.error)throw r.error;return r.data;}),
      ladeAlle<Aenderung>(async(von,bis)=>{const r=await sb.from('automatik_aenderungen').select('*').eq('owner_id',n.id).eq('application_id',id).order('erstellt',{ascending:false}).order('id').range(von,bis);if(r.error)throw r.error;return r.data;}),
    ]);
  }catch{return null;}
  return <section className="karte block kein-druck" aria-labelledby="google-bewerbung"><h2 id="google-bewerbung">Mails und Automatik</h2>
    <details><summary>Firmen-Domains</summary><form action={domainsSpeichern.bind(null,id)} className="formular" aria-label="Firmen-Domains speichern">
      <label>Firmen-Domains, kommagetrennt<input name="firma_domains" defaultValue={Array.isArray(bewerbung.firma_domains)?bewerbung.firma_domains.join(', '):''} maxLength={12750} autoCapitalize="none" spellCheck={false} aria-describedby="domain-hilfe"/></label>
      <p className="klein" id="domain-hilfe">Zum Beispiel firma.example. Jobradar ergänzt Domains aus deinen Kontakten und zugeordneten Mails. Private Mailanbieter zählen nicht.</p><SendeKnopf text="Firmen-Domains speichern"/>
    </form></details>
    {aenderungen.length>0&&<><h3>Automatische Änderungen</h3><ul className="eintraege">{aenderungen.map(a=>{
      const mail=mails.find(m=>m.id===a.mail_id);
      const tag=(mail?.datum?datumDe(mail.datum.slice(0,10)):datumDe(a.erstellt.slice(0,10)));
      const von=a.quelle==='mail'?`Automatisch aus Mail vom ${tag}`:`Automatisch aus Kalender vom ${tag}`;
      const beschreibung=a.feld==='status'?`Status → ${STATUS_LABEL[a.nachher.status as Status]??String(a.nachher.status)}`:
        a.feld==='interview'?`Interview am ${typeof a.nachher.datum==='string'?zeitDe(a.nachher.datum):''}`:`Nächster Schritt: ${String(a.nachher.naechster_schritt??'')}`;
      const kann=kannRueckgaengig(a,aktuellerAutomatikWert(a,bewerbung,interviews));
      return <li key={a.id}><div>{von}: {beschreibung}<p className="klein">{a.rueckgaengig_am?'Rückgängig gemacht':!kann?'Inzwischen von dir geändert':''}</p></div>
        {kann&&<form action={rueckgaengig.bind(null,id,a.id)}><SendeKnopf text="Rückgängig" klasse="knopf knopf-rand knopf-schmal"/></form>}</li>;
    })}</ul></>}
    <h3>Mails</h3>{mails.length===0&&<p className="gedaempft">Noch keine Mails.</p>}
    {mails.map(m=><details key={m.id}><summary>{m.datum?zeitDe(m.datum):'Ohne Datum'} · {m.betreff||'Ohne Betreff'}</summary>
      <p className="klein">Von: {m.von}</p><pre className="snapshot umbruch">{m.text}</pre>
      {gmailLink(m.thread_id)&&<p><a href={gmailLink(m.thread_id)!} target="_blank" rel="noopener noreferrer">In Gmail öffnen</a></p>}
      {!m.application_id&&<><p>Diese Mail ist noch keiner Bewerbung zugeordnet.</p><form action={mailZuordnen.bind(null,id,m.id)}><SendeKnopf text="Mail dieser Bewerbung zuordnen" klasse="knopf knopf-rand knopf-schmal"/></form></>}
    </details>)}
  </section>;
}
