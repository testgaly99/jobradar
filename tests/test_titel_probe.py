from scraper.titel_probe import auswahl


def test_auswahl_nur_oeffentliche_firmen_und_wiederholbar():
    zeilen = [{"id": f"{f}:{i}", "titel": f"T{i}", "unternehmen": f} for f in ("Oeffentlich", "Privat") for i in range(50)]
    a = auswahl(zeilen, {"Oeffentlich"}, n=30)
    assert len(a) == 30 and {z["unternehmen"] for z in a} == {"Oeffentlich"}
    assert a == auswahl(zeilen, {"Oeffentlich"}, n=30)
    assert len(auswahl(zeilen, {"Oeffentlich"}, n=500)) == 50
