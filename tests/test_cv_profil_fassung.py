"""Profilanreicherung: Originalbelege, Cachewechsel und erneute Schätzung ohne Live-Daten."""
from scraper import cv_abgleich as cv, db
import pytest


def test_profil_cache_wechselt_mit_fassung_und_behaelt_nur_echte_belege():
    text = 'Master BWL mit Nebenfach Statistik.'
    alt = {'aussage': 'alter Stand', 'beleg': text}
    doc = {'id': 'cv1', 'profil': {'text_hash': 'raw', 'aussagen': [alt]}}
    gespeichert = []
    class DB:
        def speichere_profil(self, *args):
            gespeichert.append(args)
    neu = {'aussage': 'Wirtschaftswissenschaftlicher Abschluss', 'beleg': text}
    def frage(prompt):
        assert 'Master BWL mit Nebenfach Statistik' in prompt and 'Sprachniveaus' in prompt
        return [neu, {'aussage': 'Englisch C2', 'beleg': 'Erfundener Satz'}]
    assert cv._profil(doc, {'text': text, 'hash': 'raw'}, 'o', DB(), frage) == [neu]
    assert gespeichert[0][2] != 'raw'
    doc['profil'] = {'text_hash': gespeichert[0][2], 'aussagen': [neu]}
    assert cv._profil(doc, {'text': text, 'hash': 'raw'}, 'o', DB(), None) == [neu]


def test_stufe1_vergleicht_abgeleitete_aussage_und_behaelt_originalbeleg():
    beleg = 'Master BWL mit Nebenfach Statistik.'
    profil = [{'aussage': 'Wirtschaftswissenschaftlicher Abschluss', 'beleg': beleg}]
    gesehen = []
    def einbetten(texte, art):
        gesehen.append((texte, art))
        return [[1.0] for _ in texte]
    stelle = {'anforderungen': [{'id': 'a', 'text': 'Wirtschaftswissenschaftlicher Abschluss', 'muss': True}]}
    bew, empfohlen = cv._stufe1(stelle, {'c': profil}, [{'id': 'c'}], einbetten, {})
    assert (['Wirtschaftswissenschaftlicher Abschluss'], 'passage') in gesehen
    assert bew['c'][0]['stufe'] == 'sicher' and bew['c'][0]['beleg'] == beleg
    assert empfohlen == ['c']


def test_schaetzungen_werden_bei_profilwechsel_neu_berechnet(monkeypatch):
    monkeypatch.setattr(db, 'sichtbare_firmen', lambda owner: {'Firma'})
    hashes = {'c': 'raw', '__profil_fassung': '2'}
    ergebnisse = [
        {'job_id': 'alt', 'weg': 'schaetzung', 'anforderungs_hash': 'a', 'cv_hashes': {'c': 'raw'}},
        {'job_id': 'aktuell', 'weg': 'schaetzung', 'anforderungs_hash': 'a', 'cv_hashes': hashes},
        {'job_id': 'alte_fassung', 'weg': 'schaetzung', 'anforderungs_hash': 'a', 'cv_hashes': {**hashes, '__profil_fassung': '1'}},
        {'job_id': 'claude', 'weg': 'claude', 'anforderungs_hash': 'a', 'cv_hashes': {'c': 'raw'}},
    ]
    stellen = [{'id': e['job_id'], 'unternehmen': 'Firma', 'anforderungs_hash': 'a',
                'anforderungsliste': [{'id': 'a', 'text': 'Kenntnisse'}]} for e in ergebnisse]
    monkeypatch.setattr(db, '_alle_zeilen', lambda t, p: ergebnisse if t == 'cv_ergebnisse' else stellen)
    assert [s['job_id'] for s in db.stellen_fuer_schaetzung('o', hashes)] == ['alt', 'alte_fassung']


def test_angereichertes_profil_mit_echtem_lokalem_modell():
    pytest.importorskip('onnxruntime')
    profil = [
        {'aussage': 'Abgeschlossenes wirtschaftswissenschaftliches Studium', 'beleg': 'Master BWL mit Nebenfach Statistik.'},
        {'aussage': 'Sehr gute Englischkenntnisse', 'beleg': 'Englisch: sehr gut (C1).'},
        {'aussage': 'Analyse und Darstellung von Ergebnissen', 'beleg': 'Finanzdaten analysiert und Ergebnisse im Team präsentiert.'},
    ]
    texte = [p['aussage'] for p in profil] + ['Englisch C2', 'Erfahrung mit SQL']
    anf = [{'id': str(i), 'text': t, 'muss': True} for i, t in enumerate(texte)]
    bew, _ = cv._stufe1({'anforderungen': anf}, {'c': profil}, [{'id': 'c'}], cv.cv_stufe1.einbetten, {})
    assert [b['stufe'] for b in bew['c'][:3]] == ['sicher'] * 3
    assert all(b['stufe'] != 'sicher' for b in bew['c'][3:])  # weder höheres Niveau noch erfundene Technik
    assert [b['beleg'] for b in bew['c'][:3]] == [p['beleg'] for p in profil]


def test_altes_profil_wird_nach_limit_nicht_als_neue_fassung_geschaetzt():
    from tests.test_cv_abgleich import FakeDB, _limit, _einbetten, _schaetz_stellen
    daten = FakeDB(stellen=0)
    daten.docs[0]['profil'] = {'text_hash': 'h-cv1', 'aussagen': [{'aussage': 'Alt', 'beleg': 'Datenbankabfragen'}]}
    daten.schaetz = _schaetz_stellen(1)
    cv.main(db=daten, frage=_limit, einbetten=_einbetten, heute='2026-11-24')
    assert daten.ergebnisse == []
