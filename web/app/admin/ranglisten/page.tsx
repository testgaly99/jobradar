import { notFound } from 'next/navigation';
import { aktuellerNutzer } from '@/lib/nutzer';
import { createClient } from '@/lib/supabase/server';
import { quellSchluessel, rankingQuellUrl } from '@/lib/rankings';
import Formular from './formular';
import EinfuegenLink from './einfuegen-link';
import { KATEGORIEN } from '@/lib/listen-kategorien';

export default async function Seite({searchParams}:{searchParams:Promise<{link?:string}>}) {
  const params=await searchParams;
  const n=await aktuellerNutzer(); if(!n?.admin) notFound();
  const sb=await createClient();
  const [{data},{data:ausgaben}]=await Promise.all([
    sb.from('stoebern_links').select('id,titel,url,geprueft_am,kategorie,herausgeber').eq('art','einfuegen').order('reihenfolge').order('id'),
    sb.from('ranking_ausgaben').select('quelle_url')]);  // RLS: nur aktuelle Ausgaben, abgelaufene zählen nicht
  const eingetragen=new Set((ausgaben??[]).map(a=>quellSchluessel(a.quelle_url)));
  const gewaehlt=(data??[]).find(z=>String(z.id)===params.link);
  return <div className="stapel"><h1>Ranglisten</h1><h2>Liste von Hand einfügen</h2>
    {[...KATEGORIEN,'Ohne Kategorie'].map(k=>{
      const links=(data??[]).filter(z=>(z.kategorie??'Ohne Kategorie')===k).sort((a,b)=>Number(eingetragen.has(quellSchluessel(a.url)))-Number(eingetragen.has(quellSchluessel(b.url))));
      return !!links.length&&<section key={k}><h2>{k}</h2>{links.map(z=>{const url=rankingQuellUrl(z.url); if(!url) return null; const grau=eingetragen.has(quellSchluessel(url));
        return <p key={z.id} className={grau?'gedaempft eingetragen':undefined}><a href={url} target="_blank" rel="noopener noreferrer">{z.titel}</a> <small>{grau?'eingetragen · ':''}Stand: {z.geprueft_am}</small>{' '}<EinfuegenLink href={'?link='+z.id+'#listentext'} quelle={url}/></p>;})}</section>;
    })}
    <p>Listentext kopieren, Vorschau prüfen und speichern. Höchstens 200 Firmen je Liste.</p>
    {gewaehlt?<section id="listentext"><Formular key={gewaehlt.id} link={{id:gewaehlt.id,titel:gewaehlt.titel}}/></section>:<p>Wähle oben „Diese Liste einfügen“.</p>}</div>;
}
