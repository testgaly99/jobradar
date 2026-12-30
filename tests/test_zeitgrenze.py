"""Obergrenze je Anfrage (P181): `timeout` von requests begrenzt nur die Stille, nicht die Gesamtdauer."""
import time
from contextvars import ContextVar

import pytest
import requests

from scraper import db, http, ki
from scraper.fehler import DatenbankFehler
from scraper.lauf import ist_fremd
from scraper.zeitgrenze import Gesamtgrenze, hoechstens


def _haengt(*a, **k):
    time.sleep(5)


def test_ergebnis_und_argumente_kommen_durch():
    assert hoechstens(5, lambda a, b=0: a + b, 1, b=2) == 3


@pytest.mark.parametrize("fehler", [requests.ConnectionError("x"), TimeoutError("eigener")])
def test_eigene_ausnahme_bleibt_unveraendert(fehler):
    def wirft():
        raise fehler
    with pytest.raises(type(fehler)) as e:
        hoechstens(5, wirft)
    assert e.value is fehler


def test_kontext_gilt_auch_im_thread():
    v = ContextVar("probe", default="leer")
    v.set("gesetzt")
    assert hoechstens(5, v.get) == "gesetzt"


def test_haenger_endet_nach_der_gesamtzeit():
    # Echte tröpfelnde Antwort (127.0.0.1) am 26.12.2026 von Hand geprüft; die Offline-Suite sperrt jedes Netz.
    start = time.monotonic()
    with pytest.raises(Gesamtgrenze):
        hoechstens(0.05, _haengt)
    assert time.monotonic() - start < 2


def test_ki_haenger_wird_groqweg(monkeypatch):
    monkeypatch.setattr(db, "_lade_env", lambda: None)
    monkeypatch.setenv("GROQ_API_KEY", "x")
    monkeypatch.setattr(ki, "ANFRAGE_S", 0.05)
    pausen = []
    with pytest.raises(ki.GroqWeg, match="Gesamtgrenze") as e:
        ki.anfrage("Text", ki.GROSS, post=_haengt, schlaf=pausen.append)
    assert pausen == [5, 15, 30] and ist_fremd(e.value)


def test_firmenabruf_haenger_ist_zeitueberschreitung(monkeypatch):
    monkeypatch.setattr(http, "ANFRAGE_S", 0.05)
    monkeypatch.setattr(http, "PAUSE", 0)
    monkeypatch.setattr(requests, "get", _haengt)
    with pytest.raises(requests.Timeout) as e:
        http._get("https://firma.example", "https://firma.example/jobs")
    assert ist_fremd(e.value)
    assert not http._sperren["firma.example"].locked()


def test_datenbank_haenger_ist_fremder_ausfall(monkeypatch):
    monkeypatch.setattr(db, "_lade_env", lambda: None)
    monkeypatch.setenv("SUPABASE_URL", "https://datenbank.example.invalid")
    monkeypatch.setenv("SUPABASE_SERVICE_KEY", "geheim")
    monkeypatch.setattr(db, "ANFRAGE_S", 0.05)
    monkeypatch.setattr(db._SITZUNG, "request", _haengt)
    with pytest.raises(DatenbankFehler) as e:
        db._req("GET", "jobs")
    assert e.value.ursache == "Gesamtgrenze" and ist_fremd(e.value)
