"""Täglicher Lauf: jede Phase nach dem Firmenabruf hört an der gemeinsamen Frist auf (Paket 6, Task 2). Falsche Uhr, kein Warten."""
import pytest

from scraper import db, ki, nachruesten, original_suche, run
from tests.fakedb import FakeDB
from tests.test_run import aufbau, firma, stelle  # noqa: F401  (aufbau ist eine Fixture)


class Uhr:
    def __init__(self, t=0):
        self.t = t

    def __call__(self):
        return self.t


def test_frist_vermerkt_phase_einmal():
    uhr = Uhr(0)
    rest, stopp, gestoppt = run._frist(100, uhr)
    assert rest() == 100 and stopp("a") is False and gestoppt == []
    uhr.t = 100
    assert stopp("a") is True and stopp("a") is True and stopp("b") is True
    assert gestoppt == ["a", "b"]


def test_budget_zahlen():
    assert run.LAUF_BUDGET_MIN == 300 and run.RESERVE_MIN == 10


def test_zeitanteile_passen_ins_budget():
    ueberhang, ki_min = 20, 60  # letzte vor der Grenze begonnene Firma (29.12.2026: 20 min); KI-Auswertung bis zum leeren Kontingent
    assert run.FIRMEN_BUDGET_S / 60 + ueberhang + ki_min <= run.LAUF_BUDGET_MIN - run.RESERVE_MIN - run.NACH_KI_MIN


def test_ki_laesst_den_folgephasen_zeit(aufbau, monkeypatch):
    uhr, gesehen = Uhr(0), {}
    def langsam(_, **k):
        uhr.t = 261 * 60
        return [stelle("1")]
    d, _ = aufbau([firma("A", "a")], {"a": langsam})
    monkeypatch.setattr(run, "_ki", lambda heute, rest, stopp: gesehen.update(ki=(rest(), stopp("ki"))) or {})
    monkeypatch.setattr(run, "_filterwerte", lambda h, f, o, stopp: gesehen.update(filterwerte=stopp("filterwerte")) or {})
    bericht = run.lauf("2026-12-11", d, uhr=uhr)
    assert gesehen == {"ki": (-60, True), "filterwerte": False} and bericht["frist"] == ["ki"]


def test_titel_vorpruefung_haelt_vor_dem_naechsten_buendel(monkeypatch):
    kand = [{"id": str(i), "titel": f"T{i}", "unternehmen": "F"} for i in range(4)]
    monkeypatch.setattr(db, "titel_kandidaten", lambda: kand)
    monkeypatch.setattr(db, "speichere_titel", lambda ids, nein: None)
    aus = iter([False, True])  # erstes Bündel läuft, vor dem zweiten ist die Frist um
    fragen = []
    erg = ki.titel_vorpruefung(frage=lambda e: fragen.append(e) or ["ja"] * len(e), groesse=2, stopp=lambda: next(aus))
    assert len(fragen) == 1 and erg["titel_geprueft"] == 2


def test_deutsch_haelt_vor_der_naechsten_stelle(monkeypatch):
    monkeypatch.setattr(db, "deutsch_spalte_da", lambda: True)
    monkeypatch.setattr(db, "stellen_ohne_deutsch", lambda: [{"id": "1"}, {"id": "2"}, {"id": "3"}])
    monkeypatch.setattr(run, "deutsch_nachtragen", lambda *a: {"deutsch": {"status": "pflicht", "stufe": "B2"}})
    monkeypatch.setattr(db, "setze_deutsch", lambda *a: None)
    schritte = iter([0, 11])  # vor der ersten Stelle noch Zeit, vor der zweiten vorbei
    rest, stopp, gestoppt = run._frist(10, lambda: next(schritte))
    assert run._deutsch_nachruesten(stopp) == 1 and gestoppt == ["deutsch"]


def test_anforderungen_haelt_vor_der_naechsten_zeile(monkeypatch):
    monkeypatch.setattr(db, "anforderung_spalte_da", lambda: True)
    monkeypatch.setattr(db, "anforderungen_stellen", lambda: [{"id": "1", "abschnitte": None}, {"id": "2", "abschnitte": None}])
    monkeypatch.setattr(db, "anforderungen_bewerbungen", lambda: [])
    gesetzt = []
    monkeypatch.setattr(db, "setze_anforderungen", lambda *a: gesetzt.append(a[1]))
    zeiten = iter([0, 11])
    rest, stopp, gestoppt = run._frist(10, lambda: next(zeiten))
    assert run._anforderungen_nachruesten(stopp=stopp) == 1 and gesetzt == ["1"] and gestoppt == ["anforderungen"]


def test_ki_frist_s_ist_der_kleinere_wert(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "x")
    monkeypatch.setattr(db, "ki_spalten_da", lambda: True)
    monkeypatch.setattr(db, "ki_version_da", lambda: False)
    monkeypatch.setattr(db, "titel_ausblenden", lambda f: 0)
    monkeypatch.setattr(db, "nein_loeschen", lambda: 0)
    monkeypatch.setattr(ki, "titel_vorpruefung", lambda **k: {})
    frists = []
    monkeypatch.setattr(ki, "auswerten", lambda heute, frist_s, gemerkt: frists.append(("a", frist_s)) or {})
    monkeypatch.setattr(ki, "nachfuellen", lambda frist_s: frists.append(("n", frist_s)) or 0)
    uhr = Uhr(0)
    rest, stopp, gestoppt = run._frist(900, uhr)
    run._ki("2026-12-11", rest, stopp)
    assert frists == [("a", 900), ("n", 900)] and gestoppt == []  # 900 s Rest < 3600
    frists.clear()
    rest, stopp, gestoppt = run._frist(9000, uhr)
    run._ki("2026-12-11", rest, stopp)
    assert frists == [("a", 3600), ("n", 3600)]


def test_ki_nach_der_frist_wird_nichts_gestartet(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "x")
    monkeypatch.setattr(db, "ki_spalten_da", lambda: True)
    monkeypatch.setattr(db, "ki_version_da", lambda: False)
    monkeypatch.setattr(db, "titel_ausblenden", lambda f: 0)
    monkeypatch.setattr(db, "nein_loeschen", lambda: 0)
    monkeypatch.setattr(ki, "titel_vorpruefung", lambda stopp, **k: {"titel_geprueft": 0, "gestoppt": stopp()})
    monkeypatch.setattr(ki, "auswerten", lambda *a, **k: pytest.fail("Auswertung nach der Frist"))
    monkeypatch.setattr(ki, "nachfuellen", lambda *a, **k: pytest.fail("Nachfüllen nach der Frist"))
    rest, stopp, gestoppt = run._frist(0, Uhr(5))
    erg = run._ki("2026-12-11", rest, stopp)
    assert erg["gestoppt"] is True and gestoppt == ["titel_vorpruefung", "ki"]


def test_filterwerte_wikidata_haelt_vor_dem_naechsten_buendel(monkeypatch):
    monkeypatch.setattr(db, "ki_version_da", lambda: True)
    monkeypatch.setattr(db, "filter_stellen", lambda s: [])
    monkeypatch.setattr(db, "geschlossene_notizen", lambda h: {})
    monkeypatch.setattr(db, "schreibe_werte", lambda *a: 0)
    monkeypatch.setattr(db, "firmen_werte", lambda: [{"wikidata_id": f"Q{i}", "eigentuemer": None} for i in range(250)])
    monkeypatch.setattr(run.filterwerte, "aenderungen", lambda *a: {})
    monkeypatch.setattr(run.filterwerte, "firmenwerte", lambda *a: [])
    monkeypatch.setattr(run, "wende_korrekturen_an", lambda f, p: [])
    fragen = []
    monkeypatch.setattr(run.wikidata, "suche_eigentuemer", lambda ids: fragen.append(len(ids)) or {})
    zeiten = iter([0, 0, 11])  # Start, vor Bündel 1 noch Zeit, vor Bündel 2 vorbei
    rest, stopp, gestoppt = run._frist(10, lambda: next(zeiten))
    run._filterwerte("2026-12-11", [], run.Path("."), stopp)
    assert fragen == [200] and gestoppt == ["filterwerte"]


def test_filterwerte_schreiben_haelt_an_der_frist(monkeypatch):
    uhr = Uhr(0)
    monkeypatch.setattr(db, "ki_version_da", lambda: True)
    monkeypatch.setattr(db, "filter_stellen", lambda s: [])
    monkeypatch.setattr(db, "geschlossene_notizen", lambda h: [])
    monkeypatch.setattr(db, "firmen_werte", lambda: [])
    monkeypatch.setattr(run.filterwerte, "aenderungen", lambda *a: {f"j{i}": {"f_ghost": []} for i in range(90)})
    monkeypatch.setattr(run, "wende_korrekturen_an", lambda f, p: [])

    def req(*a, **k):
        uhr.t += 6
    monkeypatch.setattr(db, "_req", req)
    rest, stopp, gestoppt = run._frist(10, uhr)
    assert run._filterwerte("2026-12-11", [], run.Path("."), stopp)["stellen"] == 80  # 2 von 3 Bündeln, der Rest kommt morgen
    assert gestoppt == ["filterwerte"]


def test_filterwerte_firmen_halten_an_der_frist(monkeypatch):
    uhr = Uhr(0)
    monkeypatch.setattr(db, "ki_version_da", lambda: True)
    monkeypatch.setattr(db, "filter_stellen", lambda s: [])
    monkeypatch.setattr(db, "geschlossene_notizen", lambda h: [])
    monkeypatch.setattr(db, "firmen_werte", lambda: [])
    monkeypatch.setattr(run.filterwerte, "firmenwerte", lambda *a: {f"F{i}": {"geschaeftsmodell": "beratung"} for i in range(90)})
    monkeypatch.setattr(run, "wende_korrekturen_an", lambda f, p: [])

    def req(*a, **k):
        uhr.t += 6
    monkeypatch.setattr(db, "_req", req)
    rest, stopp, gestoppt = run._frist(10, uhr)
    assert run._filterwerte("2026-12-11", [], run.Path("."), stopp) == {"stellen": 0, "firmen": 80} and gestoppt == ["filterwerte"]


def test_nachruesten_haelt_vor_der_naechsten_bewerbung(monkeypatch):
    monkeypatch.setattr(db, "bewerbungen_zum_nachruesten", lambda: [{"id": "1", "link": "http://x"}])
    erg = nachruesten.lauf(frage=None, frage_ft=None, hole=lambda *a, **k: pytest.fail("Abruf nach der Frist"),
                           aufloesen=lambda h: [], browser=None, stopp=lambda: True)
    assert erg == {"nachgeruestet": 0, "uebersprungen": 0}


def test_original_suche_haelt_vor_der_naechsten_bewerbung(monkeypatch):
    monkeypatch.setattr(db, "bewerbungen_original_offen", lambda limit=20: [{"id": "1", "owner_id": "o"}], raising=False)
    monkeypatch.setattr(db, "bewerbung_original", lambda *a: pytest.fail("Suche nach der Frist"), raising=False)
    assert original_suche.lauf(stopp=lambda: True)["gesucht"] == 0


def test_lauf_gesamt_vermerkt_frist_und_schreibt_80_prozent_notiz(aufbau, monkeypatch, tmp_path):
    uhr = Uhr(0)
    def langsam(_, **k):
        uhr.t = 295 * 60  # der Firmenabruf dauert bis kurz vor Schluss (Frist = 290 min)
        return [stelle("1")]
    d, _ = aufbau([firma("A", "a")], {"a": langsam})
    zusammenfassung = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(zusammenfassung))
    bericht = run.lauf("2026-12-11", d, uhr=uhr)
    assert bericht["frist"] == ["filterwerte"]
    assert bericht["laufzeit_min"] == 295.0
    assert "filterwerte" in (d / "bericht.md").read_text(encoding="utf-8")
    assert "80 %" in zusammenfassung.read_text(encoding="utf-8")


def test_bericht_nennt_phasendauer_und_datenbank_anfragen(aufbau, monkeypatch):
    uhr = Uhr(0)
    def dauert(minuten, ergebnis):
        def f(*a, **k):
            uhr.t += minuten * 60
            return ergebnis
        return f
    d, _ = aufbau([firma("A", "a")], {"a": dauert(60, [stelle("1")])})
    monkeypatch.setattr(run, "_ki", dauert(50, {}))
    monkeypatch.setattr(run, "_filterwerte", dauert(7, {}))
    monkeypatch.setattr(run, "_nachruesten", dauert(3, {}))
    monkeypatch.setattr(db, "ANFRAGEN", 99_999)  # Rest eines früheren Laufs zählt nicht mit
    bericht = run.lauf("2026-12-11", d, uhr=uhr)
    assert bericht["phasen_min"] == {"firmen": 60.0, "vorbereitung": 0.0, "ki": 50.0, "filterwerte": 7.0, "rest": 3.0}
    assert bericht["db_anfragen"] == 0  # FakeDB ersetzt _req, der echte Zähler steht in test_db
    assert "- Phasen: firmen 60.0, vorbereitung 0.0, ki 50.0, filterwerte 7.0, rest 3.0 min; Datenbank-Anfragen: 0" \
        in (d / "bericht.md").read_text(encoding="utf-8")


def test_abgebrochene_phase_steht_im_bericht(aufbau, monkeypatch):
    uhr, gespeichert = Uhr(0), []
    d, _ = aufbau([firma("A", "a")], {"a": lambda _, **k: [stelle("1")]})
    def haengt(*a):
        uhr.t = 302 * 60
        raise run.LaufUeberzug("Lauf hing bis zur Notbremse")
    monkeypatch.setattr(run, "_ki", haengt)
    monkeypatch.setattr(db, "speichere_lauf", lambda b, lauf_id=None: gespeichert.append(dict(b)) or 1)
    with pytest.raises(run.LaufUeberzug):
        run.lauf("2026-12-11", d, uhr=uhr)
    assert gespeichert[-1]["phasen_min"]["abgebrochen"] == 302.0


def test_lauf_gesamt_ohne_ueberzug_keine_notiz(aufbau, monkeypatch, tmp_path):
    uhr = Uhr(0)
    def kurz(_, **k):
        uhr.t = 239 * 60  # knapp unter 80 % von 300 min
        return [stelle("1")]
    d, _ = aufbau([firma("A", "a")], {"a": kurz})
    zusammenfassung = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(zusammenfassung))
    bericht = run.lauf("2026-12-11", d, uhr=uhr)
    assert bericht["frist"] == [] and not zusammenfassung.exists()


@pytest.mark.parametrize("phase", ["deutsch", "anforderungen", "filterwerte"])
def test_platzwart_wartet_auf_die_phasen_die_texte_lesen(aufbau, monkeypatch, phase):
    # Leert er einen Text, bevor dessen Werte gespeichert sind, fehlen sie für immer (Prüfung 30.12.2026)
    uhr = Uhr(0)
    d, _ = aufbau([firma("A", "a")], {"a": lambda _, **k: [stelle("1")]})
    monkeypatch.setattr(run, "_platzwart", lambda: pytest.fail("Platzwart trotz unfertiger Werte"))

    def an_der_frist(erg):
        def f(*a, **k):
            uhr.t = 291 * 60
            stopp = k.get("stopp") or a[-1]
            assert stopp(phase)
            return erg
        return f
    monkeypatch.setattr(run, f"_{phase}" + ("" if phase == "filterwerte" else "_nachruesten"),
                        an_der_frist({"stellen": 40} if phase == "filterwerte" else 1))
    bericht = run.lauf("2026-12-11", d, uhr=uhr)
    assert phase in bericht["frist"] and "platz" not in bericht
    assert any("Platzwart ausgelassen" in h for h in bericht["ranglisten_hinweise"])


def test_platzwart_wartet_wenn_filterwerte_scheitern(aufbau, monkeypatch):
    d, _ = aufbau([firma("A", "a")], {"a": lambda _, **k: [stelle("1")]})
    monkeypatch.setattr(db, "schreibe_werte", lambda *a: 1 / 0)
    monkeypatch.setattr(run, "_platzwart", lambda: pytest.fail("Platzwart trotz unfertiger Werte"))
    bericht = run.lauf("2026-12-11", d)
    assert bericht["filterwerte"] == {} and "platz" not in bericht


def test_platzwart_laeuft_nach_fertigen_filterwerten(aufbau, monkeypatch):
    d, _ = aufbau([firma("A", "a")], {"a": lambda _, **k: [stelle("1")]})
    aufrufe = []
    monkeypatch.setattr(run, "_platzwart", lambda: aufrufe.append(1) or {})
    assert run.lauf("2026-12-11", d)["platz"] == {} and aufrufe == [1]


def test_filterwerte_melden_studium_regel(monkeypatch):
    monkeypatch.setattr(db, "ki_version_da", lambda: True)
    monkeypatch.setattr(db, "filter_stellen", lambda s: [])
    monkeypatch.setattr(db, "geschlossene_notizen", lambda h: [])
    monkeypatch.setattr(db, "firmen_werte", lambda: [])
    monkeypatch.setattr(db, "schreibe_werte", lambda t, s, p, stopp: len(p))
    monkeypatch.setattr(run, "wende_korrekturen_an", lambda f, p: [])
    monkeypatch.setattr(run.filterwerte, "aenderungen", lambda *a: {
        "a": {"studium": "nein"}, "b": {"studium": "ja"}, "c": {"studium": "nein"}, "d": {"studium": None}, "e": {"f_ghost": []}})
    assert run._filterwerte("2026-12-11", [], run.Path("."))["studium_regel"] == {"nein": 2, "ja": 1}
