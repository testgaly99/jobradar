import type { NextConfig } from "next";
import { ROBOTS } from "./lib/oeffentlich";

const nextConfig: NextConfig = {
  // CV-Abgleich: Laufzeit ohne eingebettete WASM-Kopie; die WASM-Dateien kommen nur aus /modell/onnx (scripts/cv-assets.mjs).
  turbopack: { resolveAlias: { "onnxruntime-web/webgpu": "./node_modules/onnxruntime-web/dist/ort.webgpu.min.mjs" } },
  async headers() {
    return [{ source: "/:path*", headers: [{ key: "X-Robots-Tag", value: ROBOTS }] }];
  },
};

export default nextConfig;
