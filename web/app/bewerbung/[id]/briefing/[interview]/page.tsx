import { notFound } from 'next/navigation';
import Link from 'next/link';
import { createClient } from '@/lib/supabase/server';
import { aktuellerNutzer } from '@/lib/nutzer';
import { istUuid, zeitDe } from '@/lib/bewerbung';
import { STATUS_LABEL, type Status } from '@/lib/bewerbung';
import { interviewNotiz } from './actions';
import { SendeKnopf } from '@/app/bewerbungen/knoepfe';
import { ladeAbgleich } from '@/app/cv-abgleich';
export default async function Briefing({params}:{params:Promise<{id:string;interview:string}>}) {
  const {id,interview}=await params,n=await aktuellerNutzer();
  if(!n?.admin||!istUuid(id)||!istUuid(interview))notFound();
  const sb=await createClient();
  const [a,i,b,e,runden]=await Promise.all([
    sb.from('applications').select('*').eq('id',id).eq('owner_id',n.id).maybeSingle(),
    sb.from('interviews').select('*').eq('id',interview).eq('application_id',id).eq('owner_id',n.id).maybeSingle(),
    sb.from('briefings').select('fragen').eq('interview_id',interview).eq('owner_id',n.id).maybeSingle(),
    sb.from('application_events').select('id,datum,neuer_status,notiz').eq('application_id',id).eq('owner_id',n.id).order('datum'),
    sb.from('interviews').select('id,datum,format,eindruck').eq('application_id',id).eq('owner_id',n.id).order('datum'),
  ]);
  if(!a.data||!i.data)notFound();
  const fragen=b.data?.fragen as {fragen?:unknown; eigene?:unknown}|undefined;
  const liste=(x:unknown)=>Array.isArray(x)?x.filter((s):s is string=>typeof s==='string'):[];
  // Lebenslauf und Stelle hängen nur von der Bewerbung ab: gleichzeitig laden.
  const [cv,job]=await Promise.all([
    a.data.cv_dokument_id?sb.from('documents').select('name').eq('id',a.data.cv_dokument_id).eq('owner_id',n.id).maybeSingle():null,
    a.data.job_id?sb.from('jobs').select('anforderungsliste,anforderungs_hash').eq('id',a.data.job_id).maybeSingle():null,
  ]);
  const ziel=job?.data??a.data;
  const abgleich=await ladeAbgleich(sb,a.data.job_id?{job_id:a.data.job_id}:{application_id:id},ziel.anforderungsliste,ziel.anforderungs_hash);
  return <div className="karte prosa"><p><Link href={`/bewerbung/${id}`}>← Zur Bewerbung</Link></p>
    <h1>Briefing: {a.data.firma}</h1><p>{a.data.titel}</p><p>{i.data.datum?zeitDe(i.data.datum):'Ohne Datum'} · {i.data.format}</p>
    {i.data.teilnehmer&&<p>Gesprächspartner: {i.data.teilnehmer}</p>}{cv?.data?.name&&<p>Ausgewählter Lebenslauf: {cv.data.name}</p>}
    {abgleich?.zustand==='fertig'&&<p>Empfohlener Lebenslauf: {abgleich.spalten.map(s=>s.cv.name).join(' · ')}</p>}
    <h2>Vorbereitungsfragen</h2>{liste(fragen?.fragen).length?<ol>{liste(fragen?.fragen).map((f,k)=><li key={k}>{f}</li>)}</ol>:<p>Die Vorbereitung wird in der nächsten Stunde erneut versucht.</p>}
    <h2>Eigene Fragen</h2><ol>{liste(fragen?.eigene).map((f,k)=><li key={k}>{f}</li>)}</ol>
    <h2>Bisherige Gespräche</h2><ul>{(runden.data??[]).map(r=><li key={r.id}>{r.datum?zeitDe(r.datum):'Ohne Datum'} · {r.format}{r.eindruck&&<p>{r.eindruck}</p>}</li>)}</ul>
    <h2>Verlauf</h2><ul>{(e.data??[]).map(ev=><li key={ev.id}>{zeitDe(ev.datum)} · {STATUS_LABEL[ev.neuer_status as Status]??''}{ev.notiz&&<p>{ev.notiz}</p>}</li>)}</ul>
    <form action={interviewNotiz.bind(null,id,interview)} className="formular"><label>Notizen zu dieser Runde<textarea name="eindruck" rows={5} maxLength={10000} defaultValue={i.data.eindruck??''}/></label><SendeKnopf text="Notiz speichern"/></form>
  </div>;
}
