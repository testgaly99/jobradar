import type { NextConfig } from "next";
import { ROBOTS } from "./lib/oeffentlich";

const nextConfig: NextConfig = {
  // CV-Abgleich: Laufzeit ohne eingebettete WASM-Kopie; die WASM-Dateien kommen nur aus /modell/onnx (scripts/cv-assets.mjs).
  turbopack: { resolveAlias: { "onnxruntime-web/webgpu": "./node_modules/onnxruntime-web/dist/ort.webgpu.min.mjs" } },
  async headers() {
    return [{ source: "/:path*", headers: [
      { key: "X-Robots-Tag", value: ROBOTS },
      { key: "X-Frame-Options", value: "DENY" },
      { key: "Content-Security-Policy", value: "frame-ancestors 'none'; base-uri 'self'; object-src 'none'" },
      { key: "X-Content-Type-Options", value: "nosniff" },
      // Q625: bei "no-referrer" schickt Chrome für Formulare vor dem JS-Laden "Origin: null", Next lehnt die Server-Action dann ab.
      { key: "Referrer-Policy", value: "same-origin" },
    ] }];
  },
};

export default nextConfig;
