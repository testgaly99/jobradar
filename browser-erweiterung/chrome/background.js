import { erstelleImporteur,appOrigin } from "./kern.mjs";
import {erstelleHelfer} from './helfer.mjs';

const importeur = erstelleImporteur(chrome);
const helfer=erstelleHelfer(chrome);
// Pending-Inhalte bleiben ausschließlich im Hintergrund, nicht im Webseiten-Speicher.
chrome.storage.session.setAccessLevel({ accessLevel: "TRUSTED_CONTEXTS" }).catch(() => {});
chrome.storage.local.setAccessLevel({ accessLevel: "TRUSTED_CONTEXTS" }).catch(() => {});
chrome.action.onClicked.addListener((tab) => { void importeur.starten(tab); });
chrome.tabs.onUpdated.addListener((tabId, info) => {
  if (info.status === "complete") {void importeur.fortsetzen(tabId).catch(() => {});void helfer.fortsetzen(tabId).catch(()=>{});}
});
chrome.tabs.onRemoved.addListener((tabId) => { void importeur.geschlossen(tabId).catch(() => {}); void helfer.geschlossen(tabId).catch(()=>{}); });
chrome.storage.onChanged.addListener((changes, area) => {
  if (area === "local" && changes.appOrigin) {void importeur.verwerfen().catch(() => {});void helfer.verwerfen().then(verbindeApp).catch(()=>{});}
});
async function verbindeApp(){
  await chrome.scripting.unregisterContentScripts({ids:['helfer-app']}).catch(()=>{});
  try{const origin=appOrigin((await chrome.storage.local.get('appOrigin')).appOrigin??'');
    await chrome.scripting.registerContentScripts([{id:'helfer-app',matches:[origin+'/*'],js:['danke.js','inhalt.js'],allFrames:false,runAt:'document_idle',persistAcrossSessions:false}]);
  }catch{/* Ohne gültige Verbindung bleibt die App-Brücke aus. */}
}
chrome.runtime.onInstalled.addListener(()=>{void verbindeApp();});
chrome.runtime.onStartup.addListener(()=>{void verbindeApp();});
void verbindeApp();
chrome.runtime.onMessage.addListener((m,sender,antwort)=>{
  if(!m||!['HELFER_HELLO','HELFER_START','HELFER_PAKET','HELFER_DATEI','HELFER_MELDUNG'].includes(m.art))return;
  const arbeite=async()=>{
    if(m.art==='HELFER_START')return helfer.uebernehmen(m.paket,sender);
    if(m.art==='HELFER_PAKET')return {paket:await helfer.paketFuer(sender)};
    if(m.art==='HELFER_DATEI')return helfer.datei(sender,m.index,m.offset);
    if(m.art==='HELFER_MELDUNG')return helfer.gemeldet(sender,m.ereignis,m.daten);
    const paket=await helfer.paketFuer(sender);if(paket)return {rolle:'ziel',paket};
    try{await helfer.appPruefen(sender);return {rolle:'app'};}catch{return {rolle:'keine'};}
  };
  arbeite().then(antwort,err=>antwort({fehler:err instanceof Error?err.message:'Ausfüllhilfe nicht verfügbar.'}));
  return true;
});
