import type { FeatureExtractionPipeline } from "@huggingface/transformers";

let modell: Promise<FeatureExtractionPipeline> | undefined;

async function ladeModell(): Promise<FeatureExtractionPipeline> {
  const { env, LogLevel, pipeline } = await import("@huggingface/transformers");
  env.allowRemoteModels = false;
  env.allowLocalModels = true;
  env.localModelPath = "/modell/";
  env.logLevel = LogLevel.NONE;
  env.useWasmCache = false;
  // Kein Cache API: sonst bliebe eine Login- oder Captive-Portal-Antwort (HTML, Status 200) dauerhaft als "Modell" gespeichert. Der normale HTTP-Cache gilt weiter.
  env.useBrowserCache = false;

  const wasm = env.backends.onnx.wasm;
  if (!wasm) throw new Error("WebAssembly-Modelllaufzeit fehlt");
  wasm.numThreads = 1;
  wasm.proxy = false;
  wasm.wasmPaths = {
    mjs: new URL("/modell/onnx/ort-wasm-simd-threaded.mjs", self.location.origin).href,
    wasm: new URL("/modell/onnx/ort-wasm-simd-threaded.wasm", self.location.origin).href,
  };

  // Die quantisierte Datei heißt bereits model.onnx und liegt im Modellordner selbst.
  return pipeline("feature-extraction", "e5-small", { device: "wasm", dtype: "fp32", subfolder: "", local_files_only: true });
}

export async function einbetten(texte: readonly string[], art: "query" | "passage"): Promise<number[][]> {
  if (!texte.length) return [];
  modell ??= ladeModell().catch((fehler: unknown) => {
    modell = undefined;
    throw fehler;
  });
  const extrahiere = await modell;
  const vektoren: number[][] = [];
  // Einzelne Sätze halten den Speicherbedarf klein und nutzen dieselbe Modellrechnung wie Python.
  for (const text of texte) {
    const ausgabe = await extrahiere(`${art}: ${text}`, { pooling: "mean", normalize: true });
    vektoren.push(Array.from(ausgabe.data as Float32Array));
  }
  return vektoren;
}

// Für normierte Vektoren entspricht das Skalarprodukt der Kosinusähnlichkeit.
export function aehnlichkeit(a: readonly number[], b: readonly number[]): number {
  return a.reduce((summe, wert, index) => summe + wert * b[index], 0);
}
