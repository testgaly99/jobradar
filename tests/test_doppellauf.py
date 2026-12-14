from datetime import UTC, datetime

from scraper import doppellauf
from scraper.doppellauf import entscheide

TAEGLICH, KARRIERE, CV = "23 4 * * *", "41 0-3 * * 0,2-6", "37 7 * * *"


def _t(tag, h, m):
    return datetime(2026, 12, tag, h, m, tzinfo=UTC)


def _lauf(id, event="workflow_dispatch", status="completed", conclusion="success", h=11, m=0, titel="Täglich", tag=10):
    z = f"2026-12-{tag:02d}T{h:02d}:{m:02d}:00Z"
    return {"id": id, "event": event, "status": status, "conclusion": conclusion,
            "created_at": z, "updated_at": z, "display_title": titel}


def test_handstart_seit_soll_ueberspringt():
    weiter, text = entscheide(TAEGLICH, _t(10, 17, 43), [_lauf(1)], 99)
    assert weiter is False and "übersprungen" in text and "04:23 UTC" in text


def test_handstart_vor_soll_zaehlt_nicht():
    assert entscheide(TAEGLICH, _t(10, 17, 43), [_lauf(1, h=3)], 99)[0] is True


def test_geplante_geschwister_zaehlen_nicht():
    # Slot-Regel: ein Zeitplan-Lauf von gestern gehört zu einem anderen Slot und sperrt heute nicht
    assert entscheide(CV, _t(11, 20, 10), [_lauf(1, event="schedule", h=20, m=10)], 99)[0] is True


def test_wecker_nach_puenktlichem_zeitplan_ueberspringt():
    assert entscheide(TAEGLICH, _t(10, 4, 50), [_lauf(1, event="schedule", h=4, m=24)], 2)[0] is False


def test_zeitplan_nach_wecker_ueberspringt():
    laeufe = [_lauf(1, status="in_progress", conclusion=None, h=4, m=50)]
    assert entscheide(TAEGLICH, _t(10, 19, 16), laeufe, 2)[0] is False


def test_anderer_slot_laeuft():
    assert entscheide(KARRIERE, _t(10, 1, 45), [_lauf(1, h=0, m=50)], 2)[0] is True


# Wecker und GitHub-Zeitplan nutzen beide den vollen Workflow-Cron (Vorgabe), daher sieht entscheide immer denselben Cron
def test_wecker_jitter_im_selben_karriere_slot():
    # pünktlicher Zeitplan-Lauf (01:42, kleinere ID) läuft schon: der spätere Wecker überspringt
    laeufe = [_lauf(1, event="schedule", status="in_progress", conclusion=None, h=1, m=42)]
    assert entscheide(KARRIERE, _t(10, 1, 50), laeufe, 2)[0] is False


def test_wecker_vor_der_cron_minute():
    # Vercel feuert irgendwo in der Stunde, auch vor :23; der gestrige Lauf gehört zu einem anderen Slot
    assert entscheide(TAEGLICH, _t(10, 4, 5), [_lauf(1, h=4, m=30, tag=9)], 2)[0] is True


def test_keine_gegenseitige_sperre():
    a = _lauf(1, status="in_progress", conclusion=None, h=4, m=30)
    b = _lauf(2, event="schedule", status="pending", conclusion=None, h=4, m=31)
    assert entscheide(TAEGLICH, _t(10, 4, 30), [a, b], 1)[0] is True  # B hat die größere ID
    assert entscheide(TAEGLICH, _t(10, 4, 31), [a, b], 2)[0] is False


def test_vercel_doppelzustellung():
    erster = _lauf(1, status="in_progress", conclusion=None, h=4, m=5)
    zweiter = _lauf(2, status="pending", conclusion=None, h=4, m=6)
    assert entscheide(TAEGLICH, _t(10, 4, 5), [erster, zweiter], 1)[0] is True
    assert entscheide(TAEGLICH, _t(10, 4, 6), [erster, zweiter], 2)[0] is False


def test_rueckfall_zeitplan_zwoelf_stunden_spaet_laeuft_viermal():
    # Wecker aus: GitHub-Zeitplan allein, alle 12 h zu spät; Zeitplan sperrt nie Zeitplan (Q810: 4 Läufe wie heute)
    laeufe = [_lauf(i, event="schedule", h=11 + i, m=41) for i in range(1, 5)]
    for i in range(1, 5):
        assert entscheide(KARRIERE, _t(10, 11 + i, 41), laeufe[:i], i)[0] is True


def test_karriere_erster_wecker_ausgefallen():
    w2 = _lauf(1, status="in_progress", conclusion=None, h=1, m=10)
    g1 = _lauf(2, event="schedule", status="in_progress", conclusion=None, h=2, m=0)
    assert entscheide(KARRIERE, _t(10, 2, 0), [w2, g1], 2)[0] is True  # W2 hat Slot 01:41, G1 Slot 02:41
    # G1 startete vor 02:41, gehört also zu einem früheren Soll und sperrt den Wecker 02:50 nicht
    assert entscheide(KARRIERE, _t(10, 2, 50), [w2, g1], 3)[0] is True


def test_zeitplan_nach_laufendem_wecker_ueberspringt():
    # W1 (00:41) und W2 (01:41, läuft) sind bedient: der pünktliche Zeitplan-Lauf 01:42 findet keinen freien Soll
    laeufe = [_lauf(0, h=0, m=10), _lauf(1, status="in_progress", conclusion=None, h=1, m=10), _lauf(2, event="schedule", h=1, m=42)]
    assert entscheide(KARRIERE, _t(10, 1, 42), laeufe, 2)[0] is False


def test_zeitplan_ohne_wecker_rutscht_hinter_naechste_minute():
    # C1: S1 (für 00:41) kommt erst 01:45, S2 pünktlich 01:46; beide laufen (01:41 und 00:41), nichts geht verloren
    laeufe = [_lauf(1, event="schedule", h=1, m=45), _lauf(2, event="schedule", h=1, m=46)]
    assert "Slot 10.12. 01:41 UTC frei" in entscheide(KARRIERE, _t(10, 1, 45), laeufe, 1)[1]
    assert "Slot 10.12. 00:41 UTC frei" in entscheide(KARRIERE, _t(10, 1, 46), laeufe, 2)[1]
    # Häufung: S3 02:45, S1 02:50, S2 02:55 – alle drei laufen
    laeufe = [_lauf(i, event="schedule", h=2, m=40 + 5 * i) for i in (1, 2, 3)]
    assert all(entscheide(KARRIERE, _t(10, 2, 40 + 5 * i), laeufe, i)[0] for i in (1, 2, 3))


def test_handstart_fern_jedes_solls_laeuft():
    assert "kein Soll-Zeitpunkt" in entscheide(KARRIERE, _t(14, 23, 0), [], 99)[1]  # Montag: Karriere-Suche hat keinen Soll


def test_zeitplan_abends_nach_fruehem_wecker_ueberspringt():
    laeufe = [_lauf(1, h=4, m=5), _lauf(2, event="schedule", status="in_progress", conclusion=None, h=19, m=16)]
    weiter, text = entscheide(TAEGLICH, _t(10, 19, 16), laeufe, 2)
    assert weiter is False and "Slot 10.12. 04:23 UTC" in text


def test_wecker_nachbarstunde_sperrt_nicht():
    assert entscheide(KARRIERE, _t(10, 1, 50), [_lauf(1, event="schedule", h=0, m=41)], 2)[0] is True
    laeufe = [_lauf(1, status="in_progress", conclusion=None, h=0, m=50)]
    assert entscheide(KARRIERE, _t(10, 1, 50), laeufe, 2)[0] is True


def test_zaehlt_nur_erfolg_oder_laufend_ohne_sich():
    e = _t(10, 17, 43)
    assert entscheide(TAEGLICH, e, [_lauf(1, conclusion="failure"), _lauf(2, conclusion="cancelled"), _lauf(99)], 99)[0] is True
    assert entscheide(TAEGLICH, e, [_lauf(3, status="in_progress", conclusion=None)], 99)[0] is False


def test_karriere_nachstart_blockiert_vier_nicht():
    # der Nachstart um 05:00 bedient den jüngsten freien Slot (03:41) und sperrt den Slot 02:41 nicht
    assert entscheide(KARRIERE, _t(10, 2, 45), [_lauf(1, h=5)], 99)[0] is True


def test_n1_nachstart_und_vier_spaete_zeitplanlaeufe():
    # Wecker aus: Wächter-Nachstart 11:00 (ohne Zeitplan, läuft immer) + Zeitplan 12 h spät; alle vier Soll-Zeitpunkte bekommen einen Lauf
    laeufe = [_lauf(1, h=11)] + [_lauf(1 + i, event="schedule", h=11 + i, m=41) for i in range(1, 5)]
    ergebnis = [entscheide(KARRIERE, _t(10, 11 + i, 41), laeufe[:i + 1], 1 + i) for i in range(1, 5)]
    assert [w for w, _ in ergebnis] == [True, True, True, False]
    assert "Slot 10.12. 02:41 UTC frei" in ergebnis[0][1] and "Slot 10.12. 00:41 UTC frei" in ergebnis[2][1]
    assert "übersprungen: Slot 10.12. 03:41 UTC schon gelaufen (Lauf 1)" in ergebnis[3][1]


def test_n1_ein_wecker_ausgefallen_zeitplan_fuellt_luecke():
    # W2 fehlt; der erste verspätete Zeitplan-Lauf bedient 01:41, der zweite wird übersprungen (4 statt 3 Läufe)
    laeufe = [_lauf(1, h=0, m=10), _lauf(2, h=2, m=10), _lauf(3, h=3, m=10),
              _lauf(4, event="schedule", h=12, m=41), _lauf(5, event="schedule", h=13, m=41)]
    weiter, text = entscheide(KARRIERE, _t(10, 12, 41), laeufe, 4)
    assert weiter is True and "Slot 10.12. 01:41 UTC frei" in text
    assert entscheide(KARRIERE, _t(10, 13, 41), laeufe, 5)[0] is False


def test_zeitplan_leicht_verspaetet_bedient_eigenen_slot():
    # GitHub 39 min spät (01:20 für 00:41): kein Vorkommen in Stunde 1 vor dem Start, bedient trotzdem 00:41, nicht 01:41
    laeufe = [_lauf(1, event="schedule", h=1, m=20), _lauf(2, h=1, m=30)]
    assert "Slot 10.12. 00:41 UTC frei" in entscheide(KARRIERE, _t(10, 1, 20), laeufe, 1)[1]
    assert entscheide(KARRIERE, _t(10, 1, 30), laeufe, 2)[0] is True  # Wecker 01:30 bedient 01:41


def test_teillauf_zaehlt_nicht():
    assert entscheide(TAEGLICH, _t(10, 17, 43), [_lauf(1, titel="Teillauf nur privat")], 99)[0] is True


def test_lauf_anderen_fahrplans_zaehlt_nicht():
    # CV-Abgleich im Winter (Cron 37 7): der Sommer-Zwilling (06:10 Wecker, 18:37 Zeitplan) endet grün ohne Arbeit und sperrt nicht
    zwilling = [_lauf(1, h=6, m=10, titel="CV-Abgleich 37 6 * * *"), _lauf(2, event="schedule", h=18, m=37, titel="CV-Abgleich 37 6 * * *")]
    assert entscheide(CV, _t(10, 19, 37), zwilling + [_lauf(3, event="schedule", h=19, m=37, titel="CV-Abgleich 37 7 * * *")], 3)[0] is True
    echt = [_lauf(1, event="schedule", h=18, m=37, titel="CV-Abgleich 37 7 * * *")]
    assert entscheide(CV, _t(10, 19, 37), echt, 3)[0] is False
    assert entscheide(CV, _t(10, 19, 37), [_lauf(1, h=10, m=47, titel="CV-Abgleich ")], 3)[0] is False  # Nachstart ohne Fahrplan zählt


class _R:
    def __init__(self, status, body):
        self.status_code, self._b = status, body

    def json(self):
        return self._b


def _args(cron):
    return ["--repo", "o/r", "--workflow", "taeglich.yml", "--lauf", "99", "--cron", cron]


def test_ohne_zeitplan_kein_abruf(tmp_path, monkeypatch):
    ausgabe = tmp_path / "out"
    monkeypatch.setenv("GITHUB_OUTPUT", str(ausgabe))

    def get(*a, **k):
        assert False, "kein Abruf erwartet"

    assert doppellauf.main(_args(""), get=get) == 0
    assert "weiter=true" in ausgabe.read_text()


def test_lesefehler_laeuft_weiter(tmp_path, monkeypatch, capsys):
    ausgabe = tmp_path / "out"
    monkeypatch.setenv("GITHUB_OUTPUT", str(ausgabe))
    assert doppellauf.main(_args(TAEGLICH), get=lambda *a, **k: _R(500, {})) == 0
    assert "weiter=true" in ausgabe.read_text()
    assert "Sperre konnte nicht lesen" in capsys.readouterr().out


def test_main_ueberspringt(tmp_path, monkeypatch):
    ausgabe = tmp_path / "out"
    monkeypatch.setenv("GITHUB_OUTPUT", str(ausgabe))
    eigen = _lauf(99, event="schedule", status="in_progress", conclusion=None, h=17, m=43)

    def get(url, headers=None, params=None, timeout=None, allow_redirects=None):
        if url.endswith("/actions/runs/99"):
            return _R(200, eigen)
        return _R(200, {"workflow_runs": [eigen, _lauf(1)]})

    assert doppellauf.main(_args(TAEGLICH), get=get) == 0
    assert "weiter=false" in ausgabe.read_text()


def test_main_fenster_ab_stundenbeginn_sieht_fruehen_wecker(tmp_path, monkeypatch):
    # I1: der Wecker 04:05 feuert vor der Cron-Minute; das Fenster beginnt 20 h vorher zur vollen Stunde und enthält ihn
    ausgabe = tmp_path / "out"
    monkeypatch.setenv("GITHUB_OUTPUT", str(ausgabe))
    eigen = _lauf(99, event="schedule", status="in_progress", conclusion=None, h=4, m=23)
    fenster = []

    def get(url, headers=None, params=None, timeout=None, allow_redirects=None):
        if url.endswith("/actions/runs/99"):
            return _R(200, eigen)
        fenster.append(params["created"])
        return _R(200, {"workflow_runs": [eigen, _lauf(1, h=4, m=5)]})

    assert doppellauf.main(_args(TAEGLICH), get=get) == 0
    assert fenster == [">=2026-12-09T08:00:00Z"] and "weiter=false" in ausgabe.read_text()


def test_karriere_vier_handstarts_ueberspringt():
    laeufe = [_lauf(i, h=1 + i) for i in range(1, 5)]
    weiter, text = entscheide(KARRIERE, _t(10, 15, 0), laeufe, 99)
    assert weiter is False and "übersprungen: Slot 10.12. 03:41 UTC" in text


def test_puenktlich_laeuft_trotz_gestriger_handstarts():
    gestern = [dict(_lauf(i, h=14 + i), created_at=f"2026-12-09T{14 + i:02d}:00:00Z",
                    updated_at=f"2026-12-09T{14 + i:02d}:30:00Z") for i in range(1, 5)]
    for h in (0, 1):
        weiter, text = entscheide(KARRIERE, _t(10, h, 41), gestern, 99)
        assert weiter is True and f"weiter: Slot 10.12. {h:02d}:41 UTC frei" in text


def test_verspaetet_mit_genug_handstarts_ueberspringt():
    laeufe = [_lauf(i, h=1 + i) for i in range(1, 5)]
    weiter, text = entscheide(KARRIERE, _t(10, 6, 41), laeufe, 99)
    assert weiter is False and "übersprungen: Slot 10.12. 03:41 UTC" in text


def test_leerer_startzeitpunkt_laeuft_weiter(tmp_path, monkeypatch):
    ausgabe = tmp_path / "out"
    monkeypatch.setenv("GITHUB_OUTPUT", str(ausgabe))
    eigen = dict(_lauf(99, event="schedule"), created_at=None)
    assert doppellauf.main(_args(TAEGLICH), get=lambda *a, **k: _R(200, eigen)) == 0
    assert "weiter=true" in ausgabe.read_text()
