from scraper import digest, db, telegram
import pytest


@pytest.fixture(autouse=True)
def keine_geerbte_workflow_kennung(monkeypatch):
    monkeypatch.delenv('GITHUB_RUN_ID',raising=False)
    monkeypatch.delenv('GITHUB_RUN_ATTEMPT',raising=False)
    monkeypatch.setattr(db,'digest_fenster',lambda owner,initial:{'ab':initial,'gesendet_ids':[]},raising=False)
    monkeypatch.setattr(db,'digest_erfolg',lambda owner,ids,ab:None,raising=False)


def job(name='A',titel='Datenanalyst',id='A:1'):
    return dict(unternehmen=name,titel=titel,id=id)


def test_wortanfang_statt_beliebiger_teilzeichenfolge():
    assert digest.passt(job(),set(),['Daten'])
    assert not digest.passt(job(),set(),['Data','analyst'])
    assert digest.passt(job(titel='C++ Entwickler'),set(),['C++'])
    assert digest.passt(job(),{'A'},[])


def test_text_zwanzig_eintraege_rest_und_url_kodierung():
    text=digest.text([job(id='A/ B:1')]*25,3,'https://example.invalid/')
    assert text.count('Datenanalyst')==20
    assert '8 weitere neue Stellen' in text and 'seit=heute' not in text
    assert '/stellen/A%2F%20B%3A1' in text


def test_zwei_admins_nur_eigene_sichtbare_zeilen(monkeypatch):
    monkeypatch.setenv('SEITE_URL','https://example.invalid')
    monkeypatch.setattr(db,'letzte_laeufe',lambda n:[{'stand':'2026-11-21'},{'stand':'2026-11-20'}],raising=False)
    monkeypatch.setattr(db,'admin_ids',lambda:[{'user_id':'a','telegram_chat_id':'chat-a'},{'user_id':'b','telegram_chat_id':'chat-b'},{'user_id':'c','telegram_chat_id':None}],raising=False)
    monkeypatch.setattr(db,'neue_stellen_seit',lambda d:[job('A'),job('B'),job('Geheim')],raising=False)
    monkeypatch.setattr(db,'sichtbare_firmen',lambda owner:{owner.upper()},raising=False)
    monkeypatch.setattr(db,'wunsch_und_stichwoerter',lambda owner:({owner.upper()},[]),raising=False)
    sends=[]
    monkeypatch.setattr(telegram,'sende',lambda text,**kw:sends.append((text,kw)) or True)
    assert digest.main('2026-11-21')==0
    assert len(sends)==2
    assert [s[1]['chat'] for s in sends]==['chat-a','chat-b']
    assert 'A –' in sends[0][0] and 'B –' not in sends[0][0]
    assert all('Geheim' not in s[0] for s in sends)
    assert all('weitere' not in s[0] for s in sends)  # private Fremdstellen auch nicht mitzählen


def test_versandfehler_und_fehlender_chat_verlieren_keinen_vortag(monkeypatch):
    monkeypatch.setenv('SEITE_URL','https://example.invalid')
    tag=['2026-11-21']; chats=[None]; nachrichten=[]; fenster={}; delivered=set()
    monkeypatch.setattr(db,'letzte_laeufe',lambda n:[{'stand':tag[0]},{'stand':'2026-11-20' if tag[0]=='2026-11-21' else '2026-11-21'}])
    monkeypatch.setattr(db,'admin_ids',lambda:[{'user_id':'a','telegram_chat_id':chats[0]}])
    def seed(owner,initial):
        fenster.setdefault(owner,initial)
        return {'ab':fenster[owner],'gesendet_ids':list(delivered)}
    monkeypatch.setattr(db,'digest_fenster',seed)
    monkeypatch.setattr(db,'neue_stellen_seit',lambda ab:[job('A',id='Tag1')] if ab<'2026-11-21' else [])
    monkeypatch.setattr(db,'sichtbare_firmen',lambda owner:{'A'})
    monkeypatch.setattr(db,'wunsch_und_stichwoerter',lambda owner:({'A'},[]))
    monkeypatch.setattr(telegram,'sende',lambda text,**kw:nachrichten.append(text) or False)
    monkeypatch.setattr(db,'digest_erfolg',lambda *a:pytest.fail('Fehlschlag darf keinen Versand bestätigen'))
    digest.main(tag[0]);assert fenster['a']=='2026-11-20' and not nachrichten
    chats[0]='chat-a';digest.main(tag[0]);assert len(nachrichten)==1
    tag[0]='2026-11-22';digest.main(tag[0]);assert len(nachrichten)==2 and 'Tag1' in nachrichten[-1]


def test_zwei_laeufe_am_selben_tag_senden_nur_neue_ids(monkeypatch):
    monkeypatch.setenv('SEITE_URL','https://example.invalid')
    monkeypatch.setattr(db,'letzte_laeufe',lambda n:[{'stand':'2026-11-21'},{'stand':'2026-11-20'}])
    monkeypatch.setattr(db,'admin_ids',lambda:[{'user_id':'a','telegram_chat_id':'chat-a'}])
    geliefert=set();jobs=[job('A',id='eins')];gesendet=[]
    monkeypatch.setattr(db,'digest_fenster',lambda owner,initial:{'ab':'2026-11-20','gesendet_ids':list(geliefert)})
    monkeypatch.setattr(db,'digest_erfolg',lambda owner,ids,ab:geliefert.update(ids))
    monkeypatch.setattr(db,'neue_stellen_seit',lambda ab:jobs)
    monkeypatch.setattr(db,'sichtbare_firmen',lambda owner:{'A'})
    monkeypatch.setattr(db,'wunsch_und_stichwoerter',lambda owner:({'A'},[]))
    monkeypatch.setattr(telegram,'sende',lambda text,**kw:gesendet.append(text) or True)
    digest.main('2026-11-21');jobs.append(job('A',id='zwei'));digest.main('2026-11-21')
    assert len(gesendet)==2 and '/stellen/eins' not in gesendet[1] and '/stellen/zwei' in gesendet[1]


def test_alter_fehlgeschlagener_lauf_keine_veraltete_nachricht(monkeypatch):
    monkeypatch.setenv('SEITE_URL','https://example.invalid')
    monkeypatch.setattr(db,'letzte_laeufe',lambda n:[{'stand':'2026-11-20'}],raising=False)
    monkeypatch.setattr(db,'admin_ids',lambda:[],raising=False)
    monkeypatch.setattr(telegram,'sende',lambda *a,**kw:(_ for _ in ()).throw(AssertionError('Versand verboten')))
    assert digest.main('2026-11-21')==0


def test_keine_admins_oder_keine_neuen_stellen_keine_nachricht(monkeypatch):
    monkeypatch.setenv('SEITE_URL','https://example.invalid')
    monkeypatch.setattr(db,'letzte_laeufe',lambda n:[{'stand':'2026-11-21'}],raising=False)
    monkeypatch.setattr(db,'admin_ids',lambda:[],raising=False)
    monkeypatch.setattr(telegram,'sende',lambda *a,**kw:(_ for _ in ()).throw(AssertionError('Versand verboten')))
    assert digest.main('2026-11-21')==0


def test_fehlgeschlagene_wiederholung_am_selben_tag_nutzt_nie_altbericht(monkeypatch):
    monkeypatch.setenv('SEITE_URL','https://example.invalid')
    monkeypatch.setenv('GITHUB_RUN_ID','lauf-neu')
    monkeypatch.setenv('GITHUB_RUN_ATTEMPT','2')
    b={'stand':'2026-11-21','workflow_lauf':{'id':'lauf-neu','versuch':'1'}}
    monkeypatch.setattr(db,'letzte_laeufe',lambda n:[b])
    monkeypatch.setattr(db,'admin_ids',lambda:pytest.fail('Alter Bericht wurde weiterverarbeitet'))
    assert digest.main('2026-11-21')==0
    b['workflow_lauf']={'id':'lauf-alt','versuch':'2'}
    assert digest.main('2026-11-21')==0


def test_lauf_ueber_mitternacht_sendet_mit_stand_des_vortags(monkeypatch):
    # Review 14.12. Finding 4: auf GitHub zählt die Laufkennung, nicht das Kalenderdatum des Digest-Schritts
    monkeypatch.setenv('SEITE_URL','https://example.invalid')
    monkeypatch.setenv('GITHUB_RUN_ID','lauf-1')
    monkeypatch.setenv('GITHUB_RUN_ATTEMPT','1')
    monkeypatch.setattr(db,'letzte_laeufe',lambda n:[{'stand':'2026-11-20','workflow_lauf':{'id':'lauf-1','versuch':'1'}},{'stand':'2026-11-19'}])
    monkeypatch.setattr(db,'admin_ids',lambda:[{'user_id':'a','telegram_chat_id':'chat-a'}])
    fenster=[]
    monkeypatch.setattr(db,'digest_fenster',lambda owner,initial:fenster.append(initial) or {'ab':'2026-11-19','gesendet_ids':[]})
    monkeypatch.setattr(db,'digest_erfolg',lambda owner,ids,ab:None)
    monkeypatch.setattr(db,'neue_stellen_seit',lambda ab:[job('A',id='eins')])
    monkeypatch.setattr(db,'sichtbare_firmen',lambda owner:{'A'})
    monkeypatch.setattr(db,'wunsch_und_stichwoerter',lambda owner:({'A'},[]))
    gesendet=[]
    monkeypatch.setattr(telegram,'sende',lambda text,**kw:gesendet.append(text) or True)
    assert digest.main('2026-11-21')==0
    assert len(gesendet)==1 and fenster==['2026-11-19']  # Vortag relativ zum Laufstand 20.11., nicht zum 21.11.


def test_lade_suchen_fehlt_kaputt_teilweise(tmp_path):
    def datei(inhalt):
        p = tmp_path / 'x.json'
        p.write_text(inhalt, encoding='utf-8', newline='\n')
        return str(p)
    assert digest.lade_suchen(None) == {}
    assert digest.lade_suchen(str(tmp_path / 'fehlt.json')) == {}
    assert digest.lade_suchen(datei('{')) == {}
    assert digest.lade_suchen(datei('[]')) == {}
    assert digest.lade_suchen(datei('{"o":[]}')) == {'o': []}
    ok = {'name': 'X', 'adresse': '/stellen', 'ids': ['A:1']}
    assert digest.lade_suchen(datei('{"a":[{"name":"X","adresse":"/stellen","ids":["A:1"]},{"name":3}]}')) == {'a': [ok]}


def _eigene(ids):
    return {i: dict(id=i, unternehmen='A', titel='T' + i) for i in ids}


def test_suchen_abschnitt_grenzen_und_doppelte():
    ids1 = [f'A:{n}' for n in range(12)]
    ids2 = ids1[8:12] + [f'B:{n}' for n in range(8)]
    suchen = [{'name': 'Erste', 'adresse': '/stellen?q=Data', 'ids': ids1},
              {'name': 'Zweite', 'adresse': '/stellen?q=X', 'ids': ids2}]
    t, gezeigt = digest.suchen_text(suchen, _eigene(ids1 + ids2), 'https://example.invalid/')
    assert 'Suche „Erste“: 10 von 12 neu' in t and 'Suche „Zweite“: 10 neu' in t
    assert 'Zur Suche: https://example.invalid/stellen?q=Data' in t
    assert len(gezeigt) == len(set(gezeigt)) == 20
    assert t.count('/stellen/A%3A8') == 1 and t.count('/stellen/A%3A10') == 1


def test_fremde_id_nie_gezeigt():
    s = [{'name': 'E', 'adresse': '/stellen', 'ids': ['Geheim:1', 'A:1']}]
    t, gezeigt = digest.suchen_text(s, _eigene(['A:1']), 'https://example.invalid')
    assert 'Geheim' not in t and gezeigt == ['A:1']


def _admin_lauf(monkeypatch, eigene, erfolge):
    monkeypatch.setenv('SEITE_URL', 'https://example.invalid')
    monkeypatch.setattr(db, 'letzte_laeufe', lambda n: [{'stand': '2026-11-21'}, {'stand': '2026-11-20'}])
    monkeypatch.setattr(db, 'admin_ids', lambda: [{'user_id': 'a', 'telegram_chat_id': 'chat-a'}])
    monkeypatch.setattr(db, 'neue_stellen_seit', lambda ab: eigene)
    monkeypatch.setattr(db, 'sichtbare_firmen', lambda owner: {'A', 'W'})
    monkeypatch.setattr(db, 'wunsch_und_stichwoerter', lambda owner: ({'W'}, []))
    monkeypatch.setattr(db, 'digest_erfolg', lambda owner, ids, ab: erfolge.append((set(ids), ab)))
    monkeypatch.setattr(db, 'erinnerungs_daten', lambda owner: (None, []))  # keine Erinnerungen fällig
    gesendet = []
    monkeypatch.setattr(telegram, 'sende', lambda text, **kw: gesendet.append(text) or True)
    return gesendet


def test_main_suchen_vor_wunsch_und_geliefert(monkeypatch, tmp_path):
    eigene = [dict(id='A:1', unternehmen='A', titel='Eins', ki_version=1),
              dict(id='A:2', unternehmen='W', titel='Zwei', ki_version=None),
              dict(id='A:3', unternehmen='A', titel='Drei', ki_version=None),
              dict(id='A:4', unternehmen='A', titel='Vier', ki_version=1),
              dict(id='A:5', unternehmen='A', titel='Vier', ki_version=None, dublette_von='A:4')]  # Dublette: wird nie bewertet, gilt trotzdem sofort als gemeldet
    erfolge = []
    gesendet = _admin_lauf(monkeypatch, eigene, erfolge)
    p = tmp_path / 's.json'
    p.write_text('{"a":[{"name":"S","adresse":"/stellen?q=1","ids":["A:1"]}]}', encoding='utf-8', newline='\n')
    monkeypatch.setenv('SUCHEN_TREFFER', str(p))
    digest.main('2026-11-21')
    t = gesendet[0]
    assert t.index('Suche „S“') < t.index('Wunschfirmen und Stichwörter') < t.index('/stellen/A%3A2')
    assert t.count('/stellen/A%3A1') == 1 and '3 weitere neue Stellen' in t
    assert erfolge == [({'A:1', 'A:2', 'A:4', 'A:5'}, '2026-11-18')]


def test_main_ohne_datei_wie_bisher(monkeypatch):
    erfolge = []
    gesendet = _admin_lauf(monkeypatch, [dict(id='W:1', unternehmen='W', titel='T')], erfolge)
    monkeypatch.delenv('SUCHEN_TREFFER', raising=False)
    digest.main('2026-11-21')
    assert 'Suche' not in gesendet[0] and 'Wunschfirmen' not in gesendet[0]
    assert erfolge == [({'W:1'}, '2026-11-18')]


def test_main_stelle_in_suche_und_wunschfirma_nur_einmal(monkeypatch, tmp_path):
    eigene = [dict(id='W:1', unternehmen='W', titel='Eins', ki_version=None),
              dict(id='W:2', unternehmen='W', titel='Zwei', ki_version=None)]
    erfolge = []
    gesendet = _admin_lauf(monkeypatch, eigene, erfolge)
    geliefert = set()
    monkeypatch.setattr(db, 'digest_erfolg', lambda owner, ids, ab: geliefert.update(ids))
    monkeypatch.setattr(db, 'digest_fenster', lambda owner, initial: {'ab': initial, 'gesendet_ids': list(geliefert)})
    p = tmp_path / 's.json'
    p.write_text('{"a":[{"name":"S","adresse":"/stellen?q=1","ids":["W:1"]},{"name":"T","adresse":"/stellen?q=2","ids":["W:1"]}]}', encoding='utf-8', newline='\n')
    monkeypatch.setenv('SUCHEN_TREFFER', str(p))
    digest.main('2026-11-21')
    t = gesendet[0]
    assert t.count('/stellen/W%3A1') == 1 and t.count('/stellen/W%3A2') == 1
    assert t.index('/stellen/W%3A1') < t.index('Wunschfirmen und Stichwörter') < t.index('/stellen/W%3A2')
    assert 'W:1' in geliefert
    digest.main('2026-11-21')  # nächster Lauf: nichts mehr offen, nichts erneut
    assert len(gesendet) == 1
