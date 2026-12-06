from types import SimpleNamespace

import pytest

from scraper import db, einrichtung as e
from scraper.fehler import DatenbankFehler


@pytest.mark.parametrize('html,erwartet', [
    ('<script>phApp.ddo = {};</script>', ('phenom', None)),
    ('<script src="https://tbcdn.talentbrew.com/widget.js"></script>', ('radancy', None)),
    ('<iframe src="https://beispiel.wd3.myworkdayjobs.com/de/jobs"></iframe>', ('workday', None)),
    ('<script src="https://beispiel.avature.net/widget"></script>', ('avature', None)),
    ('<script src="https://beispiel.eightfold.ai/widget"></script>', ('eightfold', None)),
    ('<iframe src="https://beispiel.successfactors.eu/jobs"></iframe>', ('successfactors', None)),
    ('<iframe src="https://boards.greenhouse.io/beispiel"></iframe>', ('greenhouse', 'beispiel')),
    ('<script>url="https:\\/\\/jobs.ashbyhq.com\\/beispiel"</script>', ('ashby', 'beispiel')),
    ('<iframe src="https://beispiel.jobs.personio.de/"></iframe>', ('personio', 'beispiel')),
    ('<iframe src="https://beispiel.recruitee.com/"></iframe>', ('recruitee', 'beispiel.recruitee.com')),
    ('<script src="https://boards.greenhouse.io/widget.js"></script>', ('greenhouse', None)),
    ('<script src="https://boards.greenhouse.io.evil.example/beispiel"></script>', None),
    ('<p>Willkommen auf unserer Website</p>', None),
])
def test_anbieter_im_quelltext(html, erwartet):
    assert e.anbieter_im_quelltext(html) == erwartet


def suche(html):
    def holen(url):
        if url == 'https://beispiel.example/':
            return SimpleNamespace(text=html, url=url)
        raise ValueError('synthetisch nicht vorhanden')
    return e._finde_portal({'name': 'Beispiel', 'website': 'https://beispiel.example/'}, holen)


@pytest.mark.parametrize('html,code', [
    ('<script>window.app={}</script>', 'nur_javascript'),
    ('<p>Wir entwickeln gute Software für Unternehmen.</p>', 'kein_karriere_link'),
    ('<script src="https://beispiel.avature.net/widget"></script>', 'anbieter_avature'),
    ('<iframe src="https://beispiel.wd3.myworkdayjobs.com/jobs"></iframe>', 'anbieter_workday'),
    ('<a href="https://boards.greenhouse.io/alpha">Jobs</a><a href="https://boards.greenhouse.io/beta">Jobs</a>', 'mehrere_portale'),
])
def test_diagnose_aus_html(html, code):
    assert suche(html)['diagnose'] == code


def test_widget_nutzt_bestehenden_portalweg():
    r = suche('<iframe src="https://boards.greenhouse.io/beispiel"></iframe>')
    assert (r['ats_typ'], r['ats_id']) == ('greenhouse', 'beispiel')
    assert not r.get('diagnose')


def test_diagnose_ohne_website_und_nicht_erreichbar():
    assert e._finde_portal({})['diagnose'] == 'keine_website'
    assert suche('')['diagnose'] == 'nur_javascript'
    def fehlt(_):
        raise ValueError('nicht erreichbar')
    assert e._finde_portal({'website': 'https://beispiel.example'}, fehlt)['diagnose'] == 'nicht_erreichbar'


def test_diagnose_db_schreiben_loeschen_und_fehlende_migration(monkeypatch):
    aufrufe = []
    monkeypatch.setattr(db, '_diagnose', None, raising=False)
    monkeypatch.setattr(db, '_req', lambda *a, **k: aufrufe.append((a, k)) or [])
    db.setze_diagnose('Beispiel', 'nur_javascript')
    db.loesche_diagnose('Beispiel')
    assert aufrufe[1][0] == ('POST', 'firmen_diagnose')
    assert aufrufe[1][1]['json'][0]['diagnose'] == 'nur_javascript'
    assert aufrufe[2] == (('DELETE', 'firmen_diagnose'), {'params': {'name': 'eq.Beispiel'}})
    aufrufe.clear()
    monkeypatch.setattr(db, '_diagnose', None)
    def fehlt(*a, **k):
        aufrufe.append(a)
        raise DatenbankFehler('GET', 'firmen_diagnose', 404, 'PGRST205')
    monkeypatch.setattr(db, '_req', fehlt)
    db.setze_diagnose('Beispiel', 'nur_javascript')
    db.loesche_diagnose('Beispiel')
    assert len(aufrufe) == 1


def test_diagnose_db_fehler_nicht_verschlucken(monkeypatch):
    monkeypatch.setattr(db, '_diagnose', None, raising=False)
    def verboten(*a, **k):
        raise DatenbankFehler('GET', 'firmen_diagnose', 403, '42501')
    monkeypatch.setattr(db, '_req', verboten)
    with pytest.raises(DatenbankFehler):
        db.setze_diagnose('Beispiel', 'nur_javascript')


def test_aktive_firma_loescht_diagnose(monkeypatch):
    aufrufe = []
    monkeypatch.setattr(db, 'herkunft_da', lambda: True)
    monkeypatch.setattr(db, 'loesche_diagnose', lambda name: aufrufe.append(name))
    e._diagnose_speichern({'name': 'Beispiel', 'status': 'aktiv'})
    assert aufrufe == ['Beispiel']
