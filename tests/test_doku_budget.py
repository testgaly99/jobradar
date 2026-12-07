"""Startdateien bleiben klein (Q525, Q583, Q584): sonst frisst jeder Sitzungsstart das Kontextfenster.

Puffer statt harter Kante (Q626/Q627): erst über der Grenze kürzen, dann beim
„Clear vorbereiten“ bis unter das Ziel, damit nicht jede Sitzung eine Kürzungsrunde kostet.
Überschuss wortgleich archivieren: HANDOFF.md -> docs/handoff-archiv.md,
docs/STATUS.md -> docs/status-archiv.md. Grenzen nur mit Nutzer-OK ändern.
"""
from pathlib import Path

import pytest

WURZEL = Path(__file__).resolve().parent.parent
GRENZE_ZIEL = {"HANDOFF.md": (25_000, 20_000), "docs/STATUS.md": (90_000, 80_000)}


@pytest.mark.parametrize("datei,grenze,ziel", [(d, g, z) for d, (g, z) in GRENZE_ZIEL.items()])
def test_startdatei_im_budget(datei, grenze, ziel):
    zeichen = len((WURZEL / datei).read_text(encoding="utf-8"))
    assert zeichen <= grenze, (
        f"{datei} hat {zeichen} Zeichen, Grenze {grenze}: beim Clear vorbereiten erledigte oder "
        f"historische Blöcke wortgleich ins Archiv verschieben, bis unter {ziel} (CLAUDE.md, Q626/Q627)"
    )
