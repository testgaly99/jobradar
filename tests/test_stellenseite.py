from pathlib import Path
import pytest
from scraper import stellenseite as st
FIX = Path(__file__).parent / "fixtures"
URL = "https://karriere.muster.example/stellen/4711-data-analyst"

def test_h1_bewerben_ort_text():
    s = st.stelle_aus_html((FIX / "stellenseite_bewerben.html").read_text(encoding="utf-8"), URL)
    assert s["titel"] == "Data Analyst (m/w/d)"           # h1, Anhang " | Muster GmbH" abgeschnitten
    assert s["ort"] == "München" and s["ort_unbekannt"] is False and s["sprache"] == "de"
    assert len(s["text"]) >= 200 and "Cookie" not in s["text"] and s["beschreibung_kurz"] == s["text"][:300]
    assert s["vertragsart"] == "Vollzeit" and s["remote"] is False and s["arbeitsorte"] == [] and s["abteilung"] == ""
    assert isinstance(s["abschnitte"], list) and s["url"] == URL and "ext_id" not in s

def test_blog_ohne_bewerben_ist_keine_stelle():
    assert st.stelle_aus_html((FIX / "stellenseite_blog.html").read_text(encoding="utf-8"), URL) is None

def test_cookie_h1_uebersprungen_og_title_greift():
    s = st.stelle_aus_html((FIX / "stellenseite_cookie.html").read_text(encoding="utf-8"), URL)
    assert s["titel"] == "Controller (w/m/d)"

def test_titel_rueckfall_og_title():
    seite = '<html lang="de"><head><meta property="og:title" content="Buchhalter (m/w/d) - Muster GmbH"></head><body><h1></h1>' + _bewerben() + _text() + '</body></html>'
    assert st.stelle_aus_html(seite, URL)["titel"] == "Buchhalter (m/w/d)"

@pytest.mark.parametrize("html, ort, unbekannt", [
    ('<div class="job-location">Shanghai</div>', "Shanghai", False),            # Ortsfeld, Ausland zählt
    ('<p><strong>Standort:</strong> Hamburg</p>', "Hamburg", False),           # Beschriftung
    ('<p>Standort: Berlin, München, Hamburg</p>', "Berlin, München, Hamburg", False),
    ('<h1>Analyst (m/w/d) in Köln</h1>', "Köln", False),                        # deutsche Stadt in h1
    ('<footer>Muster GmbH, Essener Str. 1, 80331 München</footer>', "", True),  # Footer zählt nicht
])
def test_ortsfeld_mit_mehreren_orten(html, ort, unbekannt):  # Name deckt alle Ortsfälle ab
    seite = '<html lang="de"><body>' + ('<h1>Analyst (m/w/d)</h1>' if '<h1>' not in html else '') + html + _bewerben() + _text() + '</body></html>'
    s = st.stelle_aus_html(seite, "https://karriere.muster.example/stellen/4711")
    assert (s["ort"], s["ort_unbekannt"]) == (ort, unbekannt)

def test_ort_aus_url_zuerst():
    seite = '<html lang="de"><body><h1>Analyst (m/w/d)</h1>' + _bewerben() + _text() + '</body></html>'
    assert st.stelle_aus_html(seite, "https://karriere.muster.example/job/analyst-in-76131-karlsruhe/1")["ort"] == "Karlsruhe"

def test_sprache_heuristik_ohne_lang():
    seite = '<html><body><h1>Analyst (m/w/d)</h1>' + _bewerben() + '<main>' + ("Ihre Aufgaben und Ihr Profil: Wir bieten eine Stelle mit Bewerbung. " * 10) + '</main></body></html>'
    s = st.stelle_aus_html(seite, URL)
    assert s["sprache"] == "de" and s["ort_unbekannt"] is True

def test_englische_seite_ohne_ort():
    seite = '<html lang="en"><body><h1>Analyst</h1>' + _bewerben("Apply now") + _text("We are hiring an analyst. ") + '</body></html>'
    s = st.stelle_aus_html(seite, URL)
    assert s["sprache"] == "en" and s["ort_unbekannt"] is True and s["ort"] == ""

def test_zu_wenig_text_ist_keine_stelle():
    assert st.stelle_aus_html('<html lang="de"><body><h1>Jobs</h1>' + _bewerben() + '<main>kurz</main></body></html>', URL) is None

def test_remote_und_vertragsart():
    s = st.stelle_aus_html('<html lang="de"><body><h1>Analyst (m/w/d) – Remote</h1>' + _bewerben() + _text("Teilzeit möglich. ") + '</body></html>', URL)
    assert s["remote"] is True and s["arbeitsmodell"] == "Remote" and s["vertragsart"] == "Teilzeit"

def test_initiativbewerbung_im_footer_zaehlt_als_signal():
    # bewusst festgehalten (Spec §7): das Signal unterscheidet nicht nach Lage; Stichprobe nach der ersten Nacht entscheidet
    s = st.stelle_aus_html('<html lang="de"><body><h1>Unser Team</h1>' + _text() + '<footer><a href="/initiativbewerbung">Initiativbewerbung</a></footer></body></html>', URL)
    assert s is not None

def test_ist_stellenseite():
    assert st.ist_stellenseite((FIX / "stellenseite_bewerben.html").read_text(encoding="utf-8"), URL) is True
    assert st.ist_stellenseite((FIX / "stellenseite_blog.html").read_text(encoding="utf-8"), URL) is False

def _bewerben(text="Jetzt bewerben"):
    return f'<a class="btn" href="/bewerben/4711">{text}</a>'

def _text(satz="Sie analysieren Daten und berichten an die Leitung. "):
    return '<main><h2>Ihre Aufgaben</h2><p>' + satz * 8 + '</p><h2>Ihr Profil</h2><p>' + satz * 4 + '</p></main>'

@pytest.mark.parametrize("title, h1", [
    ("Werkstudent - Marketing (m/w/d) | Muster GmbH", "Werkstudent - Marketing (m/w/d) | Muster GmbH"),
    ("Karriere", "Werkstudent - Marketing (m/w/d)"),
    ("Stellenangebot | Muster Portal", "Werkstudent - Marketing (m/w/d) | Muster Portal"),  # Site-Name laut <title>
])
def test_titel_mit_bindestrich_bleibt_ganz(title, h1):
    seite = f'<html lang="de"><head><title>{title}</title></head><body><h1>{h1}</h1>' + _bewerben() + _text() + '</body></html>'
    assert st.stelle_aus_html(seite, URL)["titel"] == "Werkstudent - Marketing (m/w/d)"

def test_h1_im_header_wird_titel():
    seite = '<html lang="de"><head><title>Karriere</title></head><body><header class="job-header"><h1>Controller (w/m/d)</h1></header>' + _bewerben() + _text() + '</body></html>'
    assert st.stelle_aus_html(seite, URL)["titel"] == "Controller (w/m/d)"

def test_bindestrich_ohne_firmenwort_bleibt():
    t = "Werkstudent - Marketing (m/w/d)"
    seite = f'<html lang="de"><head><title>{t}</title></head><body><h1>{t}</h1>' + _bewerben() + _text() + '</body></html>'
    assert st.stelle_aus_html(seite, URL)["titel"] == t

def _seite(inhalt, kopf=""):
    return f'<html lang="de"><head>{kopf}</head><body>' + inhalt + _bewerben() + _text() + '</body></html>'

@pytest.mark.parametrize("html", [
    '<div class="place-items-center">Jetzt durchstarten</div>',
    '<div class="grid place-content-center">Jetzt durchstarten</div>',
    '<div id="place-self-end">Jetzt durchstarten</div>',
    '<div class="relocation-support">Umzugshilfe</div>',
])
def test_ortsfeld_falsch(html):
    s = st.stelle_aus_html(_seite('<h1>Analyst (m/w/d)</h1>' + html), URL)
    assert (s["ort"], s["ort_unbekannt"]) == ("", True)

@pytest.mark.parametrize("html, ort", [
    ('<div class="place-items-center">Jetzt durchstarten</div><p>Standort: Hamburg</p>', "Hamburg"),
    ('<a class="all-locations" href="/orte">Alle Standorte</a><p>Standort: Hamburg</p>', "Hamburg"),
    ('<div class="location">Shanghai</div><div class="job-location">München</div>', "Shanghai"),  # R16: erster Kandidat gewinnt
    ('<div class="location">Shanghai</div><aside><h3>Ähnliche Stellen</h3></aside><div><h3>Ähnliche Stellen</h3><span class="job-location">München</span></div>', "Shanghai"),
    ('<div class="job-location">3 Standorte anzeigen</div><p>Standort: Hamburg</p>', "Hamburg"),
    ('<div class="location">View all locations</div><p>Standort: Hamburg</p>', "Hamburg"),
    ('<div class="location">Shanghai</div><p>Standort: Tokio</p>', "Shanghai"),
    ('<div class="job-location">Jobs suchen</div><p>Standort: Hamburg</p>', "Hamburg"),  # Knopf im Ortsfeld
    ('<div class="job-location">Alle Filter zurücksetzen</div><p>Standort: Hamburg</p>', "Hamburg"),
    ('<div class="job-location">Hybrid (vor Ort + Remote)</div><p>Standort: Hamburg</p>', "Hamburg"),
    ('<div class="job-location">Hybrid, Idstein</div>', "Hybrid, Idstein"),
    ('<div class="place-items-center job-location">Shanghai</div>', "Shanghai"),
])
def test_ortsfeld_kandidaten(html, ort):
    assert st.stelle_aus_html(_seite('<h1>Analyst (m/w/d)</h1>' + html), URL)["ort"] == ort

def test_cookie_wrapper_um_main_bleibt():
    seite = ('<html lang="de"><body><div class="page has-cookie-notice"><h1>Analyst (m/w/d)</h1>'
             + _bewerben() + _text() + '</div></body></html>')
    assert st.stelle_aus_html(seite, URL)["titel"] == "Analyst (m/w/d)"

def test_banner_im_haupttext_zaehlt_nicht():
    banner = '<div class="cookie-banner"><p>Standort: Cookie-Server Hamburg</p></div>'
    s = st.stelle_aus_html(_seite('<h1>Analyst (m/w/d)</h1><main>' + banner + _text()[6:]), URL)
    assert "Cookie" not in s["text"] and s["ort_unbekannt"] is True

@pytest.mark.parametrize("t", ["Consultant – Data Analytics", "Werkstudent | Online Marketing"])
def test_titel_gleich_h1_bleibt(t):
    seite = _seite(f'<h1>{t}</h1>', f'<title>{t}</title>')
    assert st.stelle_aus_html(seite, URL)["titel"] == t

def test_sprache_lang_fr():
    seite = _seite('<h1>Analyste</h1>').replace('lang="de"', 'lang="fr-FR"')
    assert st.stelle_aus_html(seite, URL)["sprache"] == "fr"


@pytest.mark.parametrize("h1, anfang", [
    ("Data Analyst (m/w/d)", "Diese Stelle ist leider nicht mehr verfügbar. "),
    ("Data Analyst", "This job is no longer available. "),
    ("Seite nicht gefunden", ""),
    ("404", ""),
    ("Wartungsarbeiten", ""),
])
def test_abgelaufen_oder_fehlerseite_ist_keine_stelle(h1, anfang):
    seite = f'<html lang="de"><body><h1>{h1}</h1>' + _bewerben() + '<main><p>' + anfang + "Entdecken Sie weitere Angebote. " * 10 + '</p></main></body></html>'
    assert st.stelle_aus_html(seite, URL) is None

@pytest.mark.parametrize("h1", ["Ingenieur Wartung und Instandhaltung (m/w/d)", "Planer Wartungsarbeiten (m/w/d)"])
def test_wartung_als_taetigkeit_bleibt_stelle(h1):
    seite = f'<html lang="de"><body><h1>{h1}</h1>' + _bewerben() + _text("Sie planen die Wartung und Wartungsarbeiten. ") + '</body></html>'
    assert st.stelle_aus_html(seite, URL)["titel"] == h1


@pytest.mark.parametrize("t", ["Referent Datenschutz (m/w/d)", "Datenschutzbeauftragter (m/w/d)", "Consultant Data Privacy", "Legal Counsel Privacy"])
def test_datenschutz_stelle_bleibt(t):
    assert st.stelle_aus_html(_seite(f'<h1>{t}</h1>'), URL)["titel"] == t

@pytest.mark.parametrize("banner", ["Wir respektieren Ihre Privatsphäre", "We value your privacy", "Datenschutzeinstellungen", "Privacy Settings", "Cookie-Hinweis"])
def test_banner_h1_ohne_kennung_wird_uebersprungen(banner):
    assert st.stelle_aus_html(_seite(f'<h1>{banner}</h1><h1>Analyst (m/w/d)</h1>'), URL)["titel"] == "Analyst (m/w/d)"


def test_leeres_main_faellt_auf_body_zurueck():
    seite = '<html lang="de"><body><h1>Analyst (m/w/d)</h1>' + _bewerben() + '<main></main><div>' + "Sie analysieren Daten und berichten. " * 10 + '</div></body></html>'
    assert st.stelle_aus_html(seite, URL)["titel"] == "Analyst (m/w/d)"

def test_h1_im_inhalt_vor_logo_h1_im_header():
    assert st.stelle_aus_html(_seite('<header><h1>Muster GmbH</h1></header><h1>Data Analyst</h1>'), URL)["titel"] == "Data Analyst"


@pytest.mark.parametrize("h1, stelle", [
    ("104 Jobs im Bereich Industrie und Handwerk in Voerde gefunden", False),  # Randstad 30.12.2026: 916 Suchseiten als Stellen
    ("1.204 offene Stellen", False),
    ("17 Treffer", False),
    ("38 open positions in Germany", False),
    ("2 Research Software Engineers for Secure Federated AI", True),
    ("3D-Konstrukteur (m/w/d)", True),
    ("2 Stellen als Data Analyst (m/w/d)", True),
    ("2 Stellen wissenschaftliche/r Mitarbeiter/in (m/w/d)", True),
])
def test_trefferliste_ist_keine_stelle(h1, stelle):
    assert (st.stelle_aus_html(_seite(f"<h1>{h1}</h1>"), URL) is not None) is stelle


def test_cws_filter_nimmt_nur_die_deutsche_fassung():
    from scraper.companies import lade_unternehmen
    firma = next(f for f in lade_unternehmen(Path(__file__).parent.parent / "data" / "companies.csv") if f["name"] == "CWS International")
    teile = firma["ats_id"].split("#")[1:]
    passt = lambda url: all(t in url for t in teile)
    assert passt("https://www.cws.com/de-DE/healthcare/job/schichtleitung-JR1014563")
    assert not any(map(passt, ("https://www.cws.com/pl-PL/odziez/job/kierowca-JR1014595", "https://www.cws.com/de-AT/hygiene/job/x-JR2",
                               "https://www.cws.com/de-CH/hygiene/job/x-JR1", "https://www.cws.com/de-DE/hygiene/seifenspender")))


def test_randstad_filter_trennt_stellen_von_suchseiten():
    from scraper.companies import lade_unternehmen
    firma = next(f for f in lade_unternehmen(Path(__file__).parent.parent / "data" / "companies.csv") if f["name"] == "Randstad Deutschland")
    filter_ = firma["ats_id"].partition("#")[2]
    assert filter_ in "https://www.randstad.de/jobs/abfueller-mwd_frankfurt-am-main_c01363640/"
    assert filter_ not in "https://www.randstad.de/jobs/b-industrie-und-handwerk/bayern/simbach-am-inn/"
    assert filter_ not in "https://www.randstad.de/jobs/nordrhein-westfalen/aachen/remote/"
