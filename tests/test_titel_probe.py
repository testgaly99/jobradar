import pytest

from scraper import ki
from scraper.titel_probe import auswahl, vergleich, zusammenfassung


def test_auswahl_nur_oeffentliche_firmen_und_wiederholbar():
    zeilen = [{"id": f"{f}:{i}", "titel": f"T{i}", "unternehmen": f} for f in ("Oeffentlich", "Privat") for i in range(50)]
    a = auswahl(zeilen, {"Oeffentlich"}, n=30, je_firma=100)
    assert len(a) == 30 and {z["unternehmen"] for z in a} == {"Oeffentlich"}
    assert a == auswahl(zeilen, {"Oeffentlich"}, n=30, je_firma=100)
    assert len(auswahl(zeilen, {"Oeffentlich"}, n=500, je_firma=100)) == 50


def test_auswahl_hoechstens_10_titel_je_firma():
    """Q594: Probe 47643864326 bestand nur aus Vonovia (Warteschlange), Büro-/IT-/englische Titel fehlten."""
    zeilen = [{"id": f"{f}:{i}", "titel": f"T{i}", "unternehmen": f} for f in ("A", "B") for i in range(50)]
    a = auswahl(zeilen + [{"id": "C:0", "titel": "T0", "unternehmen": "C"}], {"A", "B", "C"})
    assert sorted(z["unternehmen"] for z in a) == ["A"] * 10 + ["B"] * 10 + ["C"]


@pytest.fixture(autouse=True)
def _key(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test-key")


class Antwort:
    def __init__(self, inhalt, usage, kopf):
        self.status_code, self.headers, self.text = 200, kopf, ""
        self._body = {"model": "x", "usage": usage, "choices": [{"message": {"content": inhalt}, "finish_reason": "stop"}]}

    def json(self):
        return self._body


def attrappe(urteile):
    """Fake für requests.post: je Modell feste Urteile nach Nummer; merkt sich die Modelle in Aufrufreihenfolge."""
    aufrufe = []

    def post(url, **kw):
        modell = kw["json"]["model"]
        aufrufe.append(modell)
        n = len(kw["json"]["messages"][1]["content"].splitlines())
        kopf = {"x-ratelimit-limit-tokens": "250000" if modell == ki.GROSS else "500000",
                "x-ratelimit-limit-requests": "1000", "x-ratelimit-remaining-tokens": "249000",
                "x-ratelimit-reset-tokens": "1m2s", "retry-after": "5"}
        import json
        return Antwort(json.dumps({str(i): urteile[modell][i - 1] for i in range(1, n + 1)}),
                       {"prompt_tokens": 100, "completion_tokens": 10 * n, "total_tokens": 100 + 10 * n}, kopf)
    post.aufrufe = aufrufe
    return post


PROBE = [{"titel": f"T{i}", "unternehmen": "A"} for i in range(1, 5)]


def test_vergleich_beide_modelle_je_buendel_nacheinander():
    post = attrappe({ki.GROSS: ["nein", "unklar"], ki.KLEIN: ["nein", "ja"]})  # Urteile je Bündel à 2
    erg = vergleich(PROBE, groesse=2, post=post)
    assert post.aufrufe == [ki.GROSS, ki.KLEIN, ki.GROSS, ki.KLEIN]
    assert [(z["titel"], g, k) for z, g, k in erg["paare"]] == [
        ("T1", "nein", "nein"), ("T2", "unklar", "ja"), ("T3", "nein", "nein"), ("T4", "unklar", "ja")]
    assert erg["usage"][ki.GROSS] == {"prompt_tokens": 200, "completion_tokens": 40, "total_tokens": 240}
    assert erg["limits"][ki.KLEIN] == {"x-ratelimit-limit-tokens": 500000, "x-ratelimit-limit-requests": 1000,
                                       "x-ratelimit-remaining-tokens": 249000}  # nur Zahlen, keine Zeiten


def test_zusammenfassung_gefaehrlich_und_gegenfaelle():
    paare = [({"titel": "T1", "unternehmen": "A"}, "ja", "ja"), ({"titel": "T2", "unternehmen": "A"}, "nein", "nein"),
             ({"titel": "T3", "unternehmen": "A"}, "unklar", "nein"), ({"titel": "T4", "unternehmen": "A"}, "nein", "ja")]
    s = zusammenfassung(paare)
    assert s["uebereinstimmung"] == 50.0
    assert [z["titel"] for z in s["gefaehrlich"]] == ["T3"]  # 20b nein, 120b nicht nein
    assert [z["titel"] for z in s["gegenfaelle"]] == ["T4"]  # 120b nein, 20b nicht nein
    assert zusammenfassung([])["uebereinstimmung"] is None


def test_vergleich_ungueltiges_buendel_wird_uebersprungen():
    import json

    def post(url, **kw):
        modell = kw["json"]["model"]
        inhalt = "kaputt" if modell == ki.KLEIN else json.dumps({"1": "ja", "2": "ja"})
        return Antwort(inhalt, {}, {})
    erg = vergleich(PROBE[:2], groesse=2, post=post)
    assert erg["paare"] == [] and erg["ungueltig"] == 1
