import { textAusDocx } from "./brief-datei.ts";
export { saetze } from "./cv-saetze.ts";

export const CV_TEXT_LEER = "Kein Text erkannt – bitte in der Vorschau einfügen";

async function textAusPdf(datei: File): Promise<string> {
  const { getDocument, GlobalWorkerOptions, VerbosityLevel } = await import("pdfjs-dist/legacy/build/pdf.mjs");
  const imBrowser = typeof window !== "undefined";
  if (imBrowser) GlobalWorkerOptions.workerSrc = "/pdfjs/pdf.worker.min.mjs";
  const auftrag = getDocument({
    data: await datei.arrayBuffer(), useWasm: false, verbosity: VerbosityLevel.ERRORS,
    cMapUrl: imBrowser ? "/pdfjs/cmaps/" : undefined, cMapPacked: true,
  });
  try {
    const dokument = await auftrag.promise;
    const seiten: string[] = [];
    for (let nr = 1; nr <= dokument.numPages; nr++) {
      const seite = await dokument.getPage(nr);
      const { items } = await seite.getTextContent({ disableNormalization: true });
      seiten.push(items.map((item) => "str" in item ? item.str + (item.hasEOL ? "\n" : "") : "").join("").trim());
    }
    return seiten.join("\n").trim();
  } finally {
    await auftrag.destroy();
  }
}

export async function textAusDatei(datei: File): Promise<string> {
  const name = datei.name.toLowerCase();
  try {
    if (name.endsWith(".pdf")) return await textAusPdf(datei);
    if (name.endsWith(".docx")) return await textAusDocx(await datei.arrayBuffer());
  } catch {
    // Die Datei bleibt gespeichert. In der Vorschau kann der Text eingefügt werden.
  }
  return "";
}
