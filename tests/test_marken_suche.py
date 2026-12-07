from datetime import date
from types import SimpleNamespace

import pytest

from scraper import einrichtung as e, http


def test_marken_adressen_reihenfolge_ohne_duplikate():
    assert e.marken_adressen('https://www.beispiel.de') == [
        'https://beispiel.com', 'https://beispiel.group', 'https://beispiel-group.com',
        'https://jobs.beispiel.com', 'https://careers.beispiel.com', 'https://karriere.beispiel.de',
        'https://beispiel.jobs', 'https://beispiel-jobs.com', 'https://jobs-beispiel.com']
    assert e.marken_adressen('https://abc.xyz') == []


def holen_mit(antworten, gesehen):
    def holen(url):
        gesehen.append(url)
        wert = antworten.get(url)
        if isinstance(wert, Exception):
            raise wert
        if wert is None:
            raise ValueError('synthetisch nicht vorhanden')
        return SimpleNamespace(text=wert, url=url)
    return holen


def test_karriere_host_mit_passender_firma_wird_gefunden():
    gesehen = []
    r = e.richte_ein({'name': 'Beispiel', 'website': 'https://beispiel.de'}, holen=holen_mit({
        'https://jobs.beispiel.com': '<a href="https://beispiel.de/impressum">Firma</a><a href="https://boards.greenhouse.io/beispiel">Jobs</a>'}, gesehen),
        adapter={'greenhouse': lambda _: [{'titel':'Engineer', 'ort':'Berlin'}]})
    assert r['ats_id'] == 'beispiel' and r['careers_url'] == 'https://boards.greenhouse.io/beispiel'


def test_fremdes_impressum_verwirft_geratene_domain():
    gesehen = []
    r = e._finde_portal({'name': 'Beispiel', 'website': 'https://beispiel.de'}, holen_mit({
        'https://beispiel.jobs': '<a href="https://fremde.example/impressum">Impressum</a><a href="https://boards.greenhouse.io/fremde">Jobs</a>'}, gesehen))
    assert not r.get('ats_id')


@pytest.mark.parametrize('grund', ['lehnt Abruf ab (403)', 'robots.txt verbietet Abruf', 'Website ist ein Jobportal (nicht abgerufen)'])
def test_bestehende_sperre_wird_nie_neu_abgerufen(grund):
    gesehen = []
    e._finde_portal({'website': 'https://beispiel.de', 'status_grund': grund}, holen_mit({}, gesehen))
    assert not gesehen


def test_robots_auf_geratenem_kandidaten_bleibt_verbindlich():
    gesehen = []
    r = e._finde_portal({'website': 'https://beispiel.de'}, holen_mit({
        'https://beispiel.com': http.VerbotenDurchRobots()}, gesehen))
    assert not r.get('ats_id')


def test_andere_endung_ohne_stellen_diagnose():
    r = e._finde_portal({'website': 'https://beispiel.de'}, holen_mit({
        'https://beispiel.com': '<p>Beispiel stellt sich vor</p><a href="https://beispiel.de">Firma</a>'}, []))
    assert r['diagnose'] == 'andere_endung_ohne_stellen'


def test_namensgleiche_eigene_com_firma_ohne_rueckverweis_verworfen():
    r = e.richte_ein({'website':'https://beispiel.de'}, holen=holen_mit({
        'https://beispiel.com':'<a href="/impressum">Impressum</a><a href="https://boards.greenhouse.io/fremde">Jobs</a>'}, []),
        adapter={'greenhouse':lambda _: [{'titel':'Engineer','ort':'Berlin'}]})
    assert r['aktiv'] == 'nein' and not r.get('ats_id')


def test_leeres_geratenes_board_blockiert_spaeteren_kandidaten_nicht():
    r = e.richte_ein({'website':'https://beispiel.de'}, holen=holen_mit({
        'https://beispiel.com':'<a href="https://beispiel.de">Firma</a><a href="https://boards.greenhouse.io/leer">Jobs</a>',
        'https://jobs.beispiel.com':'<a href="https://beispiel.de">Firma</a><a href="https://boards.greenhouse.io/voll">Jobs</a>'}, []),
        adapter={'greenhouse':lambda k: [] if k=='leer' else [{'titel':'Engineer','ort':'Berlin'}]})
    assert r['aktiv'] == 'ja' and r['ats_id'] == 'voll'


def test_alternativer_host_darf_gesperrten_host_nicht_wieder_anfragen():
    gesehen=[]
    r=e._finde_portal({'website':'https://beispiel.de','careers_url':'https://karriere.beispiel.de',
       'status_grund':'lehnt Abruf ab (403)', '_suchstand':{'gesperrte_hosts':['beispiel.de','jobs.beispiel.de']}},
       holen_mit({'https://karriere.beispiel.de':'<a href="https://jobs.beispiel.de/jobs">Jobs</a>'},gesehen))
    assert gesehen.count('https://karriere.beispiel.de')  # Listentreffer; „in“ hielte CodeQL für eine URL-Teilstring-Prüfung
    assert not any('jobs.beispiel.de' in u for u in gesehen)


def test_suchversion_macht_offene_firma_faellig():
    assert e.faellig({'status': 'offen'}, {'datum': '2026-12-06', 'suche': e.SUCHVERSION - 1}, date(2026, 12, 6))


def test_skript_endtag_mit_zusatz_wird_erkannt():
    # Browser beenden <script> auch bei „</script x>“ (CodeQL py/bad-tag-filter).
    html = '<script>var b="https://boards.greenhouse.io/firma"</script\t\n x><p>Text</p>'
    assert e._quelltext_adressen(html) == ['https://boards.greenhouse.io/firma']
