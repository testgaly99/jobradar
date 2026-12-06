"""Startdateien bleiben klein (Q525, Q583, Q584): sonst frisst jeder Sitzungsstart das Kontextfenster.

Überschuss wortgleich archivieren: HANDOFF.md -> docs/handoff-archiv.md,
docs/STATUS.md -> docs/status-archiv.md. Grenzen nur mit Nutzer-OK anheben.
"""
from pathlib import Path

import pytest

WURZEL = Path(__file__).resolve().parent.parent
BUDGET = {"HANDOFF.md": 20_000, "docs/STATUS.md": 80_000}


@pytest.mark.parametrize("datei,grenze", BUDGET.items())
def test_startdatei_im_budget(datei, grenze):
    zeichen = len((WURZEL / datei).read_text(encoding="utf-8"))
    assert zeichen <= grenze, (
        f"{datei} hat {zeichen} Zeichen, Budget {grenze}: erledigte oder historische "
        "Blöcke wortgleich ins Archiv verschieben (CLAUDE.md, Q525/Q583)"
    )
