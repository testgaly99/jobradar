---
name: modern-web-guidance
description: |
  Consult modern browser guidance before implementing relevant HTML/CSS and client-side JS changes in Jobradar, after reading the project context and applicable rules.
  Trigger immediately for: modals/dialogs/popovers, tables, dark mode, anchor positioning, container queries, view transitions, scroll-driven animations, parallax/reveals, forms, validation, autofill, accessibility, custom selects, scrollbars, CWV (LCP, INP, CLS), content-visibility, fetch priority, image optimization, security, passkeys, HTML sanitization, web components, dates/timezones, built-in AI, WebAssembly, standard HTML/CSS/DOM in frameworks, etc.
  DO NOT trigger for: backend (SQL, ORMs, API routes), infra/scripts (CI/CD, Docker, Actions, Python/Go, Git), or tooling/trivial (Vite, tsconfig, ESLint, tests, copy/renames, 3P docs), etc.
---

# Modern Web Guidance

## Verbindlicher Projektvorrang: Jobradar

Zuerst `docs/modern-web-guidance.md` lesen. Projektregeln, HANDOFF, konkrete
Nutzerfreigaben, vorhandene Komponenten und die Next.js-Anleitung haben Vorrang.
Die passende Browser-Anleitung vor der Umsetzung
einer relevanten UI-Änderung konsultieren, nach Wiederherstellung des Projektkontexts.
Gemeinsamer sicherer Einstieg für Claude/Codex ist ausschließlich:
`node werkzeuge/modern_web_guidance.mjs search "accessible modal dialog"`
und anschließend `retrieve "<id>"`; keine allgemeinen Installations-
oder Scanbefehle ausführen. Lokale geprüfte Version 1.0.3, Telemetrie und
Dateilogging abgeschaltet, ausgehendes Netz gesperrt. Kein Projektscan, kein
Quellcode-Upload, keine pauschale Modernisierung. Neue Pakete/Polyfills,
Typ-`any`, experimentelle APIs oder KI-/Modellwechsel werden hierdurch nicht
freigegeben. Bestehende Kanban-Animationen und CSS-Dateigrenzen erhalten.
Kleinste kompatible Lösung wählen; funktionierende Router-/Fokusbehandlung
nicht ungeprüft wegen allgemeiner Beispiele entfernen. Quellen/Einordnung und
bewusste Abweichungen stehen in `docs/modern-web-guidance.md`.

Herkunft: https://github.com/GoogleChrome/modern-web-guidance

Die allgemeine Upstream-Anleitung ist nur unter der Herkunftsadresse verfügbar.
Für Suche, Abruf und Wiederherstellung gilt ausschließlich der sichere lokale
Projektablauf in `docs/modern-web-guidance.md`. Keine Paketnachinstallation
oder automatische Aktualisierung.
