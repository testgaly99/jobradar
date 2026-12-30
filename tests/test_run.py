import pytest
import copy

from scraper import db, run
from scraper.fehler import DatenbankFehler
from tests.fakedb import FakeDB, _in as fake_in


def firma(name, typ="fake", aktiv="ja"):
    return {"name": name, "careers_url": "", "ats_typ": typ, "ats_id": name, "aktiv": aktiv,
            "kategorie": ["Tech"], "notiz": "geheim", "groesse_klasse": "<50", "mitarbeitende_ca": "",
            "hauptsitz": ""}


def test_oeffentlicher_firmenadapter_ist_ip_gepinnt(aufbau):
    from scraper import http
    geprueft = []
    def adapter(*a, **kw):
        geprueft.append(http._ipbindung.get() and bool(http._zielpruefungen.get()))
        return []
    d, _ = aufbau([firma('A')], {'fake': adapter})
    run.lauf('2026-12-05', d)
    assert geprueft == [True] and not http._ipbindung.get()


def stelle(i, titel="Engineer", ort="Berlin"):
    return {"ext_id": i, "titel": titel, "ort": ort, "remote": False, "url": f"http://x/{i}",
            "beschreibung_kurz": "", "text": "t", "abteilung": "", "arbeitsmodell": "", "vertragsart": ""}


@pytest.fixture
def aufbau(tmp_path, monkeypatch):
    fake = FakeDB()
    monkeypatch.setattr(db, "_req", fake)
    monkeypatch.setattr(db, "_deutsch", None)  # Spaltenprüfung nicht aus einem anderen Test übernehmen
    monkeypatch.delenv("GROQ_API_KEY", raising=False)  # Tests rufen Groq nie wirklich

    def setze(firmen, adapter):
        monkeypatch.setattr(run, "lade_unternehmen", lambda *a: firmen)
        monkeypatch.setattr(run, "ADAPTER", adapter)
        return tmp_path, fake.t
    return setze


def test_fehler_bricht_nicht_ab(aufbau):
    def a(_, **k):
        raise RuntimeError("kaputt")
    d, t = aufbau([firma("A", "a"), firma("B", "b")], {"a": a, "b": lambda _, **k: [stelle("1")]})
    bericht = run.lauf("2026-11-07", d)
    assert "B:1" in t["jobs"] and set(t["companies"]) == {"A", "B"}
    fa, fb = bericht["firmen"]
    assert fa["fehler"] == "Abruf: RuntimeError" and fb["fehler"] == ""
    assert "RuntimeError" in (d / "bericht.md").read_text(encoding="utf-8")
    assert t["laeufe"] == [{"datum": "2026-11-07", "bericht": bericht}]


def test_zeitbudget_vertagt_restliche_firmen_ohne_schliessen(aufbau, monkeypatch):
    monkeypatch.setattr(run, "PARALLEL", 1)  # Budget greift je Firmenstart; nacheinander ist das bestimmbar
    d, t = aufbau([firma("A", "a"), firma("B", "b")], {"a": lambda _, **k: [stelle("1")], "b": lambda _, **k: [stelle("2")]})
    run.lauf("2026-11-06", d)

    def adapter(_, **k):
        monkeypatch.setattr(run, "FIRMEN_BUDGET_S", -1)  # die erste Firma verbraucht das Budget
        return []  # liefe die zweite Firma so, würde ihre Stelle geschlossen
    monkeypatch.setattr(run, "ADAPTER", {"a": adapter, "b": adapter})
    bericht = run.lauf("2026-11-07", d)
    (erste,) = bericht["firmen"]
    andere = {"A": "B:2", "B": "A:1"}[erste["name"]]
    assert t["jobs"][andere]["status"] == "offen"
    assert "Zeitbudget: 1 Firmen auf den nächsten Lauf verschoben" in (d / "bericht.md").read_text(encoding="utf-8")


def test_startfirma_wechselt_bericht_bleibt_geordnet(aufbau, monkeypatch):
    monkeypatch.setattr(run, "PARALLEL", 1)  # Startreihenfolge nur nacheinander beobachtbar
    namen = [chr(65 + i) for i in range(4)]
    reihenfolge = []
    d, t = aufbau([firma(n, "x") for n in namen], {"x": lambda i, **k: reihenfolge.append(i) or []})
    # Tag 1: nie abgerufen, Namensreihenfolge; Bericht bleibt in CSV-Reihenfolge
    assert [f["name"] for f in run.lauf("2026-11-06", d)["firmen"]] == namen and reihenfolge == namen
    # Tag 2: B scheitert, danach ist das Budget weg (C, D vertagt)
    def adapter(i, **k):
        reihenfolge.append(i)
        if i == "B":
            monkeypatch.setattr(run, "FIRMEN_BUDGET_S", -1)
            raise RuntimeError("kaputt")
        return []
    monkeypatch.setattr(run, "ADAPTER", {"x": adapter})
    reihenfolge.clear()
    run.lauf("2026-11-07", d)
    assert reihenfolge == ["A", "B"]
    # Tag 3: C und D (zuletzt ok am 06.) und B (Fehler am 07.) vor A (ok am 07.)
    monkeypatch.setattr(run, "FIRMEN_BUDGET_S", 10 ** 9)
    monkeypatch.setattr(run, "ADAPTER", {"x": lambda i, **k: reihenfolge.append(i) or []})
    reihenfolge.clear()
    run.lauf("2026-11-08", d)
    assert reihenfolge == ["B", "C", "D", "A"]


def test_zuletzt_ok_vereint_laeufe_und_db_gesundheit():
    laeufe = [{"stand": "2026-11-08", "firmen": [{"name": "A", "fehler": ""}, {"name": "B", "fehler": "Abruf: x"}]},
              {"stand": "2026-11-07", "firmen": [{"name": "B", "fehler": ""}]}]
    gesundheit = [{"datum": "2026-11-08", "bericht": {"name": "P", "fehler": ""}}, {"datum": "2026-11-09", "bericht": None}]
    assert run._zuletzt_ok(laeufe, gesundheit) == {"A": "2026-11-08", "B": "2026-11-07", "P": "2026-11-08"}


@pytest.mark.parametrize("quelle", ["letzte_laeufe", "lade_firmen_gesundheit"])
def test_reihenfolge_ohne_laufdaten_laeuft_nach_namen(aufbau, monkeypatch, quelle):
    monkeypatch.setattr(run, "PARALLEL", 1)
    monkeypatch.setattr(db, quelle, lambda *a, **k: (_ for _ in ()).throw(RuntimeError(f"Supabase GET {quelle}: 503")))
    reihenfolge = []
    d, t = aufbau([firma("B", "x"), firma("A", "x")], {"x": lambda i, **k: reihenfolge.append(i) or []})
    bericht = run.lauf("2026-11-06", d)
    assert reihenfolge == ["A", "B"] and any(h.startswith("Abrufreihenfolge:") for h in bericht["ranglisten_hinweise"])


def _db_firma():
    return {**firma("Geheim GmbH", "x"), "ats_id": "geheim-id", "fuer_alle": False, "nutzer": 1, "status": "aktiv"}


def test_db_firma_in_einer_reihe_ohne_ausgabe_im_log(aufbau, monkeypatch, capsys):
    # Review 14.12. S4/T1: eine Reihe über CSV und DB; Ausgaben privater Firmen erreichen das Log nie, die der CSV-Firmen schon
    monkeypatch.setattr(run, "PARALLEL", 1)
    monkeypatch.setattr(db, "db_firmen", lambda status=None: [_db_firma()])
    reihenfolge = []
    d, t = aufbau([firma("A", "x")], {"x": lambda i, **k: reihenfolge.append(i) or print(f"Abruf {i}") or []})
    t["laeufe"].append({"datum": "2026-11-05", "bericht": {"stand": "2026-11-05", "firmen": [{"name": "A", "fehler": ""}]}})
    bericht = run.lauf("2026-11-06", d)  # Geheim nie abgerufen → vor A
    out = capsys.readouterr().out
    assert reihenfolge == ["geheim-id", "A"] and "Abruf A" in out and "geheim" not in out.lower()
    assert bericht["private_firmen"] == {"abgerufen": 1, "fehler": 0} and [f["name"] for f in bericht["firmen"]] == ["A"]
    assert "Geheim" not in (d / "bericht.md").read_text(encoding="utf-8")


def test_reihenfolge_nutzt_datum_aus_firmen_gesundheit(aufbau, monkeypatch):
    monkeypatch.setattr(run, "PARALLEL", 1)
    monkeypatch.setattr(db, "db_firmen", lambda status=None: [_db_firma()])
    reihenfolge = []
    d, t = aufbau([firma("A", "x")], {"x": lambda i, **k: reihenfolge.append(i) or []})
    t["laeufe"].append({"datum": "2026-11-04", "bericht": {"stand": "2026-11-04", "firmen": [{"name": "A", "fehler": ""}]}})
    t["firmen_gesundheit"] = [{"datum": "2026-11-05", "bericht": {"name": "Geheim GmbH", "fehler": ""}}]
    run.lauf("2026-11-06", d)
    assert reihenfolge == ["A", "geheim-id"]  # A (04.) vor Geheim (05.); ohne Gesundheitsdatum käme Geheim zuerst


def test_zeitbudget_vertagt_auch_db_firmen(aufbau, monkeypatch):
    monkeypatch.setattr(run, "PARALLEL", 1)
    monkeypatch.setattr(db, "db_firmen", lambda status=None: [_db_firma()])
    gespeichert = []
    monkeypatch.setattr(db, "speichere_firmen_gesundheit", lambda datum, rows: gespeichert.append(rows))

    def adapter(i, **k):
        monkeypatch.setattr(run, "FIRMEN_BUDGET_S", -1)  # die erste Firma (A, nach Namen) verbraucht das Budget
        return []
    d, t = aufbau([firma("A", "x")], {"x": adapter})
    bericht = run.lauf("2026-11-06", d)
    assert "Zeitbudget: 1 Firmen auf den nächsten Lauf verschoben" in (d / "bericht.md").read_text(encoding="utf-8")
    assert gespeichert == [[]] and bericht["private_firmen"] == {"abgerufen": 0, "fehler": 0}


def test_main_fasst_gleiche_fremde_gruende_zusammen(aufbau, monkeypatch, tmp_path):
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(tmp_path / "summary"))
    monkeypatch.setenv("GITHUB_OUTPUT", str(tmp_path / "out"))
    d, t = aufbau([firma("A", "a")], {"a": lambda _, **k: [stelle("1")]})
    echt = run.lauf

    def lauf(heute):
        b = echt(heute, d)
        run.LAUFSTAND["fremd"].extend(["verworfene: DatenbankFehler: HTTP 503"] * 3)  # je Firma gefangen
        return b
    monkeypatch.setattr(run, "lauf", lauf)
    assert run.main("2026-11-06", senden=lambda _: None) == 0
    assert (tmp_path / "summary").read_text(encoding="utf-8").count("verworfene:") == 1


def test_fehler_schliesst_nichts(aufbau):
    d, t = aufbau([firma("A", "a")], {"a": lambda _, **k: [stelle("1")]})
    run.lauf("2026-11-06", d)

    def kaputt(_, **k):
        raise RuntimeError("x")
    run.ADAPTER["a"] = kaputt
    run.lauf("2026-11-07", d)
    assert t["jobs"]["A:1"]["status"] == "offen"


def test_stelle_hat_neue_felder_und_bericht(aufbau):
    d, t = aufbau([firma("A", "a")], {"a": lambda _, **k: [
        stelle("1", "Senior Engineer", "Munich; Berlin"), stelle("2"), stelle("3", "Werkstudent Foo")]})
    run.lauf("2026-11-06", d)
    s = t["jobs"]["A:1"]
    assert (s["erfahrungslevel"], s["staedte"]) == ("Senior", ["München", "Berlin"])
    assert s["land"] == "Deutschland"
    assert s["steckbrief"]["erfahrung_jahre"] is None and s["steckbrief"]["sprachen"] == []
    run.ADAPTER["a"] = lambda _, **k: [stelle("2")]
    f = run.lauf("2026-11-07", d)["firmen"][0]
    assert (f["gefunden"], f["gefiltert"], f["neu"], f["geschlossen"]) == (1, 0, 0, 1)
    assert t["jobs"]["A:1"]["status"] == "geschlossen" and "A:3" not in t["jobs"]
    assert t["companies"]["A"]["kategorie"] == ["Tech"] and not (d / "daten.json").exists()


def test_unbekannter_adapter_ist_fehler(aufbau):
    d, _ = aufbau([firma("A", "nix")], {})
    assert run.lauf("2026-11-07", d)["firmen"][0]["fehler"] == "Adapterwahl: LookupError"


def test_filterfehler_bricht_nicht_ab(aufbau):
    d, t = aufbau([firma("A", "a"), firma("B", "b")],
                  {"a": lambda _, **k: [stelle("1")], "b": lambda _, **k: [stelle("1")]})
    run.lauf("2026-11-06", d)
    run.ADAPTER["a"] = lambda _, **k: [{"ext_id": "2", "ort": "Berlin", "remote": False}]  # titel fehlt
    run.ADAPTER["b"] = lambda _, **k: [stelle("1"), stelle("9")]
    bericht = run.lauf("2026-11-07", d)
    assert bericht["firmen"][0]["fehler"] == "Antwortprüfung: alle 1 Stellen übersprungen (Format geändert?)"
    assert bericht["firmen"][0]["uebersprungen"] == {"ohne Titel": 1}
    assert t["jobs"]["A:1"]["status"] == "offen" and "A:2" not in t["jobs"]  # nichts geschlossen
    assert "B:9" in t["jobs"]


def test_inaktive_firma_wird_nicht_abgerufen(aufbau):
    d, t = aufbau([firma("A", "a"), firma("B", "b", aktiv="nein")],
                  {"a": lambda _, **k: [stelle("1")], "b": lambda _, **k: [stelle("1")]})
    bericht = run.lauf("2026-11-06", d)
    assert [f["name"] for f in bericht["firmen"]] == ["A"] and "B:1" not in t["jobs"]
    assert t["companies"]["B"]["aktiv"] is False


def test_steckbrief_fehler_kippt_firma_nicht(aufbau, monkeypatch):
    def kaputt(*a):
        raise ValueError("x")
    monkeypatch.setattr(run, "steckbrief", kaputt)
    monkeypatch.setattr(run, "deutsch_nachtragen", kaputt)  # auch das Nachrüsten scheitert, ohne den Lauf zu kippen
    d, t = aufbau([firma("A", "a")], {"a": lambda _, **k: [stelle("1")]})
    assert run.lauf("2026-11-07", d)["firmen"][0]["fehler"] == ""
    assert t["jobs"]["A:1"]["steckbrief"] is None


def test_firma_reicht_bekannte_durch(aufbau, monkeypatch):
    d, t = aufbau([firma("A", "a")], {"a": lambda _, **k: [stelle("1")]})
    run.lauf("2026-11-06", d)
    gesehen = []

    def adapter(_, bekannte=frozenset()):
        gesehen.append(bekannte)
        return [{"ext_id": "1", "unveraendert": True}, stelle("2")]
    run.ADAPTER["a"] = adapter
    geprueft = []
    orig = run.relevant_fuer_firma
    monkeypatch.setattr(run, "relevant_fuer_firma", lambda s, *a: geprueft.append(s) or orig(s, *a))
    f = run.lauf("2026-11-07", d)["firmen"][0]
    assert gesehen == [frozenset({"1"})] and len(geprueft) == 1
    assert (f["gefunden"], f["neu"], f["geschlossen"], f["fehler"]) == (2, 1, 0, "")
    assert t["jobs"]["A:1"]["zuletzt_gesehen"] == "2026-11-07" and "A:2" in t["jobs"]


def test_logo_einmal_je_firma_ohne_logo(aufbau, monkeypatch, capsys):
    f = {**firma("A", "a"), "careers_url": "https://a.de/jobs"}
    d, t = aufbau([f, {**firma("B", "a"), "careers_url": "https://b.de"}], {"a": lambda _, **k: []})
    abrufe = []
    monkeypatch.setattr(run, "hole_logo", lambda u: abrufe.append(u) or ("https://a.de/i.png" if "a.de" in u else None))
    run.lauf("2026-11-07", d)
    assert t["companies"]["A"]["logo_url"] == "https://a.de/i.png" and "logo_url" not in t["companies"]["B"]
    run.lauf("2026-11-08", d)  # A hat Logo, B wird erneut versucht
    assert abrufe == ["https://a.de/jobs", "https://b.de", "https://b.de"]


def test_logo_spalte_fehlt_oder_fehler_kippt_lauf_nicht(aufbau, monkeypatch, capsys):
    f = {**firma("A", "a"), "careers_url": "https://a.de"}
    d, t = aufbau([f], {"a": lambda _, **k: []})
    abrufe = []
    monkeypatch.setattr(run, "hole_logo", lambda u: abrufe.append(u))
    monkeypatch.setattr(db, "_req", fake := FakeDB())
    fake.ohne_logo_spalte = True
    run.lauf("2026-11-07", d)
    assert abrufe == [] and "Migration 006" in capsys.readouterr().out
    fake.ohne_logo_spalte = False
    monkeypatch.setattr(run, "hole_logo", lambda u: 1 / 0)
    assert run.lauf("2026-11-08", d)["firmen"][0]["fehler"] == ""
    assert "Logos fehlgeschlagen" in capsys.readouterr().out


def test_lauf_ohne_key_blendet_trotzdem_aus(aufbau, monkeypatch):
    d, t = aufbau([firma("A", "a")], {"a": lambda _, **k: []})
    t["jobs"]["X:1"] = {"id": "X:1", "unternehmen": "X", "status": "offen", "sichtbar": True, "studium": "nein"}
    monkeypatch.setattr(run.ki, "auswerten", lambda *a, **k: 1 / 0)
    bericht = run.lauf("2026-11-07", d)
    assert "X:1" not in t["jobs"]  # „nein“ wird gelöscht, nicht mehr nur ausgeblendet (Q984)
    assert "GROQ_API_KEY" in bericht["ki"]["hinweis"] and bericht["ki"]["nein_geloescht"] == 1
    assert "KI:" in (d / "bericht.md").read_text(encoding="utf-8")


def test_ki_loescht_nein(aufbau, monkeypatch):
    d, t = aufbau([firma("A", "a")], {"a": lambda _, **k: []})
    aufrufe = []
    monkeypatch.setattr(db, "nein_loeschen", lambda: aufrufe.append(1) or 4)
    monkeypatch.setattr(db, "nein_ausblenden", lambda: 1 / 0)  # der alte Weg wird nicht mehr direkt gerufen
    ki_ = run.lauf("2026-11-07", d)["ki"]
    assert len(aufrufe) == 1 and ki_["nein_geloescht"] == 4 and "ausgeblendet" not in ki_  # ohne Groq-Schlüssel nur der erste Schritt


def test_ausblenden_vor_der_ki(aufbau, monkeypatch):
    d, t = aufbau([firma("A", "a")], {"a": lambda _, **k: []})
    monkeypatch.setenv("GROQ_API_KEY", "k")
    reihe = []
    monkeypatch.setattr(db, "nein_loeschen", lambda: reihe.append("aus") or 0)
    monkeypatch.setattr(run.ki, "auswerten", lambda *a, **k: reihe.append("auswerten") or {})
    monkeypatch.setattr(run.ki, "nachfuellen", lambda **kw: reihe.append("nachfuellen") or 0)
    monkeypatch.setattr(run.ki, "titel_vorpruefung", lambda **k: reihe.append("vorpruefung") or {})
    run.lauf("2026-11-07", d)
    assert reihe == ["aus", "vorpruefung", "aus", "auswerten", "nachfuellen", "aus"]  # Titel-„nein“ vor der vollen Auswertung weg  # danach: frische "nein" ausblenden, Whitelist bleibt sichtbar


def test_lauf_mit_key_wertet_aus(aufbau, monkeypatch):
    d, t = aufbau([firma("A", "a")], {"a": lambda _, **k: []})
    monkeypatch.setenv("GROQ_API_KEY", "k")
    fristen = []
    monkeypatch.setattr(run.ki, "auswerten", lambda heute, **k: fristen.append(("auswerten", k.get("frist_s"))) or {"ausgewertet": 2, "fehler": 0, "wartend": 5})
    monkeypatch.setattr(run.ki, "nachfuellen", lambda **k: fristen.append(("nachfuellen", k.get("frist_s"))) or 1)
    monkeypatch.setattr(run.ki, "titel_vorpruefung", lambda **k: {"titel_geprueft": 3, "titel_nein": 1})
    ki_ = run.lauf("2026-11-07", d)["ki"]
    assert fristen == [("auswerten", 3600), ("nachfuellen", 3600)]  # vorhandenes Schrittbudget auch beim Nachfüllen
    assert ki_ == {"ausgewertet": 2, "fehler": 0, "wartend": 5, "nachgefuellt": 1, "nein_geloescht": 0, "titel_ausgeblendet": 0,
                   "titel_geprueft": 3, "titel_nein": 1}
    assert "ausgewertet: 2" in (d / "bericht.md").read_text(encoding="utf-8")


def test_lauf_meldet_tokenverbrauch_nur_dieses_laufs(aufbau, monkeypatch):
    """P89 Schritt 0: Verbrauch je Modell in den Bericht; Reste früherer Läufe zählen nicht mit."""
    d, t = aufbau([firma("A", "a")], {"a": lambda _, **k: []})
    monkeypatch.setenv("GROQ_API_KEY", "k")
    run.ki.VERBRAUCH["alt"] = {"anfragen": 9}
    monkeypatch.setattr(run.ki, "titel_vorpruefung", lambda **k: {})
    monkeypatch.setattr(run.ki, "nachfuellen", lambda **k: 0)
    monkeypatch.setattr(run.ki, "auswerten", lambda heute, **k: run.ki.VERBRAUCH.update(m={"anfragen": 1}) or {})
    assert run.lauf("2026-11-07", d)["ki"]["tokens"] == {"m": {"anfragen": 1}}


def test_lauf_ohne_ki_spalten_wertet_nicht_aus(aufbau, monkeypatch):
    d, t = aufbau([firma("A", "a")], {"a": lambda _, **k: []})
    monkeypatch.setenv("GROQ_API_KEY", "k")
    monkeypatch.setattr(db, "_req", fake := FakeDB())
    fake.ohne_ki_spalten = True
    monkeypatch.setattr(run.ki, "auswerten", lambda *a, **k: 1 / 0)
    assert "009" in run.lauf("2026-11-07", d)["ki"]["hinweis"]


def test_ki_fehler_kippt_lauf_nicht(aufbau, monkeypatch, capsys):
    d, t = aufbau([firma("A", "a")], {"a": lambda _, **k: [stelle("1")]})
    monkeypatch.setenv("GROQ_API_KEY", "k")

    def kaputt(*a, **k):
        raise RuntimeError("boom")
    monkeypatch.setattr(run.ki, "auswerten", kaputt)
    monkeypatch.setattr(run.ki, "nachfuellen", kaputt)
    monkeypatch.setattr(db, "nein_loeschen", kaputt)
    monkeypatch.setattr(run.ki, "titel_vorpruefung", kaputt)
    bericht = run.lauf("2026-11-07", d)
    assert bericht["firmen"][0]["fehler"] == "" and "A:1" in t["jobs"] and t["laeufe"]
    ausgabe = capsys.readouterr().out
    assert ausgabe.count("RuntimeError") == 6 and "boom" not in ausgabe
    for schritt in ("vorpruefung", "ausblenden", "auswerten", "nachfuellen"):
        assert f"KI {schritt} fehlgeschlagen: RuntimeError" in ausgabe


@pytest.mark.parametrize("antwort", [None, {}, "keine Liste"])
def test_kaputte_gesamtantwort_veraendert_keine_vorhandenen_stellen(aufbau, antwort):
    d, t = aufbau([firma("A", "a")], {"a": lambda _, **k: [stelle("1"), stelle("2")]})
    run.lauf("2026-11-06", d)
    vorher = copy.deepcopy(t["jobs"])
    run.ADAPTER["a"] = lambda _, **k: antwort
    bericht = run.lauf("2026-11-07", d)["firmen"][0]
    assert bericht["fehler"].startswith("Antwortprüfung: ValueError")
    assert (bericht["neu"], bericht["geschlossen"]) == (0, 0)
    assert t["jobs"] == vorher


@pytest.mark.parametrize("kaputt,grund", [
    (None, "kein Objekt"), ([], "kein Objekt"), ({}, "ungültige ID"),
    (stelle("9", titel=""), "ohne Titel"), (stelle("9", titel=" \t "), "ohne Titel"), (stelle("9", titel=42), "ohne Titel"),
    ({**stelle("9"), "url": None}, "ohne URL"), ({**stelle("9"), "url": " "}, "ohne URL"),
    (stelle(""), "ungültige ID"), (stelle(42), "ungültige ID"), ({**stelle("9"), "unveraendert": "ja"}, "ungültige Markierung"),
    ({"ext_id": "unbekannt", "unveraendert": True}, "unbekannte ID"),
    ({"uebersprungen": "isListed ungültig"}, "isListed ungültig"),
    ({"uebersprungen": "https://geheim.invalid/roh"}, "ungültige Meldung"), ({"uebersprungen": ["x"]}, "ungültige Meldung"),
])
def test_kaputte_einzelstelle_wird_uebersprungen_und_verhindert_schliessen(aufbau, kaputt, grund):
    d, t = aufbau([firma("A", "a")], {"a": lambda _, **k: [stelle("1"), stelle("2")]})
    run.lauf("2026-11-06", d)
    vorher = copy.deepcopy(t["jobs"])
    run.ADAPTER["a"] = lambda _, **k: [stelle("3"), kaputt]
    bericht = run.lauf("2026-11-07", d)["firmen"][0]
    assert bericht["fehler"] == "" and bericht["uebersprungen"] == {grund: 1}
    assert (bericht["neu"], bericht["geschlossen"]) == (1, 0)
    assert t["jobs"]["A:3"]["status"] == "offen"
    assert {k: v for k, v in t["jobs"].items() if k != "A:3"} == vorher  # A:1/A:2 bleiben offen und unverändert
    assert f"A: 1 Stellen übersprungen ({grund}: 1), nichts geschlossen" in (d / "bericht.md").read_text(encoding="utf-8")


def test_gueltige_stellen_trotz_kaputter_stelle_uebernommen(aufbau):
    d, t = aufbau([firma("A", "a"), firma("B", "b")],
                  {"a": lambda _, **k: [stelle("1")], "b": lambda _, **k: [stelle("1")]})
    run.lauf("2026-11-06", d)
    run.ADAPTER["a"] = lambda _, **k: [stelle("3"), {**stelle("4"), "url": ""}, stelle("5", titel=""), stelle("3")]
    run.ADAPTER["b"] = lambda _, **k: [stelle("1"), stelle("2")]
    bericht = run.lauf("2026-11-07", d)
    a = bericht["firmen"][0]
    assert a["fehler"] == "" and a["uebersprungen"] == {"ohne URL": 1, "ohne Titel": 1, "doppelte ID": 1}
    assert "A:3" in t["jobs"] and "A:4" not in t["jobs"] and t["jobs"]["A:1"]["status"] == "offen"
    assert "A: 3 Stellen übersprungen (ohne URL: 1, ohne Titel: 1, doppelte ID: 1), nichts geschlossen" in (d / "bericht.md").read_text(encoding="utf-8")
    assert "B:2" in t["jobs"] and not bericht["firmen"][1]["fehler"]


@pytest.mark.parametrize("antwort", [[{}], [None, stelle("")], [{"uebersprungen": "doppelte ID"}] * 3])
def test_alle_stellen_uebersprungen_ist_firmenfehler(aufbau, antwort):
    d, t = aufbau([firma("A", "a")], {"a": lambda _, **k: [stelle("1")]})
    run.lauf("2026-11-06", d)
    vorher = copy.deepcopy(t["jobs"])
    run.ADAPTER["a"] = lambda _, **k: antwort
    bericht = run.lauf("2026-11-07", d)["firmen"][0]
    assert bericht["fehler"] == f"Antwortprüfung: alle {len(antwort)} Stellen übersprungen (Format geändert?)"
    assert (bericht["neu"], bericht["geschlossen"]) == (0, 0)
    assert t["jobs"] == vorher


def test_sauberer_lauf_schliesst_weiterhin(aufbau):
    d, t = aufbau([firma("A", "a")], {"a": lambda _, **k: [stelle("1"), stelle("2")]})
    run.lauf("2026-11-06", d)
    run.ADAPTER["a"] = lambda _, **k: [stelle("1"), {}]
    run.lauf("2026-11-07", d)
    assert t["jobs"]["A:2"]["status"] == "offen"
    run.ADAPTER["a"] = lambda _, **k: [stelle("1")]
    bericht = run.lauf("2026-11-08", d)["firmen"][0]
    assert bericht["uebersprungen"] == {} and bericht["geschlossen"] == 1
    assert t["jobs"]["A:2"]["status"] == "geschlossen"


def test_echte_leere_liste_bleibt_erfolgreich_mit_bisheriger_schliesslogik(aufbau):
    d, t = aufbau([firma("A", "a")], {"a": lambda _, **k: [stelle("1")]})
    run.lauf("2026-11-06", d)
    run.ADAPTER["a"] = lambda _, **k: []
    bericht = run.lauf("2026-11-07", d)["firmen"][0]
    assert bericht["fehler"] == "" and bericht["gefunden"] == 0 and bericht["geschlossen"] == 1
    assert t["jobs"]["A:1"]["status"] == "geschlossen"


def test_neue_stelle_bekommt_deutsch_stufe(aufbau):
    s = stelle("1") | {"text": "Sehr gute Deutschkenntnisse und gute Englischkenntnisse"}
    d, t = aufbau([firma("A", "a")], {"a": lambda _, **k: [s]})
    run.lauf("2026-11-20", d)
    assert t["jobs"]["A:1"]["deutsch_stufe"] == 5
    assert t["jobs"]["A:1"]["steckbrief"]["deutsch"] == {"status": "pflicht", "stufe": "C1", "geschaetzt": True}


def test_ohne_migration_013_keine_deutsch_stufe(aufbau, monkeypatch):
    d, t = aufbau([firma("A", "a")], {"a": lambda _, **k: [stelle("1")]})
    db._req.ohne_deutsch = True  # FakeDB prüft beim Upsert, dass deutsch_stufe fehlt
    bericht = run.lauf("2026-11-20", d)
    assert "deutsch_stufe" not in t["jobs"]["A:1"] and bericht["deutsch"] == 0


def test_deutsch_nachruesten_behaelt_uebrigen_steckbrief(aufbau):
    d, t = aufbau([], {})
    alt = {"erfahrung_jahre": 3, "sprachen": [{"sprache": "Deutsch", "niveau": "fließend"}, {"sprache": "Englisch", "niveau": "C1"}],
           "gehalt": None, "sicherheitsueberpruefung": True}
    t["jobs"] = {
        "A:1": {"id": "A:1", "unternehmen": "A", "status": "offen", "text": "German is a plus.", "abschnitte": [], "steckbrief": copy.deepcopy(alt)},
        "A:2": {"id": "A:2", "unternehmen": "A", "status": "offen", "text": "Verhandlungssichere Deutschkenntnisse (mind. C1)", "abschnitte": None, "steckbrief": None},
        "A:3": {"id": "A:3", "unternehmen": "A", "status": "offen", "text": "x", "abschnitte": [], "steckbrief": {"deutsch": {"status": "keins"}}},
    }
    assert run._deutsch_nachruesten() == 2
    s1 = t["jobs"]["A:1"]
    assert s1["steckbrief"]["deutsch"]["status"] == "vorteil" and s1["deutsch_stufe"] is None
    assert s1["steckbrief"]["erfahrung_jahre"] == 3 and s1["steckbrief"]["sicherheitsueberpruefung"] is True
    assert s1["steckbrief"]["sprachen"] == [{"sprache": "Englisch", "niveau": "C1"}]  # alte Deutsch-Zeile passt nicht mehr
    assert t["jobs"]["A:2"]["deutsch_stufe"] == 5 and t["jobs"]["A:2"]["steckbrief"]["sprachen"][0] == {"sprache": "Deutsch", "niveau": "C1"}
    assert "deutsch_stufe" not in t["jobs"]["A:3"]


def test_deutsch_nachruesten_ohne_migration(aufbau):
    d, t = aufbau([], {})
    db._req.ohne_deutsch = True
    t["jobs"] = {"A:1": {"id": "A:1", "unternehmen": "A", "status": "offen", "text": "Deutsch", "abschnitte": [], "steckbrief": None}}
    assert run._deutsch_nachruesten() == 0 and t["jobs"]["A:1"]["steckbrief"] is None


def test_vor_migration_013_geschrieben_wird_spaeter_nachgeruestet(aufbau):
    # Prüfer-Fund: ohne Spalte darf steckbrief.deutsch nicht gespeichert werden, sonst übersieht das Nachrüsten die Stelle
    s = stelle("1") | {"text": "Verhandlungssichere Deutschkenntnisse (mind. C1)"}
    d, t = aufbau([firma("A", "a")], {"a": lambda _, **k: [s]})
    db._req.ohne_deutsch = True
    run.lauf("2026-11-20", d)
    assert "deutsch" not in t["jobs"]["A:1"]["steckbrief"]
    db._req.ohne_deutsch = False
    db._deutsch = None
    assert run._deutsch_nachruesten() == 1 and t["jobs"]["A:1"]["deutsch_stufe"] == 5


def test_eine_kaputte_stelle_stoppt_das_nachruesten_nicht(aufbau, monkeypatch):
    d, t = aufbau([], {})
    t["jobs"] = {i: {"id": i, "unternehmen": "A", "status": "offen", "text": "Deutsch C1", "abschnitte": [], "steckbrief": None}
                 for i in ("A:1", "A:2", "A:3")}
    echt = run.deutsch_nachtragen
    monkeypatch.setattr(run, "deutsch_nachtragen", lambda alt, ab, text: (_ for _ in ()).throw(ValueError("x")) if text == "kaputt" else echt(alt, ab, text))
    t["jobs"]["A:1"]["text"] = "kaputt"
    assert run._deutsch_nachruesten() == 2 and t["jobs"]["A:3"]["deutsch_stufe"] == 5


@pytest.mark.parametrize("marke,offen", [("vertagt", False), ("unvollstaendig", True)])
def test_vertagt_schliesst_verschwundene_unvollstaendig_nicht(aufbau, marke, offen):
    # „vertagt“: Adressliste vollständig, nur neue Seiten auf morgen -> A:1 ist wirklich weg und wird geschlossen.
    # „unvollstaendig“: Liste nicht ganz gelesen -> A:1 kann noch online sein, nichts schließen. Beides kein Fehler.
    d, t = aufbau([firma("A", "a")], {"a": lambda _, **k: [stelle("1")]})
    run.lauf("2026-11-06", d)
    run.ADAPTER["a"] = lambda _, **k: [{"uebersprungen": marke}]
    bericht = run.lauf("2026-11-07", d)["firmen"][0]
    assert bericht["fehler"] == ""
    assert (t["jobs"]["A:1"]["status"] == "offen") is offen


# --- Phase 5 Task 4: Filterwerte im Nachtlauf ---

def test_lauf_schreibt_filterwerte_dubletten_nur_bei_aenderung(aufbau, monkeypatch):
    d, t = aufbau([firma("A", "a")], {"a": lambda _, **k: [
        stelle("1", "Data Analyst", "Berlin"), stelle("2", "Data Analyst (m/w/d)", "München")]})
    patches = []
    echt = db._req
    monkeypatch.setattr(db, "_req", lambda m, p, **kw: (m == "PATCH" and patches.append((p, kw["params"]))) or echt(m, p, **kw))
    assert run.lauf("2026-11-06", d)["filterwerte"] == {"stellen": 2, "firmen": 0}
    assert t["jobs"]["A:2"]["dublette_von"] == "A:1" and t["jobs"]["A:1"]["gruppe_staedte"] == ["Berlin", "München"]
    assert t["jobs"]["A:1"]["f_ghost"] == []
    patches.clear()
    assert run.lauf("2026-11-07", d)["filterwerte"] == {"stellen": 0, "firmen": 0}  # nichts geändert, nichts geschrieben
    assert not [p for p in patches if p[0] == "jobs" and "id" in p[1]]


def test_lauf_ohne_migration_033_nur_hinweis(aufbau, monkeypatch):
    d, t = aufbau([firma("A", "a")], {"a": lambda _, **k: [stelle("1")]})
    t_fake = db._req
    t_fake.ohne_ki_version = True
    b = run.lauf("2026-11-06", d)
    assert "033" in b["filterwerte"]["hinweis"] and "f_ghost" not in t["jobs"]["A:1"]


def test_lauf_firmenwerte_korrektur_hat_vorrang(aufbau, monkeypatch):
    d, t = aufbau([firma("A", "a")], {"a": lambda _, **k: []})
    (d / "firmen_korrekturen.csv").write_text("name,feld,wert\nA,geschaeftsmodell,beratung\nA,eigentuemer,familie;konzerntochter\n",
                                             encoding="utf-8")
    monkeypatch.setattr(run.wikidata, "suche_eigentuemer", lambda ids: 1 / 0)  # nie ins Netz; Fehler kippt nichts
    assert run.lauf("2026-11-06", d)["filterwerte"]["firmen"] == 1
    assert (t["companies"]["A"]["eigentuemer"], t["companies"]["A"]["geschaeftsmodell"]) == (["familie", "konzerntochter"], "beratung")


def test_schreibe_werte_ueberspringt_abgelehnte_zeile_bricht_bei_serverfehler_ab(monkeypatch, capsys):
    from scraper.fehler import DatenbankFehler
    geschrieben = []

    def req(m, p, params, json):
        if params["id"] == "eq.kaputt":
            raise DatenbankFehler(m, p, 400, "23514")
        if params["id"] == "eq.weg":
            raise DatenbankFehler(m, p, 503)
        geschrieben.append(params["id"])
    monkeypatch.setattr(db, "_req", req)
    assert db.schreibe_werte("jobs", "id", {"a": {"f_ghost": []}, "kaputt": {"f_urlaubstage": 99}, "b": {}}) == 2
    assert geschrieben == ["eq.a", "eq.b"] and "1 Zeilen in jobs" in capsys.readouterr().out
    with pytest.raises(DatenbankFehler):
        db.schreibe_werte("jobs", "id", {"weg": {}})


def test_schreibe_werte_buendelt_gleiche_aenderungen(monkeypatch):
    anfragen = []
    monkeypatch.setattr(db, "_req", lambda m, p, params, json: anfragen.append((params["name"], json)))
    firmen = ["A, GmbH (Test)", *(f"F{i}" for i in range(89))]
    patches = {n: {"geschaeftsmodell": "beratung"} for n in firmen} | {"Einzel": {"geschaeftsmodell": "produkt"}}
    assert db.schreibe_werte("companies", "name", patches) == 91
    assert [len(fake_in(p)) for p, _ in anfragen[:3]] == [40, 40, 10] and anfragen[3:] == [("eq.Einzel", {"geschaeftsmodell": "produkt"})]
    assert [n for p, _ in anfragen[:3] for n in fake_in(p)] == firmen


def test_schreibe_werte_abgelehntes_buendel_einzeln(monkeypatch, capsys):
    from scraper.fehler import DatenbankFehler
    geschrieben = []

    def req(m, p, params, json):
        ids = fake_in(params["id"]) if params["id"].startswith("in.") else [params["id"][3:]]
        if "kaputt" in ids:
            raise DatenbankFehler(m, p, 400, "23514")
        geschrieben.extend(ids)
    monkeypatch.setattr(db, "_req", req)
    assert db.schreibe_werte("jobs", "id", {i: {"f_ghost": []} for i in ("a", "kaputt", "b")}) == 2
    assert geschrieben == ["a", "b"] and "1 Zeilen in jobs" in capsys.readouterr().out


def test_schreibe_werte_haelt_an_der_frist(monkeypatch):
    anfragen = []
    monkeypatch.setattr(db, "_req", lambda m, p, params, json: anfragen.append(params["id"]))
    assert db.schreibe_werte("jobs", "id", {f"j{i}": {"f_ghost": []} for i in range(90)}, lambda: len(anfragen) == 1) == 40
    assert len(anfragen) == 1


# --- verworfene Sitemap-Seiten (Q501) ---
def _spion(ergebnis):
    gesehen = []

    def adapter(_, bekannte=frozenset(), verworfen=frozenset()):
        gesehen.append(verworfen)
        return list(ergebnis)
    return adapter, gesehen


def _alt_uralt(t):
    for ext_id, am in (("alt", "2026-11-27"), ("uralt", "2026-08-01")):  # uralt: älter als db.VERWORFEN_MAX
        k = db.abdruck(ext_id)
        t["verworfene_seiten"][("Firma", k)] = {"firma": "Firma", "schluessel": k, "verworfen_am": am}


def test_firma_sitemap_reicht_verworfene_durch(aufbau):
    adapter, gesehen = _spion([stelle("1")])
    d, t = aufbau([firma("Firma", "sitemap")], {"sitemap": adapter})
    _alt_uralt(t)
    run.lauf("2026-12-07", d)
    assert len(gesehen) == 1 and len(gesehen[0]) == 1 and "alt" in gesehen[0] and "uralt" not in gesehen[0]


def test_lauf_loescht_merker_erst_nach_der_laengsten_frist(aufbau):
    d, t = aufbau([], {})
    for ext_id, am in (("119 Tage", "2026-08-10"), ("121 Tage", "2026-08-08")):  # Löschen nach 60 hieße: alle laufen gleichzeitig ab
        k = db.abdruck(ext_id)
        t["verworfene_seiten"][("Firma", k)] = {"firma": "Firma", "schluessel": k, "verworfen_am": am}
    run.lauf("2026-12-07", d)
    assert list(t["verworfene_seiten"]) == [("Firma", db.abdruck("119 Tage"))]


@pytest.mark.parametrize("ats_id, offen, vergisst", [
    ("https://x.example/sitemap.xml#/job/", False, True),        # noch nie eine offene Stelle (Ort fehlte)
    ("https://x.example/sitemap.xml#/job/", True, False),
    ("https://x.example/ca/fr/sitemap.xml#/job/", True, True),   # „Allemagne“ galt als Ausland
])
def test_alte_sperren_werden_einmal_vergessen(aufbau, ats_id, offen, vergisst):
    adapter, gesehen = _spion([stelle("1")] if offen else [])
    d, t = aufbau([{**firma("Firma", "sitemap"), "ats_id": ats_id}], {"sitemap": adapter})
    run.lauf("2026-12-20", d)
    for ext_id, am in (("alt", "2026-12-27"), ("neu", "2026-12-28")):
        k = db.abdruck(ext_id)
        t["verworfene_seiten"][("Firma", k)] = {"firma": "Firma", "schluessel": k, "verworfen_am": am}
    run.lauf("2026-12-29", d)
    assert "neu" in gesehen[-1] and ("alt" not in gesehen[-1]) is vergisst


def test_firma_merkt_filter_und_adapter_verworfene(aufbau):
    adapter, _ = _spion([stelle("gut"), stelle("aus", ort="Austin, TX"), {"ext_id": "weg", "verworfen": True}])
    d, t = aufbau([firma("Firma", "sitemap")], {"sitemap": adapter})
    f = run.lauf("2026-12-07", d)["firmen"][0]
    assert set(t["verworfene_seiten"]) == {("Firma", db.abdruck("aus")), ("Firma", db.abdruck("weg"))}
    assert f["verworfen"] == 2 and f["fehler"] == "" and f["gefunden"] == 2
    assert "Firma:gut" in t["jobs"] and f["geschlossen"] == 0 and f["uebersprungen"] == {}


def test_marker_kippt_schliessen_nicht(aufbau):
    a1, _ = _spion([stelle("1"), stelle("2")])
    d, t = aufbau([firma("Firma", "sitemap")], {"sitemap": a1})
    run.lauf("2026-12-06", d)
    run.ADAPTER["sitemap"], _ = _spion([stelle("1"), {"ext_id": "weg", "verworfen": True}])
    f = run.lauf("2026-12-07", d)["firmen"][0]
    assert f["geschlossen"] == 1 and f["fehler"] == ""


def test_run_api_ueberspringt_verworfene(aufbau):
    k = db.abdruck("2")
    aufbau_ = aufbau([firma("Firma", "greenhouse")], {"greenhouse": lambda _, bekannte=frozenset(): [stelle("1"), stelle("2")]})
    d, t = aufbau_
    t["verworfene_seiten"][("Firma", k)] = {"firma": "Firma", "schluessel": k, "verworfen_am": "2026-12-01"}
    f = run.lauf("2026-12-07", d)["firmen"][0]
    assert list(t["jobs"]) == ["Firma:1"] and f["fehler"] == ""
    assert f["gefunden"] == 2 and f["gruende"]["bereits verworfen"] == 1
    assert set(t["verworfene_seiten"]) == {("Firma", k)} and t["verworfene_seiten"][("Firma", k)]["verworfen_am"] == "2026-12-01"  # nichts neu gemerkt


def test_nicht_sitemap_ohne_verworfene(aufbau, monkeypatch):
    aufrufe = []
    d, t = aufbau([firma("A", "greenhouse")], {"greenhouse": lambda _, bekannte=frozenset(): [stelle("1")]})
    orig = db._req
    monkeypatch.setattr(db, "_req", lambda m, p, *a, **k: aufrufe.append(p) or orig(m, p, *a, **k))
    f = run.lauf("2026-12-07", d)["firmen"][0]
    assert f["fehler"] == "" and f["verworfen"] == 0
    assert aufrufe.count("verworfene_seiten") == 3  # Prüfung und Bereinigung des Laufs, dazu Laden der Firma (jetzt für jeden Abrufweg)


def test_ohne_migration_053(aufbau, monkeypatch):
    adapter, gesehen = _spion([stelle("1")])
    d, t = aufbau([firma("Firma", "sitemap")], {"sitemap": adapter})
    monkeypatch.setattr(db, "_req", fake := FakeDB())
    fake.ohne_verworfene = True
    bericht = run.lauf("2026-12-07", d)
    assert bericht["firmen"][0]["fehler"] == "" and gesehen == [frozenset()]
    assert bericht["ranglisten_hinweise"].count("Migration 053 offen; verworfene Seiten werden nicht gemerkt.") == 1


def test_merken_fehlschlag_kein_firmenfehler(aufbau, monkeypatch, capsys):
    adapter, _ = _spion([stelle("1"), {"ext_id": "weg", "verworfen": True}])
    d, t = aufbau([firma("Firma", "sitemap")], {"sitemap": adapter})

    def kaputt(*a):
        raise db.DatenbankFehler("POST", "verworfene_seiten", 503)
    monkeypatch.setattr(db, "merke_verworfene", kaputt)
    f = run.lauf("2026-12-07", d)["firmen"][0]
    assert f["fehler"] == "" and "Firma:1" in t["jobs"]
    assert "verworfene nicht gemerkt" in capsys.readouterr().out


def test_lauf_bereinigt_einmal(aufbau):
    adapter, _ = _spion([])
    d, t = aufbau([firma("Firma", "sitemap")], {"sitemap": adapter})
    _alt_uralt(t)
    run.lauf("2026-12-07", d)
    assert set(t["verworfene_seiten"]) == {("Firma", db.abdruck("alt"))}


def test_verworfene_pruefung_5xx_kippt_lauf_nicht(aufbau, monkeypatch):
    adapter, gesehen = _spion([stelle("1")])
    d, t = aufbau([firma("Firma", "sitemap"), firma("Zwei", "sitemap")], {"sitemap": adapter})
    orig, aufrufe = db._req, []

    def req(m, p, *a, **k):
        if p == "verworfene_seiten":
            aufrufe.append(m)
            raise RuntimeError("Supabase GET verworfene_seiten: 503")
        return orig(m, p, *a, **k)
    monkeypatch.setattr(db, "_req", req)
    bericht = run.lauf("2026-12-07", d)
    assert [z["fehler"] for z in bericht["firmen"]] == ["", ""] and "Firma:1" in t["jobs"]
    assert gesehen == [frozenset(), frozenset()] and aufrufe == ["GET"]
    assert sum(h.startswith("Verworfene Seiten: Prüfung/Bereinigung fehlgeschlagen (") and h.endswith("), heute nicht genutzt.")
               for h in bericht["ranglisten_hinweise"]) == 1
    assert not any("Firma" in h or "Zwei" in h for h in bericht["ranglisten_hinweise"])


def test_bereits_verworfene_zaehlen_gleich_und_werden_nicht_neu_gemerkt(aufbau):
    def adapter(_, bekannte=frozenset(), verworfen=frozenset()):
        if "aus" in verworfen:  # Lauf 2: fremde Seite nicht mehr geladen, nur gemeldet
            return [{"ext_id": "gut", "unveraendert": True}, {"ext_id": "aus", "verworfen": True}]
        return [stelle("gut"), stelle("aus", ort="Austin, TX")]
    d, t = aufbau([firma("Firma", "sitemap")], {"sitemap": adapter})
    f1 = run.lauf("2026-12-06", d)["firmen"][0]
    f2 = run.lauf("2026-12-07", d)["firmen"][0]
    # sonst fiele „gefunden“ und Gesundheitsprüfung/Selbstheilung schlügen fälschlich an
    assert (f1["gefunden"], f1["gefiltert"]) == (f2["gefunden"], f2["gefiltert"]) == (2, 1)
    assert f2["gruende"] == {"bereits verworfen": 1} and f2["verworfen"] == 0 and f2["fehler"] == ""
    # nicht neu gemerkt: sonst liefe die 30-Tage-Frist nie ab
    assert t["verworfene_seiten"][("Firma", db.abdruck("aus"))]["verworfen_am"] == "2026-12-06"


def test_verworfene_laden_fehlschlag_kein_firmenfehler(aufbau, monkeypatch, capsys):
    adapter, gesehen = _spion([stelle("1")])
    d, t = aufbau([firma("Firma", "sitemap")], {"sitemap": adapter})

    def kaputt(*a):
        raise db.DatenbankFehler("GET", "verworfene_seiten", 503)
    monkeypatch.setattr(db, "lade_verworfene", kaputt)
    f = run.lauf("2026-12-07", d)["firmen"][0]
    assert f["fehler"] == "" and gesehen == [frozenset()] and "Firma:1" in t["jobs"]
    hinweis = [z for z in capsys.readouterr().out.splitlines() if "verworfene nicht geladen" in z]
    assert len(hinweis) == 1 and "Firma" not in hinweis[0]


def test_firma_liste_reicht_verworfene_durch_und_merkt_sie(aufbau):
    adapter, gesehen = _spion([stelle("1"), {"ext_id": "weg", "verworfen": True}])
    d, t = aufbau([firma("Firma", "liste")], {"liste": adapter})
    _alt_uralt(t)
    f = run.lauf("2026-12-07", d)["firmen"][0]
    assert len(gesehen) == 1 and "alt" in gesehen[0] and "uralt" not in gesehen[0]
    assert ("Firma", db.abdruck("weg")) in t["verworfene_seiten"] and f["verworfen"] == 1 and f["fehler"] == ""


def test_firmen_laufen_parallel(aufbau):
    # F4a: beide Adapter warten aufeinander; nacheinander liefe die erste Firma in den Zeitablauf der Schranke
    import threading
    schranke = threading.Barrier(2, timeout=5)
    d, t = aufbau([firma("A", "x"), firma("B", "x")], {"x": lambda i, **k: schranke.wait() and [] or []})
    bericht = run.lauf("2026-11-07", d)
    assert [f["fehler"] for f in bericht["firmen"]] == ["", ""]

def test_verworfene_seiten_90_tage():
    # Q850 (15.12.2026): 90 statt 30 Tage, damit gemerkte Seiten nicht in einer Welle neu geladen werden (Abruf-Bericht 14.12.)
    assert (db.VERWORFEN_MIN, db.VERWORFEN_MAX) == (60, 120)  # im Mittel 90 (Q850)


def _entfernung_db(monkeypatch, verzeichnis, offen):
    gesetzt = []
    monkeypatch.setattr(db, "rollieren_da", lambda: True)
    monkeypatch.setattr(db, "ortsverzeichnis", verzeichnis)
    monkeypatch.setattr(db, "ohne_entfernung", lambda: offen)
    monkeypatch.setattr(db, "setze_entfernungen", lambda je_km: gesetzt.append(je_km) or sum(map(len, je_km.values())))
    return gesetzt


def test_entfernung_nachruesten_buendelt_je_km(monkeypatch):
    offen = [{"id": "A:1", "ort": "München"}, {"id": "A:2", "ort": "Munich, Germany"}, {"id": "A:3", "ort": "Garching"},
             {"id": "A:4", "ort": "Mehrere Standorte"}]
    gesetzt = _entfernung_db(monkeypatch, lambda: {"münchen": (48.137, 11.575), "garching": (48.249, 11.651)}, offen)
    assert run._entfernung_nachruesten() == 3
    assert gesetzt == [{0: ["A:1", "A:2"], 14: ["A:3"]}]  # A:4 unbekannt → bleibt offen


def test_entfernung_fehler_stoppt_den_lauf_nicht(aufbau, monkeypatch):
    d, t = aufbau([firma("A", "a")], {"a": lambda _, **k: [stelle("1")]})
    def kaputt():
        raise DatenbankFehler("GET", "jobs", status=503)
    _entfernung_db(monkeypatch, kaputt, [{"id": "A:1", "ort": "München"}])
    bericht = run.lauf("2026-11-20", d)
    assert bericht["entfernung"] == 0 and t["jobs"]["A:1"]["status"] == "offen"
    assert any(x.startswith("entfernung:") for x in run.LAUFSTAND["fremd"])


def test_setze_entfernungen_ein_patch_je_km_in_stuecken(monkeypatch):
    aufrufe = []
    monkeypatch.setattr(db, "_req", lambda m, p, params=None, json=None, **k: aufrufe.append((m, p, params["id"].count(","), json)))
    ids = [f"A:{i}" for i in range(db.CHUNK + 1)]
    assert db.setze_entfernungen({7: ids, 9: ["B:1"]}) == db.CHUNK + 2
    assert [(a[3], a[2]) for a in aufrufe] == [({"entfernung_km": 7}, db.CHUNK - 1), ({"entfernung_km": 7}, 0), ({"entfernung_km": 9}, 0)]


def _platz(**kw):
    return {"physisch": 300_000_000, "belegt": 280_000_000, "gekuerzt": 0, "gekuerzt_bytes": 0, "grenze_km": None,
            "weiter": False, "nichts_mehr": False, **kw}


def _platzwart_db(monkeypatch, antworten):
    """Gibt die Liste der Aufrufe (p_weiter) zurück; die Antworten kommen der Reihe nach, die letzte wiederholt sich."""
    aufrufe = []
    monkeypatch.setattr(db, "rollieren_da", lambda: True)
    monkeypatch.setattr(db, "platzwart", lambda weiter: aufrufe.append(weiter) or antworten[min(len(aufrufe), len(antworten)) - 1])
    return aufrufe


def test_platzwart_schleife(monkeypatch):
    aufrufe = _platzwart_db(monkeypatch, [_platz(gekuerzt=10, gekuerzt_bytes=2_000_000, weiter=True),
                                          _platz(gekuerzt=5, gekuerzt_bytes=1_000_000, weiter=True),
                                          _platz(gekuerzt=1, gekuerzt_bytes=500_000)])
    platz = run._platzwart(senden=lambda t: pytest.fail("kein Alarm"))
    assert aufrufe == [False, True, True]  # nur der erste Aufruf wartet auf den Auslöser
    assert (platz["gekuerzt"], platz["gekuerzt_mb"]) == (16, 3.5)
    aufrufe = _platzwart_db(monkeypatch, [_platz(weiter=True)])  # immer „weiter“
    run._platzwart(senden=lambda t: None)
    assert len(aufrufe) == run.MAX_KUERZEN_AUFRUFE == 5


@pytest.mark.parametrize("antwort", [_platz(grenze_km=99), _platz(physisch=470_000_001),
                                     _platz(belegt=450_000_001, nichts_mehr=True)])
def test_platzwart_alarm(monkeypatch, antwort):
    _platzwart_db(monkeypatch, [antwort])
    gesendet = []
    platz = run._platzwart(senden=gesendet.append)
    assert len(gesendet) == 1 and "Bitte Claude fragen" in gesendet[0]
    assert all(w in gesendet[0] for w in ("physisch", "belegt", "Grenze"))
    assert platz["grenze_km"] == antwort["grenze_km"]


@pytest.mark.parametrize("antwort", [_platz(), _platz(grenze_km=100), _platz(physisch=470_000_000),
                                     _platz(belegt=450_000_001), _platz(belegt=450_000_000, nichts_mehr=True)])
def test_platzwart_ohne_bedingung_kein_alarm(monkeypatch, antwort):
    _platzwart_db(monkeypatch, [antwort])
    run._platzwart(senden=lambda t: pytest.fail("kein Alarm"))


def test_platzwart_ohne_messung(monkeypatch, capsys):
    # frei null (Plan A greift nicht): belegt fehlt, nur die physische Größe kann noch warnen
    ohne = {"physisch": 300_000_000, "frei": None, "belegt": None, "gekuerzt": 0, "weiter": False, "fehler": "keine Messung"}
    _platzwart_db(monkeypatch, [ohne])
    run._platzwart(senden=lambda t: pytest.fail("kein Alarm ohne Messung"))
    _platzwart_db(monkeypatch, [{**ohne, "physisch": 471_000_000}])
    gesendet = []
    platz = run._platzwart(senden=gesendet.append)
    assert len(gesendet) == 1 and platz["belegt_mb"] is None and "belegt – MB" in gesendet[0]
    assert "Platzwart ohne Messung (keine Messung)" in capsys.readouterr().out


def test_platzwart_ohne_migration_056_tut_nichts(monkeypatch, capsys):
    monkeypatch.setattr(db, "rollieren_da", lambda: False)
    monkeypatch.setattr(db, "platzwart", lambda weiter: pytest.fail("ohne 056 kein Aufruf"))
    assert run._platzwart() == {}
    assert "Migration 056 offen, Platzwart übersprungen" in capsys.readouterr().out


def test_markdown_zeile_platzwart():
    b = {"stand": "2026-12-22", "firmen": [], "platz": {"physisch_mb": 312.4, "belegt_mb": 280.1, "gekuerzt": 16,
                                                          "gekuerzt_mb": 3.5, "grenze_km": 140}}
    assert "- Platzwart: physisch 312.4 MB, belegt 280.1 MB, 16 Stellen gekürzt (3.5 MB), Grenze 140 km\n" in run._markdown(b)


def test_lauf_platzwart_fehler(aufbau, monkeypatch):
    # ausfall("supabase", "platzwart")
    d, t = aufbau([firma("A", "a")], {"a": lambda _, **k: [stelle("1")]})
    db._req.fehler_platzwart = True  # echter Weg db.platzwart → _req → RPC 500
    bericht = run.lauf("2026-11-20", d)
    assert db._req.platzwart_aufrufe == [{"p_weiter": False}]
    assert bericht["platz"] == {} and t["jobs"]["A:1"]["status"] == "offen"  # Lauf endet, Stelle unberührt
    assert any(x.startswith("platzwart:") for x in run.LAUFSTAND["fremd"]) and not run.LAUFSTAND["eigene"]  # teilweise, nicht rot


def test_ort_unbekannt_deutsch_wird_gespeichert_ohne_hilfsschluessel(aufbau, monkeypatch):
    geschrieben = []
    monkeypatch.setattr(run.db, "schreibe", lambda name, behalten, *a, **k: geschrieben.extend(behalten) or (len(behalten), 0))
    d, _ = aufbau([firma("A", "a")], {"a": lambda _, **k: [
        dict(stelle("7"), ort="", remote=False, ort_unbekannt=True, sprache="de")]})
    zeile = run.lauf("2026-11-06", d)["firmen"][0]
    assert geschrieben and "ort_unbekannt" not in geschrieben[0] and "sprache" not in geschrieben[0]
    assert zeile["gruende"] == {"ort unbekannt, deutsch": 1} and zeile["gefiltert"] == 0


def test_ort_unbekannt_englisch_ausland(aufbau):
    f = {**firma("A", "a"), "hauptsitz": "New York", "careers_url": "https://a.example"}
    d, _ = aufbau([f], {"a": lambda _, **k: [dict(stelle("8"), ort="", remote=False, ort_unbekannt=True, sprache="en")]})
    assert run.lauf("2026-11-06", d)["firmen"][0]["gruende"] == {"Ausland": 1}


def test_neue_stelle_bekommt_den_belegten_ort(aufbau):
    d, t = aufbau([firma("A", "a")], {"a": lambda _, **k: [
        dict(stelle("7"), ort="", ort_unbekannt=True, sprache="de", url="https://x.example/job/Berlin-Analyst/12345/")]})
    zeile = run.lauf("2026-11-06", d)["firmen"][0]
    z = t["jobs"]["A:7"]
    assert (z["ort"], z["staedte"], z["land"]) == ("Berlin, Deutschland", ["Berlin"], "Deutschland") and zeile["gruende"] == {}


def test_remote_stelle_mit_us_staat_im_titel_ist_ausland(aufbau):
    f = {**firma("A", "a"), "hauptsitz": "New York", "careers_url": "https://a.example"}
    d, t = aufbau([f], {"a": lambda _, **k: [dict(stelle("8", titel="Trading Specialist - Greater Phoenix, AZ Area (REMOTE)"), ort="", remote=True,
                                                  ort_unbekannt=True, sprache="en", text="You will lead the planning and work with teams across the region to deliver complex projects. " * 5)]})
    assert run.lauf("2026-11-06", d)["firmen"][0]["gruende"] == {"Ausland": 1} and t["jobs"] == {}


def test_markdown_ohne_ort_behalten_ist_nicht_gefiltert():
    f = {"name": "A", "gefunden": 3, "gefiltert": 0, "neu": 3, "geschlossen": 0, "fehler": "",
         "gruende": {"ort unbekannt, deutsch": 2, "ort nicht zugeordnet, deutsch": 1}}
    md = run._markdown({"stand": "2026-11-06", "firmen": [f]})
    assert "- A: 3 Stellen ohne zugeordneten Ort behalten (deutsch)\n" in md and "A gefiltert:" not in md


def test_ort_unbekannt_gemischt_zaehlt_nur_verworfene(aufbau):
    d, _ = aufbau([firma("A", "a")], {"a": lambda _, **k: [
        dict(stelle("7"), ort="", remote=False, ort_unbekannt=True, sprache="de"), stelle("8", ort="New York")]})
    f = run.lauf("2026-11-06", d)["firmen"][0]
    assert f["gefiltert"] == 1 and f["gruende"] == {"Ausland": 1, "ort unbekannt, deutsch": 1}


def _boerse(name="Geheim", **felder):
    return {**_db_firma(), "name": name, "ats_typ": "sitemap", "ats_id": "https://flexa.careers/sitemap/global.xml#/jobs/",
            "careers_url": "https://flexa.careers", **felder}


def test_jobboerse_als_quelle_wird_aufgeraeumt_statt_abgerufen(aufbau, monkeypatch, capsys):
    pfad, _ = aufbau([firma("A")], {"fake": lambda *a, **k: [stelle(1)], "sitemap": lambda *a, **k: pytest.fail("Jobbörse abgerufen")})
    # zweite Firma an derselben Börse: ohne eigene Stellen, muss trotzdem frei werden
    monkeypatch.setattr(db, "db_firmen", lambda status=None: [_boerse(), _boerse("Zweite")])
    geschlossen, gesetzt = [], {}
    echt = db.schreibe
    monkeypatch.setattr(db, "schreibe", lambda n, neue, *a, **k: geschlossen.append(n) or (0, 0) if n != "A" else echt(n, neue, *a, **k))
    monkeypatch.setattr(db, "setze_einrichtung", lambda n, felder: gesetzt.__setitem__(n, felder))
    bericht = run.lauf("2026-12-27", pfad)
    assert geschlossen == ["Geheim", "Zweite"]
    assert gesetzt["Geheim"] == gesetzt["Zweite"] == dict(careers_url="", ats_typ="", ats_id="", status="offen", aktiv="nein", status_grund="")
    assert any("2 Firmen mit einer Jobbörse als Quelle" in h for h in bericht["ranglisten_hinweise"])
    aus = capsys.readouterr()
    assert "Geheim" not in aus.out + aus.err + str(bericht["ranglisten_hinweise"])


def test_jobboerse_aufraeumen_fehler_kippt_lauf_nicht(aufbau, monkeypatch):
    pfad, _ = aufbau([firma("A")], {"fake": lambda *a, **k: [stelle(1)]})
    monkeypatch.setattr(db, "db_firmen", lambda status=None: [_boerse()])
    def kaputt(*a, **k):
        raise RuntimeError("kaputt")
    monkeypatch.setattr(db, "setze_einrichtung", kaputt)
    bericht = run.lauf("2026-12-27", pfad)
    assert [f["name"] for f in bericht["firmen"]] == ["A"] and run.LAUFSTAND["eigene"]


def test_doppelte_id_verhindert_schliessen_nicht(aufbau):
    """Randstad 09.–26.12.2026: täglich 2–3 doppelte Einträge, deshalb 18 Tage lang keine einzige Schließung."""
    d, t = aufbau([firma("A", "a")], {"a": lambda _, **k: [stelle("1"), stelle("2")]})
    run.lauf("2026-11-06", d)
    run.ADAPTER["a"] = lambda _, **k: [stelle("2"), stelle("2")]
    bericht = run.lauf("2026-11-07", d)["firmen"][0]
    assert bericht["uebersprungen"] == {"doppelte ID": 1} and bericht["geschlossen"] == 1
    assert (t["jobs"]["A:1"]["status"], t["jobs"]["A:2"]["status"]) == ("geschlossen", "offen")
    assert "nichts geschlossen" not in (d / "bericht.md").read_text(encoding="utf-8")


def _verstummt(aufbau, monkeypatch, weitere=1):
    """A antwortet ab dem zweiten Lauf nicht mehr, B… schon."""
    def kaputt(_, **k):
        raise RuntimeError("gesperrt")
    namen = [chr(66 + i) for i in range(weitere)]
    d, t = aufbau([firma("A", "a")] + [firma(n, "b") for n in namen],
                  {"a": lambda _, **k: [stelle("1"), stelle("2")], "b": lambda _, **k: [stelle("1")]})
    run.lauf("2026-12-01", d)
    monkeypatch.setitem(run.ADAPTER, "a", kaputt)
    return d, t


def test_verstummte_firma_wird_nach_14_tagen_geschlossen_mit_bewerbung_bleibt_sichtbar(aufbau, monkeypatch):
    d, t = _verstummt(aufbau, monkeypatch, 2)
    t["applications"] = ["A:2"]
    run.lauf("2026-12-14", d)
    assert [t["jobs"][i]["status"] for i in ("A:1", "A:2", "B:1")] == ["offen"] * 3
    bericht = run.lauf("2026-12-15", d)
    assert [(t["jobs"][i]["status"], t["jobs"][i]["sichtbar"]) for i in ("A:1", "A:2", "B:1")] == [
        ("geschlossen", False), ("geschlossen", True), ("offen", True)]
    assert bericht["verstummt"] == {"firmen": 1, "stellen": 2}
    run.ADAPTER["a"] = lambda _, **k: [stelle("1")]  # wieder lesbar: Stelle kommt zurück
    run.lauf("2026-12-16", d)
    assert (t["jobs"]["A:1"]["status"], t["jobs"]["A:1"]["sichtbar"]) == ("offen", True)


def test_teilweise_bestaetigte_firma_ist_nicht_verstummt(aufbau, monkeypatch):
    d, t = _verstummt(aufbau, monkeypatch, 2)
    t["jobs"]["A:2"]["zuletzt_gesehen"] = "2026-12-10"
    assert run.lauf("2026-12-20", d)["verstummt"] == {"firmen": 0, "stellen": 0}
    assert t["jobs"]["A:1"]["status"] == "offen"


def test_eigener_ausfall_schliesst_keine_verstummten(aufbau, monkeypatch):
    d, t = _verstummt(aufbau, monkeypatch)  # nur eine von zwei Firmen antwortet: eher unser Problem
    bericht = run.lauf("2026-12-20", d)
    assert bericht["verstummt"] == {} and t["jobs"]["A:1"]["status"] == "offen"


def _altbestand(id_, **k):
    return {"id": f"A:{id_}", "unternehmen": "A", "titel": "Analyst", "ort": "København Ø", "land": "", "remote": False, "staedte": [],
            "status": "offen", "sichtbar": True, "erstmals_gesehen": "2026-12-28", "zuletzt_gesehen": "2026-12-28",
            "text": "You will lead contracting for clinical trials across the region. " * 10, "abschnitte": None, **k}


def test_orte_laden_kennt_auch_orte_die_nur_mit_landkreis_im_verzeichnis_stehen(monkeypatch):
    monkeypatch.setattr(run, "ORTE", {})
    monkeypatch.setattr(db, "rollieren_da", lambda: True)
    monkeypatch.setattr(db, "ortsverzeichnis", lambda: {"göppingen, lkr. göppingen": (48.7, 9.6)})
    run._orte_laden()
    assert run.ORTE["göppingen"] == (48.7, 9.6)


def test_bestand_wird_jeden_tag_mit_dem_heutigen_filter_geprueft(aufbau, monkeypatch):
    monkeypatch.setattr(db, "ortsverzeichnis", lambda: {"norderstedt": (53.7, 10.0), "idstein": (50.2, 8.3)})
    d, t = aufbau([firma("A", "a")], {"a": lambda _, **k: [{"ext_id": i, "unveraendert": True} for i in sorted(k["bekannte"])]})
    t["companies"]["A"] = {"name": "A"}
    deutsch = [{"titel": "Aufgaben", "punkte": ["Du planst und steuerst die Logistik für das Werk mit dem Team und berichtest an die Leitung"] * 4}]
    for z in (_altbestand("weg"), _altbestand("deutsch", ort="Neckarsulm", text=None, abschnitte=deutsch),
              _altbestand("englisch", ort="Norderstedt"), _altbestand("gemerkt"), _altbestand("alt", erstmals_gesehen="2026-12-01"),
              _altbestand("remote", ort="Beijing , Beijing , China", remote=True), _altbestand("ohnetext", ort="Neckarsulm", text=None),
              _altbestand("kopfzeile", ort="", text=None, abschnitte=[{"titel": "Idstein (PLZ 65510)", "punkte": []}, *deutsch])):
        t["jobs"][z["id"]] = z
    t["applications"].append("A:gemerkt")
    bericht = run.lauf("2027-06-01", d)
    status = {i[2:]: (z["status"], z["sichtbar"]) for i, z in t["jobs"].items()}
    weg, da = ("geschlossen", False), ("offen", True)
    assert status == {"weg": weg, "deutsch": da, "englisch": da, "gemerkt": ("geschlossen", True), "alt": weg, "remote": weg, "ohnetext": da, "kopfzeile": da}
    assert [(z["ort"], z["land"], z["staedte"]) for z in (t["jobs"]["A:kopfzeile"], t["jobs"]["A:englisch"])] == [
        ("Idstein, Deutschland", "Deutschland", []), ("Norderstedt, Deutschland", "Deutschland", [])]
    assert db.abdruck("weg") in {z["schluessel"] for z in t["verworfene_seiten"].values()}  # wird nicht neu geladen
    assert "Ort im Bestand geprüft: 4 Auslandsstellen geschlossen, 2 Orte ergänzt, 2 weiter ohne Land." in bericht["ranglisten_hinweise"]


def test_bericht_zaehlt_stellen_die_nur_ohne_ortsbeleg_bleiben(aufbau):
    d, _ = aufbau([firma("A", "a")], {"a": lambda _, **k: [dict(stelle("7"), ort="", ort_unbekannt=True, sprache="de"),
                                                           dict(stelle("8", ort="Hintertupfing"), sprache="de"), stelle("9")]})
    assert run.lauf("2026-12-30", d)["ausland"] == {"ohne_land": 0, "geschlossen": 0, "ort_ergaenzt": 0, "bremse": 0, "neu_ohne_beleg": 2}


def test_platzhalter_im_bestand_gilt_wie_ein_fehlender_ort():
    f = {**firma("A"), "hauptsitz": "Berlin"}
    assert [run.bestandsurteil(_altbestand("1", ort=ort), f)[0] for ort in ("", "Hybrid (vor Ort + Remote)", "København Ø")] == ["", "", "ausland"]


def test_bestand_prueft_auch_auslandsorte_die_frueher_als_deutschland_galten(aufbau, monkeypatch):
    monkeypatch.setattr(run, "ORTE", {"norderstedt": (53.7, 10.0)})
    _, t = aufbau([], {})
    for i, ort in enumerate(("Hanover, United States", "Hanover, US", "East Berlin, US, 17316", "CHARTRES DE BRETAGNE, France", "SANTA CRUZ DE TENERIFE, ES",
                             "Berlin", "Berlin, DE, 10115", "Berlin DE 10115")):
        t["jobs"][f"A:{i}"] = _altbestand(i, ort=ort, land="Deutschland")
    assert run._ausland_nachpruefen([firma("A")], "2026-12-30", []) == {"ohne_land": 0, "geschlossen": 5, "ort_ergaenzt": 0, "bremse": 0}
    assert [z["ort"] for z in t["jobs"].values() if z["status"] == "offen"] == ["Berlin", "Berlin, DE, 10115", "Berlin DE 10115"]


def test_bestand_schreibt_gleiche_orte_in_einer_anfrage(aufbau, monkeypatch):
    monkeypatch.setattr(run, "ORTE", {"norderstedt": (53.7, 10.0)})
    _, t = aufbau([], {})
    for i in "123":
        t["jobs"][f"A:{i}"] = _altbestand(i, ort="Norderstedt")
    echt, geschrieben = db._req, []
    monkeypatch.setattr(db, "_req", lambda m, p, **k: (geschrieben.append(k["json"]) if m == "PATCH" else None) or echt(m, p, **k))
    assert run._ausland_nachpruefen([firma("A")], "2026-12-30", []) == {"ohne_land": 0, "geschlossen": 0, "ort_ergaenzt": 3, "bremse": 0}
    assert geschrieben == [{"ort": "Norderstedt, Deutschland", "land": "Deutschland", "staedte": []}]


def test_bremse_schliesst_bei_mehr_als_500_keine_einzige(aufbau, monkeypatch):
    monkeypatch.setattr(run, "ORTE", {"norderstedt": (53.7, 10.0)})
    _, t = aufbau([], {})
    for z in (*(_altbestand(f"{i:03}") for i in range(501)), _altbestand("ort", ort="Norderstedt")):
        t["jobs"][z["id"]] = z
    hinweise = []
    assert run._ausland_nachpruefen([firma("A")], "2026-12-30", hinweise) == {"ohne_land": 501, "geschlossen": 0, "ort_ergaenzt": 1, "bremse": 501}
    assert {z["status"] for z in t["jobs"].values()} == {"offen"} and "Bremse" in hinweise[0]
    del t["jobs"]["A:000"]
    assert run._ausland_nachpruefen([firma("A")], "2026-12-30", []) == {"ohne_land": 0, "geschlossen": 500, "ort_ergaenzt": 0, "bremse": 0}


def test_bestandspruefung_ohne_ortsverzeichnis_oder_bei_datenbankfehler_aendert_nichts(aufbau, monkeypatch):
    d, t = aufbau([firma("A", "a")], {"a": lambda _, **k: [stelle("1")]})
    gelesen = []
    monkeypatch.setattr(db, "ohne_land", lambda: gelesen.append(1) or [])
    run.lauf("2026-12-30", d)  # Ortsverzeichnis leer: englische Anzeigen aus kleinen deutschen Orten fielen sonst mit heraus
    assert gelesen == []
    monkeypatch.setattr(db, "ortsverzeichnis", lambda: {"norderstedt": (53.7, 10.0)})
    def kaputt():
        raise RuntimeError("Supabase GET jobs: 500")
    monkeypatch.setattr(db, "ohne_land", kaputt)
    run.lauf("2026-12-30", d)
    assert t["jobs"]["A:1"]["status"] == "offen"


@pytest.mark.parametrize("status", [401, 403, 429, 503])
def test_schreibe_werte_zugang_limit_oder_serverfehler_bricht_ab(monkeypatch, status):
    from scraper.fehler import DatenbankFehler
    anfragen = []

    def req(m, p, params, json):
        anfragen.append(params["id"])
        raise DatenbankFehler(m, p, status)
    monkeypatch.setattr(db, "_req", req)
    with pytest.raises(DatenbankFehler):  # liegt nicht an einer Zeile: nicht 40-mal einzeln wiederholen
        db.schreibe_werte("jobs", "id", {f"j{i}": {"f_ghost": []} for i in range(90)})
    assert len(anfragen) == 1
