import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const lies = (p: string) => readFileSync(new URL("../app/" + p, import.meta.url), "utf8");

test("Seitenfenster fragt auf jedem Weg nach, bevor es ungespeicherte Eingaben verwirft", () => {
  const f = lies("bewerbungen/fenster.tsx"), u = lies("bewerbung/[id]/ungespeichert.tsx");
  assert.equal(f.match(/router\.back\(\)/g)?.length, 1); // nur hinter der Rückfrage
  assert.match(f, /dispatchEvent\(new Event\("bewerbung-verlassen", \{ cancelable: true \}\)\)/);
  for (const weg of [/onCancel=\{\(e\) => \{ if \(e\.cancelable\) \{ e\.preventDefault\(\); zu\(\); \} \}\}/, /onClose=/, /e\.target === e\.currentTarget\) zu\(\)/, /onClick=\{zu\}/]) assert.match(f, weg);
  assert.match(u, /document\.addEventListener\("bewerbung-verlassen", schliessen\)/);
  assert.match(u, /document\.removeEventListener\("bewerbung-verlassen", schliessen\)/);
});

test("Löschen mit Verlust fragt nach und nennt den Eintrag", () => {
  const konto = lies("konto/page.tsx"), stellen = lies("stellen/page.tsx");
  for (const [seite, aktion] of [[konto, "zusatzfirmaEntfernen"], [konto, "synonymgruppeLoeschen"], [konto, "sucheLoeschen"], [stellen, "sucheLoeschen"]])
    assert.match(seite, new RegExp(`<LoeschForm action=\\{${aktion}\\.bind\\([^>]*frage=[^>]*label=`), aktion);
  assert.match(lies("unterlagen/konten.tsx"), /if\(confirm\([^)]*\)\)void senden\(k\.host\)/);
});

test("Entfernen-Knöpfe ohne Rückfrage nennen ihren Eintrag und sperren sich beim Senden", () => {
  const konto = lies("konto/page.tsx");
  assert.match(konto, /<SendeKnopf text="Entfernen" klasse="knopf knopf-leise" label=\{`\$\{f\.unternehmen\} entfernen`\}/);
  assert.match(konto, /<SendeKnopf text="Entfernen" klasse="knopf knopf-leise" label=\{`\$\{w\.begriff\} entfernen`\}/);
  assert.doesNotMatch(konto, /<button className="knopf knopf-leise">Entfernen/);
});

test("Kontaktfelder schlagen keine eigenen Daten vor, Versionsdatum ist der Berliner Tag", () => {
  const inhalt = lies("bewerbung/[id]/inhalt.tsx");
  const felder = inhalt.slice(inhalt.indexOf("function PersonFelder"), inhalt.indexOf("// Gemeinsamer Inhalt"));
  assert.equal(felder.match(/<input /g)?.length, felder.match(/autoComplete="off"/g)?.length);
  const upload = lies("unterlagen/upload.tsx");
  assert.doesNotMatch(upload, /toISOString/);
  assert.match(upload, /timeZone: "Europe\/Berlin"/);
});
