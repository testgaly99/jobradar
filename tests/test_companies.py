from pathlib import Path

from scraper.companies import lade_unternehmen

ROOT = Path(__file__).resolve().parent.parent
SPALTEN = ["name", "careers_url", "ats_typ", "ats_id", "groesse_klasse",
           "mitarbeitende_ca", "kategorie", "hauptsitz", "aktiv", "notiz"]
GROESSEN = {"<50", "50–249", "250–999", "1.000+"}


def _erlaubte_kategorien():
    zeilen = (ROOT / "data" / "kategorien.md").read_text(encoding="utf-8").splitlines()
    i = zeilen.index("## Kategorien")
    return set(zeilen[i + 1].split(" · "))


def test_companies_gueltig():
    firmen = lade_unternehmen(str(ROOT / "data" / "companies.csv"))
    erlaubt = _erlaubte_kategorien()
    assert len(firmen) >= 1
    for f in firmen:
        assert all(s in f for s in SPALTEN)
        # Listenfirmen ohne Mitarbeiterzahl in Wikidata haben noch keine Größe (4c: unbekannt bleibt unbekannt).
        assert f["groesse_klasse"] in GROESSEN | {""}
        assert f["kategorie"] and all(k in erlaubt for k in f["kategorie"])
        assert f["aktiv"] in ("ja", "nein")


def test_bom_wird_toleriert(tmp_path):
    p = tmp_path / "c.csv"
    p.write_text("name,kategorie\nA,Tech\n", encoding="utf-8-sig")
    firmen = lade_unternehmen(str(p))
    assert list(firmen[0])[0] == "name"


def test_korrekturen_erlauben_eigentuemer_und_geschaeftsmodell(tmp_path):
    from scraper.companies import wende_korrekturen_an
    p = tmp_path / "k.csv"
    p.write_text("name,feld,wert,quelle\nA,eigentuemer,familie;oeffentlich,Nutzer\nA,geschaeftsmodell,beratung,Nutzer\n",
                 encoding="utf-8")
    firma = wende_korrekturen_an([{"name": "A"}, {"name": "B"}], p)[0]
    assert firma["eigentuemer"] == ["familie", "oeffentlich"] and firma["geschaeftsmodell"] == "beratung"
    p.write_text("name,feld,wert,quelle\nA,unsinn,x,Nutzer\n", encoding="utf-8")
    import pytest
    with pytest.raises(ValueError):
        wende_korrekturen_an([{"name": "A"}], p)
