import { rankingStufenText, type RankingZuordnung } from "@/lib/rankings";

// Nur mit den bereits für angemeldete Nutzer geladenen Zuordnungen aufrufen.
export default function Ranglisten({ zuordnungen,kategorien=new Map(),bereich=[],einzelliste,admin=false }: { zuordnungen: RankingZuordnung[];kategorien?:Map<string,string>;bereich?:string[];einzelliste?:string;admin?:boolean }) {
  if(!admin) return null;
  if (!zuordnungen.length) return null;
  return (
    <ul className="ranglisten klein" aria-label="Ranglisten">
      {rankingStufenText(zuordnungen,kategorien,bereich,einzelliste).map(text=><li key={text}>{text}</li>)}
    </ul>
  );
}
