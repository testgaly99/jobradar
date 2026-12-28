import pytest

from scraper import db, run
from scraper.fehler import DatenbankFehler
from scraper.bestand_umziehen import umziehen
from scraper.ranglisten_holen import schreibe_firmen
from scraper.companies import lade_unternehmen
from tests.test_run import firma, stelle, aufbau


def test_verwaiste_private_firma_wird_auch_nicht_neu_eingerichtet(tmp_path,monkeypatch):
    from scraper import einrichtung
    schreibe_firmen(tmp_path/'companies.csv',[])
    monkeypatch.setattr(db,'db_firmen',lambda status=None:[dict(firma('Verwaist'),status='offen',fuer_alle=False,nutzer=0)])
    monkeypatch.setattr(db,'herkunft_da',lambda:False)  # sonst echter DB-Aufruf (SUPABASE_URL)
    monkeypatch.setattr(einrichtung,'richte_ein',lambda f:pytest.fail('Verwaiste Firma abgerufen'))
    monkeypatch.setattr(db,'setze_einrichtung',lambda *a:pytest.fail('Verwaiste Firma verändert'))
    einrichtung.lauf(tmp_path,mit_db=True)


def test_privater_abruf_nur_bei_verbleibendem_nutzer_ohne_inhalte_im_bericht(aufbau, monkeypatch, capsys):
    d, tabellen = aufbau([firma('Datei')], {'fake': lambda *a, **kw: [stelle('1')]})
    private = [dict(firma('Vertraulich'),status='aktiv',herkunft='nutzer',fuer_alle=False,nutzer=1),
               dict(firma('Verwaist'),status='aktiv',herkunft='nutzer',fuer_alle=False,nutzer=0)]
    monkeypatch.setattr(db,'db_firmen',lambda status=None:private)
    b = run.lauf('2026-11-20',d)
    assert 'Vertraulich:1' in tabellen['jobs'] and 'Verwaist:1' not in tabellen['jobs']
    for text in [str(b),str(tabellen['laeufe']),(d/'bericht.md').read_text(encoding='utf-8'),capsys.readouterr().out]:
        assert 'Vertraulich' not in text and 'Verwaist' not in text
    assert b['private_firmen'] == {'abgerufen':1,'fehler':0}


def test_oeffentlich_freigegebene_dbfirma_darf_bericht_erscheinen(aufbau,monkeypatch):
    d,t=aufbau([firma('Datei')],{'fake':lambda *a,**kw:[stelle('1')]})
    monkeypatch.setattr(db,'db_firmen',lambda status=None:[dict(firma('Freigegeben'),status='aktiv',fuer_alle=True,nutzer=0)])
    b=run.lauf('2026-11-20',d)
    assert any(z['name']=='Freigegeben' for z in b['firmen'])


def test_db_firmen_016_normalisiert_rpc_ergebnis(monkeypatch):
    monkeypatch.setattr(db,'herkunft_da',lambda:True)
    monkeypatch.setattr(db,'zusatzfirmen_da',lambda:True,raising=False)
    monkeypatch.setattr(db,'_req',lambda m,p,**kw:[{'name':'A','aktiv':True,'status':'aktiv','fuer_alle':False,'nutzer':2}])
    a=db.db_firmen('aktiv')[0]
    assert a['aktiv']=='ja' and a['nutzer']==2 and a['fuer_alle'] is False


def test_bestand_entfernt_csv_erst_nach_atomarem_erfolg(tmp_path,monkeypatch):
    bestand=[dict(firma('A'),quellen=['bestand']),dict(firma('B'),quellen=['bestand','dax'])]
    pfad=tmp_path/'companies.csv';schreibe_firmen(pfad,bestand)
    monkeypatch.setattr(db,'zusatzfirmen_da',lambda:True,raising=False)
    calls=[]
    monkeypatch.setattr(db,'privatisiere_bestand',lambda namen:calls.append(namen) or False,raising=False)
    assert umziehen(bestand,pfad)==bestand
    assert lade_unternehmen(pfad)[0]['name']=='A'
    monkeypatch.setattr(db,'privatisiere_bestand',lambda namen:True)
    result=umziehen(bestand,pfad)
    assert [f['name'] for f in result]==['B'] and result[0]['quellen']==['dax']
    assert [f['name'] for f in lade_unternehmen(pfad)]==['B']
    assert calls==[['A']]


def test_bestand_dbfehler_und_fehlende_migration_lassen_datei_unveraendert(tmp_path,monkeypatch):
    bestand=[dict(firma('A'),quellen=['bestand'])]
    p=tmp_path/'companies.csv';schreibe_firmen(p,bestand);vorher=p.read_bytes()
    monkeypatch.setattr(db,'zusatzfirmen_da',lambda:False,raising=False)
    monkeypatch.setattr(db,'privatisiere_bestand',lambda _:pytest.fail('Keine Migration'),raising=False)
    assert umziehen(bestand,p)==bestand and p.read_bytes()==vorher
    monkeypatch.setattr(db,'zusatzfirmen_da',lambda:True)
    def kaputt(_): raise RuntimeError('nicht ausgeben')
    monkeypatch.setattr(db,'privatisiere_bestand',kaputt)
    with pytest.raises(RuntimeError): umziehen(bestand,p)
    assert p.read_bytes()==vorher


def test_promotionsuebergang_ruft_gleiches_portal_nicht_doppelt_ab(aufbau,monkeypatch):
    calls=[]
    def adapter(kennung,**kw):
        calls.append(kennung); return [stelle('1')]
    d,t=aufbau([firma('Datei')],{'fake':adapter})
    monkeypatch.setattr(db,'db_firmen',lambda status=None:[dict(firma('Anderer Name'),ats_id='Datei',status='aktiv',fuer_alle=True,nutzer=1)])
    run.lauf('2026-11-20',d)
    assert calls==['Datei']


def test_source_promotion_nur_bei_exaktem_portal(monkeypatch):
    monkeypatch.setattr(db,'herkunft_da',lambda:True)
    monkeypatch.setattr(db,'firmen_quellen_da',lambda:True)
    monkeypatch.setattr(db,'zusatzfirmen_da',lambda:True)
    monkeypatch.setattr(db,'db_firmen',lambda status=None:[dict(firma('A'),herkunft='nutzer',fuer_alle=False,nutzer=1)])
    monkeypatch.setattr(db,'dateifirmen_portale',lambda:[])
    calls=[]
    monkeypatch.setattr(db,'_req',lambda *a,**kw:calls.append((a,kw)))
    assert db.sync_companies([firma('A')]) == []
    assert calls[0][1]['json']['p_firmen'][0]['fuer_alle'] is True
    # Anderes Portal: Dateizeile wird übersprungen, die private Firma bleibt unberührt.
    assert db.sync_companies([dict(firma('A'),ats_id='andere'), firma('B')]) == ['A']
    assert [z['name'] for z in calls[1][1]['json']['p_firmen']] == ['B']
    # Gleiches Portal unter zwei Dateinamen oder bei einer anders benannten DB-Firma: nur diese Zeilen überspringen.
    assert db.sync_companies([firma('B'), dict(firma('B2'), ats_id='B'), dict(firma('C'), ats_id='A'), firma('D')]) == ['B2', 'C']
    assert [c[1]['params']['name'] for c in calls[2:4] if c[0] == ('PATCH', 'companies')] == ['eq.B2', 'eq.C']
    assert [z['name'] for z in calls[4][1]['json']['p_firmen']] == ['B', 'D']


def test_wikidata_wechsel_zwischen_dateizeilen_gibt_kennung_zuerst_frei(monkeypatch):
    # Q2283 wandert von „MICROSOFT“ zu „MICROSOFT CORPORATION“: die Zeile, die sie abgibt, muss zuerst geschrieben werden.
    monkeypatch.setattr(db,'herkunft_da',lambda:True)
    monkeypatch.setattr(db,'firmen_quellen_da',lambda:True)
    monkeypatch.setattr(db,'zusatzfirmen_da',lambda:True)
    monkeypatch.setattr(db,'db_firmen',lambda status=None:[])
    monkeypatch.setattr(db,'dateifirmen_portale',lambda:[])
    calls=[]
    monkeypatch.setattr(db,'_req',lambda *a,**kw:calls.append(kw))
    db.sync_companies([dict(firma('MICROSOFT CORPORATION'),wikidata_id='Q2283'), dict(firma('MICROSOFT'),ats_id='M',wikidata_id='')])
    assert [z['name'] for z in calls[0]['json']['p_firmen']] == ['MICROSOFT', 'MICROSOFT CORPORATION']


def test_uebersprungene_portaldublette_gibt_kennung_frei_private_behaelt_sie(monkeypatch):
    # „Hoffmann-La Roche“ wird übersprungen (gleiches Portal wie „ROCHE“) und hielt in der DB noch Q1.
    monkeypatch.setattr(db,'herkunft_da',lambda:True)
    monkeypatch.setattr(db,'firmen_quellen_da',lambda:True)
    monkeypatch.setattr(db,'zusatzfirmen_da',lambda:True)
    monkeypatch.setattr(db,'db_firmen',lambda status=None:[dict(firma('Privat'),herkunft='nutzer',fuer_alle=False,nutzer=1,wikidata_id='Q9')])
    monkeypatch.setattr(db,'dateifirmen_portale',lambda:[])
    calls=[]
    monkeypatch.setattr(db,'_req',lambda *a,**kw:calls.append((a,kw)))
    assert db.sync_companies([dict(firma('ROCHE'),wikidata_id='Q1'), dict(firma('Hoffmann-La Roche'),ats_id='ROCHE'),
                              dict(firma('Y'),wikidata_id='Q9')]) == ['Hoffmann-La Roche']
    (patch,frei),(rpc,daten) = calls
    # Die Adresse kommt trotzdem an: 28.12.2026 galten 34 solche Zweitnamen (ABB, DB Regio …) als „ohne Karriereseite“.
    assert patch == ('PATCH','companies') and frei['json'] == {'wikidata_id': None, 'careers_url': firma('ROCHE')['careers_url']}
    assert frei['params'] == {'name':'eq.Hoffmann-La Roche','herkunft':'eq.datei'}
    assert rpc == ('POST','rpc/sync_dateifirmen')
    assert {z['name']: z['wikidata_id'] for z in daten['json']['p_firmen']} == {'ROCHE':'Q1','Y':None}


def test_portal_einer_anderen_dateifirma_wird_erst_im_naechsten_lauf_uebernommen(monkeypatch):
    # 16.12.: „Siemens Energy“ zieht auf ein neues Portal um, „SIEMENS ENERGY AG“ steht noch auf dem alten, das in der DB
    # bis zum Umzug „Siemens Energy“ gehört. sync_dateifirmen prüft je Zeile und kippte so den ganzen Lauf (400 P0001).
    monkeypatch.setattr(db,'herkunft_da',lambda:True)
    monkeypatch.setattr(db,'firmen_quellen_da',lambda:True)
    monkeypatch.setattr(db,'zusatzfirmen_da',lambda:True)
    monkeypatch.setattr(db,'db_firmen',lambda status=None:[])
    monkeypatch.setattr(db,'dateifirmen_portale',lambda:[dict(name='Siemens Energy',ats_typ='fake',ats_id='alt')])
    calls=[]
    monkeypatch.setattr(db,'_req',lambda *a,**kw:calls.append((a,kw)))
    datei=[dict(firma('SIEMENS ENERGY AG'),ats_id='alt',wikidata_id=''), dict(firma('Siemens Energy'),ats_id='neu',wikidata_id='Q1')]
    assert db.sync_companies(datei) == ['SIEMENS ENERGY AG']
    assert [z['name'] for z in calls[-1][1]['json']['p_firmen']] == ['Siemens Energy']
    # Nächster Lauf: das alte Portal ist frei, die Zeile wird übernommen.
    monkeypatch.setattr(db,'dateifirmen_portale',lambda:[dict(name='Siemens Energy',ats_typ='fake',ats_id='neu')])
    assert db.sync_companies(datei) == []


def test_abgelehnte_firmenzeile_stoppt_den_lauf_nicht(monkeypatch, capsys):
    # ausfall("supabase", "firmenzeile_abgelehnt")
    # Nutzer 16.12.: „Wie kann es sein, dass der gesamte Lauf rot ist, nur weil eine Firma …? Das darf nicht passieren.“
    monkeypatch.setattr(db,'herkunft_da',lambda:True)
    monkeypatch.setattr(db,'firmen_quellen_da',lambda:True)
    monkeypatch.setattr(db,'zusatzfirmen_da',lambda:True)
    monkeypatch.setattr(db,'db_firmen',lambda status=None:[])
    monkeypatch.setattr(db,'dateifirmen_portale',lambda:[])
    geschrieben=[]
    def req(method,pfad,**kw):
        namen=[z['name'] for z in kw['json']['p_firmen']]
        if 'Kollision' in namen:
            raise DatenbankFehler('POST',pfad,400,'P0001',meldung='Identitaetskollision: Portal mit anderem Firmennamen')
        geschrieben.extend(namen)
    monkeypatch.setattr(db,'_req',req)
    assert db.sync_companies([firma('A'),firma('Kollision'),firma('B')]) == ['Kollision']
    assert geschrieben == ['A','B']  # erst der ganze Rutsch (abgelehnt), dann einzeln
    aus = capsys.readouterr().out  # Grund steht im Log, der Firmenname nicht (Q879)
    assert 'Firmenzeile abgelehnt, übersprungen: ' in aus and 'Identitaetskollision' in aus and 'Kollision\n' not in aus and 'Kollision ' not in aus
    # Andere Datenbankfehler (Verbindung, 5xx) bleiben ein Abbruch: nichts stillschweigend überspringen.
    def kaputt(method,pfad,**kw):
        raise DatenbankFehler('POST',pfad,500,'XX000')
    monkeypatch.setattr(db,'_req',kaputt)
    with pytest.raises(DatenbankFehler):
        db.sync_companies([firma('A')])


def test_namensgleichheit_mit_privatfirma_stoppt_den_nachtlauf_nicht(aufbau, monkeypatch):
    # Fall nach dem ersten Ranglisten-Lauf: eine offene Liste bringt eine private Firma ohne Portal zurück in die Datei.
    d, t = aufbau([firma('Datei'), dict(firma('Doppelt'), ats_typ='', ats_id='')],
                  {'fake': lambda *a, **kw: [stelle('1')]})
    monkeypatch.setattr(db, 'herkunft_da', lambda: True)
    monkeypatch.setattr(db, 'zusatzfirmen_da', lambda: True)
    monkeypatch.setattr(db, 'db_firmen', lambda status=None: [
        dict(firma('Doppelt'), status='aktiv', herkunft='nutzer', fuer_alle=False, nutzer=1)])
    echt = db._req

    def req(method, pfad, **kw):
        if pfad == 'rpc/sync_dateifirmen':
            return echt('POST', 'companies', params={'on_conflict': 'name'}, json=kw['json']['p_firmen'],
                        headers={'Prefer': 'resolution=merge-duplicates'})
        return echt(method, pfad, **kw)
    monkeypatch.setattr(db, '_req', req)
    b = run.lauf('2026-11-20', d)
    assert 'Datei:1' in t['jobs']
    assert 'Doppelt' not in t['companies']  # die Dateizeile hat die Privatfirma nicht überschrieben
    assert [z['name'] for z in b['firmen']] == ['Datei']  # nicht als öffentliche Firma abgerufen
    assert b['private_firmen'] == {'abgerufen': 1, 'fehler': 0}  # die private Firma läuft weiter
    bericht = (d / 'bericht.md').read_text(encoding='utf-8')
    assert 'Namenskonflikt' in bericht and 'Doppelt' not in bericht
