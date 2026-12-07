export type FirmaStand = {status:string|null;status_grund:string|null;aktiv:boolean|null;careers_url?:string|null};

const DIAGNOSEN:Record<string,string>={
  nur_javascript:'Seite enthält nur JavaScript',
  kein_karriere_link:'kein Bewerbersystem auf der Karriereseite erkannt',
  mehrere_portale:'mehrere Bewerbersysteme, Zuordnung offen',
  andere_endung_ohne_stellen:'andere Domain erreichbar, keine Stellen gefunden',
  nicht_erreichbar:'Website nicht erreichbar',
  keine_website:'keine Website bekannt',
  claude_nicht_eindeutig:'Websuche ohne eindeutigen Treffer',
  websuche_treffer:'Karriereseite durch Websuche belegt, Einrichtung offen',
  anbieter_phenom:'Bewerbersystem Phenom erkannt, Einrichtung offen',
  anbieter_radancy:'Bewerbersystem Radancy erkannt, noch kein Adapter',
  anbieter_workday:'Bewerbersystem Workday erkannt, Abruf bleibt gesperrt',
  anbieter_avature:'Bewerbersystem Avature erkannt, noch kein Adapter',
  anbieter_eightfold:'Bewerbersystem Eightfold erkannt, noch kein Adapter',
  anbieter_successfactors:'Bewerbersystem SuccessFactors erkannt, noch kein Adapter',
  anbieter_greenhouse:'Bewerbersystem Greenhouse erkannt, Kennung fehlt',
  anbieter_personio:'Bewerbersystem Personio erkannt, Kennung fehlt',
  anbieter_ashby:'Bewerbersystem Ashby erkannt, Kennung fehlt',
  anbieter_recruitee:'Bewerbersystem Recruitee erkannt, Kennung fehlt',
};

export function standText(firma:FirmaStand,diagnose:string|null):string {
  if(firma.aktiv||firma.status==='aktiv') return 'aktiv';
  const grund=firma.status_grund||'';
  if(grund==='keine Website bekannt') return grund;
  if(!grund&&firma.careers_url) return 'Karriereseite gefunden, wird eingerichtet';
  const text=diagnose?DIAGNOSEN[diagnose]:null;
  return [grund,text].filter(Boolean).join(' – ')||'noch nicht eingerichtet';
}
