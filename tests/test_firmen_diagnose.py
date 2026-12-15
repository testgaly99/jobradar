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
    ('<script>url="https://[kaputt"</script>', None),
    ('<p>Unser Kunde nutzt https://boards.greenhouse.io/fremde</p>', None),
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
    monkeypatch.setattr(db, '_suchspalten', False)  # vor Migration 040: nur dann ist DELETE erlaubt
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


@pytest.mark.parametrize('oeffentlich', [True, False])
def test_bericht_behaelt_nur_oeffentliche_diagnose_ohne_neuen_abruf(tmp_path, monkeypatch, oeffentlich):
    from scraper.ranglisten_holen import schreibe_firmen
    schreibe_firmen(tmp_path / 'companies.csv', [{'name': 'Beispiel', 'website': 'https://beispiel.example', 'status': 'offen'}])
    monkeypatch.setattr(e, '_db_selbstheilung', lambda: None)
    monkeypatch.setattr(e, '_db_firmen', lambda *a, **k: [])
    monkeypatch.setattr(e, '_selbstheilung', lambda *a: False)
    monkeypatch.setattr(e, 'websites_ergaenzen', lambda *a: 0)
    monkeypatch.setattr(db, 'herkunft_da', lambda: True)
    monkeypatch.setattr(db, 'firmen_diagnosen', lambda: {'Beispiel': 'anbieter_avature', 'Privat': 'anbieter_workday'})
    monkeypatch.setattr(db, 'oeffentliche_firmennamen', lambda: {'Beispiel'} if oeffentlich else set(), raising=False)
    monkeypatch.setattr(db, 'suchstaende', lambda: {})
    e.lauf(tmp_path, budget_s=0)
    text = (tmp_path / 'karriereseite_nicht_gefunden.md').read_text(encoding='utf-8')
    assert ('anbieter_avature' in text) == oeffentlich
    assert 'Privat' not in text


def test_oeffentliche_namenskollision_darf_private_diagnose_nicht_aendern(monkeypatch):
    monkeypatch.setattr(db, 'herkunft_da', lambda: True)
    monkeypatch.setattr(db, 'oeffentliche_firmennamen', lambda: set(), raising=False)
    monkeypatch.setattr(db, 'setze_diagnose', lambda *a: pytest.fail('private Diagnose überschrieben'))
    e._diagnose_speichern({'name':'Beispiel','diagnose':'nur_javascript'}, oeffentlich=set())


def test_suchstand_und_oeffentliche_herkunft_db(monkeypatch):
    seen=[]
    def req(method,pfad,params=None,**kw):
        seen.append((method,pfad,params,kw))
        if pfad=='companies':
            assert params['herkunft']=='eq.datei'
            return [{'name':'Beispiel'}]
        return [{'name':'Beispiel','suche':{'gesperrte_hosts':['jobs.beispiel.de']}}]
    monkeypatch.setattr(db,'_req',req)
    monkeypatch.setattr(db,'_suchspalten',None)
    monkeypatch.setattr(db,'_diagnose',True)
    assert db.oeffentliche_firmennamen()=={'Beispiel'}
    assert db.suchstaende()['Beispiel']['gesperrte_hosts']==['jobs.beispiel.de']
    db.loesche_diagnose('Beispiel')
    assert seen[-1][0]=='PATCH' and seen[-1][3]['json']=={'diagnose':None}


def test_privater_statusfehler_darf_diagnose_nicht_loeschen(monkeypatch):
    import time
    monkeypatch.setattr(db,'db_firmen',lambda *a: [{'name':'Beispiel','website':''}])
    monkeypatch.setattr(db,'herkunft_da',lambda:True)
    monkeypatch.setattr(db,'suchstaende',lambda: {})
    monkeypatch.setattr(e,'websites_ergaenzen',lambda *a:0)
    def kaputt(*a):
        raise DatenbankFehler('PATCH','companies',409,'23505')
    monkeypatch.setattr(db,'setze_einrichtung',kaputt)
    monkeypatch.setattr(e,'_diagnose_speichern',lambda *a:pytest.fail('Diagnose trotz Fehler geändert'))
    assert e._db_firmen(time.monotonic(),1000,True)==[('Beispiel','Speichern fehlgeschlagen')]


def test_loesche_diagnose_loescht_nie_die_zeile_ohne_vorheriges_suchstaende(monkeypatch):
    # M4: Sperrhosts/Suchstand stehen in derselben Zeile; ohne vorherige Prüfung der Spalte darf nicht gelöscht werden.
    aufrufe = []
    monkeypatch.setattr(db, '_diagnose', True)
    monkeypatch.setattr(db, '_suchspalten', None)
    monkeypatch.setattr(db, '_req', lambda m, p, **k: aufrufe.append((m, k.get('json'))) or [])
    db.loesche_diagnose('Beispiel')
    assert ('DELETE', None) not in aufrufe and aufrufe[-1] == ('PATCH', {'diagnose': None})


def test_einrichtung_faengt_diagnosefehler_je_firma(monkeypatch):
    # M5: ein 4xx beim Diagnose-Schreiben einer Firma bricht die übrigen nicht ab (still, keine Firmennamen im Log).
    ok = []
    def setze(name, code):
        if name == 'Erste':
            raise DatenbankFehler('POST', 'firmen_diagnose', 409, '23503')
        ok.append(name)
    monkeypatch.setattr(db, 'herkunft_da', lambda: True)
    monkeypatch.setattr(db, 'setze_diagnose', setze)
    for n in ('Erste', 'Zweite'):
        e._diagnose_speichern({'name': n, 'status': 'offen', 'diagnose': 'nur_javascript'})
    assert ok == ['Zweite']


@pytest.mark.parametrize('html,treffer', [
    ('<script>var a="https://beispiel.example/x"; dashboard keyboard onboarding</script>', False),
    ('<script>board = "https://beispiel.example/x"</script>', False),
    ('<script>var j="https://boards.greenhouse.io/beispiel"</script>', True),
    ('<script>var j="https://jobs.ashbyhq.com/beispiel"</script>', True),
    ('<script>var j="https://beispiel.recruitee.com/"</script>', True),
])
def test_quelltext_adressen_board_nur_ats_muster(html, treffer):
    assert bool(e._quelltext_adressen(html)) == treffer

def test_wikidata_fragt_erfolglose_nur_reihum(monkeypatch):
    # 09.12.: 594 von 606 privaten Firmen ohne Website waren schon „keine Website bekannt“; jede Woche alle neu = 149 min.
    import time
    from datetime import date
    namen = [f'Firma {i}' for i in range(40)]
    monkeypatch.setattr(db, 'db_firmen', lambda *a: [{'name': 'Neu', 'website': '', 'status_grund': ''}] +
                        [{'name': n, 'website': '', 'status_grund': 'keine Website bekannt'} for n in namen])
    monkeypatch.setattr(db, 'herkunft_da', lambda: False)
    gefragt = []
    monkeypatch.setattr(e, 'websites_ergaenzen', lambda firmen, finden=None, phase=None: gefragt.append([f['name'] for f in firmen]) or 0)
    monkeypatch.setattr(e, 'richte_ein', lambda f: {'name': f['name'], 'status': 'offen'})
    monkeypatch.setattr(db, 'setze_einrichtung', lambda *a: None)
    monkeypatch.setattr(e, '_diagnose_speichern', lambda *a: None)
    wochen = []
    for heute in (date(2026, 12, 7), date(2026, 12, 14), date(2026, 12, 21), date(2026, 12, 28)):
        gefragt.clear()
        e._db_firmen(time.monotonic(), 1000, False, heute=heute)
        assert 'Neu' in gefragt[0] and 5 <= len(gefragt[0]) - 1 <= 16  # ~ein Viertel der 40
        wochen.append(set(gefragt[0]) - {'Neu'})
    assert set().union(*wochen) == set(namen) and sum(map(len, wochen)) == len(namen)  # in 4 Wochen jede genau einmal


def test_privater_durchgang_startet_nach_verbrauchtem_budget_nicht(monkeypatch):
    # 06.12.: sonntags lief die Wikidata-Ergänzung aller privaten Firmen nach Minute 284 ohne Zeitprüfung -> 300-min-Abbruch.
    import time
    monkeypatch.setattr(db,'db_firmen',lambda *a: pytest.fail('privater Durchgang trotz verbrauchtem Budget'))
    monkeypatch.setattr(e,'websites_ergaenzen',lambda *a: pytest.fail('Wikidata-Ergänzung trotz verbrauchtem Budget'))
    assert e._db_firmen(time.monotonic()-1000,1000,False)==[]
