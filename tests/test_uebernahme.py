from scraper.uebernahme import gruende

DATEN = ['data/companies.csv', 'data/einrichtung_stand.json']


def firma(name, aktiv='ja', url='https://karriere.example.com/'):
    return {'name': name, 'aktiv': aktiv, 'careers_url': url, 'ats_id': url + 'sitemap.xml'}


def test_reine_datenaenderung_wird_uebernommen():
    assert gruende(DATEN, [firma('A')], [firma('A'), firma('B')]) == []


def test_jede_auffaelligkeit_haelt_den_vorschlag_offen():
    alt = [firma(str(i)) for i in range(10)]
    assert gruende(DATEN + ['scraper/run.py'], alt, alt)                      # Code geändert
    assert gruende(DATEN, alt, alt[:8])                                       # Einbruch aktiver Firmen
    assert gruende(DATEN, alt, alt + [firma('0', aktiv='nein')])               # doppelter Name
    assert gruende(DATEN, alt, alt + [firma('X', url='https://www.stepstone.de/job/')])  # Jobportal
    assert gruende(DATEN, alt, []) and gruende(DATEN, alt, alt + [firma(' ')])
    # inaktive Firma mit Portal-Link ist harmlos (wird nicht abgerufen)
    assert gruende(DATEN, alt, alt + [firma('Y', aktiv='nein', url='https://www.indeed.com/')]) == []
