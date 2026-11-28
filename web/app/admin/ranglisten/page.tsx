import { notFound } from 'next/navigation';
import { aktuellerNutzer } from '@/lib/nutzer';
import { createClient } from '@/lib/supabase/server';
import { quellSchluessel, rankingQuellUrl } from '@/lib/rankings';
import Formular from './formular';

export default async function Seite() {
  const n=await aktuellerNutzer(); if(!n?.admin) notFound();
  const sb=await createClient();
  const [{data},{data:ausgaben}]=await Promise.all([
    sb.from('stoebern_links').select('id,titel,url,geprueft_am').eq('art','einfuegen').order('reihenfolge'),
    sb.from('ranking_ausgaben').select('quelle_url')]);  // RLS: nur aktuelle Ausgaben, abgelaufene zählen nicht
  const eingetragen=new Set((ausgaben??[]).map(a=>quellSchluessel(a.quelle_url)));
  return <div className="stapel"><h1>Ranglisten</h1><h2>Liste von Hand einfügen</h2>
    {(data??[]).map(z=>{const url=rankingQuellUrl(z.url); if(!url) return null; const grau=eingetragen.has(quellSchluessel(url));
      return <p key={z.id} className={grau?'gedaempft':undefined}><a href={url} target="_blank" rel="noopener noreferrer" className={grau?'gedaempft':undefined}>{z.titel}</a> <small>{grau?'eingetragen · ':''}Stand: {z.geprueft_am}</small></p>;})}
    <p>Als Quell-Link genau die Adresse aus der Liste oben eintragen, dann wird sie nach dem Speichern grau. Nur Listen mit geklärter Nutzungserlaubnis einfügen. Text aus einer PDF-Datei kopieren und hier einfügen. Erst nach Prüfung der Vorschau speichern. Pro Liste werden höchstens die Plätze 1–200 übernommen.</p><Formular/></div>;
}
