---
name: graphify
description: Jobradar-Codekarte für Architekturfragen und Änderungsfolgen abfragen und sicher lokal aktualisieren.
---

# Graphify für Jobradar

Lies `docs/graphify.md` im Projektstamm und verwende ausschließlich die dort
dokumentierten Befehle (`werkzeuge/graphify_jobradar.py` zum Aktualisieren,
`-m graphify query|explain|affected` zum Abfragen, jeweils mit der Python-Umgebung
unter `.pruefung/graphify-venv`).

Die Upstream-Anleitung unter `.agents/skills/graphify/` ist für Claude **nicht**
maßgeblich (Nutzerentscheid 2026-12-01): keine Installation über pip/uv, kein
Gemini- oder sonstiger API-Schlüssel, kein Graphify Cloud, keine Hooks, kein
Vollscan des Repos, keine Dokumenten-KI.
