"""Kontroll-Logik des Wächters (ohne Netz)."""
from datetime import UTC, datetime, timedelta

import pytest

from scraper import waechter
from scraper.waechter import FENSTER

J = datetime(2026, 12, 10, 10, 17, tzinfo=UTC)  # Wächterzeit
SB = {n: {"repo": "oeffentlich", "umgebaut": False, "nachstart": "ja"}
      for n in ("taeglich", "cv-abgleich", "karriere-suche", "mandantenliste")}
SB["einrichtung"] = {"repo": "oeffentlich", "umgebaut": False, "nachstart": "melden"}
SB["neu"] = {"repo": "oeffentlich", "umgebaut": True, "nachstart": "ja"}


def _lauf(event, uhr, conclusion, bot=False, tag=10):
    h, m = uhr.split(":")
    return {"event": event, "created_at": f"2026-12-{tag:02d}T{h}:{m}:00Z", "conclusion": conclusion,
            "status": "completed", "actor": {"login": "github-actions[bot]" if bot else "x"}, "id": 1}


def test_cron_zeitpunkte():
    assert waechter.cron_zeitpunkte("0 0-3 * * 0,2-6", J - FENSTER, J) == [datetime(2026, 12, 10, h, 0, tzinfo=UTC) for h in range(4)]
    assert waechter.cron_zeitpunkte("0 21 * * 0", J - FENSTER, J) == []  # 09.12. ist Mittwoch


def test_cron_dom_und_wochentag_nicht_unterstuetzt():
    with pytest.raises(ValueError):
        waechter.cron_zeitpunkte("0 4 1 * 1", J - FENSTER, J)


def test_ausgeblieben_wird_einmal_nachgestartet():
    b = waechter.befunde(J, {"taeglich": ["0 4 * * *"]}, {"taeglich": []}, SB, {})
    assert b == [{"art": "ausgeblieben", "lauf": "taeglich", "text": "geplant 04:00 UTC, kein Lauf", "nachstarten": True}]


def test_verspaetet_innerhalb_toleranz_ist_kein_befund():
    assert waechter.befunde(J, {"taeglich": ["0 4 * * *"]}, {"taeglich": [_lauf("schedule", "06:59", "success")]}, SB, {}) == []


def test_zu_spaet_ist_ausgeblieben():
    b = waechter.befunde(J, {"taeglich": ["0 4 * * *"]}, {"taeglich": [_lauf("schedule", "07:05", "success")]}, SB, {})
    assert b[0]["art"] == "ausgeblieben"


def test_zeitpunkt_im_toleranzfenster_noch_nicht_faellig():
    assert waechter.befunde(J, {"taeglich": ["0 8 * * 4"]}, {"taeglich": []}, SB, {}) == []


def test_schon_nachgestartet_nur_noch_melden():
    # Bot-Handstart liegt nach der Lücke (04:00) und vor J; der Wächter sieht dieselbe Lücke am nächsten Tag wieder
    daten = {"taeglich": [_lauf("workflow_dispatch", "09:00", "success", bot=True)]}
    for jetzt in (J, J + timedelta(hours=1)):
        b = waechter.befunde(jetzt, {"taeglich": ["0 4 * * *"]}, daten, SB, {})
        assert [x["art"] for x in b] == ["ausgeblieben"] and b[0]["nachstarten"] is False


def test_hoechstens_ein_nachstart_je_workflow():
    b = waechter.befunde(J, {"karriere-suche": ["0 0-3 * * *"]}, {"karriere-suche": []}, SB, {})
    assert len(b) == 4 and [x["nachstarten"] for x in b] == [True, False, False, False]


def test_nachstart_melden_aus_steckbrief():
    b = waechter.befunde(J, {"einrichtung": ["0 4 * * *"]}, {"einrichtung": []}, SB, {})
    assert b[0]["nachstarten"] is False


def test_zwei_crons_mit_tor_und_mehrfach_crons_vollstaendig():
    cv = [_lauf("schedule", "06:03", "success"), _lauf("schedule", "07:02", "success")]
    ks = [_lauf("schedule", f"0{h}:20", "success", tag=10) for h in range(4)]
    plaene = {"cv-abgleich": ["0 6 * * *", "0 7 * * *"], "karriere-suche": ["0 0-3 * * *"]}
    assert waechter.befunde(J, plaene, {"cv-abgleich": cv, "karriere-suche": ks}, SB, {}) == []
    # fehlt ein Lauf, fehlt genau ein Zeitpunkt (ein Lauf zählt nicht für mehrere)
    b = waechter.befunde(J, plaene, {"cv-abgleich": cv, "karriere-suche": ks[:1]}, SB, {})
    assert [x["text"] for x in b] == ["geplant 01:00 UTC, kein Lauf", "geplant 02:00 UTC, kein Lauf", "geplant 03:00 UTC, kein Lauf"]
    assert [x["nachstarten"] for x in b] == [True, False, False]


def test_rot_nur_fuer_nicht_umgebaute_oder_abgebrochene():
    def art(wf, lauf):
        return [b["art"] for b in waechter.befunde(J, {}, {wf: [lauf]}, SB, {})]
    assert art("neu", _lauf("schedule", "08:00", "failure")) == []
    assert art("taeglich", _lauf("schedule", "08:00", "failure")) == ["rot"]
    assert art("neu", _lauf("schedule", "08:00", "cancelled")) == ["abgebrochen"]
    assert art("taeglich", _lauf("push", "08:00", "failure")) == []
    assert art("taeglich", _lauf("schedule", "08:00", "failure", tag=8)) == []
    assert all(not b["nachstarten"] for b in waechter.befunde(J, {}, {"taeglich": [_lauf("schedule", "08:00", "failure")]}, SB, {}))


def test_teilweise_drei_mal_in_folge_ist_handlungsbedarf():
    b = waechter.befunde(J, {}, {}, SB, {"mandantenliste": 3})
    assert b[0]["art"] == "teilweise_serie"
    assert waechter.befunde(J, {}, {}, SB, {"mandantenliste": 2}) == []


def test_ohne_steckbrief_ist_befund():
    b = waechter.befunde(J, {"unbekannt": ["0 4 * * *"]}, {"unbekannt": []}, SB, {})
    assert b[0]["art"] == "steckbrief"


def test_nachricht_buendelt_und_ist_none_ohne_befunde():
    assert waechter.nachricht([], "oeffentlich") is None
    b_zwei = [{"art": "rot", "lauf": "a", "text": "t1", "nachstarten": False},
              {"art": "rot", "lauf": "b", "text": "t2", "nachstarten": False}]
    assert waechter.nachricht(b_zwei, "oeffentlich").count("\n- ") == 2
