"""Täglicher Lauf: Ergebnisregel (Paket 6, Task 4). Rot = unser Fehler, abgelaufener Schlüssel oder keine Firma ohne Fehler;
grün + Notiz „teilweise“ = fremder Ausfall; verschobene Firmen und Zeitfrist sind Alltag und bleiben vollständig mit Notiz (Q811).
Attrappen in der Antwortform der Dienste."""
import time
from types import SimpleNamespace

import pytest
import requests

from scraper import db, digest, ki, lauf, nachruesten, run, telegram
from scraper.fehler import DatenbankFehler
from tests.test_ki import GUT, Antwort, kidb, poster  # noqa: F401  (kidb ist eine Fixture)
from tests.test_run import aufbau, firma, stelle  # noqa: F401  (aufbau ist eine Fixture)

ECHT_REQ = db._req  # vor jedem monkeypatch der Fixtures


@pytest.fixture(autouse=True)
def _umgebung(tmp_path, monkeypatch):
    monkeypatch.setenv("GITHUB_OUTPUT", str(tmp_path / "out"))
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(tmp_path / "summary"))
    monkeypatch.delenv("PLAYWRIGHT_FEHLT", raising=False)
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.setattr(telegram, "letzter_fehler", None)
    ki.AUSFAELLE.clear()
    yield
    ki.AUSFAELLE.clear()


def _notiz(tmp_path):
    p = tmp_path / "summary"
    return p.read_text(encoding="utf-8") if p.exists() else ""


def _main(aufbau, monkeypatch, firmen=None, adapter=None):
    d, t = aufbau(firmen or [firma("A", "a")], {"a": adapter or (lambda _, **k: [stelle("1")])})
    echt = run.lauf
    monkeypatch.setattr(run, "lauf", lambda heute: echt(heute, d))  # nie nach data/ schreiben
    gesendet = []
    return lambda: run.main("2026-12-11", senden=gesendet.append), gesendet, t


def _db_fehler(monkeypatch, status=None, code=None, wirft=None):
    """Die Ausnahme, die db._req wirklich wirft (echter Code, Antwort in der Form von PostgREST)."""
    class Resp:
        ok = False
        status_code = status
        text = ""
        def json(self):
            return {"code": code, "message": "x", "details": None, "hint": None}
    def anfrage(*a, **k):
        if wirft:
            raise wirft
        return Resp()
    with monkeypatch.context() as m:
        m.setattr(db, "_lade_env", lambda: None)
        m.setenv("SUPABASE_URL", "https://datenbank.example.invalid")
        m.setenv("SUPABASE_SERVICE_KEY", "geheim")
        m.setattr(db._SITZUNG, "request", anfrage)
        with pytest.raises(DatenbankFehler) as e:
            ECHT_REQ("GET", "jobs")
    return e.value


def _wirft(e):
    def f(*a, **k):
        raise e
    return f


# --- Regeln von lauf.abschliessen / ist_fremd ---

def test_teilweise_ohne_ausnahme_gruen_mit_notiz(tmp_path):
    assert lauf.abschliessen("taeglich", 5, 1, teilweise="121 Firmen verschoben", senden=pytest.fail) == 0
    assert "121 Firmen verschoben" in _notiz(tmp_path)
    assert "ausgang=teilweise" in (tmp_path / "out").read_text()


def test_mindestergebnis_schlaegt_teilweise(tmp_path):
    gesendet = []
    assert lauf.abschliessen("taeglich", 0, 1, teilweise="x", senden=gesendet.append) == 1
    assert "Mindestergebnis verfehlt" in gesendet[0]


def test_eigener_fehler_schlaegt_teilweise(tmp_path):
    assert lauf.abschliessen("taeglich", 5, 1, ValueError("x"), teilweise="x", senden=lambda _: None) == 1


def test_netzfehler_der_datenbank_ohne_status_ist_fremd(monkeypatch):
    assert lauf.ist_fremd(_db_fehler(monkeypatch, wirft=requests.ConnectTimeout()))
    assert not lauf.ist_fremd(DatenbankFehler("GET", "jobs"))


def test_groq_zugang_ist_nicht_fremd_aber_ausfall_schon():
    assert lauf.ist_zugang(ki.GroqWeg("HTTP 401", 401)) and not lauf.ist_fremd(ki.GroqWeg("HTTP 403", 403))
    assert lauf.ist_fremd(ki.GroqWeg("HTTP 503", 503))


# --- Täglicher Lauf: Ausgang ---

def test_vollstaendig(aufbau, monkeypatch, tmp_path, capsys):
    main, gesendet, _ = _main(aufbau, monkeypatch)
    assert main() == 0 and gesendet == []
    assert "ERGEBNIS taeglich vollstaendig 1" in capsys.readouterr().out


# ausfall("karriereseiten", "alle_fehlgeschlagen")
def test_alle_firmen_fehlgeschlagen_ist_rot(aufbau, monkeypatch, tmp_path):
    def kaputt(_, **k):
        raise RuntimeError("kaputt")
    main, gesendet, _ = _main(aufbau, monkeypatch, adapter=kaputt)
    assert main() == 1 and gesendet == []  # kein Telegram (E1): rot + Protokoll
    assert "Mindestergebnis verfehlt" in _notiz(tmp_path)


def _verschoben(aufbau, monkeypatch):  # zwei Firmen, die erste verbraucht das Firmen-Budget -> eine wird verschoben
    monkeypatch.setattr(run, "PARALLEL", 1)
    def adapter(_, **k):
        monkeypatch.setattr(run, "FIRMEN_BUDGET_S", -1)
        return []
    d, t = aufbau([firma("A", "a"), firma("B", "a")], {"a": adapter})
    echt = run.lauf
    monkeypatch.setattr(run, "lauf", lambda heute: echt(heute, d))


# Q811: Verschiebung ist Alltag -> vollständig + Notiz, sonst meldet der Wächter dauerhaft „3× teilweise in Folge“
def test_verschobene_firmen_vollstaendig_mit_notiz(aufbau, monkeypatch, tmp_path):
    _verschoben(aufbau, monkeypatch)
    assert run.main("2026-12-11", senden=pytest.fail) == 0
    assert "1 Firmen verschoben" in _notiz(tmp_path) and "ausgang=vollstaendig" in (tmp_path / "out").read_text()


def test_verschoben_plus_fremder_ausfall_bleibt_teilweise(aufbau, monkeypatch, tmp_path):
    _verschoben(aufbau, monkeypatch)
    monkeypatch.setattr(db, "anforderung_spalte_da", _wirft(_db_fehler(monkeypatch, status=503, code="PGRST000")))
    assert run.main("2026-12-11", senden=pytest.fail) == 0
    notiz = _notiz(tmp_path)
    assert "1 Firmen verschoben" in notiz and "anforderungen" in notiz and "ausgang=teilweise" in (tmp_path / "out").read_text()


def test_zeitfrist_vollstaendig_mit_notiz(aufbau, monkeypatch, tmp_path):
    main, _, _ = _main(aufbau, monkeypatch)
    monkeypatch.setattr(run, "LAUF_BUDGET_MIN", 0)
    monkeypatch.setattr(run, "RESERVE_MIN", 0)
    assert main() == 0
    assert "Zeitfrist erreicht" in _notiz(tmp_path) and "ausgang=vollstaendig" in (tmp_path / "out").read_text()


# ausfall("supabase", "verbindung")
def test_supabase_verbindung_phase_teilweise(aufbau, monkeypatch, tmp_path):
    fehler = _db_fehler(monkeypatch, wirft=requests.ConnectionError("https://geheim.example"))
    monkeypatch.setattr(db, "stellen_ohne_deutsch", _wirft(fehler))
    main, gesendet, _ = _main(aufbau, monkeypatch)
    assert main() == 0 and gesendet == []
    assert "deutsch" in _notiz(tmp_path) and "geheim" not in _notiz(tmp_path)


# ausfall("supabase", "5xx")
def test_supabase_5xx_phase_teilweise(aufbau, monkeypatch, tmp_path):
    monkeypatch.setattr(db, "anforderung_spalte_da", _wirft(_db_fehler(monkeypatch, status=503, code="PGRST000")))
    main, gesendet, _ = _main(aufbau, monkeypatch)
    assert main() == 0 and gesendet == []
    assert "anforderungen" in _notiz(tmp_path) and "ausgang=teilweise" in (tmp_path / "out").read_text()


# ausfall("supabase", "zugang")
def test_supabase_zugang_rot_und_telegram(aufbau, monkeypatch, tmp_path):
    monkeypatch.setattr(db, "stellen_ohne_deutsch", _wirft(_db_fehler(monkeypatch, status=401, code="PGRST301")))
    main, gesendet, _ = _main(aufbau, monkeypatch)
    assert main() == 1
    assert len(gesendet) == 1 and "401 PGRST301" in gesendet[0]


def test_eigener_fehler_einer_phase_rot_ohne_telegram(aufbau, monkeypatch, tmp_path):
    monkeypatch.setattr(db, "stellen_ohne_deutsch", _wirft(ValueError("geheim")))
    main, gesendet, _ = _main(aufbau, monkeypatch)
    assert main() == 1 and gesendet == []
    assert "ValueError" in _notiz(tmp_path) and "geheim" not in _notiz(tmp_path)


def test_ausnahme_aus_lauf_wird_eingestuft_phase_ausnahme_bleibt_die_gezaehlte(aufbau, monkeypatch, tmp_path):
    main, gesendet, _ = _main(aufbau, monkeypatch)
    monkeypatch.setattr(run, "_original_suche", _wirft(KeyError("phase")))  # fängt selbst nichts mehr
    def speichern_kaputt(bericht, lauf_id=None):
        if lauf_id is not None:
            raise _db_fehler(monkeypatch, status=503, code="PGRST000")  # Endbericht scheitert, während KeyError läuft
        return 1
    monkeypatch.setattr(db, "speichere_lauf", speichern_kaputt)
    assert main() == 1  # KeyError bleibt die Ausnahme (unser Fehler), nicht der Speicherfehler (fremd)
    assert "KeyError" in _notiz(tmp_path)


def test_speicherfehler_ohne_phasenausnahme_laeuft_durch(aufbau, monkeypatch, tmp_path):
    main, gesendet, _ = _main(aufbau, monkeypatch)
    def speichern_kaputt(bericht, lauf_id=None):
        if lauf_id is not None:
            raise ValueError("Endbericht")
        return 1
    monkeypatch.setattr(db, "speichere_lauf", speichern_kaputt)
    assert main() == 1 and "ValueError" in _notiz(tmp_path)


# --- Wikidata ---

def _mit_wikidata_original(monkeypatch, fehler):
    echt = run.wikidata.suche_eigentuemer
    monkeypatch.setattr(run.wikidata, "suche_eigentuemer", lambda ids: echt(ids, _wirft(fehler)))
    monkeypatch.setattr(db, "ki_version_da", lambda: True)
    monkeypatch.setattr(db, "filter_stellen", lambda s: [])
    monkeypatch.setattr(db, "geschlossene_notizen", lambda h: {})
    monkeypatch.setattr(db, "schreibe_werte", lambda *a: 0)
    monkeypatch.setattr(db, "firmen_werte", lambda: [{"wikidata_id": "Q1001", "eigentuemer": None}])
    monkeypatch.setattr(run.filterwerte, "aenderungen", lambda *a: {})
    monkeypatch.setattr(run.filterwerte, "firmenwerte", lambda *a: [])
    monkeypatch.setattr(run, "wende_korrekturen_an", lambda f, p: [])
    run.LAUFSTAND.update({"fremd": [], "eigene": []})
    run._filterwerte("2026-12-11", [], run.Path("."))
    return run.LAUFSTAND


# ausfall("wikidata", "5xx")
def test_wikidata_5xx_ist_teilergebnis(monkeypatch):
    antwort = requests.Response()
    antwort.status_code = 503
    try:
        antwort.raise_for_status()
    except requests.HTTPError as e:
        stand = _mit_wikidata_original(monkeypatch, e)
    assert stand["eigene"] == [] and len(stand["fremd"]) == 1 and stand["fremd"][0].startswith("wikidata: HTTPError: HTTP 503")


# ausfall("wikidata", "zeitueberschreitung")
def test_wikidata_zeitueberschreitung_ist_teilergebnis(monkeypatch):
    stand = _mit_wikidata_original(monkeypatch, requests.ReadTimeout())
    assert stand["eigene"] == [] and stand["fremd"][0].startswith("wikidata: ReadTimeout")


def test_wikidata_eigener_fehler_ist_nicht_fremd(monkeypatch):
    stand = _mit_wikidata_original(monkeypatch, ValueError("SPARQL-Antwort ungültig"))
    assert stand["fremd"] == [] and len(stand["eigene"]) == 1


# --- Groq / Cloudflare (echte Antwortformen aus test_ki) ---

def _auswerten_mit(kidb, monkeypatch, groq, cloudflare=None):
    kidb.stelle("1")
    if cloudflare:
        monkeypatch.setenv("CLOUDFLARE_ACCOUNT_ID", "abc123")
        monkeypatch.setenv("CLOUDFLARE_API_TOKEN", "cf")
    monkeypatch.setenv("GROQ_API_KEY", "k")
    gp, cp = poster(*groq), poster(*(cloudflare or []))
    frage = lambda t, m: ki.frage_groq(t, m, post=cp if m == ki.CLOUDFLARE else gp, schlaf=lambda s: None)
    return ki.auswerten("2026-12-11", frage=frage)


# ausfall("groq", "erschoepft")
def test_groq_erschoepft_ist_teilergebnis(kidb, monkeypatch):
    _auswerten_mit(kidb, monkeypatch, [Antwort(429, text="Rate limit reached ... tokens per day (TPD) ...")])
    (e,) = ki.AUSFAELLE
    assert isinstance(e, ki.Erschoepft) and lauf.ist_fremd(e)


# ausfall("groq", "weg")
def test_groq_weg_ist_teilergebnis(kidb, monkeypatch):
    _auswerten_mit(kidb, monkeypatch, [Antwort(503, text="")] * 4)
    (e,) = ki.AUSFAELLE
    assert isinstance(e, ki.GroqWeg) and lauf.ist_fremd(e)


# ausfall("groq", "haenger")
def test_groq_haenger_in_der_titelpruefung_haelt_den_lauf_nicht_auf(aufbau, monkeypatch, tmp_path):
    main, gesendet, _ = _main(aufbau, monkeypatch)
    monkeypatch.setenv("GROQ_API_KEY", "k")
    monkeypatch.setattr(ki, "ANFRAGE_S", 0.05)
    monkeypatch.setattr(db, "ki_spalten_da", lambda: True)
    monkeypatch.setattr(db, "titel_ausblenden", lambda *a: 0)
    monkeypatch.setattr(db, "nein_loeschen", lambda: 0)
    monkeypatch.setattr(db, "titel_kandidaten", lambda: [{"id": "1", "titel": "Analyst", "unternehmen": "A"}])
    echt = ki.anfrage
    monkeypatch.setattr(ki, "anfrage", lambda t, m, post, schlaf, **k: echt(t, m, lambda *a, **kw: time.sleep(5), lambda s: None, **k))
    weiter = []
    monkeypatch.setattr(ki, "auswerten", lambda *a, **k: weiter.append("auswerten") or {})
    monkeypatch.setattr(ki, "nachfuellen", lambda **k: weiter.append("nachfuellen") or 0)
    assert main() == 0 and gesendet == []
    assert weiter == ["auswerten", "nachfuellen"]
    assert "Gesamtgrenze" in _notiz(tmp_path) and "ausgang=teilweise" in (tmp_path / "out").read_text()


# ausfall("groq", "zugang")
def test_groq_zugang_ist_handlungsbedarf(kidb, monkeypatch):
    _auswerten_mit(kidb, monkeypatch, [Antwort(401, text='{"error":{"message":"Invalid API Key","code":"invalid_api_key"}}')])
    (e,) = ki.AUSFAELLE
    assert lauf.ist_zugang(e) and not lauf.ist_fremd(e)


# ausfall("cloudflare", "erschoepft")
def test_cloudflare_erschoepft_nach_groq_ist_teilergebnis(kidb, monkeypatch):
    voll = Antwort(status=429, text='{"errors":[{"code":3036,"message":"You have used up your daily free allocation of 10,000 neurons."}]}')
    _auswerten_mit(kidb, monkeypatch, [Antwort(429, text="tokens per day (TPD)")], [voll])
    (e,) = ki.AUSFAELLE  # Groq allein (mit Ausweichanbieter) zählt nicht, erst wenn auch Cloudflare leer ist
    assert isinstance(e, ki.Erschoepft) and e.modell == ki.CLOUDFLARE


# ausfall("cloudflare", "zugang")
def test_cloudflare_zugang_ist_handlungsbedarf(kidb, monkeypatch):
    fehler = Antwort(401, text='{"success":false,"errors":[{"code":10000,"message":"Authentication error"}]}')
    _auswerten_mit(kidb, monkeypatch, [Antwort(429, text="tokens per day (TPD)")], [fehler])
    (e,) = ki.AUSFAELLE
    assert lauf.ist_zugang(e)


def test_ki_ausfall_kommt_in_der_laufphase_an(kidb, monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "k")
    echt = ki.auswerten
    monkeypatch.setattr(ki, "auswerten", lambda heute, **k: echt(
        heute, frage=lambda t, m: ki.frage_groq(t, m, post=poster(Antwort(429, text="tokens per day (TPD)")), schlaf=lambda s: None), **k))
    monkeypatch.setattr(ki, "titel_vorpruefung", lambda **k: {})
    monkeypatch.setattr(ki, "nachfuellen", lambda **k: 0)
    kidb.stelle("1")
    run.LAUFSTAND.update({"fremd": [], "eigene": []})
    run._ki("2026-12-11")
    assert run.LAUFSTAND["eigene"] == [] and run.LAUFSTAND["fremd"][0].startswith("ki: Erschoepft") and ki.AUSFAELLE == []


# --- Playwright ---

# ausfall("playwright", "installation")
def test_ohne_browser_wird_nachruesten_uebersprungen_und_teilweise(aufbau, monkeypatch, tmp_path):
    monkeypatch.setenv("PLAYWRIGHT_FEHLT", "1")
    monkeypatch.setattr(nachruesten, "lauf", lambda **k: pytest.fail("ohne Browser darf nichts als „nicht lesbar“ abgehakt werden"))
    main, gesendet, _ = _main(aufbau, monkeypatch)
    assert main() == 0 and gesendet == []
    assert "Browser nicht installiert" in _notiz(tmp_path)


def test_nachruesten_groq_erschoepft_teilweise(aufbau, monkeypatch, tmp_path):
    def lauf_(**k):
        ki.AUSFAELLE.append(ki.Erschoepft(ki.GROSS, "TPD"))
        return {}
    monkeypatch.setattr(nachruesten, "lauf", lauf_)
    main, _, _ = _main(aufbau, monkeypatch)
    assert main() == 0 and "nachruesten: Erschoepft" in _notiz(tmp_path)


# --- Telegram im Digest (Job „zusammenfassung“) ---

def _digest(monkeypatch, antwort):
    """Echtes telegram.sende mit einer Antwort in Telegram-Form; digest.main gibt den Ausgangscode zurück."""
    monkeypatch.setenv("SEITE_URL", "https://example.invalid")
    monkeypatch.delenv("GITHUB_RUN_ID", raising=False)
    monkeypatch.setattr(db, "letzte_laeufe", lambda n: [{"stand": "2026-12-11"}, {"stand": "2026-12-10"}])
    monkeypatch.setattr(db, "admin_ids", lambda: [{"user_id": "a", "telegram_chat_id": "chat-a"}])
    monkeypatch.setattr(db, "digest_fenster", lambda o, i: {"ab": i, "gesendet_ids": []})
    monkeypatch.setattr(db, "digest_erfolg", lambda *a: pytest.fail("Fehlschlag darf keinen Versand bestätigen"))
    monkeypatch.setattr(db, "neue_stellen_seit", lambda ab: [dict(unternehmen="A", titel="Datenanalyst", id="A:1")])
    monkeypatch.setattr(db, "sichtbare_firmen", lambda o: {"A"})
    monkeypatch.setattr(db, "wunsch_und_stichwoerter", lambda o: ({"A"}, []))
    monkeypatch.setattr(db, "erinnerungs_daten", lambda o: (None, []))
    echt = telegram.sende
    monkeypatch.setattr(telegram, "sende", lambda text, **kw: echt(text, post=lambda *a, **k: antwort, token="t", chat=kw["chat"]))
    return digest.main("2026-12-11")


# ausfall("telegram", "fehler")
def test_digest_telegram_5xx_ist_teilweise(monkeypatch, tmp_path):
    antwort = SimpleNamespace(ok=False, status_code=502, json=lambda: {"ok": False, "error_code": 502, "description": "Bad Gateway"})
    assert _digest(monkeypatch, antwort) == 0
    assert "1 Telegram-Nachrichten nicht zugestellt" in _notiz(tmp_path)
    assert "ausgang=teilweise" in (tmp_path / "out").read_text()


# ausfall("telegram", "zugang")
def test_digest_telegram_401_ist_rot_ohne_telegram(monkeypatch, tmp_path):
    antwort = SimpleNamespace(ok=False, status_code=401, json=lambda: {"ok": False, "error_code": 401, "description": "Unauthorized"})
    assert _digest(monkeypatch, antwort) == 1
    assert "HTTP 401" in _notiz(tmp_path) and "ausgang=handlungsbedarf" in (tmp_path / "out").read_text()



# --- Workflow ---

def _jobs():
    import pathlib
    import yaml
    return yaml.safe_load((pathlib.Path(__file__).parent.parent / ".github/workflows/taeglich.yml").read_text(encoding="utf-8"))["jobs"]


def test_workflow_teilergebnis_schritte_und_playwright():
    schritte = _jobs()["lauf"]["steps"]
    teil = next(s for s in schritte if s.get("name") == lauf.TEILERGEBNIS_SCHRITT)
    assert "steps.scraper.outputs.ausgang == 'teilweise'" in teil["if"]
    install = next(s for s in schritte if "playwright install" in s.get("run", ""))
    assert install["continue-on-error"] is True and install["id"] == "playwright"
    assert "steps.playwright.outcome" in next(s for s in schritte if s.get("id") == "scraper")["env"]["PLAYWRIGHT_FEHLT"]


def test_workflow_zusammenfassung_exit_codes():
    schritte = _jobs()["zusammenfassung"]["steps"]
    treffer = next(s for s in schritte if s.get("id") == "treffer")
    assert "continue-on-error" not in treffer and "exit=$?" in treffer["run"]  # Exit-Code in die Ausgabe, Digest läuft immer
    namen = [s.get("name") for s in schritte]
    assert namen.index("Tägliche Zusammenfassungen") < namen.index(lauf.TEILERGEBNIS_SCHRITT) < namen.index("Suchen-Abgleich fehlgeschlagen")
    rot = next(s for s in schritte if s.get("name") == "Suchen-Abgleich fehlgeschlagen")
    assert "!= '0'" in rot["if"] and "!= '2'" in rot["if"] and "exit 1" in rot["run"]


# --- Fix-Runde 1 ---

def test_zwischenbericht_nicht_gespeichert_ist_rot(aufbau, monkeypatch, tmp_path):
    main, gesendet, _ = _main(aufbau, monkeypatch)
    fehler = _db_fehler(monkeypatch, status=503, code="PGRST000")
    monkeypatch.setattr(db, "speichere_lauf", _wirft(fehler))
    assert main() == 1  # fremder Fehler, aber ohne laeufe-Zeile gibt es kein Ergebnis (und keinen Digest)
    assert "Mindestergebnis verfehlt" in _notiz(tmp_path)


@pytest.mark.parametrize("status,code", [(400, "model_decommissioned"), (404, "model_not_found")])
def test_groq_4xx_ist_nicht_fremd_und_wird_vermerkt(kidb, monkeypatch, status, code):
    body = '{"error":{"message":"x","type":"invalid_request_error","code":"%s"}}' % code
    _auswerten_mit(kidb, monkeypatch, [Antwort(status, text=body)], None)
    (e,) = ki.AUSFAELLE
    assert e.status == status and not lauf.ist_fremd(e)


def test_groq_4xx_mit_ausweichanbieter_wird_trotzdem_vermerkt(kidb, monkeypatch):
    body = '{"error":{"code":"model_decommissioned"}}'
    _auswerten_mit(kidb, monkeypatch, [Antwort(400, text=body)], [Antwort(content=__import__("json").dumps(GUT))])
    (e,) = ki.AUSFAELLE
    assert not lauf.ist_fremd(e)


def test_groq_netzfehler_ohne_status_ist_fremd():
    assert lauf.ist_fremd(ki.GroqWeg("ConnectionError"))


def _digest_basis(monkeypatch):
    monkeypatch.setenv("SEITE_URL", "https://example.invalid")
    monkeypatch.delenv("GITHUB_RUN_ID", raising=False)
    monkeypatch.setattr(db, "letzte_laeufe", lambda n: [{"stand": "2026-12-11"}, {"stand": "2026-12-10"}])
    monkeypatch.setattr(db, "admin_ids", lambda: [{"user_id": "a", "telegram_chat_id": "chat-a"}])


def test_digest_vorbereitung_fremd_notiz_eigen_rot(monkeypatch, tmp_path):
    _digest_basis(monkeypatch)
    monkeypatch.setattr(db, "admin_ids", _wirft(_db_fehler(monkeypatch, status=503, code="PGRST000")))
    assert digest.main("2026-12-11") == 0 and "ausgang=teilweise" in (tmp_path / "out").read_text()
    monkeypatch.setattr(db, "admin_ids", _wirft(KeyError("bug")))
    assert digest.main("2026-12-11") == 1 and "KeyError" in _notiz(tmp_path)


def test_digest_je_admin_fremd_notiz_eigen_rot(monkeypatch, tmp_path):
    _digest_basis(monkeypatch)
    monkeypatch.setattr(db, "digest_fenster", _wirft(_db_fehler(monkeypatch, status=503, code="PGRST000")))
    assert digest.main("2026-12-11") == 0 and "ausgang=teilweise" in (tmp_path / "out").read_text()
    monkeypatch.setattr(db, "digest_fenster", _wirft(KeyError("bug")))
    assert digest.main("2026-12-11") == 1 and "KeyError" in _notiz(tmp_path)
