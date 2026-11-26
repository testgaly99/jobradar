import { einbetten } from "../lib/cv-modell.ts";
import { abgleichImWorker, wichtigImWorker, type WorkerAnfrage } from "../lib/cv-worker.ts";

let warteschlange = Promise.resolve();
self.addEventListener("message", ({ data }: MessageEvent<WorkerAnfrage>) => {
  if (data?.art !== "abgleich" && data?.art !== "wichtig") return;
  warteschlange = warteschlange.then(async () => {
    const antwort = data.art === "abgleich" ? await abgleichImWorker(data, einbetten) : await wichtigImWorker(data, einbetten);
    self.postMessage(antwort);
  });
});
