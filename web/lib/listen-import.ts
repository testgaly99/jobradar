import { htmlZuText, normFirma } from './link-import.ts';
import { erkenneListe } from './groq-kern.ts';
export type Eintrag = { rang: number | null; firma: string };

export function leseRangZeilen(text: string): Eintrag[] {
  const zeilen = text.replace(/<\/(?:tr|p|li|div)>|<br\s*\/?\s*>/gi,'\n').split(/\r?\n/).map(z=>htmlZuText(z)).filter(Boolean);
  const result: Eintrag[] = [];
  for (const zeile of zeilen) {
    const m = zeile.match(/^(?:Platz\s+|#)?(\d{1,6})(?:[.):]\s*|\s+)(.+)$/i);
    if(m && Number(m[1])>0) result.push({rang:Number(m[1]),firma:m[2].trim()});
  }
  return zeilen.length && result.length/zeilen.length>=.8 ? result : [];
}
export async function leseListe(text: string, groq = erkenneListe, warten=(ms:number)=>new Promise<void>(r=>setTimeout(r,ms)), jetzt=()=>Date.now()): Promise<{eintraege:Eintrag[];hinweis:string|null;reihenfolge?:boolean}> {
  const start=jetzt();
  if(text.length>200000) return {eintraege:[],hinweis:'Bitte in kleineren Teilen einfügen.'};
  const bereinigt=text.replace(/<\/(?:tr|p|li|div)>|<br\s*\/?\s*>/gi,'\n').split(/\r?\n/).map(z=>htmlZuText(z)).filter(z=>z && !/ logo$|^\d{4}$|^[\d.,\s]+%$|^(?:[$€£]\s*[\d.,]+|[\d.,]+\s*[$€£])\s*(?:[MBKT]|Mio\.?|Mrd\.?)?$|^(?:Technology|Technologie|Finance|Finanzen|Industry|Industrie|Healthcare|Gesundheit|Software)\s+[\d.,\s]+$/i.test(z)).join('\n');
  const direkt=leseRangZeilen(bereinigt);
  const stuecke:string[]=[];
  let teil='';
  for(const zeile of bereinigt.split('\n')) {
    if(teil.length+zeile.length+1>6000 && teil) {stuecke.push(teil); teil='';}
    let rest=zeile;
    while(rest.length>6000) {stuecke.push(rest.slice(0,6000)); rest=rest.slice(6000);}
    teil+=(teil?'\n':'')+rest;
  }
  if(teil) stuecke.push(teil);
  const unique=new Map<string,Eintrag>();
  let abbruch=false;
  for(const stueck of direkt.length?['']:stuecke) {
    let eintraege:Eintrag[]|null=direkt;
    if(!direkt.length) {
      // Nach 45 s kein neues Stück mehr: lieber Teilvorschau als Abbruch der ganzen Anfrage durch das Zeitlimit des Servers
      if(unique.size && jetzt()-start>45000) {abbruch=true;break;}
      try { eintraege=await groq(stueck); }
      catch(e) {
        if(e && typeof e==='object' && 'status' in e && e.status===429) {
          const ms='warteMs' in e && typeof e.warteMs==='number' && Number.isFinite(e.warteMs)?Math.max(0,Math.min(30000,e.warteMs)):1000;
          await warten(ms);
          try {eintraege=await groq(stueck);} catch {eintraege=null;}
        } else eintraege=null;
      }
    }
    if(!eintraege) {abbruch=true;break;}
    for(const z of eintraege) {
    if(typeof z.firma!=='string'||!z.firma.trim()||z.firma.length>200|| (z.rang!==null && (!Number.isSafeInteger(z.rang)||z.rang<1)))
      return {eintraege:[],hinweis:'Ungültige Einträge erkannt. Bitte den Text prüfen.'};
    if(z.rang!==null&&z.rang>200) continue;
    const key=normFirma(z.firma)||z.firma.toLowerCase(); const alt=unique.get(key);
    if(alt&&alt.firma.toLowerCase()!==z.firma.trim().toLowerCase()) return {eintraege:[],hinweis:'Mehrdeutige Firmennamen mit unterschiedlichen Schreibweisen oder Rechtsformen. Bitte die Quelle und exakten Firmennamen prüfen.'};
    if(!alt || (z.rang??Infinity)<(alt.rang??Infinity)) unique.set(key,{rang:z.rang,firma:z.firma.trim()});
    if(unique.size>=200) break;
    }
    if(unique.size>=200) break;
  }
  let eintraege=[...unique.values()].filter(z=>z.rang===null||z.rang<=200).slice(0,200);
  if(!eintraege.length) return {eintraege:[],hinweis:'Keine verlässlichen Einträge erkannt. Bitte Rang und Firma zeilenweise einfügen.'};
  let reihenfolge=false;
  if(eintraege.every(z=>z.rang===null)) {
    // Erst ab 10 Namen: ein kurzer Nachtrag ist sonst oft zufällig alphabetisch und verlöre seine Reihenfolge
    const alphabetisch=eintraege.length>=10 && eintraege.every((z,i)=>i===0||eintraege[i-1].firma.localeCompare(z.firma,'de',{sensitivity:'base'})<=0);
    if(!alphabetisch) {reihenfolge=true;eintraege=eintraege.map((z,i)=>({...z,rang:i+1}));}
  }
  return {eintraege,reihenfolge,hinweis:abbruch?`Nur ein Teil erkannt (${eintraege.length} Firmen). Bitte den Rest später erneut einfügen.`:null};
}
