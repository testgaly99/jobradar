import json
from pathlib import Path

from scraper.quellen import wikidata

# Von Hand gebaute Antwort im Format von QLever (die Abfrage eigentuemer.rq wurde nicht ausgeführt).
ANTWORT = json.loads((Path(__file__).parent / "fixtures" / "wikidata_eigentuemer.json").read_text(encoding="utf-8"))


def test_eigentuemer_aus_fixture():
    assert wikidata.eigentuemer(ANTWORT) == {
        "Q1001": ["boersennotiert"], "Q1002": ["konzerntochter"],
        "Q1003": ["boersennotiert", "konzerntochter", "oeffentlich"], "Q1004": []}


def test_eigentuemer_abfrage_setzt_die_kennungen_ein():
    urls = []
    holen = lambda url: urls.append(url) or type("A", (), {"content": json.dumps(ANTWORT).encode()})()
    assert wikidata.suche_eigentuemer(["Q1001", "Q1002"], holen)["Q1002"] == ["konzerntochter"]
    assert "wd%3AQ1001+wd%3AQ1002" in urls[0] and "%7BFIRMEN%7D" not in urls[0]


def test_eigentuemer_vorlage_hat_platzhalter_und_eigenschaften():
    q = wikidata.vorlage("eigentuemer")
    assert "{FIRMEN}" in q and all(p in q for p in ("P414", "P749", "P127", "Q1048835", "Q270791"))


def test_listen_vorlagen_nehmen_mul_namen_wenn_de_fehlt():
    # Wikidata ersetzt gleichlautende de-Namen durch "mul" (für alle Sprachen); ohne Rückfall fielen z. B.
    # Siemens Healthineers und Schaeffler aus DAX/MDAX/Bayern (Q917/Q922).
    for name in ("index", "arbeitgeber", "bayern"):
        q = wikidata.vorlage(name)
        assert '?firma rdfs:label ?name FILTER(lang(?name) = "de")' not in q, name
        assert 'lang(?name_mul) = "mul"' in q and "COALESCE(?name_de, ?name_mul) AS ?name" in q, name
