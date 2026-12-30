"""Kontroll-Logik des Wächters (ohne Netz)."""
import io
import re
from contextlib import redirect_stdout
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from scraper import db, run, waechter
from scraper.waechter import FENSTER
from tests.test_run import aufbau, firma, stelle  # noqa: F401  (aufbau ist eine Fixture)

J = datetime(2026, 12, 10, 10, 17, tzinfo=UTC)  # Wächterzeit
SB = {n: {"repo": "oeffentlich", "umgebaut": False, "nachstart": "ja"}
      for n in ("taeglich", "cv-abgleich", "karriere-suche", "mandantenliste")}
SB["einrichtung"] = {"repo": "oeffentlich", "umgebaut": False, "nachstart": "melden"}
SB["neu"] = {"repo": "oeffentlich", "umgebaut": True, "nachstart": "ja"}


def _lauf(event, uhr, conclusion, bot=False, tag=10):
    h, m = uhr.split(":")
    zeit = f"2026-12-{tag:02d}T{h}:{m}:00Z"
    return {"event": event, "created_at": zeit, "updated_at": zeit, "conclusion": conclusion,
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


def test_rot_auch_fuer_umgebaute_und_abgebrochene():
    def art(wf, lauf):
        return [b["art"] for b in waechter.befunde(J, {}, {wf: [lauf]}, SB, {})]
    # M-2: ein Absturz vor lauf.abschliessen meldet sich nicht selbst
    assert art("neu", _lauf("schedule", "08:00", "failure")) == ["rot"]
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


# ---- Hauptprogramm (Fake-API, kein Netz) ----
API = "https://api.github.com"
WF = "on:\n  schedule:\n    - cron: '0 4 * * *'\njobs:\n  a:\n    runs-on: x\n  b:\n    runs-on: x\n"


class _R:
    def __init__(self, status, body):
        self.status_code, self._b = status, body
        self.ok = 200 <= status < 300

    def json(self):
        return self._b


class _Api:
    """Feste Antworten je Pfad (ohne Abfrageteil); unbekannt = 404. Merkt sich alle Aufrufe."""

    def __init__(self, routes, antwort=True):
        self.routes, self.gets, self.posts, self.texte, self.antwort = routes, [], [], [], antwort

    def get(self, url, headers=None, params=None, timeout=None, allow_redirects=None):
        self.gets.append((url, params, headers))
        assert headers.get("Authorization", "Bearer ").startswith("Bearer ") and timeout == 20 and allow_redirects is False
        r = self.routes.get(url if url.startswith(SUPA) else url[len(API):], (404, {}))
        return _R(*r(params, headers) if callable(r) else r)

    def post(self, url, headers=None, json=None, timeout=None, allow_redirects=None):
        self.posts.append((url, json))
        if url in self.routes:  # Supabase-RPC (Frühwarnung): Antwort oder Ausnahme je Test
            assert timeout == 20 and allow_redirects is False and headers["apikey"] == headers["Authorization"][7:]
            r = self.routes[url]
            return _R(*(r() if callable(r) else r))
        return _R(self.routes.get("POST", 204), {})

    def senden(self, text):
        self.texte.append(text)
        if isinstance(self.antwort, Exception):
            raise self.antwort
        return self.antwort


def _lauf_api(tmp_path, monkeypatch, routes, extra=(), plan=WF, sb=None, jetzt=J, art="oeffentlich", antwort=True,
              run_id=None):
    monkeypatch.setenv("GITHUB_TOKEN", "t")
    (tmp_path / "taeglich.yml").write_text(plan, encoding="utf-8")
    key = "taeglich" if art == "oeffentlich" else "privat/taeglich"
    profile = {key: {"repo": art, "umgebaut": False, "nachstart": "ja"}, **(sb or {})}
    monkeypatch.setattr(waechter.lauf_steckbrief, "lade", lambda *a, **k: profile)
    monkeypatch.delenv("GITHUB_RUN_ID", raising=False)  # in CI gesetzt; Tests setzen es selbst
    if run_id:
        monkeypatch.setenv("GITHUB_RUN_ID", run_id)
    # ohne eigenen Vorlauf: Untergrenze fällt auf jetzt - 24 h zurück
    api = _Api({"/repos/o/r/actions/workflows/waechter.yml/runs": (200, {"workflow_runs": []}), **routes}, antwort)
    with redirect_stdout(io.StringIO()) as aus:  # api.log = Lauf-Protokoll; api.texte = Telegram
        code = waechter.main(["--repo", "o/r", "--workflows", str(tmp_path), "--art", art, *extra],
                             get=api.get, post=api.post, senden=api.senden, jetzt=jetzt)
    api.log = aus.getvalue()
    print(api.log, end="")
    return code, api


RUNS = "/repos/o/r/actions/workflows/taeglich.yml/runs"


@pytest.mark.parametrize("status", [401, 403])
def test_zugang_abgelehnt_meldet_telegram_und_rot(tmp_path, monkeypatch, status):
    code, api = _lauf_api(tmp_path, monkeypatch, {RUNS: (status, {})})
    assert code == 1 and len(api.texte) == 1 and "Zugang abgelehnt" in api.texte[0] and f"HTTP {status}" in api.texte[0]
    assert "konnte Läufe nicht lesen" in api.log and "ausgeblieben" not in api.log and not api.posts


def test_nachstart_ruft_dispatch_einmal(tmp_path, monkeypatch):
    code, api = _lauf_api(tmp_path, monkeypatch, {RUNS: (200, {"workflow_runs": []})})
    assert api.posts == [(f"{API}/repos/o/r/actions/workflows/taeglich.yml/dispatches", {"ref": "main"})]
    assert code == 0 and api.texte == [] and "kein Lauf - nachgestartet" in api.log


def test_nachstart_403_wird_gemeldet_nicht_abgestuerzt(tmp_path, monkeypatch):
    code, api = _lauf_api(tmp_path, monkeypatch, {RUNS: (200, {"workflow_runs": []}), "POST": 403})
    assert code == 0 and api.texte == [] and "Nachstart fehlgeschlagen (HTTP 403)" in api.log


# ---- E1 (Q765): Telegram + rot nur bei Backup, Schlüssel, Grenze, fehlendem Wächter ----
def _backup(monkeypatch):
    monkeypatch.setattr(waechter, "BACKUP", {"taeglich"})  # Testdatei heißt taeglich.yml


def test_anderer_lauf_rot_nur_im_protokoll(tmp_path, monkeypatch):
    code, api = _lauf_api(tmp_path, monkeypatch, {RUNS: (200, {"workflow_runs": [_lauf("schedule", "04:01", "failure")]})})
    assert code == 0 and api.texte == [] and "rot (failure)" in api.log


@pytest.mark.parametrize("c", ["failure", "cancelled"])
def test_backup_rot_oder_abgebrochen_eilt(tmp_path, monkeypatch, c):
    _backup(monkeypatch)
    code, api = _lauf_api(tmp_path, monkeypatch, {RUNS: (200, {"workflow_runs": [_lauf("schedule", "04:01", c)]})})
    assert code == 1 and len(api.texte) == 1 and "taeglich: Lauf 1" in api.texte[0]


@pytest.mark.parametrize("c", ["failure", "cancelled"])
def test_backup_rot_danach_gruen_eilt_nicht(tmp_path, monkeypatch, c):
    # 11.12.: Probe rot, 7 min später grün -> kein Handlungsbedarf; sonst bliebe der Wächter rot und sein Fenster stünde still
    _backup(monkeypatch)
    rot, gruen = _lauf("workflow_dispatch", "04:01", c), {**_lauf("workflow_dispatch", "04:08", "success"), "id": 2}
    code, api = _lauf_api(tmp_path, monkeypatch, {RUNS: (200, {"workflow_runs": [gruen, rot]})})
    assert code == 0 and api.texte == [] and "Lauf 1 rot" in api.log and "danach Lauf 2 grün" in api.log


def test_rot_vor_spaeterem_roten_lauf_bleibt_rot():
    erst, dann = _lauf("schedule", "04:01", "failure"), {**_lauf("schedule", "05:01", "failure"), "id": 2}
    assert [b["art"] for b in waechter.befunde(J, {}, {"taeglich": [dann, erst]}, SB, {})] == ["rot", "rot"]


def test_backup_ausgeblieben_nachgestartet_eilt_nicht(tmp_path, monkeypatch):
    _backup(monkeypatch)
    code, api = _lauf_api(tmp_path, monkeypatch, {RUNS: (200, {"workflow_runs": []})})
    assert code == 0 and api.texte == [] and "nachgestartet" in api.log


def test_backup_ausgeblieben_nachstart_gescheitert_eilt(tmp_path, monkeypatch):
    _backup(monkeypatch)
    code, api = _lauf_api(tmp_path, monkeypatch, {RUNS: (200, {"workflow_runs": []}), "POST": 500})
    assert code == 1 and "kein Lauf - Nachstart fehlgeschlagen (HTTP 500)" in api.texte[0]


def test_backup_kam_spaet_eilt_nicht(tmp_path, monkeypatch):
    _backup(monkeypatch)
    code, api = _lauf_api(tmp_path, monkeypatch, {RUNS: (200, {"workflow_runs": [_lauf("schedule", "07:30", "success")]})})
    assert code == 0 and api.texte == [] and "kam erst 07:30" in api.log


def test_ohne_befunde_keine_nachricht_exit_0(tmp_path, monkeypatch):
    lauf = _lauf("schedule", "04:01", "success", tag=10)
    code, api = _lauf_api(tmp_path, monkeypatch, {RUNS: (200, {"workflow_runs": [lauf]})})
    assert code == 0 and api.texte == [] and api.posts == []


def _privat_routes(size=1000, datei_mb=1, laeufe=()):
    ok = _lauf("schedule", "04:01", "success")
    return {RUNS.replace("o/r", "o/r"): (200, {"workflow_runs": [ok, *laeufe]}),
            "/repos/o/r": (200, {"size": size}),
            "/repos/o/r/git/trees/main": (200, {"tree": [{"type": "blob", "size": datei_mb * 1024 * 1024}]})}


def _privat(tmp_path, monkeypatch, routes, **kw):
    kw.setdefault("sb", {})
    return _lauf_api(tmp_path, monkeypatch, routes, art="privat", **kw)


def test_privat_grenzen_repo_groesse_und_datei(tmp_path, monkeypatch):
    code, api = _privat(tmp_path, monkeypatch, _privat_routes(size=850000, datei_mb=95))
    assert code == 1 and len(api.texte) == 1 and "Teilung kaputt" in api.texte[0] and "Repo-Größe" not in api.texte[0]
    assert "Repo-Größe" in api.log and "größte Datei über 90 MB" in api.log
    code, api = _privat(tmp_path, monkeypatch, _privat_routes(size=850000, datei_mb=90))  # genau 90 MB: noch geteilt
    assert code == 0 and api.texte == [] and "Repo-Größe" in api.log and "größte Datei" not in api.log
    _, api = _privat(tmp_path, monkeypatch, _privat_routes(size=1000, datei_mb=70))
    assert api.texte == [] and api.log == ""


def test_privat_minuten_schaetzung():
    lauf = {"run_started_at": "2026-12-10T04:00:00Z", "updated_at": "2026-12-10T04:01:01Z"}
    assert waechter._minuten([lauf], 2) == 4


def test_privat_minuten_grenze(tmp_path, monkeypatch):
    lang = {"event": "schedule", "created_at": "2026-12-10T04:00:00Z", "conclusion": "success", "id": 2,
            "run_started_at": "2026-12-10T04:00:00Z", "updated_at": "2026-12-10T10:00:00Z"}  # 360 min x 2 Jobs x 3
    code, api = _privat(tmp_path, monkeypatch, _privat_routes(laeufe=[lang, lang, lang]))
    assert code == 1 and "Actions-Minuten" in api.texte[0]


def test_privat_steckbrief_gegenrichtung(tmp_path, monkeypatch):
    (tmp_path / "x.yml").write_text("on: push\njobs: {}\n", encoding="utf-8")
    routes = {**_privat_routes(), "/repos/o/r/actions/workflows/x.yml/runs": (200, {"workflow_runs": []})}
    code, api = _privat(tmp_path, monkeypatch, routes)
    assert code == 0 and api.texte == [] and "privat/x" in api.log and "kein Steckbrief" in api.log


def test_partner_waechter_fehlt_wird_gemeldet(tmp_path, monkeypatch):
    routes = {**_privat_routes(), "/repos/p/q/actions/workflows/waechter.yml/runs": (200, {"workflow_runs": []})}
    code, api = _privat(tmp_path, monkeypatch, routes, extra=["--partner", "p/q"])
    assert code == 1 and "Partner" in api.texte[0]
    routes["/repos/p/q/actions/workflows/waechter.yml/runs"] = (200, {"workflow_runs": [_lauf("schedule", "09:00", "success")]})
    _, api = _privat(tmp_path, monkeypatch, routes, extra=["--partner", "p/q"])
    assert api.texte == []


def test_wochenbericht_nur_sonntags_auch_ohne_befunde(tmp_path, monkeypatch):
    sonntag = datetime(2026, 12, 13, 10, 17, tzinfo=UTC)
    eigene = [_lauf("schedule", "10:00", "success", tag=t) for t in (8, 8, 10, 13)]  # 3 verschiedene Tage
    routes = {**_privat_routes(), "/repos/o/r/actions/workflows/waechter.yml/runs": (200, {"workflow_runs": eigene})}
    ok = _lauf("schedule", "04:01", "success", tag=13)
    routes[RUNS] = (200, {"workflow_runs": [ok, _lauf("schedule", "04:01", "success", tag=10)]})
    code, api = _privat(tmp_path, monkeypatch, routes, extra=["--wochenbericht"], jetzt=sonntag)
    assert code == 0 and api.texte == [] and api.log == "Wächter privat: 3 von 7 Tagen kontrolliert, heute 0 Befunde\n"
    _, api = _privat(tmp_path, monkeypatch, routes, extra=["--wochenbericht"])  # Donnerstag
    assert api.log == ""


def test_umgebaut_teilweise_serie_ueber_jobs_api(tmp_path, monkeypatch):
    from scraper.lauf import TEILERGEBNIS_SCHRITT
    laeufe = [{**_lauf("schedule", "04:01", "success", tag=10 - i), "id": 10 + i} for i in range(3)]
    routes = {RUNS: (200, {"workflow_runs": laeufe})}
    for i in range(3):
        routes[f"/repos/o/r/actions/runs/{10 + i}/jobs"] = (200, {"jobs": [{"steps": [
            {"name": TEILERGEBNIS_SCHRITT, "conclusion": "success"}]}]})
    _, api = _lauf_api(tmp_path, monkeypatch, routes,
                       sb={"taeglich": {"repo": "oeffentlich", "umgebaut": True, "nachstart": "ja"}})
    assert "3x Teilergebnis in Folge" in api.log


def test_serie_ueberspringt_von_der_sperre_uebersprungene_laeufe(tmp_path, monkeypatch):
    from scraper.lauf import TEILERGEBNIS_SCHRITT
    teil = [{**_lauf("schedule", "04:01", "success", tag=10 - i), "id": 10 + i} for i in range(3)]
    gesperrt = [{**_lauf("workflow_dispatch", "04:30", "success", tag=10 - i), "id": 20 + i} for i in range(3)]
    routes = {RUNS: (200, {"workflow_runs": teil + gesperrt})}
    for i in range(3):
        routes[f"/repos/o/r/actions/runs/{10 + i}/jobs"] = (200, {"jobs": [{"conclusion": "success", "steps": [
            {"name": TEILERGEBNIS_SCHRITT, "conclusion": "success"}]}]})
        routes[f"/repos/o/r/actions/runs/{20 + i}/jobs"] = (200, {"jobs": [
            {"conclusion": "success", "steps": [{"name": "sperre", "conclusion": "success"}]},
            {"conclusion": "skipped", "steps": []}]})
    _, api = _lauf_api(tmp_path, monkeypatch, routes,
                       sb={"taeglich": {"repo": "oeffentlich", "umgebaut": True, "nachstart": "ja"}})
    assert "3x Teilergebnis in Folge" in api.log


# ---- Fix Runde 1: falsche Antwortform, Teilausfälle, abgeschnittener Baum ----
def _lese_fehler(code, api):
    # rot (Q759 prüft sonst nicht nach), aber ohne Telegram: kein Schlüsselproblem
    assert code == 1 and api.texte == [] and "konnte Läufe nicht lesen" in api.log


@pytest.mark.parametrize("body", [[], {"size": None}, {"size": "x"}])
def test_falsche_form_repo_ist_lesefehler(tmp_path, monkeypatch, body):
    code, api = _privat(tmp_path, monkeypatch, {**_privat_routes(), "/repos/o/r": (200, body)})
    _lese_fehler(code, api)


@pytest.mark.parametrize("body", [[], {"tree": None}, {"tree": ["x"]}, {"tree": [{"size": 1}], "truncated": True}])
def test_falsche_form_oder_abgeschnittener_baum_ist_lesefehler(tmp_path, monkeypatch, body):
    code, api = _privat(tmp_path, monkeypatch, {**_privat_routes(), "/repos/o/r/git/trees/main": (200, body)})
    _lese_fehler(code, api)


@pytest.mark.parametrize("body", [[], {"jobs": ["x"]}, {"jobs": [{"steps": ["x"]}]}])
def test_falsche_form_jobs_ist_lesefehler(tmp_path, monkeypatch, body):
    laeufe = [{**_lauf("schedule", "04:01", "success"), "id": 10}]
    routes = {RUNS: (200, {"workflow_runs": laeufe}), "/repos/o/r/actions/runs/10/jobs": (200, body)}
    code, api = _lauf_api(tmp_path, monkeypatch, routes,
                          sb={"taeglich": {"repo": "oeffentlich", "umgebaut": True, "nachstart": "ja"}})
    _lese_fehler(code, api)


def test_jobs_lauf_ohne_id_ist_lesefehler(tmp_path, monkeypatch):
    lauf = _lauf("schedule", "04:01", "success")
    del lauf["id"]
    code, api = _lauf_api(tmp_path, monkeypatch, {RUNS: (200, {"workflow_runs": [lauf]})},
                          sb={"taeglich": {"repo": "oeffentlich", "umgebaut": True, "nachstart": "ja"}})
    _lese_fehler(code, api)


def test_hilfslesefehler_loescht_befund_und_nachstart_nicht(tmp_path, monkeypatch):
    routes = {**_privat_routes(), RUNS: (200, {"workflow_runs": []})}  # Lauf fehlt; Partner liefert 404
    code, api = _privat(tmp_path, monkeypatch, routes, extra=["--partner", "p/q"])
    assert code == 1 and len(api.posts) == 1 and api.texte == []
    assert "kein Lauf" in api.log and "konnte Läufe nicht lesen" in api.log


# ---- Abschlussrunde nach Gesamtreview ----
PLAN = {"taeglich": ["0 4 * * *"]}


def _fertig(start, ende, conclusion, status="completed"):
    return {"event": "schedule", "created_at": start, "updated_at": ende, "conclusion": conclusion,
            "status": status, "actor": {"login": "x"}, "id": 7}


def test_spaet_rot_beendeter_lauf_wird_genau_einmal_gemeldet():
    # I-1: Start 04:50, beim Wächter (10:17) noch in Arbeit, rot beendet um 10:30 -> erst am Folgetag gemeldet
    laeuft = _fertig("2026-12-09T04:50:00Z", "2026-12-09T10:00:00Z", None, status="in_progress")
    rot = _fertig("2026-12-09T04:50:00Z", "2026-12-09T10:30:00Z", "failure")
    durchgaenge = [waechter.befunde(J + timedelta(days=d), {}, {"taeglich": [rot]}, SB, {}) for d in (-1, 0, 1)]
    assert waechter.befunde(J - timedelta(days=1), PLAN, {"taeglich": [laeuft]}, SB, {}) == []
    assert [[b["art"] for b in x] for x in durchgaenge] == [[], ["rot"], []]
    # vor dem Wächter rot beendet -> genau am selben Tag gemeldet
    frueh = _fertig("2026-12-10T04:01:00Z", "2026-12-10T10:00:00Z", "cancelled")
    assert [[b["art"] for b in waechter.befunde(J + timedelta(days=d), {}, {"taeglich": [frueh]}, SB, {})]
            for d in (0, 1)] == [["abgebrochen"], []]


def test_abrufzeitraum_reicht_fuer_lange_laeufe(tmp_path, monkeypatch):
    _, api = _lauf_api(tmp_path, monkeypatch, {RUNS: (200, {"workflow_runs": []})})
    assert [p["created"] for u, p, _ in api.gets if u.endswith(RUNS)] == [">=2026-12-09T00:17:00Z"]


def test_alte_laeufe_im_groesseren_abruf_aendern_ausgeblieben_nicht():
    alt = [_lauf("schedule", "04:00", "success", tag=9), _lauf("workflow_dispatch", "05:00", "success", tag=9)]
    assert waechter.befunde(J, PLAN, {"taeglich": alt}, SB, {}) == [
        {"art": "ausgeblieben", "lauf": "taeglich", "text": "geplant 04:00 UTC, kein Lauf", "nachstarten": True}]


def test_zu_spaeter_geplanter_lauf_ohne_nachstart():
    b = waechter.befunde(J, PLAN, {"taeglich": [_lauf("schedule", "07:30", "success")]}, SB, {})
    assert b == [{"art": "ausgeblieben", "lauf": "taeglich", "text": "geplant 04:00 UTC, kam erst 07:30 UTC", "nachstarten": False}]


def test_slot_vorkommen_in_der_startstunde_sonst_davor():
    def t(tag, h, m):
        return datetime(2026, 12, tag, h, m, tzinfo=UTC)
    assert waechter.slot("23 4 * * *", t(10, 4, 5)) == t(10, 4, 23)  # Vercel feuert vor der Cron-Minute
    assert waechter.slot("23 4 * * *", t(10, 3, 59)) == t(9, 4, 23)
    assert waechter.slot("23 4 * * *", t(10, 19, 16)) == t(10, 4, 23)
    assert [waechter.slot("0,30 4 * * *", t(10, 4, m)) for m in (10, 45)] == [t(10, 4, 0), t(10, 4, 30)]


def test_puenktlicher_wecker_erfuellt_soll_trotz_spaetem_zeitplan():
    laeufe = [_lauf("workflow_dispatch", "04:30", "success"), _lauf("schedule", "07:30", "success")]
    assert waechter.befunde(J, PLAN, {"taeglich": laeufe}, SB, {}) == []
    # Vercel feuert irgendwo in der Stunde, auch vor der Cron-Minute
    frueh = [_lauf("workflow_dispatch", "04:05", "success")]
    assert waechter.befunde(J, {"taeglich": ["23 4 * * *"]}, {"taeglich": frueh}, SB, {}) == []


def test_handstart_nach_luecke_ohne_nachstart():
    b = waechter.befunde(J, PLAN, {"taeglich": [_lauf("workflow_dispatch", "08:00", "success")]}, SB, {})
    assert b == [{"art": "ausgeblieben", "lauf": "taeglich",
                  "text": "geplant 04:00 UTC ausgeblieben, Handstart 08:00 UTC vorhanden", "nachstarten": False}]


def test_grenzen_genau_drei_stunden():
    j = datetime(2026, 12, 10, 7, 0, tzinfo=UTC)  # t = jetzt - 3 h ist schon fällig
    assert waechter.befunde(j, PLAN, {"taeglich": [_lauf("schedule", "07:00", "success")]}, SB, {}) == []  # t + 3 h pünktlich
    assert [x["text"] for x in waechter.befunde(j, PLAN, {"taeglich": []}, SB, {})] == ["geplant 04:00 UTC, kein Lauf"]


def test_absturz_wird_gemeldet_exit_1(tmp_path, monkeypatch, capsys):
    code, api = _lauf_api(tmp_path, monkeypatch, {RUNS: (200, {"workflow_runs": []})}, plan=WF.replace("0 4", "*/5 4"))
    assert code == 1 and len(api.texte) == 1 and api.texte[0].startswith("Wächter abgestürzt (ValueError")
    assert "Wächter abgestürzt" in capsys.readouterr().out


def test_absturz_und_telegram_kaputt_exit_1(tmp_path, monkeypatch):
    code, api = _lauf_api(tmp_path, monkeypatch, {RUNS: (200, {"workflow_runs": []})}, plan=WF.replace("0 4", "*/5 4"),
                          antwort=RuntimeError("weg"))
    assert code == 1


@pytest.mark.parametrize("antwort", [False, RuntimeError("weg")])
def test_telegram_fehler_mit_befund_exit_1(tmp_path, monkeypatch, capsys, antwort):
    _backup(monkeypatch)
    code, api = _lauf_api(tmp_path, monkeypatch, {RUNS: (200, {"workflow_runs": []}), "POST": 500}, antwort=antwort)
    assert code == 1 and "kein Lauf" in api.texte[0]
    assert "kein Lauf" in capsys.readouterr().out


@pytest.mark.parametrize("feld", ["created_at", "updated_at"])
@pytest.mark.parametrize("zeit", [None, 5])
def test_lauf_ohne_zeitfeld_ist_lesefehler(tmp_path, monkeypatch, zeit, feld):
    lauf = {**_lauf("schedule", "08:00", "success"), feld: zeit}
    code, api = _lauf_api(tmp_path, monkeypatch, {RUNS: (200, {"workflow_runs": [lauf]})})
    assert code == 1 and f"{RUNS}: unerwartete Antwort" in api.log and "abgestürzt" not in api.log


def test_lesefehler_nennt_pfad(tmp_path, monkeypatch):
    code, api = _lauf_api(tmp_path, monkeypatch, {RUNS: (404, {})})
    assert code == 1 and api.texte == [] and f"{RUNS}: HTTP 404" in api.log and "konnte Läufe nicht lesen" in api.log
    assert "api.github.com" not in api.log and "per_page" not in api.log
    assert sum(u.endswith(RUNS) for u, _, _ in api.gets) == 1  # eigenes Repo: kein zweiter Versuch


def test_partner_ohne_zugang_wird_ohne_token_gelesen(tmp_path, monkeypatch):
    pfad = "/repos/p/q/actions/workflows/waechter.yml/runs"
    lauf = _lauf("schedule", "09:00", "success")
    routes = {**_privat_routes(),
              pfad: lambda params, headers: (404, {}) if "Authorization" in headers else (200, {"workflow_runs": [lauf]})}
    code, api = _privat(tmp_path, monkeypatch, routes, extra=["--partner", "p/q"])
    assert code == 0 and api.texte == []
    partner = [h for u, _, h in api.gets if u.endswith(pfad)]
    assert len(partner) == 2 and "Authorization" in partner[0] and "Authorization" not in partner[1]


def test_minuten_ueberspringt_lauf_ohne_zeit():
    assert waechter._minuten([{"updated_at": None, "run_started_at": "2026-12-10T04:00:00Z"}], 1) == 0


@pytest.mark.parametrize("c,art", [("startup_failure", ["rot"]), ("action_required", ["rot"]), ("timed_out", ["rot"]),
                                   ("success", []), ("skipped", []), ("neutral", [])])
def test_weitere_abschluesse_sind_rot(c, art):
    assert [b["art"] for b in waechter.befunde(J, {}, {"taeglich": [_lauf("schedule", "08:00", c)]}, SB, {})] == art


def test_alle_echten_crons_sind_lesbar():
    wf = Path(__file__).resolve().parent.parent / ".github/workflows"
    crons = [c for f in sorted(wf.glob("*.yml")) for c in waechter.lauf_steckbrief.zeitplaene(f)]
    assert crons
    for c in crons:
        waechter.cron_zeitpunkte(c, J - timedelta(days=7), J)


def test_lauf_eines_noch_nicht_faelligen_zeitpunkts_ist_nicht_zu_spaet():
    # gestern 10:17 ausgeblieben; der Lauf von heute 10:17 gehört zu heute, nicht „kam erst“ für gestern
    sb = {"waechter": {"repo": "oeffentlich", "umgebaut": False, "nachstart": "melden"}}
    heute = {**_lauf("schedule", "10:17", None), "status": "in_progress"}
    b = waechter.befunde(J, {"waechter": ["17 10 * * *"]}, {"waechter": [heute]}, sb, {})
    assert b == [{"art": "ausgeblieben", "lauf": "waechter", "text": "geplant 10:17 UTC, kein Lauf", "nachstarten": False}]


# ---- Runde 2 (Q759): Fenster ab letztem erfolgreichem Wächterlauf ----
def _z(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def _rot(i, ende, c="failure"):
    return {"event": "schedule", "created_at": "2026-12-09T04:00:00Z", "updated_at": ende, "status": "completed",
            "conclusion": c, "id": i}


def test_luecke_bei_spaeterem_waechter_wird_genau_einmal_gemeldet():
    # gap.py: Wächter Tag N 10:20, Tageslauf endet 10:25 timed_out, Wächter Tag N+1 erst 10:40
    laeuft = {**_rot(9, "2026-12-10T10:19:00Z", None), "status": "in_progress"}
    rot = _rot(9, "2026-12-10T10:25:00Z", "timed_out")
    starts = [_z(s) for s in ("2026-12-09T10:17:00Z", "2026-12-10T10:20:00Z", "2026-12-11T10:40:00Z", "2026-12-12T10:10:00Z")]
    arten = [[b["art"] for b in waechter.befunde(starts[i], {}, {"taeglich": [laeuft if i == 1 else rot]}, SB, {}, ab=starts[i - 1])]
             for i in (1, 2, 3)]
    assert arten == [[], ["rot"], []]


def test_zittern_in_beide_richtungen_ohne_luecke_und_doppel():
    starts = [_z(f"2026-12-{d:02d}T{hm}:00Z") for d, hm in ((9, "10:17"), (10, "10:40"), (11, "10:05"), (12, "10:30"), (13, "10:17"))]
    laeufe, t = [], starts[0] + timedelta(minutes=5)
    while t <= starts[-1]:  # alle 5 min endet ein roter Lauf, auch genau auf den Wächterzeiten
        laeufe.append(_rot(len(laeufe), f"{t:%Y-%m-%dT%H:%M:%SZ}"))
        t += timedelta(minutes=5)
    sb = {**SB, "stuendlich": {"repo": "oeffentlich", "umgebaut": False, "nachstart": "melden"}}
    gemeldet, ausgeblieben = [], 0
    for vorher, jetzt in zip(starts, starts[1:]):
        b = waechter.befunde(jetzt, {"stuendlich": ["0 0-23 * * *"]}, {"taeglich": laeufe, "stuendlich": []}, sb, {}, ab=vorher)
        gemeldet += [x["text"] for x in b if x["art"] == "rot"]
        ausgeblieben += sum(x["art"] == "ausgeblieben" for x in b)
    assert sorted(gemeldet) == sorted(f"Lauf {l['id']} rot (failure)" for l in laeufe)  # jeder genau einmal
    assert ausgeblieben == 96  # volle Stunden in (09.12. 07:17, 13.12. 07:17]


def test_ausgefallener_waechtertag_deckt_48_stunden():
    jetzt, ab = _z("2026-12-12T10:17:00Z"), _z("2026-12-10T10:17:00Z")
    rote = [_rot(1, "2026-12-10T20:00:00Z"), _rot(2, "2026-12-11T09:00:00Z")]
    b = waechter.befunde(jetzt, PLAN, {"taeglich": rote}, SB, {}, ab=ab)
    assert [(x["art"], x["text"], x["nachstarten"]) for x in b] == [
        ("ausgeblieben", "geplant 04:00 UTC, kein Lauf", True), ("ausgeblieben", "geplant 04:00 UTC, kein Lauf", False),
        ("rot", "Lauf 1 rot (failure)", False), ("rot", "Lauf 2 rot (failure)", False)]


WRUNS = "/repos/o/r/actions/workflows/waechter.yml/runs"


def _w(i, start, c="success"):
    return {"event": "schedule", "id": i, "conclusion": c, "status": "completed",
            "created_at": start, "run_started_at": start, "updated_at": start}


def _abruf(api):
    return [p["created"] for u, p, _ in api.gets if u.endswith(RUNS)]


def test_untergrenze_aus_letztem_erfolgreichem_waechter(tmp_path, monkeypatch):
    eigene = [_w(5, "2026-12-08T10:17:00Z"), _w(6, "2026-12-09T10:17:00Z", "failure"), _w(7, "2026-12-10T10:17:00Z")]
    routes = {WRUNS: (200, {"workflow_runs": eigene}), RUNS: (200, {"workflow_runs": []})}
    # laufender Lauf 7 zählt nicht, roter Lauf 6 auch nicht -> U = 08.12. 10:17, Abruf ab U - 3 h - 7 h
    code, api = _lauf_api(tmp_path, monkeypatch, routes, run_id="7")
    assert code == 0 and _abruf(api) == [">=2026-12-08T00:17:00Z"]
    # 35 Tage: nach > 8 Tagen Pause greift sonst still der 24-h-Rückfall statt der 7-Tage-Meldung
    assert [p["created"] for u, p, _ in api.gets if u.endswith(WRUNS)] == [">=2026-11-05T10:17:00Z"]
    _, api = _lauf_api(tmp_path, monkeypatch, routes)  # ohne GITHUB_RUN_ID wird nichts ausgeschlossen
    assert _abruf(api) == [">=2026-12-10T00:17:00Z"]


def test_ohne_vorlauf_rueckfall_24_stunden(tmp_path, monkeypatch):
    code, api = _lauf_api(tmp_path, monkeypatch, {RUNS: (200, {"workflow_runs": []}), WRUNS: (200, {"workflow_runs": [_w(6, "2026-12-09T10:17:00Z", "failure")]})})
    assert code == 0 and _abruf(api) == [">=2026-12-09T00:17:00Z"] and "nicht lesen" not in api.log


def test_vorlauf_nicht_lesbar_rueckfall_und_lesefehler(tmp_path, monkeypatch):
    code, api = _lauf_api(tmp_path, monkeypatch, {RUNS: (200, {"workflow_runs": []}), WRUNS: (500, {})})
    assert code == 1 and _abruf(api) == [">=2026-12-09T00:17:00Z"]
    assert api.texte == [] and f"{WRUNS}: HTTP 500" in api.log and "kein Lauf" in api.log


def test_untergrenze_hoechstens_sieben_tage(tmp_path, monkeypatch):
    routes = {RUNS: (200, {"workflow_runs": []}), WRUNS: (200, {"workflow_runs": [_w(5, "2026-12-02T10:00:00Z")]})}
    code, api = _lauf_api(tmp_path, monkeypatch, routes)
    assert _abruf(api) == [">=2026-12-03T00:17:00Z"] and "Wächter lief seit über 7 Tagen nicht erfolgreich" in api.texte[0]
    # Telegram ja, aber grün: sonst zählt dieser Lauf nicht als Erfolg und die Meldung käme täglich wieder
    assert code == 0 and "kein Lauf" not in api.texte[0]  # nachgestarteter Tageslauf nur im Protokoll


def test_lange_pause_wird_gemeldet_und_erholt_sich_am_naechsten_tag(tmp_path, monkeypatch):
    erfolge = [_w(5, "2026-11-30T10:17:00Z")]  # 10 Tage vor J

    def wrunds(p, h):  # filtert wie GitHub nach created
        return 200, {"workflow_runs": [l for l in erfolge if l["created_at"] >= p["created"][2:]]}
    routes = {RUNS: (200, {"workflow_runs": []}), WRUNS: wrunds}
    code, api = _lauf_api(tmp_path, monkeypatch, routes)
    assert code == 0 and _abruf(api) == [">=2026-12-03T00:17:00Z"]
    assert "über 7 Tagen" in api.texte[0]
    erfolge.append(_w(6, J.strftime("%Y-%m-%dT%H:%M:%SZ")))  # dieser Lauf war grün
    code, api = _lauf_api(tmp_path, monkeypatch, routes, jetzt=J + timedelta(days=1))
    assert code == 0 and api.texte == []


def test_luecke_im_hauptprogramm(tmp_path, monkeypatch):
    jetzt = _z("2026-12-11T10:40:00Z")
    eigene = [_w(5, "2026-12-10T10:20:00Z"), {**_w(6, "2026-12-11T10:40:00Z", None), "status": "in_progress"}]
    taeglich = [{**_rot(9, "2026-12-10T10:25:00Z", "timed_out"), "created_at": "2026-12-10T04:50:00Z"},
                _lauf("schedule", "04:01", "success", tag=11)]
    routes = {WRUNS: (200, {"workflow_runs": eigene}), RUNS: (200, {"workflow_runs": taeglich})}
    code, api = _lauf_api(tmp_path, monkeypatch, routes, jetzt=jetzt, run_id="6")
    assert code == 0 and api.texte == [] and "Lauf 9 rot (timed_out)" in api.log and "kein Lauf" not in api.log


def test_ein_spaeter_lauf_erklaert_nur_einen_zeitpunkt():
    b = waechter.befunde(J, {"karriere-suche": ["0 0-3 * * *"]}, {"karriere-suche": [_lauf("schedule", "06:30", "success")]}, SB, {})
    assert [(x["text"], x["nachstarten"]) for x in b] == [
        ("geplant 00:00 UTC, kam erst 06:30 UTC", False), ("geplant 01:00 UTC, kein Lauf", True),
        ("geplant 02:00 UTC, kein Lauf", False), ("geplant 03:00 UTC, kein Lauf", False)]


@pytest.mark.parametrize("pfad,body,erwartet", [
    ("/repos/o/r", [], "/repos/o/r: unerwartete Antwort"),
    ("/repos/o/r/git/trees/main", {"tree": None}, "/repos/o/r/git/trees/main: unerwartete Antwort"),
    ("/repos/o/r/git/trees/main", {"tree": [], "truncated": True}, "/repos/o/r/git/trees/main: Dateibaum abgeschnitten"),
    (RUNS, {"workflow_runs": None}, f"{RUNS}: unerwartete Antwort"),
    (RUNS, lambda p, h: (200, {"workflow_runs": [{"created_at": "2026-12-10T08:00:00Z", "updated_at": "2026-12-10T08:00:00Z"}] * 100}), f"{RUNS}: zu viele Seiten"),
])
def test_formfehler_nennen_pfad(tmp_path, monkeypatch, pfad, body, erwartet):
    code, api = _privat(tmp_path, monkeypatch, {**_privat_routes(), pfad: body if callable(body) else (200, body)})
    assert code == 1 and erwartet in api.log


def test_jobs_formfehler_nennt_pfad(tmp_path, monkeypatch):
    routes = {RUNS: (200, {"workflow_runs": [{**_lauf("schedule", "04:01", "success"), "id": 10}]}),
              "/repos/o/r/actions/runs/10/jobs": (200, [])}
    code, api = _lauf_api(tmp_path, monkeypatch, routes, sb={"taeglich": {"repo": "oeffentlich", "umgebaut": True, "nachstart": "ja"}})
    assert code == 1 and "/repos/o/r/actions/runs/10/jobs: unerwartete Antwort" in api.log


def test_falsche_argumente_melden_absturz():
    texte = []
    code = waechter.main(["--repo", "o/r", "--workflows", ".", "--art", "falsch"], senden=lambda t: texte.append(t) or True)
    assert code == 1 and len(texte) == 1 and texte[0].startswith("Wächter abgestürzt (SystemExit")


# ---- Frühwarnung (Plan Ladezeit L4): db_gesundheit() über PostgREST, Fake-Antworten, kein Netz ----
SUPA = "https://x.supabase.test"
RPC = SUPA + "/rest/v1/rpc/db_gesundheit"
LAEUFE = SUPA + "/rest/v1/laeufe"
GUT = {"probe_ms": 40.2, "db_summe_bytes": 400_000_000, "vorrat_alter_s": 1200}


def _gesund(tmp_path, monkeypatch, antwort, secrets=True, laeufe=(200, [])):
    """antwort: (status, body) oder eine Ausnahme; liefert (Exit-Code, Fake-API)."""
    for k, v in (("SUPABASE_URL", SUPA + "/"), ("SUPABASE_SERVICE_KEY", "geheim-schluessel")):
        monkeypatch.setenv(k, v) if secrets else monkeypatch.delenv(k, raising=False)

    def route(*a):
        if isinstance(antwort, Exception):
            raise antwort
        return antwort
    ok = _lauf("schedule", "04:01", "success", tag=10)
    code, api = _lauf_api(tmp_path, monkeypatch, {RUNS: (200, {"workflow_runs": [ok]}), RPC: route, LAEUFE: laeufe},
                          extra=["--db-gesundheit"])
    assert "geheim-schluessel" not in api.log + "".join(api.texte)
    return code, api


# ---- P201: Werte des letzten Täglichen Laufs; nur ins Protokoll, nie Telegram, nie rot ----
LAUF_GUT = {"datum": "2026-12-31", "laufzeit": 150.2, "frist": [], "anfragen": 9000,
            "phasen": {"firmen": 70.1, "vorbereitung": 4, "ki": 60, "filterwerte": 8, "rest": 8.1},
            "ausland": {"ohne_land": 1000, "geschlossen": 12, "ort_ergaenzt": 40, "bremse": 0, "neu_ohne_beleg": 150}}


@pytest.mark.parametrize("aenderung, text", [
    ({"ausland": {**LAUF_GUT["ausland"], "bremse": 501}}, "Bremse im Ortsfilter: 501 Auslandsstellen auf einmal erkannt, keine geschlossen"),
    ({"ausland": {**LAUF_GUT["ausland"], "neu_ohne_beleg": 151}}, "151 Stellen nur ohne Ortsbeleg behalten (Grenze 150)"),
    ({"ausland": {**LAUF_GUT["ausland"], "ohne_land": 1001}}, "1001 offene Stellen ohne Land (Grenze 1000)"),
    ({"laufzeit": 240}, "240 min (Grenze 240 min; firmen 70.1, vorbereitung 4, ki 60, filterwerte 8, rest 8.1)"),
    ({"anfragen": 30_001}, "30001 Datenbank-Anfragen (Grenze 30000)"),
    ({"frist": ["ki", "filterwerte"]}, "Zeitfrist erreicht: ki, filterwerte"),
])
def test_laufwerte_warnen_nur_im_protokoll(tmp_path, monkeypatch, aenderung, text):
    code, api = _gesund(tmp_path, monkeypatch, (200, GUT), laeufe=(200, [{**LAUF_GUT, **aenderung}]))
    assert code == 0 and api.texte == [] and f"Täglicher Lauf 2026-12-31: {text}" in api.log and "1 Befund(e)" in api.log


def test_laufwerte_liest_den_neuesten_fertigen_bericht(aufbau, tmp_path, monkeypatch):
    # Zwischenbericht (nach dem Firmenabruf, `frist` fehlt noch) zählt nicht: Am 26.12.2026 lief der Wächter mitten im Lauf
    berichte = []
    monkeypatch.setattr(db, "speichere_lauf", lambda bericht, lauf_id=None: berichte.append(dict(bericht)) or 1)
    ordner, _ = aufbau([firma("A", "a")], {"a": lambda _, **k: [stelle("1")]})
    run.lauf("2026-12-31", ordner)
    _, api = _gesund(tmp_path, monkeypatch, (200, GUT), laeufe=(200, [LAUF_GUT]))
    (params,) = [p for url, p, _ in api.gets if url == LAEUFE]
    assert params["order"] == "id.desc" and params["limit"] == 1 and params["bericht->frist"] == "not.is.null"
    assert "frist" not in berichte[0]
    assert set(re.findall(r"bericht->(\w+)", params["select"])) <= set(berichte[-1])  # Felder heißen wie im echten Bericht


@pytest.mark.parametrize("zeilen", [[LAUF_GUT], [], [{"datum": "2026-12-29", "laufzeit": 114.8, "frist": None, "anfragen": None, "phasen": None, "ausland": None}]])
def test_laufwerte_ruhig_bei_gutem_leerem_oder_altem_bericht(tmp_path, monkeypatch, zeilen):
    code, api = _gesund(tmp_path, monkeypatch, (200, GUT), laeufe=(200, zeilen))
    assert code == 0 and api.texte == [] and api.log == ""


@pytest.mark.parametrize("antwort", [(503, "kaputt"), (200, {"code": "x"}), (200, ["x"]), (200, [{"laufzeit": "x", "frist": 3, "anfragen": "y"}])])
def test_laufwerte_nicht_lesbar_ist_befund_kein_absturz(tmp_path, monkeypatch, antwort):
    code, api = _gesund(tmp_path, monkeypatch, (200, GUT), laeufe=antwort)
    assert code == 0 and api.texte == [] and "Werte des letzten Laufs nicht lesbar" in api.log


def test_gesundheit_ohne_flag_kein_aufruf(tmp_path, monkeypatch):
    ok = _lauf("schedule", "04:01", "success", tag=10)
    code, api = _lauf_api(tmp_path, monkeypatch, {RUNS: (200, {"workflow_runs": [ok]})})
    assert code == 0 and api.posts == [] and api.texte == []


def test_gesundheit_gut_keine_meldung(tmp_path, monkeypatch):
    code, api = _gesund(tmp_path, monkeypatch, (200, GUT))
    assert code == 0 and api.texte == [] and api.log == ""
    url, body = api.posts[0]
    assert url == RPC and body == {}


@pytest.mark.parametrize("aenderung, text", [
    ({"probe_ms": 1500.4}, "Probelauf 1500 ms"),
    ({"db_summe_bytes": waechter.GRENZE_DB_BYTES + 1}, str(waechter.GRENZE_DB_BYTES // 1_000_000)),
    ({"vorrat_alter_s": waechter.GRENZE_VORRAT_S + 1}, "Vorrat"),
])
def test_gesundheit_schwellen_melden_per_telegram_ohne_rot(tmp_path, monkeypatch, aenderung, text):
    code, api = _gesund(tmp_path, monkeypatch, (200, {**GUT, **aenderung}))
    assert code == 0 and len(api.texte) == 1 and text in api.texte[0] and "Datenbank" in api.texte[0]


@pytest.mark.parametrize("aenderung", [{"probe_ms": waechter.GRENZE_PROBE_MS}, {"db_summe_bytes": waechter.GRENZE_DB_BYTES}, {"vorrat_alter_s": waechter.GRENZE_VORRAT_S}])
def test_gesundheit_genau_an_der_grenze_ist_ruhig(tmp_path, monkeypatch, aenderung):
    code, api = _gesund(tmp_path, monkeypatch, (200, {**GUT, **aenderung}))
    assert code == 0 and api.texte == []


def test_gesundheit_leerer_vorrat_und_fehlende_summe_werden_gemeldet(tmp_path, monkeypatch):
    code, api = _gesund(tmp_path, monkeypatch, (200, {**GUT, "vorrat_alter_s": None, "db_summe_bytes": None}))
    assert code == 0 and "Vorrat leer" in api.texte[0] and "Datenbanken nicht lesbar" in api.texte[0]


@pytest.mark.parametrize("antwort", [(404, {"code": "PGRST202", "message": "x"}), (404, {})])
def test_gesundheit_funktion_fehlt_ist_klarer_befund_kein_absturz(tmp_path, monkeypatch, antwort):
    # ausfall("supabase", "funktion_fehlt")
    code, api = _gesund(tmp_path, monkeypatch, antwort)
    assert code == 0 and len(api.texte) == 1 and "Frühwarnung inaktiv: 057 nicht eingespielt" in api.texte[0]


@pytest.mark.parametrize("antwort, code", [((404, {"code": "42P01"}), "42P01"), ((404, {"code": "42883"}), "42883"),
                                            ((401, {"code": "PGRST301"}), "PGRST301")])
def test_gesundheit_anderer_404_oder_status_nennt_postgrest_code_statt_057(tmp_path, monkeypatch, antwort, code):
    _, api = _gesund(tmp_path, monkeypatch, antwort)
    assert f"HTTP {antwort[0]} {code}" in api.texte[0] and "057 nicht eingespielt" not in api.texte[0]


def test_gesundheit_zeitueberschreitung_ist_befund(tmp_path, monkeypatch):
    # ausfall("supabase", "zeitueberschreitung")
    import requests
    code, api = _gesund(tmp_path, monkeypatch, requests.Timeout("langsam"))
    assert code == 0 and "Zeitüberschreitung" in api.texte[0] and "20 s" in api.texte[0]


def test_gesundheit_datenbank_abbruch_57014_ist_befund(tmp_path, monkeypatch):
    # ausfall("supabase", "abbruch_57014")
    code, api = _gesund(tmp_path, monkeypatch, (500, {"code": "57014", "message": "canceling statement due to statement timeout"}))
    assert code == 0 and "Probelauf abgebrochen" in api.texte[0]


@pytest.mark.parametrize("antwort", [(401, {}), (503, "kaputt"), (200, [1]), (200, {"probe_ms": "x"})])
def test_gesundheit_sonstige_fehler_sind_befund_kein_absturz(tmp_path, monkeypatch, antwort):
    # ausfall("supabase", "zugang")
    code, api = _gesund(tmp_path, monkeypatch, antwort)
    assert code == 0 and len(api.texte) == 1 and "Frühwarnung" in api.texte[0]


def test_gesundheit_verbindungsfehler_ist_befund(tmp_path, monkeypatch):
    # ausfall("supabase", "verbindung")
    import requests
    code, api = _gesund(tmp_path, monkeypatch, requests.ConnectionError("https://x.supabase.test geheim-schluessel"))
    assert code == 0 and "nicht erreichbar" in api.texte[0]


def test_gesundheit_secrets_fehlen_ist_befund_ohne_aufruf(tmp_path, monkeypatch):
    # ausfall("supabase", "secrets_fehlen")
    code, api = _gesund(tmp_path, monkeypatch, (200, GUT), secrets=False)
    assert code == 0 and "Supabase-Secrets fehlen" in api.texte[0] and api.posts == []
