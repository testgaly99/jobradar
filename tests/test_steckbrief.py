from scraper.steckbrief import steckbrief


def sb(text, abschnitte=None):
    return steckbrief(abschnitte or [], text)


def test_erfahrung():
    assert sb("We want 3+ years of experience in sales")["erfahrung_jahre"] == 3
    assert sb("mindestens 5 Jahre Berufserfahrung")["erfahrung_jahre"] == 5
    assert sb("5–7 years of experience")["erfahrung_jahre"] == 5
    assert sb("Join us, we are great")["erfahrung_jahre"] is None
    assert sb("Founded 10 years ago. You have 4 years of experience.")["erfahrung_jahre"] == 4


def test_firmenerfahrung_ist_keine_bewerberanforderung():
    for text, titel, anforderung in (
        ("With over 75 years of experience, we are a trusted partner.", "Your Profile", "Professional HR experience"),
        ("Mit 25 Jahren Erfahrung sind wir ein etablierter Anbieter.", "Ihr Profil", "Mehrjährige Berufserfahrung im Personalbereich"),
    ):
        abschnitte = [{"titel": titel, "punkte": [anforderung]}]
        assert sb(text, abschnitte)["erfahrung_jahre"] is None
        abschnitte[0]["punkte"] = ["5 Jahre Berufserfahrung"]
        assert sb(text, abschnitte)["erfahrung_jahre"] == 5
    assert sb("Mit über 75 Jahren Erfahrung sind wir ein etablierter Anbieter.")["erfahrung_jahre"] is None
    assert sb("With over 75 years of experience, we are established. You have 10 years of experience.")["erfahrung_jahre"] == 10
    # Nutzer 31.12.2026: „Lead (ab 50 Jahren)“ bei einer Reinigungsstelle; Firmenalter und Mindestalter sind keine Berufserfahrung
    for text in ("Die Muster GmbH verfügt als inhabergeführtes Unternehmen mit 50 Jahren Erfahrung über ein einzigartiges Know-how.",
                 "Mit über 35 Jahren Erfahrung sind wir Ihr Ansprechpartner.", "With over 20 years’ experience in developing wind farms",
                 "Mindestalter von 18 Jahren erforderlich. Berufserfahrung im Lager"):
        assert sb(text)["erfahrung_jahre"] is None, text
    assert sb("Mit über 35 Jahren Erfahrung sind wir für Sie da. Sie bringen 3 Jahre Berufserfahrung mit.")["erfahrung_jahre"] == 3
    assert sb("In der Regel mehr als 15 Jahre Erfahrung in der Beratung")["erfahrung_jahre"] == 15


def test_gehalt():
    erwartet = {"min": 70000, "max": 85000, "waehrung": "EUR", "zeitraum": "Jahr"}
    assert sb("€70.000 – €85.000 brutto pro Jahr")["gehalt"] == erwartet
    assert sb("70k-85k EUR")["gehalt"] == erwartet
    assert sb("90-110k CHF")["gehalt"] == {"min": 90000, "max": 110000, "waehrung": "CHF", "zeitraum": "Jahr"}
    assert sb("5.500 € pro Monat")["gehalt"] == {"min": 5500, "max": 5500, "waehrung": "EUR", "zeitraum": "Monat"}
    assert sb("Relocation support up to €2,500 and €9/day meal card")["gehalt"] is None
    assert sb("kein Gehalt genannt")["gehalt"] is None


def test_sprachen():
    assert sb("German (C1)")["sprachen"] == [{"sprache": "Deutsch", "niveau": "C1"}]
    assert sb("fließend Englisch")["sprachen"] == [{"sprache": "Englisch", "niveau": "fließend"}]
    # Deutsch kommt seit dem Sprachniveau-Paket aus scraper.sprachniveau ("fluent" = geschätzt C1)
    assert sb("fluent German and native French")["sprachen"] == [
        {"sprache": "Deutsch", "niveau": "≈ C1"}, {"sprache": "Französisch", "niveau": "Muttersprache"}]
    assert sb("offices in Germany and English-speaking markets")["sprachen"] == []


def test_steckbrief_enthaelt_deutsch():
    s = sb("Sehr gute Deutschkenntnisse und gute Englischkenntnisse")
    assert s["deutsch"] == {"status": "pflicht", "stufe": "C1", "geschaetzt": True}
    assert {"sprache": "Deutsch", "niveau": "≈ C1"} in s["sprachen"]


def test_deutsch_auch_aus_stichpunkten_satzweise():
    abschnitte = [{"titel": "Profil", "punkte": ["Excellent English", "German is a plus"]}]
    assert steckbrief(abschnitte, "")["deutsch"]["status"] == "vorteil"


def test_deutsch_vorteil_steht_nicht_in_sprachen():
    assert sb("Fluent English, German a plus.")["sprachen"] == [{"sprache": "Englisch", "niveau": "fließend"}]


def test_sicherheit():
    assert sb("Ü2")["sicherheitsueberpruefung"] is True
    assert sb("Active security clearance")["sicherheitsueberpruefung"] is True
    assert sb("Sicherheitsüberprüfung nötig")["sicherheitsueberpruefung"] is True
    assert sb("nothing")["sicherheitsueberpruefung"] is False


def test_abschnitte_zaehlen_mit():
    assert sb("", [{"titel": "Profil", "punkte": ["3+ years of experience"]}])["erfahrung_jahre"] == 3


def test_erfahrung_ohne_bezug_ist_none():
    for t in ("for the past 12 years we grew", "3 years contract", "within 2 years", "5–7 years"):
        assert sb(t)["erfahrung_jahre"] is None


def test_gehalt_kaputte_zahlen_und_falsche_treffer():
    assert sb("01.09.2026 – 30.09.2026 EUR")["gehalt"] is None
    assert sb("1.2.3 - 4.5.6 EUR")["gehalt"] is None
    for t in ("€50.000–100.000 Budget", "EUR 1.000-2.000 sign-on bonus", "€5.000 per year bonus"):
        assert sb(t)["gehalt"] is None


def test_lange_anzeige_ist_schnell():
    # Schutz vor quadratischem Verhalten: 10-fache Länge darf höchstens ~30-fach dauern.
    # Eine absolute Grenze (1 s) flackerte, sobald mehrere Suiten parallel liefen.
    import time

    def dauer(n):
        t = ("1 2 3 4 5 " * 5000)[:n]
        start = time.perf_counter()
        sb(t)
        return time.perf_counter() - start
    dauer(50000)  # Aufwärmen
    kurz = min(dauer(5000) for _ in range(3))
    lang = min(dauer(50000) for _ in range(3))
    assert lang < 30 * max(kurz, 0.001) and lang < 5, (kurz, lang)
