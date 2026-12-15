# Phenom: Liste trotz instabiler Sortierung vollständig lesen – Entwurf (P73 (3))

Stand 08.12.2026, Claude. **Entwurf, nicht freigegeben.** Kein Code vor Freigabe; gehört zu Plan
`docs/plans/2026-12-06-abrufmodell-filter-zuerst.md` Task 2 (Phenom-Adapter, CSV-Umstellung noch nicht übernommen).

## Problem

`scraper/ats/phenom.py` `_liste` blättert die Deutschland-Auswahl in Seiten zu 100 Treffern. In Probe 47643861108 (06.12.)
kamen 365 von 370 bzw. 105 von 106 eindeutige Stellen an. Dann hängt `hole_stellen` `uebersprungen: unvollstaendig` an,
und run.py schließt für diese Firma **nie** eine verschwundene Stelle. Fehlende Stellen bleiben dauerhaft fehlend,
geschlossene bleiben dauerhaft offen.

Ursache ungeklärt. Seit a139f22 zählt `_liste` Wiederholungen getrennt:
- **„wiederholt (Vorseite)“**: Die Sortierung verschiebt sich zwischen zwei Seitenabrufen. Eine Stelle kommt doppelt,
  eine andere rutscht durch die Lücke.
- **„wiederholt (gleiche Seite)“**: Eine Stelle mit mehreren Orten zählt in `totalHits` mehrfach. Dann fehlt nichts,
  die Zählung passt nur nicht.

## Menschlicher Weg (Maßstab)

Ein Mensch würde erst nachsehen, *welche* der beiden Ursachen vorliegt. Bei Mehrfachorten würde er die Doppelten
mitzählen. Bei verrutschter Sortierung würde er die Liste in einem Rutsch laden oder ein zweites Mal durchblättern
und beide Durchgänge zusammenlegen.

## Schritt 0: Diagnose ohne zusätzlichen Lauf

Die ohnehin geplante Portal-Probe (HANDOFF Abschnitt 6 Nr. 4: EnBW, Thales, PwC, je Klick-OK) gibt den neuen Hinweis
„wiederholt (…)“ aus. Das zeigt die Ursache je Portal. Vorher nichts bauen.

**Ergebnis Probe 48109833078 (08.12., Q690):** Die Probe ruft jede Firma zweimal ab (alle bekannt / 3 zurückgehalten).
PwC: 1. Abruf 343 von 369, „wiederholt (Vorseite)“ 26; 2. Abruf 369 von 369. Thales: 1. Abruf 106 von 106; 2. Abruf
105 von 106, „Vorseite“ 1. EnBW: beide 120 von 120. Kein „gleiche Seite“. → **Ursache B** (Sortierung verrutscht
zufällig je Abruf, nicht dauerhaft). Ein zweiter Durchgang hätte bei PwC und Thales die Lücke geschlossen; das stützt
Weg B1. Ursache A kam nicht vor, die Zeile aus A wird trotzdem als Vollständigkeitsregel gebraucht.

## Entwurf je Ursache

**A – Mehrfachorte (nur „gleiche Seite“):** Als vollständig gilt die Liste, wenn eindeutige Stellen plus
Wiederholungen auf derselben Seite mindestens `totalHits` ergeben. Das ist eine Zeile in `hole_stellen`; die Zählung
liefert `_liste` schon.

**B – instabile Sortierung („Vorseite“ > 0):**
1. **Empfohlen: zweiter Durchgang nur bei Lücke.** Nach dem ersten Durchgang mit Lücke und Wiederholungen aus einer
   Vorseite blättert `_liste` die Auswahl ein zweites Mal, mit anderer Seitengröße (z. B. 50), und legt die Ergebnisse
   zusammen. Vollständig nur, wenn danach die Regel aus A erfüllt ist; sonst bleibt es wie heute bei `unvollstaendig`
   (nichts schließen). Kosten: bei 370 Stellen 8 statt 4 Listenabfragen je Lauf, nur bei betroffenen Portalen. Höchstens
   ein Zusatzdurchgang, damit die Laufzeit kalkulierbar bleibt.
2. *Alternative: eine einzige große Seite* (`size` = `totalHits`): ganz ohne Blättern. Verworfen als Erstweg, weil
   unbekannt ist, welche Portale große Seiten ablehnen. Für einige gibt es heute schon den Rückfall auf 10.
3. *Alternative: fester Sortierparameter*: verworfen, weil kein Beleg vorliegt, dass `widgets` einen stabilen
   Sortierschlüssel annimmt. Ihn zu raten, hieße ungeprüfte Anfragen an echte Portale.

Sicherheitsnetz bleibt in beiden Fällen: Wird die Regel nicht erfüllt, gilt `unvollstaendig`, und nichts wird geschlossen.

## Tests (Attrappen, kein Netz)

- Die Attrappe liefert beim Blättern eine verschobene Reihenfolge (eine Stelle doppelt, eine fehlt). Der zweite
  Durchgang findet sie, und die Liste gilt als vollständig.
- Die Attrappe verschiebt dauerhaft, sodass auch der zweite Durchgang lückenhaft bleibt → `unvollstaendig`, und es gibt
  höchstens einen Zusatzdurchgang.
- Mehrfachorte auf derselben Seite → vollständig ohne zweiten Durchgang.
- Bestehende Fälle in `tests/test_phenom.py` bleiben grün.

## Nicht-Ziele

Kein Sortierparameter und kein Umbau der Blätterlogik für andere Adapter. Die CSV-Umstellung bleibt ein eigener PR
nach der Probe (P73).

## Freigabe

Technische Entscheidung, sichtbar wird nur „Stellen schließen bei Phenom-Firmen“. Freigabe per Klickfrage nach
Schritt 0, mit der Ursache aus der Probe.
