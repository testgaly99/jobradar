// Ausschließlich lokale Kopien aus fest installierten Paketen; kein CDN zur Laufzeit.
import { copyFile, cp, mkdir } from "node:fs/promises";
const web = new URL("../", import.meta.url);
for (const [quelle, ziel] of [
  ["node_modules/pdfjs-dist/legacy/build/pdf.worker.min.mjs", "public/pdfjs/pdf.worker.min.mjs"],
  ["node_modules/pdfjs-dist/LICENSE", "public/pdfjs/LICENSE"],
  ["node_modules/onnxruntime-web/dist/ort-wasm-simd-threaded.mjs", "public/modell/onnx/ort-wasm-simd-threaded.mjs"],
  ["node_modules/onnxruntime-web/dist/ort-wasm-simd-threaded.wasm", "public/modell/onnx/ort-wasm-simd-threaded.wasm"],
  ["scripts/lizenzen/onnxruntime.txt", "public/modell/onnx/LICENSE"],
]) {
  await mkdir(new URL(".", new URL(ziel, web)), { recursive: true });
  await copyFile(new URL(quelle, web), new URL(ziel, web));
}
await cp(new URL("node_modules/pdfjs-dist/cmaps/", web), new URL("public/pdfjs/cmaps/", web), { recursive: true });
