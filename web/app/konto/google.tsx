import { createClient } from '@/lib/supabase/server';
import { zeitDe } from '@/lib/bewerbung';
import { googleTrennen, mailsLoeschen } from './google-actions';
import { LoeschForm, SendeKnopf } from '../bewerbungen/knoepfe';
export default async function GoogleKonto({ergebnis}:{ergebnis?:string}) {
  const r=await (await createClient()).rpc('google_status');
  const z=r.data?.[0] as {google_email:string;status:string;letzter_lauf:string|null}|undefined;
  return <section className="abschnitt" aria-labelledby="google-titel"><h2 id="google-titel">Google (Gmail und Kalender)</h2>
    {ergebnis==='ok'&&<p role="status">Google ist verbunden.</p>}
    {ergebnis==='mails_geloescht'&&<p role="status">Gespeicherte Mails gelöscht.</p>}
    {ergebnis==='fehler'&&<p role="alert">Google konnte nicht verbunden oder geändert werden. Bitte versuche es erneut.</p>}
    {r.error?<p>Die Google-Verbindung ist noch nicht verfügbar.</p>:<>
      {!z?<p>Nicht verbunden</p>:<p>{z.status==='unterbrochen'?'Verbindung unterbrochen':`Verbunden mit ${z.google_email}`} · letzter Abgleich {z.letzter_lauf?zeitDe(z.letzter_lauf):'noch keiner'}</p>}
      {z?.status==='trennen'?<p>Wird beim nächsten Abgleich innerhalb einer Stunde getrennt. Sofort: <a href="https://myaccount.google.com/permissions" target="_blank" rel="noopener noreferrer">Zugriff bei Google entfernen</a>.</p>:<>
        {(!z||z.status==='unterbrochen')&&<><p><a className="knopf knopf-schmal" href="/api/google/start">{z?'Google neu verbinden':'Google verbinden'}</a></p><p className="klein gedaempft">Google zeigt „App nicht überprüft“ – das ist bei deiner eigenen App normal: „Erweitert“ → „Weiter zu jobradar“.</p></>}
        {z&&<form action={googleTrennen} aria-label="Google-Verbindung trennen"><SendeKnopf text="Trennen" klasse="knopf knopf-rand knopf-schmal"/></form>}
      </>}
      <p className="klein">Jobradar liest Bewerbungsmails und Termine im Hauptkalender. Es ändert nur den eigenen Kalender „Jobradar“. Für die Auswertung gehen erforderliche Mailauszüge an dein Claude-Abo. <a href="/datenschutz#google">Datenschutz und Löschung</a></p>
      <LoeschForm action={mailsLoeschen} frage="Alle in Jobradar gespeicherten Mails löschen? Die Originale in Gmail und deine Bewerbungen bleiben erhalten." text="Gespeicherte Mails löschen"/>
    </>}
  </section>;
}
