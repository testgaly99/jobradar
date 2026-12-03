import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync, existsSync } from "node:fs";
import { fileURLToPath } from "node:url";

const web = new URL("../", import.meta.url);
test("reduziertes E5 hat lokale, zum Wortschatz passende Browser-Konfiguration", () => {
  const config = JSON.parse(readFileSync(new URL("public/modell/e5-small/config.json", web), "utf8"));
  const tokenizer = JSON.parse(readFileSync(new URL("public/modell/e5-small/tokenizer.json", web), "utf8"));
  const tokens = JSON.parse(readFileSync(new URL("public/modell/e5-small/tokenizer_config.json", web), "utf8"));
  assert.equal(config.model_type, "xlm-roberta");
  assert.equal(config.vocab_size, tokenizer.model.vocab.length + 1);
  assert.equal(tokens.tokenizer_class, "XLMRobertaTokenizer");
  assert.equal(tokens.model_max_length, 512);
});
test("PDF- und ONNX-Laufzeit stammen aus lokalen Paketen", async () => {
  await import("../scripts/cv-assets.mjs");
  for (const p of ["pdfjs/pdf.worker.min.mjs", "pdfjs/cmaps/Adobe-Japan1-UCS2.bcmap", "modell/onnx/ort-wasm-simd-threaded.wasm", "modell/onnx/ort-wasm-simd-threaded.mjs", "pdfjs/LICENSE", "modell/onnx/LICENSE"]) {
    assert.ok(existsSync(fileURLToPath(new URL("public/" + p, web))), p);
  }
});
