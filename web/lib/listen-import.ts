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
// Tabellen mit mehreren Zeilen je Firma (z. B. Rang / Firma / Punktzahl / Branche). Der Rang steht vor oder nach dem
// Block; mittendrin sieht beides gleich aus, deshalb entscheiden Anfang und Ende. Bei Zweifel [] (dann Groq), nie raten.
export function leseBloecke(zeilen: string[]): Eintrag[] {
  const arten=zeilen.map(z=>/^\d{1,4}\.?$/.test(z)?'R':/^\d+[.,]\d+$/.test(z)?'D':/^[\d.,\s]+$/.test(z)?'N':'T');
  const raenge=arten.flatMap((a,i)=>a==='R'?[i]:[]);
  if(raenge.length<3) return [];
  const werte=raenge.map(i=>parseInt(zeilen[i],10));
  // Ränge steigen um 0 (Gleichstand) oder 1; sonst sind die Zahlen etwas anderes (z. B. Mitarbeiterzahlen)
  if(werte.slice(1).filter((w,i)=>w-werte[i]===0||w-werte[i]===1).length<(werte.length-1)*.9) return [];
  const mitte=raenge.slice(1).map((r,i)=>arten.slice(raenge[i]+1,r).join(''));
  const anzahl=new Map<string,number>(); for(const f of mitte) anzahl.set(f,(anzahl.get(f)??0)+1);
  const [form,haeufig]=[...anzahl].sort((a,b)=>b[1]-a[1])[0];
  if(!form.startsWith('T')||!form.includes('D')||haeufig<mitte.length*.8) return [];
  const vorneVoll=arten.slice(0,raenge[0]).join('').endsWith(form), hintenVoll=arten.slice(raenge.at(-1)!+1).join('').startsWith(form);
  // Ein ganzer Block vor Rang 1 kann nur zu Rang 1 gehören; ein Block am Ende ist dann ein abgeschnittener Eintrag ohne Rang
  if(vorneVoll===hintenVoll&&!(vorneVoll&&werte[0]===1)) return [];
  const danach=vorneVoll;
  return raenge.flatMap((r,i)=>{
    const start=danach?r-form.length:r+1;
    return arten.slice(start,start+form.length).join('')===form?[{rang:werte[i],firma:zeilen[start]}]:[];
  });
}
// Erst ab 10 Namen: ein kurzer Nachtrag ist sonst oft zufällig alphabetisch und verlöre seine Reihenfolge
const alphabetisch=(namen:string[])=>namen.length>=10 && namen.every((z,i)=>i===0||namen[i-1].localeCompare(z,'de',{sensitivity:'base'})<=0);
export async function leseListe(text: string, groq = erkenneListe, warten=(ms:number)=>new Promise<void>(r=>setTimeout(r,ms)), jetzt=()=>Date.now()): Promise<{eintraege:Eintrag[];hinweis:string|null;reihenfolge?:boolean}> {
  const start=jetzt();
  if(text.length>200000) return {eintraege:[],hinweis:'Bitte in kleineren Teilen einfügen.'};
  const bereinigt=text.replace(/<\/(?:tr|p|li|div)>|<br\s*\/?\s*>/gi,'\n').split(/\r?\n/).map(z=>htmlZuText(z)).filter(z=>z && !/ logo$|^\d{4}$|^[\d.,\s]+%$|^(?:[$€£]\s*[\d.,]+|[\d.,]+\s*[$€£])\s*(?:[MBKT]|Mio\.?|Mrd\.?)?$|^(?:Technology|Technologie|Finance|Finanzen|Industry|Industrie|Healthcare|Gesundheit|Software)\s+[\d.,\s]+$/i.test(z)).join('\n');
  const zeilen=bereinigt.split('\n');
  // Alphabetische Namenszeilen tragen keinen Rang: direkt übernehmen statt Groq (das nummeriert sonst selbst und scheitert an der Prüfung)
  const namen=alphabetisch(zeilen)&&new Set(zeilen).size===zeilen.length&&zeilen.every(z=>z.length<=200)?zeilen.map(firma=>({rang:null,firma})):[];
  const direkt=leseRangZeilen(bereinigt).length?leseRangZeilen(bereinigt):leseBloecke(zeilen).length?leseBloecke(zeilen):namen;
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
  let abbruch=false, tageslimit=false;
  for(const stueck of direkt.length?['']:stuecke) {
    let eintraege:Eintrag[]|null=direkt;
    if(!direkt.length) {
      // Nach 45 s kein neues Stück mehr: lieber Teilvorschau als Abbruch der ganzen Anfrage durch das Zeitlimit des Servers
      if(unique.size && jetzt()-start>45000) {abbruch=true;break;}
      try { eintraege=await groq(stueck); }
      catch(e) {
        if(e && typeof e==='object' && 'tageslimit' in e && e.tageslimit) {tageslimit=true;eintraege=null;}
        else if(e && typeof e==='object' && 'status' in e && e.status===429) {
          const ms='warteMs' in e && typeof e.warteMs==='number' && Number.isFinite(e.warteMs)?Math.max(0,Math.min(30000,e.warteMs)):1000;
          await warten(ms);
          try {eintraege=await groq(stueck);} catch(f) {eintraege=null; tageslimit=!!f&&typeof f==='object'&&'status' in f&&f.status===429;}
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
  if(!eintraege.length&&tageslimit) return {eintraege:[],hinweis:'Groq-Tageslimit erreicht: Der Text konnte nicht ausgewertet werden. Bitte morgen erneut versuchen oder Rang und Firma zeilenweise einfügen.'};
  if(!eintraege.length) return {eintraege:[],hinweis:'Keine verlässlichen Einträge erkannt. Bitte Rang und Firma zeilenweise einfügen.'};
  let reihenfolge=false;
  if(eintraege.every(z=>z.rang===null)) {
    if(!alphabetisch(eintraege.map(z=>z.firma))) {reihenfolge=true;eintraege=eintraege.map((z,i)=>({...z,rang:i+1}));}
  }
  return {eintraege,reihenfolge,hinweis:abbruch?`Nur ein Teil erkannt (${eintraege.length} Firmen). Bitte den Rest später erneut einfügen.`:null};
}
