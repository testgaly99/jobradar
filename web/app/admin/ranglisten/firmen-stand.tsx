import 'server-only';
import { createAdminClient } from '@/lib/supabase/admin';
import { standText, type FirmaStand } from '@/lib/firmen-stand';

type Ausgabe={id:string;name:string;jahr:number};

// Nur von der bereits admin-geprüften Ranglistenseite aufgerufen.
export default async function FirmenStand({ausgaben}:{ausgaben:Ausgabe[]}) {
  if(!ausgaben.length) return null;
  const sb=createAdminClient();
  const zuordnungen:{ausgabe_id:string;unternehmen:string}[]=[];
  const firmen=new Map<string,FirmaStand>();
  const diagnosen=new Map<string,string>();
  const fehler=<p role="status">Firmenstand konnte nicht geladen werden.</p>;
  for(let i=0;i<ausgaben.length;i+=40) {
    for(let von=0;;von+=1000) {
      const {data,error}=await sb.from('ranking_firmen').select('ausgabe_id,unternehmen')
        .in('ausgabe_id',ausgaben.slice(i,i+40).map(a=>a.id)).order('ausgabe_id').order('unternehmen').range(von,von+999);
      if(error) return fehler;
      zuordnungen.push(...data??[]);
      if((data??[]).length<1000) break;
    }
  }
  const namen=[...new Set(zuordnungen.map(z=>z.unternehmen))];
  // Pakete zu 40 Namen, je 5 Pakete gleichzeitig (K5: vorher ~38 Runden nacheinander).
  const pakete=Array.from({length:Math.ceil(namen.length/40)},(_,k)=>namen.slice(k*40,k*40+40));
  for(let g=0;g<pakete.length;g+=5) {
    const runde=await Promise.all(pakete.slice(g,g+5).map(paket=>Promise.all([
      sb.from('companies').select('name,status,status_grund,aktiv,careers_url').in('name',paket),
      sb.from('firmen_diagnose').select('name,diagnose').in('name',paket),
    ])));
    for(const [f,d] of runde) {
      if(f.error||(d.error&&!['42P01','PGRST205'].includes(d.error.code))) return fehler;
      for(const z of f.data??[]) firmen.set(z.name,z);
      for(const z of d.data??[]) diagnosen.set(z.name,z.diagnose);
    }
  }
  return <section aria-labelledby="firmenstand"><h2 id="firmenstand">Firmenstand je Ausgabe</h2>
    {ausgaben.map(a=>{
      const zeilen=zuordnungen.filter(z=>z.ausgabe_id===a.id);
      const aktiv=zeilen.filter(z=>{const f=firmen.get(z.unternehmen);return f?.aktiv||f?.status==='aktiv';}).length;
      return <details key={a.id}><summary>{a.name} – Ausgabe {a.jahr}: {aktiv} von {zeilen.length} aktiv</summary>
        {zeilen.length?<ul>{zeilen.map(z=>{const f=firmen.get(z.unternehmen);return <li key={z.unternehmen}>
          <strong>{z.unternehmen}</strong> – {f?standText(f,diagnosen.get(z.unternehmen)??null):'Firmenstand unbekannt'}
        </li>;})}</ul>:<p>Keine Firmen eingetragen.</p>}
      </details>;
    })}
  </section>;
}
