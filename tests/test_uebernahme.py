import pytest

from scraper.uebernahme import gruende

DATEN = ['data/companies.csv', 'data/einrichtung_stand.json']


def firma(name, aktiv='ja', url='https://karriere.example.com/'):
    return {'name': name, 'aktiv': aktiv, 'careers_url': url, 'ats_typ': 'sitemap', 'ats_id': url + 'sitemap.xml'}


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


@pytest.mark.parametrize('url', [
    'file:///etc/passwd', 'https://127.0.0.1/', 'https://[::1]/',
    'https://169.254.169.254/', 'https://2130706433/', 'https://127.1/',
    'https://localhost/', 'https://intern.local/', 'https://user:pass@example.com/',
    'https://example.com:444/', 'https://example.com\\@127.0.0.1/',
    'https://example.com/\nHost:localhost',
])
def test_automatik_verwirft_interne_oder_ungueltige_adressen(url):
    alt = [firma('A')]
    assert gruende(DATEN, alt, [firma('A', url=url)])
    neu = firma('A'); neu['ats_id'] = url
    assert gruende(DATEN, alt, [neu])


@pytest.mark.parametrize('typ,kennung', [
    ('personio', 'beispiel'), ('greenhouse', 'beispiel-2'), ('ashby', 'beispiel_2'),
    ('recruitee', 'beispiel.recruitee.com'), ('sitemap', 'https://jobs.example.com/sitemap.xml#/jobs/'),
    ('liste', 'https://jobs.example.com/karriere#/stellen/'), ('phenom', 'https://careers.example.com/dach/de'),
    ('eightfold', 'https://apply.example.com#example.com'),
])
def test_gueltige_ats_kennungen_bleiben_erlaubt(typ, kennung):
    neu = dict(firma('A'), ats_typ=typ, ats_id=kennung)
    assert gruende(DATEN, [firma('A')], [neu]) == []


@pytest.mark.parametrize('typ,kennung', [
    ('personio', 'beispiel@127.0.0.1'), ('greenhouse', '../fremd'),
    ('ashby', 'beispiel?befehl=1'), ('recruitee', '127.0.0.1'),
    ('recruitee', 'www.linkedin.com'), ('fremd', 'beispiel'), ('phenom', 'https://127.0.0.1/dach/de'),
])
def test_automatik_verwirft_unsichere_ats_kennungen(typ, kennung):
    assert gruende(DATEN, [firma('A')], [dict(firma('A'), ats_typ=typ, ats_id=kennung)])


def test_cli_liest_kandidaten_aus_git_ohne_code_oder_arbeitsdateien_zu_oeffnen(monkeypatch):
    from scraper import uebernahme
    aufrufe = []
    csv = 'name,aktiv,careers_url,ats_typ,ats_id\nA,ja,https://example.com,sitemap,https://example.com/sitemap.xml\n'
    def git(*args, kandidat='.'):
        aufrufe.append((args, kandidat))
        if args[0] == 'diff':
            return 'data/companies.csv\0'
        if args[0] == 'ls-tree':
            return '100644 blob abc\tdata/companies.csv\0'
        return csv
    monkeypatch.setattr(uebernahme, '_git', git)
    assert uebernahme.main('basis-sha', 'kandidat-repo', 'kopf-sha') == 0
    assert all(k == 'kandidat-repo' for _, k in aufrufe)
    assert ('show', 'kopf-sha:data/companies.csv') in [a for a, _ in aufrufe]


@pytest.mark.parametrize('baum', ['', '120000 blob abc\tdata/companies.csv\0', '100755 blob abc\tdata/companies.csv\0'])
def test_cli_verwirft_geloeschte_verlinkte_oder_ausfuehrbare_datendatei(monkeypatch, baum):
    from scraper import uebernahme
    def git(*args, **kwargs):
        if args[0] == 'diff':
            return 'data/companies.csv\0'
        if args[0] == 'ls-tree':
            return baum
        pytest.fail('Ungepruefte Datei darf nicht gelesen werden')
    monkeypatch.setattr(uebernahme, '_git', git)
    assert uebernahme.main() == 1


KOPF = 'name,feld,wert,quelle\n'
ALT_K = KOPF + 'A,careers_url,https://karriere.example.com/,Hand\n'
NEU_Z = ('B,careers_url,https://boards.greenhouse.io/beispiel,"ATS-Mandantenliste (CC BY 4.0)"\n'
         'B,ats_typ,greenhouse,Quelle\nB,ats_id,beispiel,Quelle\nB,website,https://beispiel.example,Quelle\n')
KORR = ['data/firmen_korrekturen.csv']


def korr(alt=ALT_K, neu=ALT_K + NEU_Z):
    return gruende(KORR, [firma('A')], [firma('A'), firma('B')], (alt, neu))


def test_angehaengte_korrekturzeilen_werden_uebernommen():
    assert korr() == []
    assert korr(alt='', neu=KOPF + NEU_Z) == []  # Datei ist neu
    assert korr(neu=ALT_K.replace('\n', '\r\n') + NEU_Z) == []  # Zeilenenden egal


@pytest.mark.parametrize('neu', [
    KOPF + NEU_Z,                                                            # vorhandene Zeile entfernt
    ALT_K.replace('Hand', 'Fremd') + NEU_Z,                                  # vorhandene Zeile verändert
    ALT_K,                                                                   # nichts angehängt
    ALT_K + 'C,careers_url,https://x.example/,Q\n',                          # Firma unbekannt
    ALT_K + 'B,notiz,irgendwas,Q\n',                                         # Feld nicht erlaubt
    ALT_K + 'B,careers_url,https://127.0.0.1/,Q\n',                          # interne Adresse
    ALT_K + 'B,website,https://www.stepstone.de/,Q\n',                       # Jobportal
    ALT_K + 'B,careers_url,https://x.example/,\n',                           # ohne Quelle
    ALT_K + 'B,ats_typ,greenhouse,Q\n',                                      # ats_id fehlt
    ALT_K + 'B,ats_typ,workday,Q\nB,ats_id,beispiel,Q\n',                    # ATS nicht erlaubt
    ALT_K + 'B,ats_typ,greenhouse,Q\nB,ats_id,../fremd,Q\n',                 # unsichere Kennung
    ALT_K + 'B,careers_url,https://x.example/\n',                            # zu wenige Spalten
])
def test_unsichere_korrekturen_halten_den_vorschlag_offen(neu):
    assert korr(neu=neu)


def test_korrekturen_ohne_text_und_andere_dateien():
    assert gruende(KORR, [firma('A')], [firma('A')])  # Text nicht übergeben
    assert korr() == [] and gruende(KORR + ['scraper/run.py'], [firma('A')], [firma('A'), firma('B')], (ALT_K, ALT_K + NEU_Z))


def test_cli_liest_korrekturen_aus_git(monkeypatch):
    from scraper import uebernahme
    companies = 'name,aktiv,careers_url,ats_typ,ats_id\nB,nein,,,\n'
    def git(*args, kandidat='.'):
        if args[0] == 'diff':
            return 'data/firmen_korrekturen.csv\0'
        if args[0] == 'ls-tree':
            return '100644 blob abc\tdata/firmen_korrekturen.csv\0'
        if args[1].endswith('firmen_korrekturen.csv'):
            return ALT_K if args[1].startswith('basis') else ALT_K + NEU_Z
        return companies
    monkeypatch.setattr(uebernahme, '_git', git)
    assert uebernahme.main('basis', 'k', 'kopf') == 0
    monkeypatch.setattr(uebernahme, '_git', lambda *a, **k: git(*a, **k).replace('beispiel', '../x') if a[0] == 'show' else git(*a, **k))
    assert uebernahme.main('basis', 'k', 'kopf') == 1

