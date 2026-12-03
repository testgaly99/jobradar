"""Plan 6a, Task 1: Anforderungsliste je Stelle (Review Focus 1)."""
import pytest
import json
from html import escape
from pathlib import Path

from scraper.abschnitte import abschnitte
from scraper.anforderungen import pruefsumme, zerlege

ROOT = Path(__file__).resolve().parents[1]


def _html(text, titel):
    return ''.join(f'<h3>{escape(z)}</h3>' if z in titel else f'<p>{escape(z)}</p>' for z in text.splitlines() if z.strip())


def test_beispielanzeige_ergibt_die_sechs_anforderungen():
    b = json.loads((ROOT / 'docs/beispiele/cv-abgleich.json').read_text(encoding='utf-8'))
    liste = zerlege(abschnitte(_html(b['anzeige']['text'], {'Aufgaben', 'Anforderungen', 'Bewerbung'})))
    assert [a['text'] for a in liste] == [x['anzeigenpassage']['zitat'] for x in b['anforderungen']]
    assert all(a['muss'] for a in liste)
    assert all(len(a['id']) == 10 for a in liste) and len({a['id'] for a in liste}) == 6


def test_soll_woerter_nur_als_ganzes_wort():
    liste = zerlege([{'titel': 'Dein Profil', 'punkte': ['Power BI wünschenswert', 'Erfahrung mit Plusminus-Rechnung',
                                                           'SQL ist ein Plus', 'SQL ist ein Plus']}])
    assert [(a['text'], a['muss']) for a in liste] == [('Power BI wünschenswert', False),
                                                        ('Erfahrung mit Plusminus-Rechnung', True), ('SQL ist ein Plus', False)]


@pytest.mark.parametrize('einleitung', ['Darüber hinaus wünschenswert:', 'Wünschenswert:', 'Von Vorteil:', 'Nice to have:'])
def test_einleitung_bewertet_nicht_sich_selbst_sondern_die_folgenden_punkte(einleitung):
    liste = zerlege([{'titel': 'Dein Profil', 'punkte': [
        'Studium abgeschlossen', einleitung, 'Kenntnisse in SQL', 'Englischkenntnisse',
        'Unsere Anforderungen:', 'Erfahrung mit Analysen',
    ]}])
    assert [(a['text'], a['muss']) for a in liste] == [
        ('Studium abgeschlossen', True), ('Kenntnisse in SQL', False), ('Englischkenntnisse', False),
        ('Erfahrung mit Analysen', True),
    ]


@pytest.mark.parametrize('titel', ['Unternehmensprofil', 'Company profile', 'Über uns: Dein Profil',
                                    'Wir bieten Qualifikationen', 'Benefits für dein Profil'])
def test_firmenbeschreibung_hat_vorrang_vor_anforderungs_signal(titel):
    assert zerlege([{'titel': titel, 'punkte': ['Wir beraten Kunden weltweit']}]) == []


@pytest.mark.parametrize('titel', ['Dein Profil', 'Ihr Profil', 'Your profile', 'Anforderungsprofil'])
def test_echte_profil_abschnitte_bleiben_erhalten(titel):
    assert [a['text'] for a in zerlege([{'titel': titel, 'punkte': ['Englischkenntnisse']}])] == ['Englischkenntnisse']


@pytest.mark.parametrize('ueberschrift', ['Wissenswertes vor der Abfahrt:', 'Rahmen:', 'Wir bieten:', 'Benefits:', 'Eckdaten:'])
def test_rahmen_zwischenueberschrift_beendet_anforderungsteil(ueberschrift):
    liste = zerlege([{'titel': 'Dein Profil', 'punkte': [
        'Studium abgeschlossen', ueberschrift, 'Kostenloses Obst',
        'Dein Profil:', 'Sprache: Deutsch und Englisch (C1)',
    ]}])
    assert [a['text'] for a in liste] == ['Studium abgeschlossen', 'Sprache: Deutsch und Englisch (C1)']


@pytest.mark.parametrize('schluessel', ['Beginn', 'Start', 'Arbeitszeit', 'Urlaub', 'Arbeitsverhältnis',
    'Vertrag', 'Befristung', 'Bereich', 'Standort', 'Einsatzort', 'Gehalt', 'Vergütung', 'Home-Office'])
def test_rahmen_schluessel_werden_uebersprungen_ohne_sprachanforderung_zu_verlieren(schluessel):
    liste = zerlege([{'titel': 'Qualifikationen', 'punkte': [
        f'{schluessel}: beliebiger Rahmenwert', 'Sprache: Deutsch und Englisch (C1)',
    ]}])
    assert [a['text'] for a in liste] == ['Sprache: Deutsch und Englisch (C1)']


def test_eigener_wunsch_abschnitt_und_neuer_muss_abschnitt():
    liste = zerlege([{'titel': 'Nice to have', 'punkte': ['SQL']},
                     {'titel': 'Dein Profil', 'punkte': ['Englisch']}])
    assert [(a['text'], a['muss']) for a in liste] == [('SQL', False), ('Englisch', True)]


@pytest.mark.parametrize('einleitung,anforderung', [
    ('Fachliche Kompetenzen:', 'Studium BWL'), ('Persönliche Kompetenzen:', 'Teamfähigkeit'),
    ('Zusätzlich bringst du mit:', 'Sehr gute Englischkenntnisse'), ('Außerdem:', 'SAP-Kenntnisse'),
    ('Technische Kenntnisse:', 'Python'), ('Soft Skills:', 'Teamfähigkeit')])
def test_neutrale_einleitungen_erhalten_nachfolgende_anforderungen(einleitung, anforderung):
    liste = zerlege([{'titel': 'Dein Profil', 'punkte': [einleitung, anforderung]}])
    assert [(a['text'], a['muss']) for a in liste] == [(anforderung, True)]


def test_fachliche_und_persoenliche_kompetenzen_bleiben_beide_erhalten():
    liste = zerlege([{'titel': 'Dein Profil', 'punkte': [
        'Fachliche Kompetenzen:', 'Studium BWL', 'Persönliche Kompetenzen:', 'Teamfähigkeit']}])
    assert [a['text'] for a in liste] == ['Studium BWL', 'Teamfähigkeit']


@pytest.mark.parametrize('titel,erwartet', [('Dein Profil', [False, True]), ('Nice to have', [False, False])])
def test_soll_gilt_bis_naechster_einleitung_aber_abschnitts_soll_bleibt(titel, erwartet):
    liste = zerlege([{'titel': titel, 'punkte': [
        'Nice to have:', 'SQL', 'Technische Kenntnisse:', 'Python']}])
    assert [a['muss'] for a in liste] == erwartet


def test_neutrale_einleitung_oeffnet_beendeten_rahmen_nicht_wieder():
    liste = zerlege([{'titel': 'Dein Profil', 'punkte': [
        'SQL', 'Wissenswertes:', 'Kostenloses Obst', 'Außerdem:', 'Flexible Arbeitszeit',
        'Unsere Anforderungen:', 'Python']}])
    assert [a['text'] for a in liste] == ['SQL', 'Python']


def test_sonstiges_kann_echte_anforderung_sein():
    assert [a['text'] for a in zerlege([{'titel': 'Dein Profil', 'punkte': [
        'Sonstiges: Führerschein Klasse B']}])] == ['Sonstiges: Führerschein Klasse B']


@pytest.mark.parametrize('einleitung', [
    'Im Rahmen der Stelle bringst du mit:', 'Was du für unser Unternehmen mitbringst:',
    'Für unser Unternehmen bringen Sie mit:', 'Für unser Unternehmen erwarten wir:',
    'Im Rahmen des Projekts:',
])
def test_beilaeufige_rahmen_und_firmenwoerter_verwerfen_keine_anforderungen(einleitung):
    liste = zerlege([{'titel': 'Dein Profil', 'punkte': [einleitung, 'Teamfähigkeit']}])
    assert [(a['text'], a['muss']) for a in liste] == [('Teamfähigkeit', True)]


@pytest.mark.parametrize('einleitung', ['Rahmenbedingungen:', 'Rahmendaten:', 'Rahmen :'])
def test_echte_rahmeneinleitungen_sperren_weiterhin(einleitung):
    liste = zerlege([{'titel': 'Dein Profil', 'punkte': [
        'Teamfähigkeit', einleitung, 'Kostenloses Obst']}])
    assert [a['text'] for a in liste] == ['Teamfähigkeit']


def test_anforderungsverb_oeffnet_nach_rahmen_wieder_ohne_abschnitts_soll_zu_verlieren():
    liste = zerlege([{'titel': 'Nice to have', 'punkte': [
        'Wir bieten:', 'Kostenloses Obst', 'Was du für unser Unternehmen mitbringst:', 'SQL']}])
    assert [(a['text'], a['muss']) for a in liste] == [('SQL', False)]


@pytest.mark.parametrize('titel', [('Nice to have', 'Dein Profil'), ('Dein Profil', 'Nice to have')])
def test_doppelte_anforderung_behaelt_muss_aus_jedem_abschnitt(titel):
    liste = zerlege([{'titel': t, 'punkte': ['SQL']} for t in titel])
    assert [(a['text'], a['muss']) for a in liste] == [('SQL', True)]


def test_nachgebauter_anzeigenfall_aendert_hash_ohne_falsche_anforderungen():
    abschnitt = [{'titel': 'Deine Qualifikationen', 'punkte': [
        'Abgeschlossenes Studium', 'Darüber hinaus wünschenswert:', 'SQL-Kenntnisse',
        'Wissenswertes vor der Abfahrt:', 'Beginn: nach Vereinbarung',
        'Arbeitszeit: Vollzeit (40h); 30 Urlaubstage', 'Arbeitsverhältnis: Unbefristet',
        'Bereich: Consulting', 'Sonstiges: gültige Arbeitserlaubnis',
    ]}, {'titel': 'Unternehmensprofil', 'punkte': ['Wir beraten Kunden weltweit']}]
    liste = zerlege(abschnitt)
    assert [(a['text'], a['muss']) for a in liste] == [('Abgeschlossenes Studium', True), ('SQL-Kenntnisse', False)]
    assert pruefsumme(liste) != pruefsumme([{**a, 'muss': True} for a in liste])


def test_ohne_anforderungstitel_leere_liste():
    assert zerlege([{'titel': 'Aufgaben', 'punkte': ['Berichte erstellen']}, {'titel': 'Benefits', 'punkte': ['Obst']}]) == []
    assert zerlege([]) == [] and zerlege(None) == []


def test_englische_titel_und_pruefsumme_stabil():
    a = [{'titel': 'What you bring', 'punkte': ['3+ years of Python', 'Nice to have: dbt']}]
    liste = zerlege(a)
    assert [x['muss'] for x in liste] == [True, False]
    assert pruefsumme(liste) == pruefsumme(zerlege(a)) and pruefsumme(liste) != pruefsumme(liste[:1])


def test_regeln_liegen_einmal_fuer_python_und_web_vor():
    r = json.loads((ROOT / 'web/lib/cv-regeln.json').read_text(encoding='utf-8'))
    assert {'oben', 'unten', 'fachbegriff', 'soll_woerter', 'anforderungs_titel'} <= set(r)
    assert {'anforderung', 'profil', 'qualifikation', 'das bringst du mit', 'was du mitbringst', 'requirements',
            'your profile', 'what you bring', 'qualifications'} <= set(r['anforderungs_titel'])


def test_nachtlauf_traegt_nur_fehlende_oder_geaenderte_listen_ein(monkeypatch):
    from scraper import db, run
    profil = [{'titel': 'Your profile', 'punkte': ['SQL']}]
    aktuell = pruefsumme(zerlege(profil))
    geschrieben = []
    monkeypatch.setattr(db, 'anforderung_spalte_da', lambda: True)
    monkeypatch.setattr(db, 'anforderungen_stellen', lambda: [
        {'id': 'J1', 'abschnitte': profil, 'anforderungs_hash': None},
        {'id': 'J2', 'abschnitte': profil, 'anforderungs_hash': aktuell},
        {'id': 'J3', 'abschnitte': [{'titel': 'Aufgaben', 'punkte': ['x']}], 'anforderungs_hash': 'alt'}])
    monkeypatch.setattr(db, 'anforderungen_bewerbungen', lambda: [{'id': 'B1', 'snapshot_abschnitte': profil, 'anforderungs_hash': None}])
    monkeypatch.setattr(db, 'setze_anforderungen', lambda *a: geschrieben.append(a[:2]))
    assert run._anforderungen_nachruesten() == 3
    assert geschrieben == [('jobs', 'J1'), ('jobs', 'J3'), ('applications', 'B1')]


def test_nachtlauf_ohne_migration_018_ueberspringt_still(monkeypatch):
    from scraper import db, run
    monkeypatch.setattr(db, 'anforderung_spalte_da', lambda: False)
    monkeypatch.setattr(db, 'anforderungen_stellen', lambda: pytest.fail('ohne Spalte nichts lesen'))
    assert run._anforderungen_nachruesten() == 0


def test_sprache_und_reisebereitschaft_unter_wissenswertes_bleiben_anforderungen():
    # Nachbau der SAP-EWM-Anzeige (Nutzer-Screenshot 03.12.): Rahmendaten raus, Sprache/Reisebereitschaft drin.
    liste = zerlege([{'titel': 'Dein Profil', 'punkte': [
        'Erfahrung mit SAP EWM', 'Wissenswertes vor der Abfahrt:', 'Beginn: ab sofort', 'Bereich: Logistik',
        'Sprache: Deutsch und Englisch fließend', 'Reisebereitschaft', 'Einsatz in ganz Deutschland', 'Kostenloses Obst',
    ]}])
    assert [a['text'] for a in liste] == ['Erfahrung mit SAP EWM', 'Sprache: Deutsch und Englisch fließend', 'Reisebereitschaft']
