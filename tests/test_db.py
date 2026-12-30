import hashlib
import socket

import pytest
import requests

from scraper import db
from tests.fakedb import FakeDB, _in as fake_in


@pytest.fixture
def fake(monkeypatch):
    f = FakeDB()
    monkeypatch.setattr(db, "_req", f)
    monkeypatch.setattr(db, "_ki_version", None)
    return f


def job(ext_id, titel="Dev", text="Text", **kw):
    return {"ext_id": ext_id, "titel": titel, "ort": "Berlin", "remote": False, "url": f"https://x/{ext_id}",
            "beschreibung_kurz": "", "text": text, "abteilung": "Eng", "arbeitsmodell": "", "vertragsart": "",
            "erfahrungslevel": "Mid", "staedte": ["Berlin"], **kw}


def test_neue_stelle(fake):
    assert db.schreibe("acme", [job("1")], "2026-11-08") == (1, 0)
    s = fake.t["jobs"]["acme:1"]
    assert s["erstmals_gesehen"] == s["zuletzt_gesehen"] == "2026-11-08"
    assert (s["status"], s["sichtbar"], s["unternehmen"]) == ("offen", True, "acme")
    assert s["text_hash"] == hashlib.sha256(b"Text").hexdigest() and "ext_id" not in s
    assert list(db.lade_offene("acme")) == ["acme:1"]


def test_bleibt_offen(fake):
    db.schreibe("acme", [job("1")], "2026-11-07")
    assert db.schreibe("acme", [job("1", titel="Neu")], "2026-11-08") == (0, 0)
    s = fake.t["jobs"]["acme:1"]
    assert (s["status"], s["titel"]) == ("offen", "Neu")
    assert (s["erstmals_gesehen"], s["zuletzt_gesehen"]) == ("2026-11-07", "2026-11-08")


def test_ausgeblendete_offene_stelle_bleibt_ausgeblendet(fake):
    # Review 14.12. Finding 3: der tägliche Upsert darf KI-/Titel-Ausblendung nicht bis zum KI-Schritt zurücksetzen
    db.schreibe("acme", [job("1"), job("2")], "2026-11-07")
    fake.t["jobs"]["acme:1"]["sichtbar"] = False
    db.schreibe("acme", [job("1"), job("2")], "2026-11-08")
    assert fake.t["jobs"]["acme:1"]["sichtbar"] is False and fake.t["jobs"]["acme:2"]["sichtbar"] is True
    db.schreibe("acme", [job("2")], "2026-11-09")  # geschlossen: Text weg, ausgeblendet
    assert fake.t["jobs"]["acme:1"]["status"] == "geschlossen"
    db.schreibe("acme", [job("1")], "2026-11-10")  # wieder da: wieder sichtbar
    assert (fake.t["jobs"]["acme:1"]["status"], fake.t["jobs"]["acme:1"]["sichtbar"]) == ("offen", True)
    fake.t["jobs"]["acme:1"]["sichtbar"] = False
    db.schreibe("acme", [job("1", titel="Neuer Titel")], "2026-11-11")  # Titel geändert: wieder sichtbar (Titelliste/KI prüfen neu)
    assert fake.t["jobs"]["acme:1"]["sichtbar"] is True


def test_unveraendert_bleibt_offen(fake):
    db.schreibe("A", [job("1")], "2026-11-07")
    assert db.schreibe("A", [], "2026-11-08", unveraendert=["1"]) == (0, 0)
    s = fake.t["jobs"]["A:1"]
    assert (s["status"], s["zuletzt_gesehen"], s["text"]) == ("offen", "2026-11-08", "Text")


def test_unveraendert_fehlt_wird_geschlossen(fake):
    db.schreibe("A", [job("1"), job("2")], "2026-11-07")
    assert db.schreibe("A", [], "2026-11-08", unveraendert=["1"]) == (0, 1)
    assert fake.t["jobs"]["A:1"]["status"] == "offen" and fake.t["jobs"]["A:2"]["status"] == "geschlossen"


def test_fehlt_ohne_bewerbung(fake):
    db.schreibe("acme", [job("1")], "2026-11-07")
    assert db.schreibe("acme", [], "2026-11-08") == (0, 1)
    s = fake.t["jobs"]["acme:1"]
    assert (s["status"], s["text"], s["sichtbar"]) == ("geschlossen", None, False)
    assert s["zuletzt_gesehen"] == "2026-11-07"
    assert db.schreibe("acme", [], "2026-11-09") == (0, 0)  # nicht erneut geschlossen


def test_fehlt_mit_bewerbung(fake):
    db.schreibe("acme", [job("1"), job("2")], "2026-11-07")
    fake.t["applications"].append("acme:1")
    db.schreibe("acme", [], "2026-11-08")
    s, t = fake.t["jobs"]["acme:1"], fake.t["jobs"]["acme:2"]
    assert (s["status"], s["text"], s["sichtbar"]) == ("geschlossen", "Text", True)
    assert (t["status"], t["text"], t["sichtbar"]) == ("geschlossen", None, False)


def test_taucht_wieder_auf(fake):
    db.schreibe("acme", [job("1")], "2026-11-07")
    db.schreibe("acme", [], "2026-11-08")
    assert db.schreibe("acme", [job("1", text="Neuer Text")], "2026-11-09") == (0, 0)  # nicht "neu"
    s = fake.t["jobs"]["acme:1"]
    assert (s["status"], s["sichtbar"], s["text"]) == ("offen", True, "Neuer Text")
    assert (s["erstmals_gesehen"], s["zuletzt_gesehen"]) == ("2026-11-07", "2026-11-09")


def test_hash_aendert_sich_nur_bei_neuem_text(fake):
    db.schreibe("acme", [job("1")], "2026-11-07")
    h = fake.t["jobs"]["acme:1"]["text_hash"]
    db.schreibe("acme", [job("1", titel="Anders")], "2026-11-08")
    assert fake.t["jobs"]["acme:1"]["text_hash"] == h
    db.schreibe("acme", [job("1", text="Anderer Text")], "2026-11-09")
    assert fake.t["jobs"]["acme:1"]["text_hash"] != h


def test_andere_firma_unberuehrt(fake):
    db.schreibe("foo", [job("1")], "2026-11-07")
    vorher = dict(fake.t["jobs"]["foo:1"])
    db.schreibe("acme", [], "2026-11-08")
    assert fake.t["jobs"]["foo:1"] == vorher


def test_sync_companies(fake):
    f = {"name": "Neu", "careers_url": "u", "ats_typ": "ashby", "ats_id": "n", "mitarbeitende_ca": "900",
         "groesse_klasse": "250-999", "kategorie": ["A", "B"], "hauptsitz": "Berlin", "aktiv": "ja", "notiz": "x"}
    db.sync_companies([f, {**f, "name": "Zwei", "mitarbeitende_ca": "", "aktiv": "nein"}])
    assert fake.t["companies"]["Neu"] == {
        "name": "Neu", "careers_url": "u", "ats_typ": "ashby", "ats_id": "n", "mitarbeitende_ca": 900,
        "groesse_klasse": "250-999", "kategorie": ["A", "B"], "hauptsitz": "Berlin", "aktiv": True,
        "website": None, "wikidata_id": None, "quellen": [], "status": "aktiv", "status_grund": None}
    assert fake.t["companies"]["Zwei"]["mitarbeitende_ca"] is None and fake.t["companies"]["Zwei"]["aktiv"] is False


def test_batches(fake, monkeypatch):
    monkeypatch.setattr(db, "BATCH", 2)
    aufrufe = []
    monkeypatch.setattr(db, "_req", lambda *a, **k: aufrufe.append(k.get("json")) or fake(*a, **k))
    db.schreibe("acme", [job(str(i)) for i in range(5)], "2026-11-08")
    assert [len(a) for a in aufrufe if isinstance(a, list)] == [2, 2, 1]


def test_paging_liest_alle_und_schliesst_nichts(fake, monkeypatch):
    jobs = [job(str(i)) for i in range(5)]
    db.schreibe("acme", jobs, "2026-11-07")
    monkeypatch.setattr(db, "SEITE", 2)
    assert len(db.lade_offene("acme")) == 5
    assert db.schreibe("acme", jobs, "2026-11-08") == (0, 0)
    assert {z["status"] for z in fake.t["jobs"].values()} == {"offen"}


def test_fehlgeschlagener_upsert_schliesst_nichts(fake, monkeypatch):
    db.schreibe("acme", [job("1"), job("2")], "2026-11-07")
    aufrufe = []

    def kaputt(method, pfad, **kw):
        aufrufe.append(method)
        if method == "POST":
            raise RuntimeError("Supabase POST jobs: 500")
        return fake(method, pfad, **kw)
    monkeypatch.setattr(db, "_req", kaputt)
    with pytest.raises(RuntimeError):
        db.schreibe("acme", [job("3")], "2026-11-08")
    assert "PATCH" not in aufrufe
    assert {z["status"] for z in fake.t["jobs"].values()} == {"offen"}


def test_bewerbungspruefung_in_chunks(fake, monkeypatch):
    # Ids mit Komma und Anfuehrungszeichen pruefen das Quoting mit
    db.schreibe("acme", [job(i) for i in ("1", "2", "3", 'a,"b', "5")], "2026-11-07")
    fake.t["applications"].append('acme:a,"b')
    monkeypatch.setattr(db, "CHUNK", 2)
    assert db.schreibe("acme", [], "2026-11-08") == (0, 5)
    for i, z in fake.t["jobs"].items():
        assert (z["text"], z["sichtbar"]) == (("Text", True) if i == 'acme:a,"b' else (None, False))
        assert z["status"] == "geschlossen"


def test_spalten_fehlen_wird_uebersprungen(fake, capsys):
    fake.ohne_spalten = True
    db._spalten = None
    db.schreibe("acme", [job("1", abschnitte=[{"titel": "A", "punkte": ["x"]}], land="Deutschland")], "2026-11-01")
    db.schreibe("acme", [job("2")], "2026-11-01")
    assert "abschnitte" not in fake.t["jobs"]["acme:1"] and fake.pruefungen == 1  # nur einmal geprueft
    assert capsys.readouterr().out.count("Migration 005") == 1


def test_spalten_da_werden_geschrieben(fake):
    db._spalten = None
    db.schreibe("acme", [job("1", abschnitte=[{"titel": "A", "punkte": ["x"]}], land="Deutschland", steckbrief={"erfahrung_jahre": 3})], "2026-11-01")
    assert fake.t["jobs"]["acme:1"]["steckbrief"] == {"erfahrung_jahre": 3}
    assert fake.t["jobs"]["acme:1"]["abschnitte"] == [{"titel": "A", "punkte": ["x"]}]
    assert fake.t["jobs"]["acme:1"]["land"] == "Deutschland"


def test_snapshot_nachruesten_normal(fake, capsys):
    db.snapshot_nachruesten()
    assert fake.nachgeruestet == 1
    assert "nachgerüstet: 3" in capsys.readouterr().out


def test_snapshot_nachruesten_funktion_fehlt(fake, capsys):
    fake.ohne_funktion = True
    db.snapshot_nachruesten()  # wirft nicht
    assert "Migration 005 offen" in capsys.readouterr().out


def test_snapshot_nachruesten_anderer_fehler_bricht_nicht(monkeypatch, capsys):
    def kaputt(*a, **k):
        raise RuntimeError("Supabase POST rpc/snapshot_nachruesten: 500 boom")
    monkeypatch.setattr(db, "_req", kaputt)
    db.snapshot_nachruesten()
    assert "fehlgeschlagen" in capsys.readouterr().out


def test_unveraendert_wird_in_paketen_gepatcht(fake, monkeypatch):
    ids = [str(i) for i in range(5)]
    db.schreibe("A", [job(i) for i in ids], "2026-11-07")
    monkeypatch.setattr(db, "CHUNK", 2)
    patches = []
    monkeypatch.setattr(db, "_req", lambda m, p, **k: (m == "PATCH" and patches.append(k["params"]["id"])) or fake(m, p, **k))
    assert db.schreibe("A", [], "2026-11-08", unveraendert=ids) == (0, 0)
    assert len(patches) == 3 and all(len(fake_in(p)) <= 2 for p in patches)
    assert {z["zuletzt_gesehen"] for z in fake.t["jobs"].values()} == {"2026-11-08"}


ERG = {"aufgaben": ["a"], "rahmen": ["r"], "abschluss": "x", "erfahrung": "y", "muss": ["m"],
       "benefits": ["b"], "studium": "ja", "taetigkeit": "einfach", "sprache": "de"}


def stelle(fake, id_="acme:1", **kw):
    fake.t["jobs"][id_] = {"id": id_, "unternehmen": "acme", "status": "offen", "sichtbar": True,
                           "text": "T", "text_hash": "h", "erstmals_gesehen": "2026-11-01", **kw}


def test_speichere_ki_ja_bleibt_sichtbar(fake):
    stelle(fake)
    db.speichere_ki("acme:1", ERG, "modell", "h", 2)
    z = fake.t["jobs"]["acme:1"]
    assert z["ki"] == {k: v for k, v in ERG.items() if k not in ("studium", "taetigkeit")}
    assert (z["studium"], z["taetigkeit"], z["ki_modell"], z["ki_hash"], z["sichtbar"]) == ("ja", "einfach", "modell", "h", True)


def test_speichere_ki_blendet_nicht_selbst_aus(fake):
    # Ausblenden macht nur nein_ausblenden (kennt die Whitelist), nie speichere_ki
    stelle(fake)
    db.speichere_ki("acme:1", {**ERG, "studium": "nein", "taetigkeit": "einfach"}, "modell", "h", 2)
    z = fake.t["jobs"]["acme:1"]
    assert (z["studium"], z["sichtbar"]) == ("nein", True)


def test_speichere_ki_fehler_ohne_ergebnis(fake):
    stelle(fake)
    db.speichere_ki("acme:1", None, "fehler", "h", 2)
    z = fake.t["jobs"]["acme:1"]
    assert (z["ki"], z["ki_modell"], z["ki_hash"], z["sichtbar"]) == (None, "fehler", "h", True)
    assert "studium" not in z


def test_titel_ausblenden_ohne_bewerbung(fake):
    stelle(fake, "acme:1", titel="Paketzusteller (m/w/d)")
    stelle(fake, "acme:2", titel="Data Engineer")
    stelle(fake, "acme:3", titel="Zusteller (m/w/d)")  # gemerkt: bleibt
    stelle(fake, "acme:4", titel="Zusteller", status="geschlossen")
    fake.t["applications"].append("acme:3")
    assert db.titel_ausblenden(lambda t: "zusteller" in t.lower()) == 1
    assert [z["sichtbar"] for z in fake.t["jobs"].values()] == [False, True, True, True]


def test_nein_ausblenden_ruft_rpc(fake):
    stelle(fake, "acme:1", studium="nein")
    stelle(fake, "acme:2", studium="nein")
    assert db.nein_ausblenden() == 2
    assert fake.rpc_nein == 1 and not hasattr(fake, "letzte_params")  # kein PATCH auf jobs


def test_nein_ausblenden_rueckfall_ohne_migration(fake, capsys):
    fake.ohne_whitelist = True
    stelle(fake, "acme:1", studium="nein")
    assert db.nein_ausblenden() == 1
    assert "Migration 011 offen" in capsys.readouterr().out


def test_nein_ausblenden_nur_offene_sichtbare(fake):
    fake.ohne_whitelist = True
    stelle(fake, "acme:1", studium="nein")
    stelle(fake, "acme:2", studium="nein", status="geschlossen")
    stelle(fake, "acme:3", studium="ja")
    stelle(fake, "acme:4", studium="nein", sichtbar=False)
    assert db.nein_ausblenden() == 1
    assert fake.letzte_params["select"] == "id"
    assert [z["sichtbar"] for z in fake.t["jobs"].values()] == [False, True, True, False]


def test_nachfuellen_ueberschreibt_nichts(fake):
    fake.t["applications"] = [{"id": "a1", "firma": None, "titel": None, "snapshot_text": "S"},
                              {"id": "a2", "firma": "Alt", "titel": "T", "snapshot_text": "S"},
                              {"id": "a3", "firma": None, "titel": None, "snapshot_text": ""}]
    assert [a["id"] for a in db.bewerbungen_ohne_firma()] == ["a1"]
    fake.t["applications"][0]["firma"] = "Inzwischen"  # Nutzer war schneller
    db.setze_firma_titel("a1", "KI", "KI-Titel")
    assert fake.t["applications"][0]["firma"] == "Inzwischen"
    assert fake.t["applications"][0]["titel"] is None
    db.setze_firma_titel("a3", "F", "T")
    assert fake.t["applications"][2]["firma"] == "F"


def test_setze_firma_titel_ueberschreibt_getippten_titel_nicht(fake):
    fake.t["applications"] = [{"id": "a1", "firma": None, "titel": "Getippt", "snapshot_text": "S"}]
    db.setze_firma_titel("a1", "KI", "KI-Titel")
    assert fake.t["applications"][0] == {"id": "a1", "firma": None, "titel": "Getippt", "snapshot_text": "S"}


def test_ki_kandidaten_und_lade_anzeige(fake):
    stelle(fake, "acme:1", abschnitte=[{"titel": "Aufgaben", "punkte": ["a"]}])
    stelle(fake, "acme:2", status="geschlossen")
    stelle(fake, "acme:3", text=None)  # weder Text noch Abschnitte: nichts zum Auswerten
    stelle(fake, "acme:4", text=None, abschnitte=[{"titel": "A", "punkte": ["b"]}])  # Text liegt nur in den Abschnitten
    stelle(fake, "acme:5", text="", abschnitte=[])  # echte Adapter-Form einer leeren Anzeige: bliebe ewig wartend
    stelle(fake, "acme:6", text=None, abschnitte=[])
    stelle(fake, "acme:7", dublette_von="acme:1")  # gleiche Stelle, weiterer Ort: die Website zeigt die Auswertung von acme:1
    assert [z["id"] for z in db.ki_kandidaten()] == ["acme:1", "acme:4"]
    assert db.lade_anzeige("acme:1") == ("T", [{"titel": "Aufgaben", "punkte": ["a"]}])
    assert db.lade_anzeige("acme:2") == ("T", None)
    assert db.lade_anzeige("acme:9") == (None, None)


def test_ki_kandidaten_liest_seitenweise(fake, monkeypatch):
    monkeypatch.setattr(db, "SEITE", 1)
    for i in (1, 2, 3):
        stelle(fake, f"acme:{i}")
    assert [z["id"] for z in db.ki_kandidaten()] == ["acme:1", "acme:2", "acme:3"]


def test_ki_version_gelesen_und_auch_bei_fehler_geschrieben(fake):
    # Phase 5: mit Migration 033 liefert ki_kandidaten die Version; Fehler bekommen sie auch, sonst holt Gruppe 3
    # dieselbe kaputte Anzeige jede Nacht erneut nach
    stelle(fake, "acme:1", ki_version=1)
    assert db.ki_kandidaten()[0]["ki_version"] == 1
    db.speichere_ki("acme:1", None, "fehler", "h", version=2)
    assert fake.t["jobs"]["acme:1"]["ki_version"] == 2


def test_ohne_ki_version_spalte_wie_bisher(fake, capsys):
    fake.ohne_ki_version = True
    stelle(fake, "acme:1")
    assert "ki_version" not in db.ki_kandidaten()[0]  # ohne Schlüssel keine Gruppe 3 (ki.warteschlange)
    db.speichere_ki("acme:1", ERG, "modell", "h", version=2)
    assert "ki_version" not in fake.t["jobs"]["acme:1"] and fake.pruefungen_ki_version == 1  # nur einmal geprüft
    assert capsys.readouterr().out.count("Migration 033") == 1


def test_gemerkte_job_ids(fake):
    fake.t["applications"] = [{"id": "a1", "job_id": "acme:1", "status": "gemerkt"},
                              {"id": "a2", "job_id": None, "status": "gemerkt"},
                              {"id": "a3", "job_id": "acme:2", "status": "beworben"}]
    assert db.gemerkte_job_ids() == {"acme:1"}


def test_ki_spalten_fehlen_gibt_false(fake, capsys):
    assert db.ki_spalten_da() is True
    fake.ohne_ki_spalten = True
    assert db.ki_spalten_da() is False
    assert "009" in capsys.readouterr().out


def _schaetz_daten(monkeypatch, ergebnisse):
    jobs = [{'id': 'J1', 'unternehmen': 'Sichtbar', 'anforderungsliste': [{'id': 'a'}], 'anforderungs_hash': 'neu'},
            {'id': 'J2', 'unternehmen': 'Sichtbar', 'anforderungsliste': [{'id': 'a'}], 'anforderungs_hash': 'h'},
            {'id': 'J3', 'unternehmen': 'Fremd', 'anforderungsliste': [{'id': 'a'}], 'anforderungs_hash': 'h'},
            {'id': 'J4', 'unternehmen': 'Sichtbar', 'anforderungsliste': [{'id': 'a'}], 'anforderungs_hash': 'h'}]
    monkeypatch.setattr(db, '_alle_zeilen', lambda t, p: ergebnisse if t == 'cv_ergebnisse' else jobs)
    monkeypatch.setattr(db, 'sichtbare_firmen', lambda o: {'Sichtbar'})


def test_stellen_fuer_schaetzung_filtert(monkeypatch):
    _schaetz_daten(monkeypatch, [{'job_id': 'J1', 'weg': 'schaetzung', 'anforderungs_hash': 'alt'},
                                 {'job_id': 'J2', 'weg': 'schaetzung', 'anforderungs_hash': 'h'},
                                 {'job_id': 'J4', 'weg': 'claude', 'anforderungs_hash': 'alt'}])
    # J1 veraltete Schätzung -> neu; J2 aktuell -> nein; J3 fremde Firma -> nein; J4 Claude-Ergebnis -> nein
    assert [k['job_id'] for k in db.stellen_fuer_schaetzung('o', {})] == ['J1']


def test_stellen_fuer_schaetzung_behandelt_vorlaeufig_wie_schaetzung(monkeypatch):
    _schaetz_daten(monkeypatch, [{'job_id': 'J1', 'weg': 'browser-vorlaeufig', 'anforderungs_hash': 'alt', 'cv_hashes': {'cv1': 'a'}},
                                 {'job_id': 'J2', 'weg': 'browser-vorlaeufig', 'anforderungs_hash': 'h', 'cv_hashes': {'cv1': 'a'}},
                                 {'job_id': 'J4', 'weg': 'browser-vorlaeufig', 'anforderungs_hash': 'h', 'cv_hashes': {'cv1': 'alt'}}])
    # J1 Anforderungen veraltet, J4 CV veraltet -> neu; J2 aktuell -> nein
    assert [k['job_id'] for k in db.stellen_fuer_schaetzung('o', {'cv1': 'a'})] == ['J1', 'J4']


def test_stellen_fuer_schaetzung_laesst_browser_ergebnis_in_ruhe(monkeypatch):
    _schaetz_daten(monkeypatch, [{'job_id': 'J1', 'weg': 'browser', 'anforderungs_hash': 'alt', 'cv_hashes': {'cv1': 'x'}}])
    assert 'J1' not in [k['job_id'] for k in db.stellen_fuer_schaetzung('o', {'cv1': 'a'})]


def test_schaetzung_neu_wenn_cv_dazukommt(monkeypatch):
    _schaetz_daten(monkeypatch, [{'job_id': 'J2', 'weg': 'schaetzung', 'anforderungs_hash': 'h', 'cv_hashes': {'cv1': 'a'}}])
    assert [k['job_id'] for k in db.stellen_fuer_schaetzung('o', {'cv1': 'a', 'cv2': 'b'})] == ['J1', 'J2', 'J4']


def test_schaetzung_neu_wenn_cv_text_anders(monkeypatch):
    _schaetz_daten(monkeypatch, [{'job_id': 'J2', 'weg': 'schaetzung', 'anforderungs_hash': 'h', 'cv_hashes': {'cv1': 'alt'}}])
    assert 'J2' in [k['job_id'] for k in db.stellen_fuer_schaetzung('o', {'cv1': 'neu'})]


def test_schaetzung_bleibt_bei_weniger_cvs(monkeypatch):
    _schaetz_daten(monkeypatch, [{'job_id': 'J2', 'weg': 'schaetzung', 'anforderungs_hash': 'h', 'cv_hashes': {'cv1': 'a', 'cv2': 'b'}}])
    assert 'J2' not in [k['job_id'] for k in db.stellen_fuer_schaetzung('o', {'cv1': 'a'})]


def test_speichere_ergebnis_ohne_spalte_zweiter_post(monkeypatch):
    aufrufe = []

    def req(methode, pfad, **kw):
        aufrufe.append((methode, dict(kw.get('json') or {})))
        if methode == 'POST' and 'passung_sortwert' in kw['json']:
            raise db.DatenbankFehler(methode, pfad, 400, 'PGRST204')
    monkeypatch.setattr(db, '_req', req)
    db.speichere_ergebnis('o', {'job_id': 'J'}, weg='schaetzung', passung_sortwert=5)
    posts = [j for m, j in aufrufe if m == 'POST']
    assert len(posts) == 2 and 'passung_sortwert' in posts[0] and 'passung_sortwert' not in posts[1]


def test_nein_loeschen_ruft_rpc(fake):
    stelle(fake, "acme:1", studium="nein")
    stelle(fake, "acme:2", studium="ja")
    assert db.nein_loeschen() == 1
    assert fake.rpc_loeschen == 1 and fake.rpc_nein == 0 and list(fake.t["jobs"]) == ["acme:2"]


def test_nein_loeschen_rueckfall_ohne_migration(fake, capsys):
    fake.ohne_nein_loeschen = True
    stelle(fake, "acme:1", studium="nein")
    assert db.nein_loeschen() == 1  # Rückfall: ausgeblendet statt gelöscht
    assert fake.rpc_nein == 1 and fake.t["jobs"]["acme:1"]["sichtbar"] is False
    assert "Migration 053 offen" in capsys.readouterr().out


def test_nein_loeschen_fehler_blendet_trotzdem_aus(fake):
    fake.fehler_nein_loeschen = True  # z. B. Zeitlimit beim Löschen: das Ausblenden darf nie ausfallen
    stelle(fake, "acme:1", studium="nein")
    with pytest.raises(RuntimeError, match="57014"):
        db.nein_loeschen()
    assert fake.rpc_nein == 1 and fake.t["jobs"]["acme:1"]["sichtbar"] is False


def test_titel_kandidaten_nur_ungepruefte_sichtbare(fake):
    stelle(fake, "acme:1", titel="A")
    stelle(fake, "acme:2", titel="B", studium="ja")
    stelle(fake, "acme:3", titel="C", ki_modell="titel")
    stelle(fake, "acme:4", titel="D", sichtbar=False)
    assert db.titel_kandidaten() == [{"id": "acme:1", "titel": "A", "unternehmen": "acme"}]


def _verworfen(fake, *zeilen):
    for firma, ext_id, datum in zeilen:
        k = db.abdruck(ext_id)
        fake.t["verworfene_seiten"][(firma, k)] = {"firma": firma, "schluessel": k, "verworfen_am": datum}


def test_merke_verworfene_dedupliziert(fake):
    assert db.merke_verworfene("A", ["x", "x", "y"], "2026-12-05") == 2
    t = fake.t["verworfene_seiten"]
    x, y = db.abdruck("x"), db.abdruck("y")
    assert {k: z["verworfen_am"] for k, z in t.items()} == {("A", x): "2026-12-05", ("A", y): "2026-12-05"}
    db.merke_verworfene("A", ["x"], "2026-12-06")
    assert t[("A", x)]["verworfen_am"] == "2026-12-06" and t[("A", y)]["verworfen_am"] == "2026-12-05"


def test_merke_verworfene_schluessel(fake):
    db.merke_verworfene("A", ["x/2"], "2026-12-05")
    assert fake.t["verworfene_seiten"][("A", -8143269266934118851)] == {
        "firma": "A", "schluessel": -8143269266934118851, "verworfen_am": "2026-12-05"}  # nur der Fingerabdruck, nie die Adresse


def test_abdruck_wie_sql():
    # dieselben Werte prüft tests/sql/nein_loeschen.sql gegen public.abdruck
    assert db.abdruck("beispiel/123") == 1621676215457214811
    assert db.abdruck("stelle-ä-ß/9") == 100996587435297642
    assert db.abdruck("x/2") == -8143269266934118851


def test_abdruecke_in():
    assert "x/2" in db.Abdruecke({db.abdruck("x/2")})
    assert "x/3" not in db.Abdruecke({db.abdruck("x/2")})
    assert "x/2" not in db.Abdruecke()


def test_merke_verworfene_leer_ohne_aufruf(monkeypatch):
    aufrufe = []
    monkeypatch.setattr(db, "_req", lambda *a, **k: aufrufe.append(a))
    assert db.merke_verworfene("A", [], "2026-12-05") == 0
    assert aufrufe == []


def test_lade_verworfene_nur_firma_und_frisch(fake, monkeypatch):
    _verworfen(fake, ("A, GmbH", "x", "2026-08-01"), ("A, GmbH", "y", "2026-12-01"), ("A, GmbH", "w", "2026-12-02"),
               ("B", "z", "2026-12-01"))
    monkeypatch.setattr(db, "SEITE", 1)  # erzwingt mehrere Seiten
    erg = db.lade_verworfene("A, GmbH", "2026-12-05")
    assert isinstance(erg, db.Abdruecke) and len(erg) == 2 and "y" in erg and "w" in erg and "x" not in erg and "z" not in erg


def test_lade_verworfene_schluessel(fake, monkeypatch):
    _verworfen(fake, ("A", "y", "2026-12-01"))
    aufrufe = []
    orig = db._req
    monkeypatch.setattr(db, "_req", lambda m, p, *a, **k: aufrufe.append((p, k["params"]["select"])) or orig(m, p, *a, **k))
    assert "y" in db.lade_verworfene("A", "2026-12-05")
    assert aufrufe == [("verworfene_seiten", "schluessel,verworfen_am")]


def test_verworfene_laufen_verteilt_ab(fake):
    """P201: 80.000 Merker aus einer Woche dürfen nicht in einer Woche ablaufen (Welle ab 09.03.2027); im Mittel bleiben 90 Tage (Q850)."""
    from datetime import date, timedelta
    _verworfen(fake, *(("A", f"https://a.example/job/{i}", "2026-12-09") for i in range(6000)))
    bekannt = [len(db.lade_verworfene("A", (date(2026, 12, 9) + timedelta(days=t)).isoformat())) for t in range(59, 122)]
    assert bekannt[0] == 6000 and bekannt[-1] == 0
    ab = [a - b for a, b in zip(bekannt, bekannt[1:])]  # ab[i]: läuft im Alter von 60 + i Tagen ab
    assert max(ab) <= 200 and abs(sum((60 + i) * n for i, n in enumerate(ab)) / 6000 - 90) < 2


def test_bereinige_verworfene(fake):
    _verworfen(fake, ("A", "x", "2026-11-01"), ("A", "y", "2026-12-01"))
    db.bereinige_verworfene("2026-11-05")
    assert list(fake.t["verworfene_seiten"]) == [("A", db.abdruck("y"))]


def test_verworfene_da_ohne_tabelle(fake, monkeypatch):
    monkeypatch.setattr(db, "_verworfene", None)
    assert db.verworfene_da() is True
    monkeypatch.setattr(db, "_verworfene", None)
    fake.ohne_verworfene = True
    assert db.verworfene_da() is False


ABSCHN = [{"titel": "Aufgaben", "punkte": ["A"]}]


def test_schreibe_text_nur_ohne_abschnitte(fake):
    db.schreibe("acme", [job("1", abschnitte=ABSCHN), job("2"), job("3", text="", abschnitte=[])], "2026-11-08")
    a, b, c = (fake.t["jobs"][f"acme:{i}"] for i in "123")
    assert a["text"] is None and a["abschnitte"] == ABSCHN and a["text_hash"] == hashlib.sha256(b"Text").hexdigest()
    assert b["text"] == "Text"
    assert c["text"] is None  # leerer Text → NULL


def test_schreibe_ohne_abschnitt_spalte_behaelt_text(fake, monkeypatch):
    fake.ohne_spalten = True  # Spalte abschnitte fehlt: dann darf der Text nicht entfallen
    monkeypatch.setattr(db, "_spalten", None)
    db.schreibe("acme", [job("1", abschnitte=ABSCHN)], "2026-11-08")
    assert fake.t["jobs"]["acme:1"]["text"] == "Text"


def test_schliessen_mini_notiz(fake):
    db.schreibe("acme", [job("1", abschnitte=ABSCHN, steckbrief={"x": 1}), job("2", abschnitte=ABSCHN), job("3")], "2026-11-07")
    fake.t["jobs"]["acme:1"].update(ki={"k": 1}, ki_hash="h", studium="ja", anforderungs_hash="a", arbeitsorte=["Berlin"])
    fake.t["applications"].append("acme:2")
    db.schreibe("acme", [], "2026-11-08")
    s, mit, ohne = (fake.t["jobs"][f"acme:{i}"] for i in "123")
    assert (s["status"], s["sichtbar"]) == ("geschlossen", False)
    assert all(s[k] == v for k, v in db.MINI_NOTIZ.items()) and ohne["text"] is None
    assert set(db.MINI_NOTIZ) == {"text", "abschnitte", "steckbrief", "anforderungsliste", "anforderungs_hash",
                                  "beschreibung_kurz", "arbeitsorte"} and db.MINI_NOTIZ["arbeitsorte"] == []
    assert (s["ki"], s["ki_hash"], s["studium"], s["text_hash"]) == ({"k": 1}, "h", "ja", hashlib.sha256(b"Text").hexdigest())
    assert (mit["status"], mit["sichtbar"], mit["abschnitte"]) == ("geschlossen", True, ABSCHN)  # Bewerbung: nichts leeren


def test_wieder_geoeffnet_fuellt_inhalt(fake, monkeypatch):
    db.schreibe("acme", [job("1")], "2026-11-07")
    fake.t["jobs"]["acme:1"].update(ki={"k": 1}, ki_hash="h", ki_modell="m")
    db.schreibe("acme", [], "2026-11-08")
    posts = []
    echt = fake.__call__
    monkeypatch.setattr(db, "_req", lambda m, p, params=None, json=None, headers=None:
                        (posts.extend(json) if m == "POST" else None, echt(m, p, params, json, headers))[1])
    db.schreibe("acme", [job("1", abschnitte=ABSCHN, steckbrief={"x": 1})], "2026-11-09")
    z = fake.t["jobs"]["acme:1"]
    assert (z["status"], z["abschnitte"], z["steckbrief"], z["text"]) == ("offen", ABSCHN, {"x": 1}, None)
    assert (z["ki"], z["ki_hash"], z["ki_modell"]) == ({"k": 1}, "h", "m")
    assert z["text_hash"] == hashlib.sha256(b"Text").hexdigest()
    assert not {"ki", "ki_hash", "ki_modell"} & set(posts[0])


def test_warteschlangen_inhalt(fake, monkeypatch):
    gesehen = []
    echt = fake.__call__
    monkeypatch.setattr(db, "_req", lambda m, p, params=None, **kw: (gesehen.append(params), echt(m, p, params, **kw))[1])
    stelle(fake, "acme:1", text=None, abschnitte=ABSCHN)
    stelle(fake, "acme:2", text=None)  # Mini-Notiz-artig: weder Text noch Abschnitte
    stelle(fake, "acme:3", text="", abschnitte=[])  # leere Anzeige aus dem Adapter
    db.ki_kandidaten()
    db.stellen_ohne_deutsch()
    db.titel_kandidaten()
    ki, deutsch, titel = (p for p in gesehen if p and p.get("select", "").startswith(("id,text_hash", "id,text,", "id,titel,unternehmen")))
    for p in (ki, deutsch):
        assert p["or"] == db._MIT_INHALT["or"] == "(abschnitte.neq.[],text.neq.)" and "text" not in p
    assert "text" not in titel and "or" not in titel
    assert [z["id"] for z in db.ki_kandidaten()] == ["acme:1"]
    assert [z["id"] for z in db.titel_kandidaten()] == ["acme:1", "acme:2", "acme:3"]


def test_lade_anzeige_rueckfall(fake):
    stelle(fake, "acme:1", text=None, abschnitte=ABSCHN)
    stelle(fake, "acme:2", text=None)
    assert db.lade_anzeige("acme:1") == ("Aufgaben\nA", ABSCHN)
    assert db.lade_anzeige("acme:2") == (None, None)


def test_schreibe_gekuerzt_bleibt_leer(fake):
    db.schreibe("acme", [job("1", abschnitte=ABSCHN), job("2", abschnitte=ABSCHN)], "2026-11-07")
    fake.t["jobs"]["acme:1"].update(text=None, abschnitte=None, gekuerzt_am="2026-11-07")  # vom Platzwart gekürzt
    db.schreibe("acme", [job("1", text="Neuer Text", abschnitte=ABSCHN, titel="Neu"), job("2", abschnitte=ABSCHN)], "2026-11-08")
    a, b = fake.t["jobs"]["acme:1"], fake.t["jobs"]["acme:2"]
    assert a["text"] is None and a["abschnitte"] is None  # API liefert den Text neu, er bleibt trotzdem leer
    assert a["text_hash"] == hashlib.sha256(b"Neuer Text").hexdigest() and a["titel"] == "Neu" and a["zuletzt_gesehen"] == "2026-11-08"
    assert b["abschnitte"] == ABSCHN  # ungekürzte Stelle wie bisher


def test_schreibe_ortswechsel_setzt_entfernung_zurueck(fake, monkeypatch):
    # Final-Review M1: _entfernung_nachruesten liest nur entfernung_km is.null; ein neuer Ort muss neu gerechnet werden
    monkeypatch.setattr(db, "_rollieren", None)
    db.schreibe("acme", [job("1"), job("2"), job("3", arbeitsorte=[{"addressLocality": "Berlin"}])], "2026-11-07")
    for z in fake.t["jobs"].values():
        z["entfernung_km"] = 500
    aufrufe = []
    monkeypatch.setattr(db, "_req", lambda m, p, params=None, json=None, headers=None:
                        (aufrufe.append((m, params, json)), fake(m, p, params, json, headers))[1])
    db.schreibe("acme", [job("1", ort="München", staedte=["München"]), job("2"),
                         job("3", arbeitsorte=[{"addressLocality": "München"}])], "2026-11-08")
    t = fake.t["jobs"]
    assert (t["acme:1"]["entfernung_km"], t["acme:2"]["entfernung_km"], t["acme:3"]["entfernung_km"]) == (None, 500, None)
    assert [p["id"] for m, p, j in aufrufe if m == "PATCH" and "entfernung_km" in j] == ['in.("acme:1","acme:3")']
    assert not any("entfernung_km" in z for m, p, j in aufrufe if m == "POST" for z in j)  # Sammel-Upsert: gleiche Felder je Zeile


def test_anforderungen_ohne_abschnitte_uebersprungen(monkeypatch):
    params = []
    monkeypatch.setattr(db, "_alle_zeilen", lambda tabelle, p: params.append(p) or [])
    db.anforderungen_stellen()
    assert params[0]["abschnitte"] == "not.is.null"  # gekürzte Stellen (abschnitte NULL) nicht jede Nacht neu ausrechnen


def test_platzwart_ruft_die_funktion(fake):
    fake.platzwart.append({"gekuerzt": 4})
    assert db.platzwart(True) == {"gekuerzt": 4}
    assert fake.platzwart_aufrufe == [{"p_weiter": True}]


def test_titel_ausblenden_liest_bewerbungen_nur_einmal(fake, monkeypatch):
    """27.12.2026: je Treffer eine komplette Bewerbungsabfrage, rund 47.000 Anfragen, Lauf lief in die Notbremse."""
    for i in range(5):
        stelle(fake, f"acme:{i}", titel="Zusteller")
    fake.t["applications"] = ["acme:3"]
    abfragen, echt = [], db._req
    monkeypatch.setattr(db, "_req", lambda m, p, **kw: (abfragen.append(p), echt(m, p, **kw))[1])
    assert db.titel_ausblenden(lambda t: t == "Zusteller") == 4
    assert abfragen.count("applications") == 1


# --- P201: eine Verbindung für alle Anfragen (jede neue kostete ~0,2 s, bei 10.000 Anfragen über 30 min) ---
def test_req_nutzt_immer_dieselbe_sitzung_und_zaehlt(monkeypatch):
    monkeypatch.setattr(db, "_lade_env", lambda: None)
    monkeypatch.setenv("SUPABASE_URL", "https://datenbank.example.invalid")
    monkeypatch.setenv("SUPABASE_SERVICE_KEY", "geheim")
    monkeypatch.setattr(db, "ANFRAGEN", 0)
    wege = []

    def anfrage(methode, url, **kw):
        wege.append((methode, url))
        r = requests.Response()
        r.status_code, r._content = 200, b"[]"
        return r
    monkeypatch.setattr(db._SITZUNG, "request", anfrage)
    monkeypatch.setattr(requests, "request", lambda *a, **k: pytest.fail("eigene Verbindung je Anfrage"))
    for _ in range(3):
        assert db._req("GET", "jobs") == []
    assert isinstance(db._SITZUNG, requests.Session)
    assert wege == [("GET", "https://datenbank.example.invalid/rest/v1/jobs")] * 3 and db.ANFRAGEN == 3


def test_sitzung_haelt_ruhende_verbindungen_wach():
    # Ruhende Verbindung stumm vergessen (Router, NAT) = nächste Anfrage hängt 60 s und scheitert; Lebenszeichen ab 60 s Stille
    optionen = db._SITZUNG.get_adapter("https://datenbank.example.invalid").poolmanager.connection_pool_kw["socket_options"]
    assert (socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1) in optionen
    assert {(socket.IPPROTO_TCP, socket.TCP_KEEPIDLE, 60), (socket.IPPROTO_TCP, socket.TCP_KEEPINTVL, 15),
            (socket.IPPROTO_TCP, socket.TCP_KEEPCNT, 4)} <= set(optionen)
    assert (socket.IPPROTO_TCP, socket.TCP_NODELAY, 1) in optionen  # Vorgabe von urllib3; ohne sie wird jede Anfrage langsamer


def test_in_maskiert_backslash_und_anfuehrungszeichen():
    assert db._in(['a\\b', 'c"d']) == 'in.("a\\\\b","c\\"d")'


def _seiten(monkeypatch, zeilen, zwischendurch=lambda: None):
    """Künstliche API: beherrscht id=gt.X, offset und limit; gibt die Parameter jeder Anfrage zurück."""
    anfragen = []
    def req(method, pfad, params=None, **kw):
        if anfragen:
            zwischendurch()
        anfragen.append(params)
        ab = params.get("id", "gt.")[3:]
        teil = sorted((z for z in zeilen if z.get("id", "x") > ab), key=lambda z: z.get("id", ""))
        return [dict(z) for z in teil[params.get("offset", 0):][:params["limit"]]]
    monkeypatch.setattr(db, "_req", req)
    monkeypatch.setattr(db, "SEITE", 2)
    return anfragen


def test_alle_zeilen_blaettert_nach_kennung_statt_zu_ueberspringen(monkeypatch):
    # 30.12.2026: offset=19000 kostete je Seite 37 s (ganze Tabelle sortiert), die KI-Auswertung brach ab
    zeilen = [{"id": f"A & B:{i}"} for i in range(5)]
    anfragen = _seiten(monkeypatch, zeilen)
    assert db._alle_zeilen("jobs", {"select": "id,titel", "status": "eq.offen", "order": "id"}) == zeilen
    assert [p.get("id") for p in anfragen] == [None, "gt.A & B:1", "gt.A & B:3"]
    assert not any(p.get("offset") for p in anfragen) and all(p["status"] == "eq.offen" for p in anfragen)


def test_alle_zeilen_verliert_nichts_wenn_sich_der_bestand_beim_lesen_aendert(monkeypatch):
    zeilen = [{"id": str(i)} for i in range(6)]
    _seiten(monkeypatch, zeilen, zwischendurch=lambda: zeilen.pop(0))
    assert [z["id"] for z in db._alle_zeilen("jobs", {"select": "*", "order": "id"})] == list("012345")


@pytest.mark.parametrize("params", [{"select": "name", "order": "name"}, {"select": "titel", "order": "id"},
                                    {"select": "id", "order": "rang,id"}, {"select": "id", "order": "id", "id": "gt."}])
def test_alle_zeilen_ohne_nutzbare_kennung_zaehlt_weiter(monkeypatch, params):
    anfragen = _seiten(monkeypatch, [{"id": str(i)} for i in range(5)])
    assert len(db._alle_zeilen("companies", params)) == 5
    assert [p["offset"] for p in anfragen] == [0, 2, 4] and all(p.get("id") == params.get("id") for p in anfragen)


def test_ki_warteschlange_und_probe_blaettern_nach_kennung(monkeypatch):
    from scraper import ki_probe
    monkeypatch.setattr(db, "_ki_version", True)
    monkeypatch.setattr(db, "rollieren_da", lambda: True)
    for lies in (db.ki_kandidaten, db.titel_kandidaten, ki_probe._lade_offene):
        anfragen = _seiten(monkeypatch, [{"id": str(i)} for i in range(5)])
        assert len(lies()) == 5
        assert [p.get("id") for p in anfragen] == [None, "gt.1", "gt.3"], lies.__name__


def test_grosse_listen_blaettern_alle_nach_kennung(monkeypatch):
    # PR #161 (19.12.) lag 11 Tage: jede Liste über die ganze Tabelle muss nach id lesen, sonst dauert jede Seite 20–40 s
    monkeypatch.setattr(db, "sichtbare_firmen", lambda o: {"Sichtbar"})
    monkeypatch.setattr(db, "wunsch_und_stichwoerter", lambda o: (set(), ["Data"]))
    for lies in (lambda: db.geschlossene_notizen("2026-12-10"), lambda: db.stellen_ohne_deutsch(limit=5),
                 lambda: db.stellen_fuer_schaetzung("o", {}), lambda: db.stellen_fuer_abgleich("o", 50)):
        gelesen = []
        def req(method, pfad, params=None, **kw):
            if pfad not in ("jobs", "cv_ergebnisse"):
                return []
            gelesen.append((pfad, params))
            ids = [i for i in "12345" if i > params.get("id", "gt.")[3:]]
            return [{"id": i, "job_id": i, "unternehmen": "Sichtbar", "titel": "Data", "erstmals_gesehen": None}
                    for i in ids[params.get("offset", 0):][:params["limit"]]]
        monkeypatch.setattr(db, "_req", req)
        monkeypatch.setattr(db, "SEITE", 2)
        lies()
        for tabelle in {t for t, _ in gelesen}:
            assert [p.get("id") for t, p in gelesen if t == tabelle] == [None, "gt.2", "gt.4"], (tabelle, gelesen)


def test_stellen_ohne_deutsch_haelt_die_grenze(monkeypatch):
    anfragen = _seiten(monkeypatch, [{"id": str(i)} for i in range(9)])
    assert [z["id"] for z in db.stellen_ohne_deutsch(limit=3)] == ["0", "1", "2"]
    assert [p["limit"] for p in anfragen] == [2, 1]


def test_stellen_fuer_schaetzung_neueste_zuerst_bei_gleichem_datum_nach_id(monkeypatch):
    jobs = [{"id": f"J{i}", "unternehmen": "Sichtbar", "anforderungsliste": [{"id": "a"}], "anforderungs_hash": "h",
             "erstmals_gesehen": d} for i, d in ((1, "2026-01-01"), (2, "2026-03-01"), (3, "2026-03-01"), (4, None))]
    monkeypatch.setattr(db, "_alle_zeilen", lambda t, p: [] if t == "cv_ergebnisse" else
                        [{k: j[k] for k in p["select"].split(",")} for j in jobs])  # nur Abgefragtes, sonst fiele ein fehlendes Datum nicht auf
    monkeypatch.setattr(db, "sichtbare_firmen", lambda o: {"Sichtbar"})
    assert [k["job_id"] for k in db.stellen_fuer_schaetzung("o", {})] == ["J2", "J3", "J1", "J4"]
