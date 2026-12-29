import pytest

from scraper.filter import deutsche_staedte, erfahrungslevel, ist_relevant, relevant_fuer_firma, stellenart


@pytest.mark.parametrize("titel,ort,remote", [
    ("Software Engineer", "Munich - London", False),
    ("Mechanical Engineer", "Gilching", False),
    ("Backend Engineer", "Remote - Europe", True),
    ("Backend Engineer", "", True),
    ("Backend Engineer", "  ", True),
    ("International Sales Manager", "Berlin", False),
    ("Internal Tools Engineer", "Berlin", False),
    ("Trainee Finance", "Frankfurt am Main", False),
    ("Graduate Engineer", "Germany", False),
    ("Junior Developer", "Stuttgart, DE", False),
    ("Engineer", "Düsseldorf", False),
    ("Engineer", "Muenchen", False),
    ("Engineer", "Berlin, DE", False),
    ("Dualität Engineer", "Berlin", False),
    ("Dual-Use Systems Engineer", "Munich", False),
    ("Dual Use Program Manager", "Berlin", False),
    ("Projektleiter Initiative Digitalisierung", "Berlin", False),
    ("Praktiker Instandhaltung (m/w/d)", "Berlin", False),
    ("Ingenieur für praktische Anwendungen", "Berlin", False),
    ("Ausbildungsleiter (m/w/d)", "Berlin", False),
    ("Praktikumsbetreuer HR", "Berlin", False),
    ("Data Engineer", "Berlin", False),
    ("Elektrotechnik-Ingenieur (m/w/d)", "Berlin", False),
    ("Mechatronik-Ingenieur (m/w/d)", "Berlin", False),
    ("Fahrerassistenzsysteme Entwickler (m/w/d)", "Berlin", False),
    ("Entwickler Fahrerassistenzsysteme (ADAS)", "Berlin", False),
    ("Fahrer-Assistenzsysteme Entwickler (m/w/d)", "Berlin", False),
    ("Fahrer-Fahrzeug-Interaktion Ingenieur", "Berlin", False),
    ("Service Manager (m/w/d)", "Berlin", False),
    ("Nachwuchsführungskraft (w/m/d)", "Berlin", False),
    ("Elektronikentwickler Hardware", "Berlin", False),
    # Studiums-Stellen in denselben Bereichen wie die neuen Ausschlusswörter (P41)
    ("Leiter Kommissionierung (m/w/d)", "Berlin", False),
    ("Lagerleiter (m/w/d)", "Berlin", False),
    ("Produktionsplaner (m/w/d)", "Berlin", False),
    ("Produktionsleiterin", "Berlin", False),
    ("Projektmanager Zustellnetz (m/w/d)", "Berlin", False),
    ("Ingenieur Sortieranlagen", "Berlin", False),
    ("Key Account Manager Kurierdienste", "Berlin", False),
    ("Referent Sicherheitstechnik", "Berlin", False),
    ("Servicemanager (m/w/d) Premiumkundenservice Post", "München", False),
    ("Data Engineer", "Böblingen, Allemagne", False),  # HPE und UCB liefern die französische Fassung
])
def test_bleibt(titel, ort, remote):
    assert ist_relevant(titel, ort, remote) == (True, "")


@pytest.mark.parametrize("titel,ort,remote", [
    ("Account Executive", "New York Office United States", True),
    ("Engineer", "Comunidad de Madrid", False),
    ("Engineer", "Paris", False),
    ("Engineer", "Remote - Europe", False),
    ("Engineer", "Remote - USA", True),
    ("Engineer", "Euston London", True),
])
def test_ausland(titel, ort, remote):
    assert ist_relevant(titel, ort, remote) == (False, "Ausland")


def test_werkstudent():
    assert ist_relevant("Werkstudent Controlling (m/w/d)", "Hamburg", False) == (False, "Stellenart: werkstudent")


@pytest.mark.parametrize("titel", [
    "Verkäufer (m/w/d) Filiale Köln", "Ausbildung zum Fachinformatiker", "Praktikum Marketing",
    "Werkstudentin Marketing (w/m/d)", "Praktikantin HR", "Verkäuferin (m/w/d)", "Kassiererin", "Aushilfen gesucht", "Azubis",
    "Intern Data", "Summer Internship", "Duales Studium BWL", "Dualer Student", "Masterarbeit KI", "Working Student Ops",
    "Initiativbewerbung", "Initiativbewerbungen Studierende", "Unsolicited Application", "Open Application (m/f/d)",
    "Spontaneous Application", "Schülerpraktikum dm-Markt (w/m/d) in Berlin", "Pflichtpraktikum Marketing",
    "Schülerpraktikant (m/w/d)", "Schülerpraktikantin IT",
    # nicht-akademische Berufe (der Nutzer will nur Stellen mit Studium)
    "Warenverräumer (w/m/d) 6 Std./Wo. in 59065 Hamm", "Warenverräumerin", "Reinigungskraft (w/m/d) 10 Std./Wo.",
    "Reinigungskräfte gesucht", "Stellvertretender Filialleiter (w/m/d)", "stellv. Filialleitung", "Filialleiterin",
    "Servicekraft für die Cafeteria im Geldmuseum", "Kfz-Mechatroniker (m/w/d)", "Mechatronikerin",
    "Elektroniker für Betriebstechnik (m/w/d)", "Industrieelektronikerin", "Servicemonteur (m/w/d)", "Monteurin",
    "Lagerist (m/w/d)", "Fachlageristin", "LKW-Fahrer (m/w/d)", "Auslieferungsfahrer", "Fahrer/in", "Fahrerin Shuttle", "Fahrer (m/w/d)",
    "Schülerjob dm-Markt (w/m/d)",
    # P41: Logistik, Produktion, Bahn, Sicherheit
    "Paketzusteller (m/w/d)", "Paketzusteller - Milbertshofen (m/w/d)", "Zusteller (m/w/d)", "Verbundzustellerin",
    "Postbote (m/w/d)", "Kommissionierer (m/w/d)", "Kommissioniererin", "Lagermitarbeiter (m/w/d)", "Lagerhelferin",
    "Lagerarbeiter", "Produktionshelfer (m/w/d)", "Produktionsmitarbeiterin", "Paketsortierer (m/w/d)", "Sortierkraft",
    "Pflegehelfer (m/w/d)", "Küchenhilfe", "Lokführer (m/w/d)", "Triebfahrzeugführerin", "Zugbegleiter (m/w/d)",
    "Sicherheitsmitarbeiter (m/w/d)", "Sicherheitskraft", "Hausmeister (m/w/d)",
    # Q1033–Q1037 (26.12.2026): Einzelhandel, Handwerk/Produktion, Pflege, Abiprogramme, kaufmännische Ausbildungsberufe
    "Mitarbeiter (m/w/d) Kommission und Warenverräumung", "Teamleiter Warenverräumung (m/w/d)", "Bäckereifachverkäufer (m/w/d)",
    "Fleischereifachverkäufer / Abteilungsleiter (m/w/d)", "Abteilungsleiter (m/w/d) Bedientheke Fleisch/Wurst", "Frischetheke Käse (m/w/d)",
    "Thekenkraft", "Bäcker (m/w/d)", "Metzger / Fleischer (m/w/d)", "Mitarbeiter im Verkauf - Fachberater (m/w/d)",
    "Mitarbeiterin (m/w/d) in der Einzelhandel", "Mitarbeiter (m/w/d) im Markt", "Marktmitarbeiter (m/w/d) in TZ", "Verkaufshilfe (m/w/d)",
    "Verkaufskraft", "Flexible Kassenkraft (m/w/d)", "Kassiererin", "Marktleiter (m/w/d) Bau- und Gartenmarkt", "Assistenz der Marktleitung",
    "Industriemechaniker (m/w/d)", "Anlagenmechanikerin HKLS", "Zerspanungsmechaniker", "Maschinenbediener (m/w/d)",
    "Anlagen- und Maschinenbediener", "Produktionsanlagenführer (m/w/d)", "Maschinenführerin", "Schweißer (m/w/d)", "Konstruktionsschlosser",
    "Elektriker (m/w/d) Fahrleitung", "Fahrzeuglackierer", "Vorarbeiter (m/w/d)", "Fertigungsmitarbeiter", "Transportarbeiter (m/w/d)",
    "Facharbeiter (m/w/d) CNC-Drehen", "Abbruchhelfer - Duisburg (m/w/d)", "Alten- und Krankenpflegehelfer (m/w/d)", "Lagerfachkraft",
    "Fachkraft für Lagerlogistik (m/w/d)", "Haustechniker (m/w/d)", "Pflegefachkraft (m/w/d)", "Gesundheits- und Krankenpfleger (m/w/d)",
    "Examinierter Altenpfleger (m/w/d)", "Medizinische Fachangestellte (m/w/d)", "Abiturientenprogramm Handel (m/w/d)",
    "Abiprogramm Führungskraft im Einzelhandel", "Abi-Programm zur Führungskraft - Handelsfachwirt (m/w/d)",
    "Kreditsachbearbeiter (d/m/w)", "Sachbearbeiterin Einkauf", "Bilanzbuchhalter (m/w/d)", "Finanzbuchhalterin", "Kundenberater Versicherung",
    "Kundenbetreuer (m/w/d)", "Bankkaufmann / Bankkauffrau (m/w/d)", "Bankkaufleute 2027", "Kaufmann für Büromanagement (m/w/d)",
    "Kauffrau für Versicherungen und Finanzen", "Disponent (m/w/d)", "Servicetechniker Heizung (m/w/d)", "Techniker:in Elektrotechnik",
    "Zahntechnikerin",
])
def test_stellenart_raus(titel):
    ok, grund = ist_relevant(titel, "Berlin", False)
    assert not ok and grund.startswith("Stellenart: ")


@pytest.mark.parametrize("titel,level", [
    ("Senior Engineering Manager", "Senior"), ("Head of Junior Talent", "Lead"), ("Trainee Finance", "Junior"),
    ("Backend Engineer", "Mid"), ("Teamleiter Controlling", "Mid"), ("Leiter Controlling", "Lead"),
    ("Sr. Data Scientist", "Senior"), ("Staff Engineer", "Lead"),
])
def test_erfahrungslevel(titel, level):
    assert erfahrungslevel(titel) == level


@pytest.mark.parametrize("ort,staedte", [
    ("Berlin; London; Munich; Paris", ["Berlin", "München"]),
    ("Remote - Europe", []),
    ("Muenchen, Cologne, Frankfurt am Main, Nuremberg, Duesseldorf",
     ["München", "Köln", "Frankfurt", "Nürnberg", "Düsseldorf"]),
    ("Berlin / Berlin, Germany", ["Berlin"]),
    # Großschreibung der Portale (Costco "BERLIN", Bouygues "HAMBURG"): immer die Schreibweise der Städteliste (24.12.2026)
    ("BERLIN, Germany", ["Berlin"]),
    ("MUNICH / FRANKFURT AM MAIN / hamburg", ["München", "Frankfurt", "Hamburg"]),
    ("K\u0130EL", ["K\u0130EL"]),  # türkisches İ: re.I trifft „Kiel“, .lower() nicht; Rückfall statt KeyError
])
def test_deutsche_staedte(ort, staedte):
    assert deutsche_staedte(ort) == staedte


@pytest.mark.parametrize("titel,jahre,level", [
    ("Head of Data", 3, "Mid"), ("Junior Analyst", 6, "Senior"), ("Engineer", 0, "Junior"), ("Engineer", 1, "Junior"),
    ("Engineer", 2, "Mid"), ("Engineer", 4, "Mid"), ("Engineer", 5, "Senior"), ("Engineer", 7, "Senior"),
    ("Engineer", 8, "Lead"), ("Senior Engineer", None, "Senior"),
])
def test_erfahrungslevel_aus_jahren(titel, jahre, level):
    """Jahre aus der Anzeige gewinnen; nur ohne Angabe wird aus dem Titel geschätzt."""
    assert erfahrungslevel(titel, jahre) == level


@pytest.mark.parametrize("titel", [
    "Sales Representative (m/w/d) Porsche Design Store Frankfurt Airport in Teilzeit (32h/Woche)",
    "Controller (m/w/d) in Teilzeit", "Office Manager (part-time)", "Part time Data Analyst",
    "Assistenz (w/m/d) 20 Std./Wo.", "Controller 30 Stunden pro Woche",
])
def test_unter_35_stunden_raus(titel):
    assert ist_relevant(titel, "Berlin", False) == (False, "Stellenart: teilzeit")


@pytest.mark.parametrize("titel", [
    "Nachwuchsführungskraft (w/m/d) 37,5 Std./Wo. Großraum Kaiserslautern", "Controller (m/w/d) Voll- oder Teilzeit",
    "Engineer (full-time or part-time)", "Projektleiter (m/w/d) in Teilzeit (35h/Woche)", "Teilzeit/Vollzeit Analyst",
    "24h-Service Manager Leitstelle", "Senior Consultant 40h/Woche",
])
def test_ab_35_stunden_oder_vollzeit_bleibt(titel):
    assert ist_relevant(titel, "Berlin", False) == (True, "")


@pytest.mark.parametrize("ort", ["Remote - Worldwide", "Anywhere", "Remote (Global)", "Weltweit", "Remote", "Remote - Remote", "remote, "])
def test_remote_weltweit_bleibt(ort):
    assert ist_relevant("Engineer", ort, True) == (True, "")


@pytest.mark.parametrize("ort,remote", [("Remote - USA", True), ("Remote - Worldwide", False), ("Remote", False),
                                        ("Remote - Canada", True), ("Global Ventures, New York", True)])
def test_remote_mit_land_oder_ohne_kennzeichen_raus(ort, remote):
    assert ist_relevant("Engineer", ort, remote) == (False, "Ausland")


@pytest.mark.parametrize("titel", [
    # Q1035/Q1037: bleiben für die KI
    "(Junior) Elektroingenieur:in oder Meister:in / Techniker:in Elektrotechnik", "Field Service Engineer, Außendiensttechniker (m/w/d)",
    "Elektromeister als Bauleiter (m/w/d)", "Ausbildungsmeister Elektrotechnik", "Metzgermeister (m/w/d)", "Bäckermeister",
    "Nachwuchsführungskraft Logistik (w/m/d)", "Führungskraft Vertrieb", "Quereinsteiger / Trainee Kundenberatung", "Vertriebsmitarbeiter Außendienst (m/w/d)",
    "Leiter Bäckerei (m/w/d)", "Ausbildungsleiter (m/w/d)", "Referent Bilanzierung", "Data Engineer", "Mitarbeiter Marketing (m/w/d)",
    "Markteinführung Manager", "Bedienungsanleitung Redakteur", "International Sales Manager",
])
def test_stellenart_bleibt(titel):
    assert stellenart(titel) is None


def test_stellenart_nur_titel():
    assert stellenart("Paketzusteller (m/w/d)") == "paketzusteller"
    assert stellenart("Data Engineer") is None


def _s(**k):
    return {"titel": "Data Analyst (m/w/d)", "ort": "", "remote": False, "ort_unbekannt": True, "sprache": "en", **k}

def test_ort_unbekannt_deutsche_seite_bleibt():
    assert relevant_fuer_firma(_s(sprache="de"), {"hauptsitz": "", "careers_url": "https://x.example/jobs"}) == (True, "ort unbekannt, deutsch")

def test_ort_unbekannt_sitz_deutschland_bleibt():
    assert relevant_fuer_firma(_s(), {"hauptsitz": "München", "careers_url": "https://x.example"})[0] is True

def test_relevant_ohne_hauptsitz_mit_deutscher_seite():
    assert relevant_fuer_firma(_s(sprache="de"), {})[0] is True

def test_ort_unbekannt_de_adresse_bleibt():
    assert relevant_fuer_firma(_s(), {"careers_url": "https://karriere.x.de/stellen"})[0] is True

def test_ort_unbekannt_englisch_ausland():
    assert relevant_fuer_firma(_s(), {"hauptsitz": "New York", "careers_url": "https://x.com/careers"}) == (False, "Ausland")

def test_ort_unbekannt_titelfilter_greift_trotzdem():
    assert relevant_fuer_firma(_s(sprache="de", titel="Reinigungskraft (m/w/d)"), {})[0] is False

def test_ohne_hilfsschluessel_wie_ist_relevant():
    assert relevant_fuer_firma({"titel": "Analyst", "ort": "Paris", "remote": False}, {"hauptsitz": "München"}) == (False, "Ausland")
    assert relevant_fuer_firma({"titel": "Analyst", "ort": "Berlin", "remote": False}, {}) == (True, "")


@pytest.mark.parametrize("ort, sprache, erwartet", [
    ("Neckarsulm", "de", (True, "ort nicht zugeordnet, deutsch")),
    ("bundesweit", "de", (True, "ort nicht zugeordnet, deutsch")),
    ("Wien", "de", (False, "Ausland")),
    ("Zürich", "de", (False, "Ausland")),
    ("Shanghai", "en", (False, "Ausland")),
    ("Shanghai", "de", (True, "ort nicht zugeordnet, deutsch")),  # bewusst: Nutzer entscheidet per Klickfrage
])
def test_unbekannter_ort_auf_deutscher_stellenseite(ort, sprache, erwartet):
    assert relevant_fuer_firma(_s(ort=ort, ort_unbekannt=False, sprache=sprache), {}) == erwartet

def test_ohne_hilfsschluessel_bleibt_unbekannter_ort_ausland():
    stelle = {"titel": "Analyst", "ort": "Neckarsulm", "remote": False}
    assert relevant_fuer_firma(stelle, {"hauptsitz": "München", "careers_url": "https://x.de"}) == (False, "Ausland")


# 29.12.2026: weltweite Portale (Johnson & Johnson, Caterpillar) zeigen jede Stelle auch unter /de/: deutsches Menü, englischer Text
_EN = "You will lead site contracting for clinical trials and work with teams across the region. " * 5
_DE = "Du verantwortest die Verträge mit Studienzentren und arbeitest für ein Team, das wir gerade aufbauen. " * 5
_KRONEN = _EN + "The base pay range for this position is kr784,000 to kr1,285,700."


@pytest.mark.parametrize("ort, text, erwartet", [
    ("København Ø", _KRONEN, (False, "Ausland")),
    ("Peoria, Illinois", _EN, (False, "Ausland")),
    ("青岛", "负责区域销售 " * 60, (False, "Ausland")),
    ("Norderstedt", _EN, (True, "ort nicht zugeordnet, deutsch")),  # deutscher Ort laut Ortsverzeichnis, auch bei englischem Text
    ("Birkerød / Norderstedt", _EN, (True, "ort nicht zugeordnet, deutsch")),
    ("Neckarsulm", _DE, (True, "ort nicht zugeordnet, deutsch")),
    ("Kopenhagen, Dänemark", _DE, (False, "Ausland")),
    ("Norderstedt, Denmark", _DE, (False, "Ausland")),
    ("Bern", _DE + "Lohn: CHF 90'000 oder 90.000 - 110.000 CHF pro Jahr", (False, "Ausland")),
    ("München", _KRONEN, (True, "")),  # ausdrücklich deutscher Ort: Währung zählt nicht
])
def test_deutsches_menue_macht_keine_deutsche_stelle(ort, text, erwartet):
    s = _s(ort=ort, ort_unbekannt=False, sprache="de", text=text)
    assert relevant_fuer_firma(s, {"hauptsitz": "New Brunswick"}, {"norderstedt": (53.7, 10.0)}) == erwartet


@pytest.mark.parametrize("text, bleibt", [
    (_EN, True),  # Q1062: Sitz in Deutschland, Ort nicht lesbar
    (_KRONEN, False),
    (_EN + "Salary: 550.000 - 700.000 DKK per year", False),
    (_EN + "$128,470.00 - $192,710.00", False),
    (_EN + "Pay: USD 120,000 – 150,000 (US) or €80,000 – €95,000 (Germany)", True),
    (_EN + "We grew revenue from $5 to 7 billion and serve 10,000 to 20,000 customers.", True),
])
def test_ort_unbekannt_fremdwaehrung(text, bleibt):
    assert relevant_fuer_firma(_s(text=text), {"hauptsitz": "München"})[0] is bleibt


def test_ort_unbekannt_deutsches_menue_englischer_text():
    assert relevant_fuer_firma(_s(sprache="de", text=_EN), {"hauptsitz": "New Brunswick"}) == (False, "Ausland")
