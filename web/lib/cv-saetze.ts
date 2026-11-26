// Häufige Abkürzungen bleiben im Satz, damit der ganze Beleg erhalten bleibt.
const SATZENDE = /(?<!\b(?:inkl|bzw|ca|ggf|evtl|Dr|Prof|Nr|z|u|d)\.|\b(?:z\.\s*B|u\.\s*a|d\.\s*h)\.)(?<=[.!?…]["'»”’)]?)\s+/iu;

export function saetze(text: string): string[] {
  return text.split(/[\r\n\u2028\u2029•▪◦‣●]+/u).flatMap((zeile) => zeile
    .trim()
    .replace(/^(?:[-*–—]|\d+[.)])\s+/u, "")
    .split(SATZENDE)
    .map((satz) => satz.trim())
    .filter((satz) => (satz.match(/[\p{L}\p{N}][\p{L}\p{N}\p{M}]*(?:['’.-][\p{L}\p{N}\p{M}]+)*/gu)?.length ?? 0) >= 3));
}
