"""Täglicher Lauf: Bericht übersteht Abbruch (Paket 6, Task 3): Zwischenbericht, Speichern vor dem Weiterwerfen, Commit-Schritt."""
from pathlib import Path

import pytest
import yaml

from scraper import db, run
from tests.test_run import aufbau, firma, stelle  # noqa: F401  (aufbau ist eine Fixture)

WORKFLOW = Path(__file__).resolve().parent.parent / ".github" / "workflows" / "taeglich.yml"


def test_zwischenbericht_dann_gleiche_zeile_ergaenzt(aufbau, monkeypatch):
    d, t = aufbau([firma("A", "a")], {"a": lambda _, **k: [stelle("1")]})
    stand = []
    echt = db.speichere_lauf
    monkeypatch.setattr(db, "speichere_lauf", lambda b, i=None: stand.append((i, sorted(b))) or echt(b, i))
    monkeypatch.setattr(run, "_ki", lambda *a, **k: stand.append("ki") or {"ausgewertet": 1})
    bericht = run.lauf("2026-12-11", d)
    assert stand[0][0] is None and "ki" not in stand[0][1] and stand[1] == "ki"  # erst Zwischenbericht, dann KI
    assert stand[2][0] == 1 and "ki" in stand[2][1]  # am Ende dieselbe Zeile (id 1) ergänzt
    assert t["laeufe"] == [{"datum": "2026-12-11", "bericht": bericht}] and bericht["ki"] == {"ausgewertet": 1}


@pytest.mark.parametrize("phase", ["snapshot", "ki"])
def test_ausnahme_in_spaeter_phase_speichert_und_wirft_weiter(aufbau, monkeypatch, phase):
    d, t = aufbau([firma("A", "a")], {"a": lambda _, **k: [stelle("1")]})
    def kaputt(*a, **k):
        raise RuntimeError("phase kaputt")
    monkeypatch.setattr(db if phase == "snapshot" else run, "snapshot_nachruesten" if phase == "snapshot" else "_ki", kaputt)
    with pytest.raises(RuntimeError, match="phase kaputt"):
        run.lauf("2026-12-11", d)
    assert len(t["laeufe"]) == 1 and t["laeufe"][0]["bericht"]["frist"] == []  # vervollständigt, nicht nur Zwischenstand
    assert "A" in (d / "bericht.md").read_text(encoding="utf-8")


def test_notiz_schreibfehler_verhindert_speichern_nicht(aufbau, monkeypatch, tmp_path):
    class Uhr:
        t = 0
        def __call__(self):
            return self.t
    uhr = Uhr()
    def langsam(_, **k):
        uhr.t = 295 * 60
        return [stelle("1")]
    d, t = aufbau([firma("A", "a")], {"a": langsam})
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(tmp_path / "gibt-es-nicht" / "summary.md"))  # Ordner fehlt: open() scheitert
    bericht = run.lauf("2026-12-11", d, uhr=uhr)
    assert t["laeufe"][0]["bericht"]["laufzeit_min"] == 295.0 and bericht["laufzeit_min"] == 295.0
    assert (d / "bericht.md").exists()


def test_speichere_lauf_ohne_schema_aenderung(monkeypatch):
    aufrufe = []
    monkeypatch.setattr(db, "_req", lambda m, p, **kw: aufrufe.append((m, p, kw.get("params"))) or [{"id": 7}])
    assert db.speichere_lauf({"stand": "2026-12-11"}) == 7
    assert db.speichere_lauf({"stand": "2026-12-11"}, 7) == 7
    assert aufrufe == [("POST", "laeufe", None), ("PATCH", "laeufe", {"id": "eq.7"})]


# ausfall("github", "push_konflikt")
def test_commit_schritt_laeuft_nach_rotem_scraper_und_wiederholt_push():
    schritt = next(s for s in yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))["jobs"]["lauf"]["steps"]
                   if s.get("name") == "Änderungen committen")
    assert schritt["if"].startswith("always() && !cancelled()")
    skript = schritt["run"]
    assert "for versuch in 1 2 3" in skript and "git pull --rebase && git push" in skript
    assert "exit 1" in skript.split("done", 1)[1]  # nach dem dritten Fehlschlag rot
