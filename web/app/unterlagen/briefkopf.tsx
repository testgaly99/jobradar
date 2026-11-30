"use client";
import { useActionState, useState } from "react";
import type { Briefkopf } from "@/lib/brief-datei";
import type {ProfilBriefkopf} from '@/lib/unterlagen';
import {fruehesterStart,type FristEinheit,type FristTermin} from '@/lib/bewerben';
import { SendeKnopf } from "../bewerbungen/knoepfe";
import { briefkopfSpeichern } from "./actions";

const FELDER: [keyof Briefkopf, string, string][] = [
  ["name", "Name", "text"], ["strasse", "Straße und Hausnummer", "text"], ["plz_ort", "PLZ und Ort", "text"],
  ["telefon", "Telefon", "tel"], ["email", "E-Mail", "email"], ["linkedin", "LinkedIn (optional)", "url"],
];

export function BriefkopfFormular({ kopf }: { kopf: ProfilBriefkopf | null }) {
  const [menge,setMenge]=useState(String(kopf?.kuendigung_menge??''));
  const [einheit,setEinheit]=useState<FristEinheit>(kopf?.kuendigung_einheit??'monate');
  const [termin,setTermin]=useState<FristTermin>(kopf?.kuendigung_termin??'beliebig');
  let start='';
  try {if(menge!==''||termin==='sofort')start=fruehesterStart(new Date(),termin==='sofort'?0:Number(menge),einheit,termin).toLocaleDateString('de-DE');}catch{}
  const [zustand, aktion] = useActionState<{ fehler?: string; ok?: boolean } | null, FormData>(async (_, f) => {
    const r = await briefkopfSpeichern(f);
    return r.fehler ? r : { ok: true };
  }, null);
  return (
    <form action={aktion} className="formular">
      {FELDER.map(([k, titel, typ]) => (
        <label key={k}>{titel}
          <input name={k} type={typ} defaultValue={kopf?.[k] ?? ""} required={k === "name"} maxLength={200} />
        </label>
      ))}
      <label>Gehaltswunsch (Euro brutto pro Jahr)<input name="gehalt_wunsch" inputMode="numeric" defaultValue={kopf?.gehalt_wunsch??''} placeholder="z. B. 85.000" /></label>
      <fieldset className="formular">
        <legend>Kündigungsfrist</legend>
        <label>Dauer<input name="kuendigung_menge" type="number" min="0" max="24" step="1" value={menge} onChange={e=>setMenge(e.target.value)} /></label>
        <label>Einheit<select aria-label="Einheit" name="kuendigung_einheit" value={einheit} onChange={e=>setEinheit(e.target.value as FristEinheit)}><option value="wochen">Wochen</option><option value="monate">Monate</option></select></label>
        <label>Endtermin<select aria-label="Endtermin" name="kuendigung_termin" value={termin} onChange={e=>setTermin(e.target.value as FristTermin)}><option value="beliebig">Beliebiger Tag</option><option value="monatsende">Monatsende</option><option value="quartalsende">Quartalsende</option><option value="sofort">Sofort verfügbar</option></select></label>
        {start&&<p role="status">Frühester Start heute gerechnet: {start}</p>}
      </fieldset>
      {zustand?.fehler && <p className="meldung fehler" role="alert">{zustand.fehler}</p>}
      {zustand?.ok && <p className="meldung" role="status">Gespeichert.</p>}
      <SendeKnopf text="Briefkopf speichern" warte="Speichere …" />
    </form>
  );
}
