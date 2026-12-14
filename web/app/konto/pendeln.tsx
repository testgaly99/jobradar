'use client';
import { useEffect, useRef, useState } from 'react';
import { SendeKnopf } from '../bewerbungen/knoepfe';
import type { PendelStart } from '@/lib/pendel-daten';
import { pendelnSpeichern, pendelnDeaktivieren } from './pendel-actions';

type Haltestelle = { id: string; name: string; ort: string | null };

export default function Pendeln({ start }: { start: PendelStart | null }) {
  const [suche, setSuche] = useState('');
  const [treffer, setTreffer] = useState<Haltestelle[]>(start ? [{ id: start.haltestelle_id, name: start.haltestelle_name, ort: null }] : []);
  const [wahl, setWahl] = useState(start?.haltestelle_id ?? '');
  const [meldung, setMeldung] = useState('');
  const [laedt, setLaedt] = useState(false);
  const anfrage = useRef<AbortController | null>(null);
  useEffect(() => () => anfrage.current?.abort(), []);
  async function suchen(event: React.FormEvent) {
    event.preventDefault();
    anfrage.current?.abort();
    const controller = new AbortController(); anfrage.current = controller;
    setLaedt(true); setMeldung('');
    try {
      const r = await fetch('/api/haltestellen?q=' + encodeURIComponent(suche.trim()), { signal: controller.signal, cache: 'no-store' });
      const daten = await r.json();
      if (!r.ok) { setMeldung(typeof daten?.fehler === 'string' ? daten.fehler : 'Haltestellen konnten nicht geladen werden.'); return; }
      if (!Array.isArray(daten) || daten.some(t => !t || typeof t.id !== 'string' || typeof t.name !== 'string' || (t.ort !== null && typeof t.ort !== 'string'))) throw new Error('Ungültige Haltestellenantwort');
      setTreffer(daten); setWahl('');
      setMeldung(daten.length ? `${daten.length} Haltestellen gefunden. Bitte auswählen.` : 'Keine Haltestelle gefunden. Bitte Name oder Ort ergänzen.');
    } catch {
      if (!controller.signal.aborted) setMeldung('Haltestellen konnten nicht geladen werden. Bitte erneut versuchen.');
    } finally { if (!controller.signal.aborted) setLaedt(false); }
  }
  return <section className="abschnitt" aria-labelledby="pendeln-titel">
    <h2 id="pendeln-titel">Pendeln</h2>
    <p>Wähle deine Start-Haltestelle und den Fußweg dorthin. Eine Wohnadresse wird nicht benötigt.</p>
    <search><form className="formular" aria-label="Start-Haltestelle suchen" onSubmit={suchen}>
      <label>Haltestelle oder Ort<input name="q" type="search" value={suche} onChange={e => setSuche(e.target.value)} minLength={2} maxLength={80} required autoComplete="off" /></label>
      <button type="submit" className="knopf knopf-rand" disabled={laedt}>{laedt ? 'Wird gesucht…' : 'Haltestellen suchen'}</button>
    </form></search>
    {meldung && <p role="status">{meldung}</p>}
    <form className="formular" action={pendelnSpeichern} aria-label="Pendeln einstellen">
      <label>Start-Haltestelle<select aria-label="Start-Haltestelle" name="haltestelle_id" value={wahl} onChange={e => setWahl(e.target.value)} required>
        <option value="">Bitte auswählen</option>
        {treffer.map(t => <option key={t.id} value={t.id}>{t.name}{t.ort ? ` · ${t.ort}` : ''}</option>)}
      </select></label>
      <label>Fußweg zur Haltestelle (Minuten)<input name="fussweg_min" type="number" min={0} max={60} required defaultValue={start?.fussweg_min ?? 0} /></label>
      <SendeKnopf text="Pendeln speichern" klasse="knopf knopf-rand" />
    </form>
    {start && <form action={pendelnDeaktivieren}><button className="knopf knopf-leise">Pendeln deaktivieren</button></form>}
    <p className="gedaempft klein">Gerechnet für Dienstag, Ankunft bis 9:00; neue Werte ab der nächsten Nacht</p>
    {/* shortcut: aktuelles Jahr statt „Jahr des letzten Datenbezugs“ (Grenzen kommen alle 30 Tage neu, Abweichung nur Anfang Januar); bei Bedarf Bezugsjahr im Pendellauf speichern */}
    <p className="gedaempft klein">Orte der Haltestellen: Gemeindegrenzen © <a href="https://www.bkg.bund.de">BKG</a> ({new Date().getFullYear()}), <a href="https://www.govdata.de/dl-de/by-2-0">dl-de/by-2-0</a>, Datenquellen: <a href="https://sgx.geodatenzentrum.de/web_public/gdz/datenquellen/datenquellen_vg_nuts.pdf">BKG-Quellenliste</a>; Daten geändert (Zuordnung zu Haltestellen)</p>
  </section>;
}
