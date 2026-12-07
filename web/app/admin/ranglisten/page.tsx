import { notFound } from 'next/navigation';
import { aktuellerNutzer } from '@/lib/nutzer';
import { createClient } from '@/lib/supabase/server';
import { quellSchluessel, rankingQuellUrl } from '@/lib/rankings';
import Formular from './formular';
import EinfuegenLink from './einfuegen-link';
import { KATEGORIEN } from '@/lib/listen-kategorien';
import { markierung } from '@/lib/linksammlung';
import FirmenStand from './firmen-stand';

export default async function Seite({searchParams}:{searchParams:Promise<{link?:string}>}) {
  const params=await searchParams;
  const n=await aktuellerNutzer(); if(!n?.admin) notFound();
  const sb=await createClient();
  const [ergebnis,{data:ausgaben},{data:listen}]=await Promise.all([
    sb.from('stoebern_links').select('id,titel,url,geprueft_am,kategorie,herausgeber,neue_ausgabe_seit,neue_ausgabe_jahr').eq('art','einfuegen').order('reihenfolge').order('id'),
    sb.from('ranking_ausgaben').select('id,jahr,quelle_url,liste_id,veroeffentlicht_am'), // RLS: nur aktuelle Ausgaben
    sb.from('ranking_listen').select('id,name')]);
  let {data}=ergebnis;
  if(ergebnis.error && ['42703','PGRST204'].includes(ergebnis.error.code)) {
    const alt=await sb.from('stoebern_links').select('id,titel,url,geprueft_am,kategorie,herausgeber').eq('art','einfuegen').order('reihenfolge').order('id');
    data=alt.data?.map(z=>({...z,neue_ausgabe_seit:null,neue_ausgabe_jahr:null}))??null;
  }
  const zeilen=(data??[]).map(z=>({...z,markierung:markierung({...z,neue_ausgabe_seit:z.neue_ausgabe_seit??null,neue_ausgabe_jahr:z.neue_ausgabe_jahr??null},ausgaben??[])}));
  const eingetragen=new Set((ausgaben??[]).map(a=>quellSchluessel(a.quelle_url)));
  const gewaehlt=zeilen.find(z=>String(z.id)===params.link);
  return <div className="stapel"><h1>Ranglisten</h1><h2>Liste von Hand einfügen</h2>
    {[...KATEGORIEN,'Ohne Kategorie'].map(k=>{
      const links=zeilen.filter(z=>(z.kategorie??'Ohne Kategorie')===k).sort((a,b)=>Number(!!b.markierung)-Number(!!a.markierung)||Number(eingetragen.has(quellSchluessel(a.url)))-Number(eingetragen.has(quellSchluessel(b.url))));
      return !!links.length&&<section key={k}><h2>{k}</h2>{links.map(z=>{const url=rankingQuellUrl(z.url); if(!url) return null; const grau=!z.markierung&&eingetragen.has(quellSchluessel(url));
        return <p key={z.id} className={z.markierung?'neue-ausgabe':grau?'gedaempft eingetragen':undefined}><a href={url} target="_blank" rel="noopener noreferrer">{z.titel}</a> <small>Stand: {z.geprueft_am}</small>{' '}{z.markierung&&<strong>Neue Ausgabe – eintragen{z.markierung==='unsicher'?' (Jahr unklar)':''} </strong>}{grau?'✓ eingetragen':<EinfuegenLink href={'?link='+z.id+'#listentext'} quelle={url}/>}</p>;})}</section>;
    })}
    <p>Listentext kopieren, Vorschau prüfen und speichern. Höchstens 200 Firmen je Liste.</p>
    {gewaehlt?<section id="listentext"><Formular key={gewaehlt.id} link={{id:gewaehlt.id,titel:gewaehlt.titel}}/></section>:<p>Wähle oben „Diese Liste einfügen“.</p>}
    <FirmenStand ausgaben={(ausgaben??[]).map(a=>({id:a.id,jahr:a.jahr,name:listen?.find(l=>l.id===a.liste_id)?.name??'Rangliste'}))}/>
  </div>;
}
