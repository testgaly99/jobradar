"""Schritt 1 der Mandantenliste: Messung ohne Schreiben. Alle Namen erfunden, kein Netz."""
import csv
from types import SimpleNamespace

import pytest

from scraper import mandanten as m
from scraper.ranglisten_holen import schreibe_firmen

FIRMA = {'name': 'Beispiel GmbH', 'website': 'https://beispiel.example', 'status': 'offen',
         'status_grund': 'Karriereseite nicht gefunden', 'gruppe': 'oeffentlich'}
BOARD = dict(ats='greenhouse', ats_id='beispiel', url='https://boards.greenhouse.io/beispiel')
STELLE = {'titel': 'Softwareentwickler', 'ort': 'Berlin', 'remote': False, 'url': 'https://beispiel.example/jobs/1'}


def seiten(**s):
    """Fake für http.hole: bekannte Adressen liefern Text, alles andere ist ein Netzfehler."""
    def holen(url):
        if url not in s:
            raise OSError('kein Netz')
        return SimpleNamespace(text=s[url], url=url)
    return holen


def adapter(stellen=(STELLE,)):
    return {k: (lambda i, st=list(stellen): st) for k in m.UNTERSTUETZT}


def stufe(firma=FIRMA, board=BOARD, belegt=None, holen=None, stellen=(STELLE,)):
    return m.einstufen(firma, board, belegt or {}, holen or seiten(), adapter(stellen))


def test_schluessel():
    assert m.schluessel('Müller & Söhne GmbH') == m.schluessel('Mueller & Soehne AG') == 'muellersoehne'
    assert m.schluessel('Beispiel Group') == m.schluessel('beispiel') == 'beispiel'
    assert m.schluessel('Abc GmbH') is None and m.schluessel('Jobs') is None and m.schluessel('Global') is None
    assert m.schluessel('my-firma'.replace('-', ' ')) == 'myfirma'


@pytest.mark.parametrize('ats,slug', [('greenhouse', '../x'), ('greenhouse', 'a/jobs/1'), ('ashby', 'a?b'), ('ashby', 'a#b'),
                                      ('personio', 'A'), ('personio', 'a.evil.example'), ('recruitee', 'a.evil.example'),
                                      ('recruitee', 'a/b'), ('recruitee', ''), ('greenhouse', 'x@evil.example'), ('lever', 'x')])
def test_ungueltiger_slug_wird_nie_zur_adresse(ats, slug):
    assert m.baue_board(ats, slug) is None


def test_gueltige_boards_gebaut():
    assert m.baue_board('greenhouse', 'beispiel')['url'] == 'https://boards.greenhouse.io/beispiel'
    assert m.baue_board('ashby', 'beispiel')['url'] == 'https://jobs.ashbyhq.com/beispiel'
    assert m.baue_board('personio', 'bsp-ag') == dict(ats='personio', ats_id='bsp-ag', url='https://bsp-ag.jobs.personio.de')
    assert m.baue_board('recruitee', 'bsp')['ats_id'] == 'bsp.recruitee.com'


def liste(tmp_path, zeilen, kopf='ats,slug,company_name,open_jobs,board_url,api_url'):
    p = tmp_path / 'boards.csv'
    p.write_text(kopf + '\n' + '\n'.join(zeilen) + '\n', encoding='utf-8')
    return p


def test_liste_laden_und_ablehnen(tmp_path, monkeypatch):
    p = liste(tmp_path, ['greenhouse,beispiel,Beispiel Inc.,3,https://evil.example/x,https://evil.example/y',
                         'greenhouse,../x,Boese,1,,', 'smartrecruiters,sr,Beispiel SR,1,,'])
    index, zeilen, unterstuetzt = m.lade_liste(p)
    assert (zeilen, unterstuetzt) == (3, 1)
    assert [b['url'] for b in index['beispiel'] if b['ats_id']] == ['https://boards.greenhouse.io/beispiel']  # board_url der Liste ignoriert
    assert any(b['ats'] == 'smartrecruiters' and not b['ats_id'] for b in index['beispielsr'])
    assert 'boese' not in index
    with pytest.raises(ValueError):
        m.lade_liste(liste(tmp_path, ['a,b'], kopf='ats,slug'))
    monkeypatch.setattr(m, 'MAX_BYTES', 10)
    with pytest.raises(ValueError):
        m.lade_liste(p)


def test_treffer_mit_beleg_auf_firmendomain():
    holen = seiten(**{BOARD['url']: '<a href="https://www.beispiel.example/">Website</a>'})
    assert stufe(holen=holen) == ('treffer', '', False)
    # Beleg nur aus den Stellenadressen des Adapters
    assert stufe(holen=seiten()) == ('treffer', '', False)


def test_kein_beleg_ist_sichtpruefung():
    assert stufe(stellen=({**STELLE, 'url': 'https://fremd.example/j/1'},)) == ('sichtpruefung', 'kein_beleg', False)


def test_fremdes_impressum_verworfen_ohne_probe():
    holen = seiten(**{BOARD['url']: '<a href="https://namensvetter.example/impressum">Impressum</a>'})
    aufgerufen = []
    ad = {k: (lambda i: aufgerufen.append(i) or [STELLE]) for k in m.UNTERSTUETZT}
    assert m.einstufen(FIRMA, BOARD, {}, holen, ad) == ('verworfen', 'fremdes_impressum', False)
    assert not aufgerufen


def test_probe_ohne_de_stellen_oder_fehler_verworfen():
    assert stufe(stellen=({**STELLE, 'ort': 'Paris'},))[:2] == ('verworfen', 'probe_keine_de_stellen')
    def kaputt(i):
        raise OSError('x')
    assert m.einstufen(FIRMA, BOARD, {}, seiten(), {'greenhouse': kaputt})[:2] == ('verworfen', 'probe_fehler')


def test_halter_konflikt():
    assert stufe(belegt={('greenhouse', 'beispiel'): 'Andere AG'})[:2] == ('verworfen', 'schon_vergeben')
    assert stufe(belegt={('greenhouse', 'beispiel'): FIRMA['name']})[0] == 'treffer'


OHNE = {**FIRMA, 'website': ''}
STELLE_FREMD = {**STELLE, 'url': 'https://www.firma-x.example/karriere/1'}


def test_ohne_website_name_im_impressum_zwei_seiten():
    holen = seiten(**{BOARD['url']: '<a href="https://firma-x.example/karriere">Zur Website</a>',
                      'https://firma-x.example/karriere': '<a href="/impressum">Impressum</a>',
                      'https://firma-x.example/impressum': '<p>Beispiel GmbH, Musterweg 1</p>'})
    assert stufe(OHNE, holen=holen, stellen=(STELLE_FREMD,)) == ('treffer', '', True)


def test_ohne_website_namensvetter_und_mehrdeutige_domain():
    holen = seiten(**{BOARD['url']: '<a href="https://firma-x.example/impressum">Impressum</a>',
                      'https://firma-x.example/impressum': '<p>Anderes Unternehmen KG</p>'})
    assert stufe(OHNE, holen=holen, stellen=(STELLE_FREMD,)) == ('sichtpruefung', 'name_nicht_belegt', True)
    zwei = seiten(**{BOARD['url']: '<a href="https://firma-y.example/">Y</a>'})
    assert stufe(OHNE, holen=zwei, stellen=(STELLE_FREMD,)) == ('sichtpruefung', 'mehrere_domains', True)
    assert stufe(OHNE, stellen=({**STELLE, 'url': ''},)) == ('sichtpruefung', 'keine_domain', True)


def test_ohne_website_hoechstens_zwei_seiten():
    abgerufen = []
    def holen(url):
        abgerufen.append(url)
        if url == BOARD['url']:
            return SimpleNamespace(text='<a href="https://firma-x.example/a">x</a>', url=url)
        return SimpleNamespace(text='<a href="/impressum-' + str(len(abgerufen)) + '/impressum">I</a>', url=url)
    stufe(OHNE, holen=holen, stellen=(STELLE_FREMD,))
    assert len(abgerufen) <= 3  # Board + höchstens zwei Seiten der Firmendomain


# ---- Gesamtlauf -------------------------------------------------------------

def umgebung(tmp_path, oeffentlich, privat=(), liste_zeilen=()):
    schreibe_firmen(tmp_path / 'companies.csv', oeffentlich)
    pfad = tmp_path / 'firmen_korrekturen.csv'
    pfad.write_text('name,feld,wert,quelle\nHat Korrektur AG,careers_url,https://hk.example/jobs,Hand\n', encoding='utf-8')

    def verboten(*a, **k):
        raise AssertionError('Schreibzugriff im Modus messen')
    db = SimpleNamespace(db_firmen=lambda: list(privat), firmen_diagnosen=lambda: {},
                         oeffentliche_firmennamen=lambda: {f['name'] for f in oeffentlich},
                         setze_einrichtung=verboten, speichere_suchstand=verboten, setze_diagnose=verboten,
                         loesche_diagnose=verboten, sync_companies=verboten)
    return pfad, db, liste(tmp_path, liste_zeilen)


def firma(name, **k):
    return {'name': name, 'website': 'https://beispiel.example', 'status': 'offen', 'status_grund': '', **k}


def lauf(tmp_path, oeffentlich, privat, zeilen, holen=None):
    pfad, db, l = umgebung(tmp_path, oeffentlich, privat, zeilen)
    vorher = {p.name: p.read_bytes() for p in tmp_path.glob('*.csv')}
    rc = m.main('messen', l, db=db, korrektur_pfad=pfad, holen=holen or seiten(), identitaeten=lambda n: {}, adapter=adapter())
    assert {p.name: p.read_bytes() for p in tmp_path.glob('*.csv') if p.name != 'boards.csv'} == {k: v for k, v in vorher.items() if k != 'boards.csv'}
    return rc


def test_messen_nur_offene_und_vier_ats_ohne_private_namen(tmp_path, capsys):
    oeff = [firma('Beispiel GmbH'), firma('Aktiv Beispielfirma AG', status='aktiv', ats_typ='ashby', ats_id='aktiv-bsp'),
            firma('Hat Korrektur AG')]
    privat = [firma('Geheim Privatfirma GmbH', website='https://geheim.example')]
    zeilen = ['greenhouse,beispiel,Beispiel Inc.,1,,', 'greenhouse,geheimprivatfirma,Geheim Privatfirma,1,,',
              'smartrecruiters,bspsr,Beispiel,1,,', 'ashby,hat-korrektur,Hat Korrektur,1,,',
              'ashby,aktiv-bsp,Aktiv Beispielfirma,1,,', 'ashby,aktiv-anders,Aktiv Beispielfirma,1,,']
    assert lauf(tmp_path, oeff, privat, zeilen) == 0
    out = capsys.readouterr().out
    assert 'Geheim' not in out and 'geheim' not in out
    assert '- Beispiel GmbH -> https://boards.greenhouse.io/beispiel (treffer)' in out
    assert 'Hat Korrektur' not in out and 'greenhouse: Kandidaten 1' in out
    assert 'smartrecruiters' not in out.replace('nur anderes ATS', '')
    assert 'privat: offene Firmen 1' in out and 'oeffentlich: offene Firmen 1' in out
    # Kalibrierung: aktive Firma hat Namenstreffer auf eigenes und fremdes Board; Gegenprobe läuft am fremden
    assert 'Kalibrierung: aktive Firmen mit Board 1, Namenstreffer 1, davon auf fremdes Board (Fehltreffer) 1' in out
    assert 'fälschlich Treffer 1' in out  # Beispielseite belegt per Stellen-URL: genau das soll die Messung zeigen


def test_messen_mehrdeutig_und_privat_nur_zahlen(tmp_path, capsys):
    oeff = [firma('Beispiel GmbH')]
    zeilen = ['greenhouse,beispiel,Beispiel,1,,', 'ashby,beispiel,Beispiel,1,,']
    assert lauf(tmp_path, oeff, [], zeilen) == 0
    out = capsys.readouterr().out
    assert 'greenhouse: Kandidaten 1, sichtpruefung:mehrdeutig 1' in out and 'ashby: Kandidaten 1, sichtpruefung:mehrdeutig 1' in out


def test_website_nur_fuer_namen_mit_listentreffer(tmp_path, capsys):
    # Messlauf 48017415258 (08.12.): Wikidata für alle ~660 Firmen ohne Website lief in die 60-Minuten-Grenze.
    oeff = [firma('Ohne Treffer GmbH', website=''), firma('Beispiel GmbH', website=''), firma('Nur Anderes AG', website='')]
    zeilen = ['greenhouse,beispiel,Beispiel Inc.,1,,', 'smartrecruiters,nuranderes,Nur Anderes,1,,']
    pfad, db, l = umgebung(tmp_path, oeff, [], zeilen)
    gefragt = []
    assert m.main('messen', l, db=db, korrektur_pfad=pfad, holen=seiten(),
                  identitaeten=lambda namen: gefragt.extend(namen) or {}, adapter=adapter()) == 0
    assert gefragt == ['Beispiel GmbH']
    assert 'Mandantenliste: Website nachschlagen für 1 Firmen' in capsys.readouterr().out


def test_modus_und_fehler(tmp_path, capsys):
    with pytest.raises(ValueError):
        m.main('oeffentlich', 'x')
    assert m.main('messen', tmp_path / 'fehlt.csv', db=None) == 1
    assert 'fehlgeschlagen' in capsys.readouterr().out
