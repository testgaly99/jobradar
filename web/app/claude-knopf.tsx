"use client";
import { useState } from "react";

export default function ClaudeKnopf({ text, label, disabled = false }: { text: string; label: string; disabled?: boolean }) {
  const [kopiert, setKopiert] = useState(false);
  const [fehler, setFehler] = useState(false);
  async function kopieren() {
    setKopiert(false); setFehler(false);
    try { await navigator.clipboard.writeText(text); setKopiert(true); }
    catch { setFehler(true); }
  }
  return <span>
    <button className="knopf knopf-rand knopf-schmal" type="button" disabled={disabled} onClick={kopieren}>{label}</button>
    {kopiert && <span role="status"> Auftrag kopiert – <a href="https://claude.ai/new" target="_blank" rel="noopener noreferrer">Claude öffnen ↗</a> und mit Strg+V einfügen. Vor dem Senden prüfen.</span>}
    {fehler && <span role="alert"> Der Auftrag konnte nicht kopiert werden. Bitte Zwischenablage im Browser erlauben und erneut versuchen.</span>}
  </span>;
}
