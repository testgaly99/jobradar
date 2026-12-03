import { rankingKategorien, rankingStufenText, type RankingZuordnung } from "@/lib/rankings";

// Nur mit den bereits für angemeldete Nutzer geladenen Zuordnungen aufrufen. Admins sehen Stufen, alle anderen nur Kategorien.
export default function Ranglisten({ zuordnungen,kategorien=new Map(),bereich=[],einzelliste,admin=false }: { zuordnungen: RankingZuordnung[];kategorien?:Map<string,string>;bereich?:string[];einzelliste?:string;admin?:boolean }) {
  const texte=admin?rankingStufenText(zuordnungen,kategorien,bereich,einzelliste):rankingKategorien(zuordnungen,kategorien);
  if (!texte.length) return null;
  return (
    <ul className="ranglisten klein" aria-label="Ranglisten">
      {texte.map(text=><li key={text}>{text}</li>)}
    </ul>
  );
}
