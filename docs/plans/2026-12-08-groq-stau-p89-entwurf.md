# Groq-Stau beseitigen (P89) – Entwurf

Stand 08.12.2026 ~19:00 Europe/Berlin, Claude. **Entwurf, nicht freigegeben.** Auftrag (Nutzer, Wortlaut): „egal wie,
Finde einen Weg, wie wir P89 lösen können. Sei kreativ. Durchsuche das Internet nach Optionen für ähnliche Probleme.
Zweite VM? Zweites GitHub? Beseitige das Bottleneck“. Vorläufig umgesetzt: Titel-Vorprüfung auf 20b (#75, Q685).

## Problem in Zahlen (gemessen, nur Zahlen aus Sicherungen und `laeufe.bericht`)

- Voll ausgewertet je Nacht: 48–74 (03.–07.12.); `wartend` 4.369, davon München/Remote 438 (07.12.).
- Neue Stellen je Nacht beim Hochlauf: ~1.400–1.650 (06./07.12.), Anteil München/Remote ~10 %.
- Groq gratis je Modell und Organisation: 200.000 Token/Tag, 1.000 Anfragen/Tag, 8.000 Token/Minute (Header der
  Titel-Probe 48104765331 bestätigt 1.000 Anfragen und 8.000 Token/Minute).
- Kosten je Auswertung: Groq-Probe-Workflow nennt ~68.000 Token für 20 Stellen (~3.400 je Stelle); aus dem Nachtlauf
  rückgerechnet ~2.500. Anleitung `scraper/ki_prompt.md` 9.574 Zeichen (~2.600 Token), Anzeigentext im Mittel 3.487
  Zeichen (~1.000 Token, Sicherung 08.12., 4.350 wartende), Ausgabe bis 1.500 Token. **Die Anleitung ist ~70 % jeder
  Eingabe.**
- **Nicht gemessen:** wie viele Token Groq schon aus dem Zwischenspeicher nimmt (`usage.prompt_tokens_details.
  cached_tokens`); unser Code schreibt `usage` nicht mit.

## Menschlicher Weg (Maßstab, Memory „simpelste-loesung-zuerst“)

Ein Mensch liest nur die Anzeigen gründlich, die für ihn infrage kommen, und überfliegt den Rest. Übertragen: Volle
Auswertung zuerst für München/Umland/Remote und Gemerkte (so sortiert `ki.warteschlange` heute schon), der Rest nur
mit freier Kapazität. **Ziel ist deshalb nicht „alle 4.369“, sondern: Die Region hält mit dem Zulauf Schritt.** Bedarf:
~140 Region-Stellen/Nacht im Hochlauf, danach weniger. Heute ~75 (mit #75) → Lücke ~×2.

## Recherche: Wege und Bewertung

| Weg | Zusatz je Nacht (Schätzung) | Kosten/Risiko für den Nutzer | Bewertung |
|---|---|---|---|
| **A. Zwischenspeicher (Prompt-Caching) nutzen** | bis ~×2, falls heute ungenutzt | keins; Groq-Doku: zwischengespeicherte Token zählen bei gpt-oss **nicht** gegen die Limits | **zuerst messen**, dann ggf. Anfrage so bauen, dass der feste Anfang immer gleich ist |
| **B. Zweites Groq-Modell `qwen/qwen3.8-27b`** (eigenes Tageskontingent) | ~+70 | keins (gleiches Konto, eigenes Kontingent, Anleitung `ki_prompt_qwen.md` liegt vor) | **bestehender Auftrag 13.11.** („dieselbe Probe A/B …, nur bestandene Modelle als zusätzliches Kontingent“); Probe braucht nur Qwen-Kontingent, das heute ungenutzt ist |
| **C. Cloudflare Workers AI mit demselben gpt-oss-120b** | ~+58 (10.000 Neurons/Tag gratis; je Auswertung ~115 Eingabe- + ~55 Ausgabe-Neurons) | neues Gratis-Konto ohne Kreditkarte; nur öffentliche Anzeigentexte; CLAUDE.md 3.2 nennt bisher nur Groq | **empfohlen**, gleiche Qualität, gleiche Anleitung |
| D. Anzeigentext kürzen (nur relevante Abschnitte) | ~+10–20 % | Qualitätsrisiko | später, nur mit Probe |
| E. Eigenes Modell auf GitHub Actions („zweite VM“) | groß (gpt-oss-20b auf 4 Kernen ~8 Token/s) | GitHub-Bedingungen: Actions nur für Bauen/Testen/Veröffentlichen der Software; stundenlanges KI-Rechnen ist Grauzone → **Risiko für das GitHub-Konto** (CLAUDE.md 3.8); kleineres Modell | verworfen als Hauptweg |
| F. Zweites Groq-/GitHub-Konto | ×2 | Umgehen von Limits über Mehrfachkonten verstößt gegen Nutzungsbedingungen → Sperre des eigenen Kontos | **verworfen** |
| G. Cerebras (gpt-oss-120b, 1 Mio. Token/Tag) | groß | verlangt Zahlungsmittel für das Gratisguthaben, einmalig 5 $ / 30 Tage | verworfen (CLAUDE.md 3.1) |
| H. NVIDIA NIM, OpenRouter frei, Gemini/Gemma frei | klein bis unklar | NIM nur „Evaluation“, gpt-oss dort laut einer Quelle eingestellt; OpenRouter 50 Anfragen/Tag; Gemini Flash ~20/Tag, Gratis-Daten fließen ins Training | verworfen |

Summe A–C (ohne A): ~75 + 70 + 58 ≈ **~200 Auswertungen/Nacht ≈ ×2,7**; mit A ggf. mehr. Damit hält die Region mit
dem Zulauf Schritt, und der Region-Rückstand (438) ist in ~1 Woche abgebaut.

**Warnung, nicht offiziell bestätigt:** Mehrere Seiten berichten, Groq kürze die Gratis-Stufe ab **14.12.2026** auf 100
Anfragen/Tag je Modell (Mail vom 01.12.). Dann: 120b ≤ 100 Anfragen (davon bis ~30 für die 20b-Bestätigung aus #75),
Qwen ≤ 100. Prüfbar ohne Kosten am Header `x-ratelimit-limit-requests` der nächsten Anfrage. Gerade dann wird C wichtig,
und die Bestätigung in `ki.titel_doppelt` muss ggf. auf wenige große Bündel begrenzt werden.

## Vorgeschlagene Schritte (je testbar, je Klick-OK für echte Läufe)

0. **Messen** (klein, ohne Kosten): `ki.anfrage` summiert `usage` (Eingabe, davon zwischengespeichert, Ausgabe, davon
   Denken) je Modell; Nachtbericht bekommt `ki.tokens`; Header `x-ratelimit-limit-requests` in den Bericht. Test mit
   Attrappen-Antwort.
1. **A nach Messung:** Ist `cached_tokens` ≈ 0, Ursache suchen (z. B. Anleitung nicht byte-gleich, Rückfrage-Runde) und
   beheben; sonst entfällt A.
2. **B:** Workflow `groq-probe.yml` bekommt die Eingabe `modell`; Probe 20 Stellen mit Qwen (nur Qwen-Kontingent);
   Nutzer vergleicht mit 120b-Ergebnis; bei „bestanden“: `ki.auswerten` wertet nach `Erschoepft` von 120b mit Qwen weiter
   (Anleitung `ki_prompt_qwen.md`, eigener `ki_modell`-Eintrag, `ki_version` gleich).
3. **C:** Nutzer legt Cloudflare-Konto an (Klickschritte folgen), Schlüssel als GitHub-Secret; `ki.anfrage` bekommt
   einen zweiten Endpunkt für dasselbe Modell (OpenAI-kompatibel); Reihenfolge 120b Groq → 120b Cloudflare → Qwen.
   CLAUDE.md 3.2 ergänzen.
4. Danach eine Woche messen; erst dann D oder weitere Quellen.

## Nicht-Ziele

Keine Mehrfachkonten, kein Ausweichen auf Claude für Anzeigentexte (CLAUDE.md 3.2), keine Kosten, keine Auswertung
persönlicher Daten über neue Anbieter.

## Quellen (Recherche 08.12.2026)

- Groq Prompt-Caching (offiziell): https://console.groq.com/docs/prompt-caching
- Groq-Limits (Drittseiten, decken sich): https://fireplexity.org/groq-free-tier/ · https://plugsky.com/articles/free-groq-api-limits
- Groq-Kürzung 14.12. (Drittseiten, unbestätigt): https://www.activepieces.com/blog/groq-free-tier-daily-request-limits-2026-guide · https://klymentiev.com/blog/groq-api-free-tier
- Cloudflare Workers AI Preise/gpt-oss-120b (offiziell): https://developers.cloudflare.com/workers-ai/platform/pricing/ · https://developers.cloudflare.com/workers-ai/models/gpt-oss-120b/
- Cerebras-Limits (offiziell): https://inference-docs.cerebras.ai/support/rate-limits
- NVIDIA NIM: https://agentdeals.dev/vendor/nvidia-nim
- Gemini-Limits: https://ai.google.dev/gemini-api/docs/rate-limits
- GitHub-Bedingungen Actions: https://docs.github.com/en/site-policy/github-terms/github-terms-for-additional-products-and-features
- gpt-oss-20b auf CPU: https://github.com/geerlingguy/ai-benchmarks/blob/main/README.md
