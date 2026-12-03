import { test } from "node:test";
import assert from "node:assert/strict";
import pdfMake from "pdfmake/build/pdfmake.js";
import { Document, Packer, Paragraph } from "docx";
import { createHash } from "node:crypto";
import { createRequire } from "node:module";
import { CV_TEXT_LEER, saetze, textAusDatei } from "../lib/cv-text.ts";
import { cvTextBereinigen } from "../lib/cv-ergebnis.ts";
import einwilligungen from "../lib/cv-einwilligung.json" with { type: "json" };
import { laden } from "./attrappe-helfer.ts";

test("CV-Belege trennen Sätze und Stichpunkte und bleiben wörtlich erhalten", () => {
  const text = "  Leitung im Außendienst. Führung von fünf Teams!\r\n- Überwachte Budgets für Österreich\n" +
    "• Konzipierte  neue Abläufe • Öffnete neue Märkte\nBeruflicher Werdegang\n… – …";
  const belege = saetze(text);
  assert.deepEqual(belege, [
    "Leitung im Außendienst.", "Führung von fünf Teams!", "Überwachte Budgets für Österreich",
    "Konzipierte  neue Abläufe", "Öffnete neue Märkte",
  ]);
  assert.ok(belege.every((beleg) => text.includes(beleg)));
});

test("CV-Belege behalten deutsche Abkürzungen mitten im Satz", () => {
  const erster = "Projektleitung inkl. Führung von fünf Teams.";
  const zweiter = "Unterstützte z. B. neue Führungsgruppen.";
  const dritter = "Einführung u. a. moderner Prozesse";
  assert.deepEqual(saetze(`${erster} ${zweiter}\n- ${dritter}`), [erster, zweiter, dritter]);
});

test("Leerer CV-Text hat keine Belege und einen Hinweis für die Vorschau", () => {
  assert.deepEqual(saetze(" \r\n"), []);
  assert.equal(CV_TEXT_LEER, "Kein Text erkannt – bitte in der Vorschau einfügen");
});

test("Manuell geleerter CV-Text bleibt eine Korrektur, ein Scan bleibt leer", async () => {
  const uid = "eigener-nutzer";
  const id = "eigener-lebenslauf";
  const geschrieben: [string, string, boolean][] = [];
  const sb = {
    auth: { getClaims: () => ({ data: { claims: { sub: uid } } }) },
    from(tabelle: string) {
      if (tabelle === "cv_texte") return {
        upsert: (zeile: { text: string; herkunft: string }, optionen: { ignoreDuplicates: boolean }) => {
          geschrieben.push([zeile.text, zeile.herkunft, optionen.ignoreDuplicates]);
          return { error: null };
        },
      };
      const q = {
        select: () => q,
        eq: () => q,
        maybeSingle: () => ({ data: tabelle === "documents" ? { id } : { fassung: einwilligungen.admin.fassung } }),
      };
      return q;
    },
  };
  const cvTextSpeichern: typeof import("../app/unterlagen/actions.ts").cvTextSpeichern = laden("../app/unterlagen/actions.ts", {
    "next/navigation": {}, "next/cache": { revalidatePath() {} },
    "@/lib/dokumente": {}, "@/lib/unterlagen": {}, "@/lib/cv-ergebnis": { cvTextBereinigen },
    "node:crypto": { createHash }, "@/lib/supabase/server": { createClient: () => sb },
    "@/lib/nutzer": { aktuellerNutzer: () => ({ id: uid, admin: true }) },
    "@/lib/cv-einwilligung.json": { default: einwilligungen },
  }).cvTextSpeichern;
  const vorschau = new FormData();
  vorschau.set("text", " \r\n");
  await cvTextSpeichern(id, vorschau);
  await cvTextSpeichern(id, vorschau, "leer");
  assert.deepEqual(geschrieben, [["", "korrigiert", false], ["", "leer", true]]);
});

test("Nicht unterstütztes Format und beschädigter CV ergeben leeren Text", async () => {
  assert.equal(await textAusDatei(new File(["Erfahrung in Vertrieb"], "CV.txt")), "");
  assert.equal(await textAusDatei(new File(["kein Word-Dokument"], "CV.docx")), "");
});

test("Word: Text aus Absätzen lesen", async () => {
  const absaetze = ["Führung von mehreren Teams", "Überwachung großer Budgets"];
  const dokument = new Document({ sections: [{ children: absaetze.map((text) => new Paragraph(text)) }] });
  const datei = new File([await Packer.toArrayBuffer(dokument)], "CV.DOCX");
  assert.equal(await textAusDatei(datei), absaetze.join("\n\n"));
});

test("PDF: Text und Ligaturen bewahren, Seiten trennen und Bildseiten überspringen", async () => {
  const pixel = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADElEQVR4nGNgYGAAAAAEAAH2FzhVAAAAAElFTkSuQmCC";
  pdfMake.addFontContainer(createRequire(import.meta.url)("pdfmake/build/fonts/Roboto.js"));
  const pdf = async (content: unknown[]) =>
    new File([new Uint8Array(await pdfMake.createPdf({ content }).getBuffer())], "CV.pdf");
  const erste = "Proﬁl in der Teamführung";
  const zweite = "Überwachung großer Budgets";
  assert.equal(await textAusDatei(await pdf([erste, { text: zweite, pageBreak: "before" }])), `${erste}\n${zweite}`);
  assert.equal(await textAusDatei(await pdf([{ image: pixel, width: 10 }])), "");
});
