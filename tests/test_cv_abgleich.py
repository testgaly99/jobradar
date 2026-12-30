"""Plan 6a, Task 4: Nachtlauf mit Attrappen für Datenbank, Claude und Modell (Review Focus 3–5)."""
import json

import pytest

from scraper import claude_cli, cv_abgleich, cv_stufe1, db as datenbank
from scraper.fehler import DatenbankFehler

GEHEIM_CV = 'Datenbankabfragen regelmäßig erstellt. Führerschein Klasse B nicht vorhanden. Wohnort Geheimstadt'
GEHEIM_ANZ = 'Erfahrung mit SQL bei der Firma Geheimfirma'


class FakeDB:
    def __init__(self, stellen=1, einwilligung=cv_abgleich.EINWILLIGUNG_FASSUNG, cvs=('cv1',), text=GEHEIM_CV):
        self.einwilligung, self.ergebnisse, self.texte, self.profile = einwilligung, [], {}, {}
        self.docs = [{'id': c, 'name': c, 'storage_pfad': f'u/{c}.pdf', 'standard': False,
                      'cv_text': {'text': text, 'hash': 'h-' + c, 'herkunft': 'ausgelesen'}, 'profil': None} for c in cvs]
        self.stellen = [{'job_id': f'J:{i}', 'anforderungs_hash': f'a{i}',
                         'anforderungen': [{'id': 'a1', 'text': GEHEIM_ANZ, 'muss': True},
                                           {'id': 'a2', 'text': 'Python', 'muss': True}]} for i in range(stellen)]
        self.grenze = None
        self.schaetz, self.schaetz_fehler = [], False

    def admin_ids(self):
        return [{'user_id': 'admin-1'}]

    def hat_cv_einwilligung(self, owner, fassung):
        return self.einwilligung == fassung

    def cv_dokumente(self, owner):
        return self.docs

    def speichere_cv_text(self, dokument_id, _owner, eintrag, _vorher_hash):
        self.texte[dokument_id] = eintrag
        return eintrag

    def speichere_profil(self, dokument_id, owner, text_hash, aussagen):
        self.profile[dokument_id] = aussagen

    def stellen_fuer_abgleich(self, owner, grenze):
        self.grenze = grenze
        return self.stellen

    def stellen_fuer_schaetzung(self, owner, cv_hashes):
        self.schaetz_hashes = cv_hashes
        if self.schaetz_fehler:
            raise self.schaetz_fehler if isinstance(self.schaetz_fehler, Exception) else RuntimeError('Geheimfirma kaputt')
        return self.schaetz

    def speichere_ergebnis(self, owner, ziel, **daten):
        self.ergebnisse.append((ziel, daten))


def test_browser_leer_laesst_admin_scan_im_nachtlauf_zu(monkeypatch):
    db = FakeDB(text='')
    doc = db.docs[0]
    doc['cv_text']['herkunft'] = 'leer'
    db.lade_datei = lambda _pfad: b'%PDF-synthetisch'
    monkeypatch.setattr(cv_abgleich, 'text_lesen', lambda _datei: '')
    anfragen = []
    def frage(_prompt, bilder=()):
        anfragen.append(len(bilder))
        return {'text': 'Erfahrung mit synthetischen Daten.'}
    ergebnis = cv_abgleich._cv_text(doc, 'admin-1', db, frage)
    assert ergebnis['text'] == 'Erfahrung mit synthetischen Daten.'
    assert anfragen == [1]


def test_korrigierter_cv_wird_nie_erneut_ausgelesen():
    db = FakeDB(text='')
    doc = db.docs[0]
    doc['cv_text']['herkunft'] = 'korrigiert'
    assert cv_abgleich._cv_text(doc, 'admin-1', db, None) is doc['cv_text']


@pytest.mark.parametrize('vorhanden', [False, True])
def test_cv_scan_bewahrt_gleichzeitige_korrektur(monkeypatch, vorhanden):
    hash_leer = cv_abgleich._hash('')
    vorher = {'text': '', 'herkunft': 'leer', 'hash': hash_leer} if vorhanden else None
    doc = {'id': 'cv1', 'storage_pfad': 'u/cv1.pdf', 'cv_text': vorher}
    korrektur = {'text': '', 'herkunft': 'korrigiert', 'hash': hash_leer}
    zeile, aufrufe = {}, []

    def frage(_prompt, bilder=()):
        assert len(bilder) == 1
        zeile.update(korrektur)  # Beim laufenden Scan leert der Nutzer die Vorschau manuell.
        return {'text': 'Veraltete Auslesung des Scans'}

    def req(methode, tabelle, **kw):
        assert tabelle == 'cv_texte'
        aufrufe.append((methode, kw.get('params', {})))
        if methode == 'POST':
            if 'resolution=ignore-duplicates' not in kw.get('headers', {}).get('Prefer', ''):
                zeile.update(kw['json'])
        elif methode == 'PATCH':
            filterwerte = {'dokument_id': 'eq.cv1', 'owner_id': 'eq.admin-1',
                           'herkunft': f"eq.{zeile['herkunft']}", 'hash': f"eq.{zeile['hash']}"}
            if all(filterwerte.get(k) == v for k, v in kw['params'].items()):
                zeile.update(kw['json'])
        elif methode == 'GET':
            return [dict(zeile)]

    monkeypatch.setattr(datenbank, '_req', req)
    monkeypatch.setattr(datenbank, 'lade_datei', lambda _pfad: b'%PDF-synthetisch')
    monkeypatch.setattr(cv_abgleich, 'text_lesen', lambda _datei: '')
    assert cv_abgleich._cv_text(doc, 'admin-1', datenbank, frage) == korrektur
    assert zeile == korrektur
    if vorhanden:
        assert aufrufe[0] == ('PATCH', {'dokument_id': 'eq.cv1', 'owner_id': 'eq.admin-1',
                                       'herkunft': 'eq.leer', 'hash': f'eq.{hash_leer}'})
    else:
        assert aufrufe[0] == ('POST', {'on_conflict': 'dokument_id'})
    assert aufrufe[1][0] == 'GET'
    assert aufrufe[1][1]['dokument_id'] == 'eq.cv1'
    assert aufrufe[1][1]['owner_id'] == 'eq.admin-1'


def _einbetten(texte, art):
    # SQL-Texte zeigen in dieselbe Richtung; der Beleg nennt „SQL“ nicht wörtlich -> Grenzfall für Claude.
    return [[1.0, 0.0] if 'SQL' in t or 'Datenbank' in t else [0.0, 1.0] for t in texte]


def _profil_antwort():
    return [{'aussage': 'Datenbank', 'beleg': 'Datenbankabfragen regelmäßig erstellt.'}]


class Claude:
    def __init__(self, fehler_bei=None, kaputt=False):
        self.aufrufe, self.fehler_bei, self.kaputt = 0, fehler_bei, kaputt

    def __call__(self, prompt, bilder=()):
        if '<cv>' in prompt:
            return _profil_antwort()
        self.aufrufe += 1
        if self.fehler_bei == self.aufrufe:
            raise claude_cli.AboLimit('Limit')
        if self.kaputt:
            raise claude_cli.UngueltigeAntwort('kein JSON')
        nutzlast = json.loads(prompt[prompt.rindex('<daten>') + 7:prompt.rindex('</daten>')])
        return [{'stelle': s['stelle'], 'id': a['id'], 'cv': cv, 'farbe': 'gruen', 'grund': 'belegt',
                 'beleg': 'Datenbankabfragen regelmäßig erstellt.', 'begruendung': 'nennt Datenbankabfragen'}
                for s in nutzlast for cv, anf in s['grenzfaelle'].items() for a in anf]


def _lauf(db, claude):
    return cv_abgleich.main(db=db, frage=claude, einbetten=_einbetten, heute='2026-11-24')


def test_gueltige_antwort_wird_gespeichert(capsys):
    db, c = FakeDB(), Claude()
    assert _lauf(db, c) == 0
    (ziel, d), = db.ergebnisse
    assert ziel == {'job_id': 'J:0'} and d['weg'] == 'claude' and d['empfohlen'] == ['cv1']
    a1 = next(a for a in d['anforderungen'] if a['id'] == 'a1')
    assert a1['je_cv']['cv1']['farbe'] == 'gruen' and d['anforderungs_hash'] == 'a0' and d['cv_hashes'] == {'cv1': 'h-cv1', '__profil_fassung': cv_abgleich.PROFIL_FASSUNG}
    log = capsys.readouterr().out
    for geheim in ('Geheimstadt', 'Geheimfirma', 'Datenbankabfragen'):
        assert geheim not in log
    assert 'CV-Abgleich:' in log


def test_kaputtes_json_macht_gelb_und_lauf_geht_weiter():
    db = FakeDB(stellen=6)
    assert _lauf(db, Claude(kaputt=True)) == 0
    assert len(db.ergebnisse) == 6
    a1 = next(a for a in db.ergebnisse[0][1]['anforderungen'] if a['id'] == 'a1')
    assert a1['je_cv']['cv1'] == cv_abgleich.GELB_NICHT_PRUEFBAR


def test_limit_in_buendel_drei_behaelt_buendel_eins_und_zwei(capsys):
    db, c = FakeDB(stellen=50), Claude(fehler_bei=3)
    assert _lauf(db, c) == 0
    assert len(db.ergebnisse) == 10 and c.aufrufe == 3
    assert 'Abbruch: Limit' in capsys.readouterr().out


@pytest.mark.parametrize('db,grund', [(FakeDB(einwilligung=None), 'keine Einwilligung'), (FakeDB(einwilligung='admin-alt'), 'keine Einwilligung'),
                                     (FakeDB(cvs=()), 'kein CV')])
def test_ohne_einwilligung_oder_cv_kein_aufruf(db, grund, capsys):
    c = Claude()
    assert _lauf(db, c) == 0 and c.aufrufe == 0 and not db.ergebnisse
    assert f'übersprungen: {grund}' in capsys.readouterr().out


def test_buendel_zu_fuenf_und_grenze_fuenfzig():
    db, c = FakeDB(stellen=12), Claude()
    _lauf(db, c)
    assert c.aufrufe == 3 and len(db.ergebnisse) == 12
    db, c = FakeDB(stellen=60), Claude()
    _lauf(db, c)
    assert db.grenze == 50 and len(db.ergebnisse) == 50


@pytest.mark.parametrize('wert,erwartet', [('5', 5), ('500', 50), ('0', 50), ('abc', 50)])
def test_grenze_fuer_probelauf_nur_nach_unten(monkeypatch, wert, erwartet):
    monkeypatch.setenv('CV_MAX_STELLEN', wert)
    db = FakeDB(stellen=60)
    _lauf(db, Claude())
    assert db.grenze == erwartet and len(db.ergebnisse) == erwartet


def test_leerer_cv_nie_rot(monkeypatch):
    db = FakeDB(text='')
    db.docs[0]['cv_text']['herkunft'] = 'leer'
    db.lade_datei = lambda _pfad: b'%PDF-synthetisch'
    monkeypatch.setattr(cv_abgleich, 'text_lesen', lambda _datei: '')
    _lauf(db, lambda _prompt, bilder=(): {'text': ''})
    for _, d in db.ergebnisse:
        assert all(e['farbe'] != 'rot' for a in d['anforderungen'] for e in a['je_cv'].values())


def test_offen_nur_ohne_gueltiges_ergebnis():
    kandidaten = [{'job_id': 'J1', 'anforderungs_hash': 'x', 'anforderungen': [{'id': 'a'}]},
                  {'job_id': 'J2', 'anforderungs_hash': 'x', 'anforderungen': [{'id': 'a'}]},
                  {'application_id': 'B1', 'anforderungs_hash': 'x', 'anforderungen': [{'id': 'a'}]},
                  {'job_id': 'J3', 'anforderungs_hash': 'x', 'anforderungen': []}]
    vorhanden = [{'job_id': 'J1', 'application_id': None, 'weg': 'claude'},
                 {'job_id': 'J2', 'application_id': None, 'weg': 'browser-vorlaeufig'}]
    assert [k.get('job_id') or k.get('application_id') for k in cv_abgleich.offen(kandidaten, vorhanden, 50)] == ['J2', 'B1']


def test_stellen_fuer_abgleich_reihenfolge_sichtbarkeit_und_vorhandene(monkeypatch):
    from scraper import db
    liste = [{'id': 'a1', 'text': 'SQL', 'muss': True}]
    daten = {
        'applications': [{'id': 'B1', 'job_id': 'J1', 'anforderungsliste': None, 'anforderungs_hash': None},
                         {'id': 'B2', 'job_id': None, 'anforderungsliste': liste, 'anforderungs_hash': 'b2'}],
        'jobs_gemerkt': [{'id': 'J1', 'anforderungsliste': liste, 'anforderungs_hash': 'j1'}],
        'jobs_offen': [{'id': 'J2', 'unternehmen': 'Sichtbar', 'titel': 'Data Engineer', 'anforderungsliste': liste, 'anforderungs_hash': 'j2'},
                       {'id': 'J3', 'unternehmen': 'Fremd privat', 'titel': 'Data Analyst', 'anforderungsliste': liste, 'anforderungs_hash': 'j3'},
                       {'id': 'J4', 'unternehmen': 'Sichtbar', 'titel': 'Koch', 'anforderungsliste': liste, 'anforderungs_hash': 'j4'},
                       {'id': 'J5', 'unternehmen': 'Sichtbar', 'titel': 'Data Scientist', 'anforderungsliste': liste, 'anforderungs_hash': 'j5'}],
        'cv_ergebnisse': [{'job_id': 'J5', 'application_id': None, 'weg': 'claude'}],
    }

    def alle(tabelle, params):
        if tabelle == 'applications':
            assert params['status'] == 'eq.gemerkt' and params['owner_id'] == 'eq.o'
            return daten['applications']
        if tabelle == 'jobs':
            return daten['jobs_gemerkt'] if 'id' in params else daten['jobs_offen']
        return daten[tabelle]
    monkeypatch.setattr(db, '_alle_zeilen', alle)
    monkeypatch.setattr(db, 'wunsch_und_stichwoerter', lambda o: (set(), ['Data']))
    monkeypatch.setattr(db, 'sichtbare_firmen', lambda o: {'Sichtbar'})
    erg = db.stellen_fuer_abgleich('o', 50)
    assert [k.get('job_id') or k.get('application_id') for k in erg] == ['J1', 'B2', 'J2']


def test_stellen_fuer_abgleich_offene_neueste_zuerst(monkeypatch):
    from scraper import db
    jobs = [{'id': i, 'unternehmen': 'Sichtbar', 'titel': 'Data Engineer', 'anforderungsliste': [{'id': 'a'}], 'anforderungs_hash': i,
             'erstmals_gesehen': d} for i, d in (('J1', '2026-01-01'), ('J2', None), ('J3', '2026-03-01'))]
    monkeypatch.setattr(db, '_alle_zeilen', lambda t, p: [] if t in ('applications', 'cv_ergebnisse') else
                        [{k: j[k] for k in p['select'].split(',')} for j in jobs])  # nur Abgefragtes
    monkeypatch.setattr(db, 'wunsch_und_stichwoerter', lambda o: (set(), ['Data']))
    monkeypatch.setattr(db, 'sichtbare_firmen', lambda o: {'Sichtbar'})
    assert [k['job_id'] for k in db.stellen_fuer_abgleich('o', 50)] == ['J3', 'J1', 'J2']


def test_text_lesen_unbekanntes_format_ist_leer(tmp_path):
    datei = tmp_path / 'cv.odt'
    datei.write_bytes(b'x')
    assert cv_abgleich.text_lesen(datei) == ''


def test_text_lesen_word(tmp_path):
    docx = pytest.importorskip('docx')
    d = docx.Document()
    d.add_paragraph('Regelmäßig SQL-Abfragen erstellt.')
    d.add_paragraph('Englisch C1')
    d.save(tmp_path / 'cv.docx')
    assert cv_abgleich.text_lesen(tmp_path / 'cv.docx') == 'Regelmäßig SQL-Abfragen erstellt.\nEnglisch C1'


def _anf(n, muss=True):
    return [{'id': f'a{i}', 'text': 't', 'muss': muss} for i in range(n)]


def _je(anf, farben):
    return {a['id']: {'cv1': {'farbe': f}} for a, f in zip(anf, farben)}


def test_passung_sortwert():
    sw = cv_abgleich.passung_sortwert
    a = _anf(10)
    assert sw(a, _je(a, ['gruen'] * 10), ['cv1']) == 0
    assert sw(a, _je(a, ['rot'] + ['gruen'] * 9), ['cv1']) >= 1000
    s = _anf(10, muss=False)
    assert sw(s, _je(s, ['rot'] + ['gruen'] * 9), ['cv1']) == 15
    assert sw(a, _je(a, ['gelb', 'gelb'] + ['gruen'] * 8), ['cv1']) == 20
    assert sw([], {}, ['cv1']) is None


def test_offen_schaetzung_darf_ueberschrieben_werden():
    k = [{'job_id': 'J1', 'anforderungs_hash': 'x', 'anforderungen': [{'id': 'a'}]}]
    assert cv_abgleich.offen(k, [{'job_id': 'J1', 'application_id': None, 'weg': 'schaetzung'}], 50) == k


def test_claude_ergebnis_hat_sortwert():
    db = FakeDB()
    _lauf(db, Claude())
    assert isinstance(db.ergebnisse[0][1]['passung_sortwert'], int)


def _schaetz_stellen(n):
    return [{'job_id': f'S:{i}', 'anforderungs_hash': f's{i}',
             'anforderungen': [{'id': 'a1', 'text': GEHEIM_ANZ, 'muss': True}, {'id': 'a2', 'text': 'Python', 'muss': True}]}
            for i in range(n)]


def test_schaetzung_nur_gruen_gelb_und_ohne_claude():
    db, c = FakeDB(stellen=0), Claude()
    db.schaetz = _schaetz_stellen(3)
    _lauf(db, c)
    assert c.aufrufe == 0 and len(db.ergebnisse) == 3
    for ziel, d in db.ergebnisse:
        assert d['weg'] == 'schaetzung' and d['passung_sortwert'] is not None
        assert {e['farbe'] for a in d['anforderungen'] for e in a['je_cv'].values()} <= {'gruen', 'gelb'}


def test_schaetzen_gibt_cv_hashes_weiter():
    db = FakeDB(stellen=0, cvs=('cv1', 'cv2'))
    _lauf(db, Claude())
    assert db.schaetz_hashes == {'cv1': 'h-cv1', 'cv2': 'h-cv2', '__profil_fassung': cv_abgleich.PROFIL_FASSUNG}


def test_schaetzung_haelt_zeitbudget(monkeypatch):
    db = FakeDB(stellen=0)
    db.schaetz = _schaetz_stellen(10)
    t = iter(range(0, 10000, 400))  # jeder Aufruf +400 s
    monkeypatch.setattr(cv_abgleich.time, 'monotonic', lambda: next(t))
    _lauf(db, Claude())
    assert len(db.ergebnisse) == 2  # Uhr: Start 0, Prüfungen bei 400, 800 ok, 1200 > 900


def test_schaetzfehler_bricht_nicht_ab(capsys):
    db = FakeDB()
    db.schaetz_fehler = True
    assert _lauf(db, Claude()) == 0
    assert len(db.ergebnisse) == 1
    log = capsys.readouterr().out
    assert 'Schätzung' in log and 'Geheimfirma' not in log


def test_schaetzfehler_nennt_abfrage_und_code(capsys):
    db = FakeDB()
    db.schaetz_fehler = DatenbankFehler('GET', 'jobs', 500, '57014')  # P113: Log zeigte nur den Typ
    _lauf(db, Claude())
    assert 'Schätzung abgebrochen (DatenbankFehler: Supabase GET jobs: 500 57014)' in capsys.readouterr().out


def test_abo_limit_beide_admins_bekommen_schaetzung(capsys):
    class ZweiAdmins(FakeDB):
        def admin_ids(self):
            return [{'user_id': 'admin-1'}, {'user_id': 'admin-2'}]

        def speichere_ergebnis(self, owner, ziel, **daten):
            self.ergebnisse.append((owner, daten))

    db = ZweiAdmins(stellen=1)
    _mit_profil(db, 'cv1')
    db.schaetz = _schaetz_stellen(2)
    aufrufe = []

    def frage(prompt, bilder=()):
        aufrufe.append(1)
        raise claude_cli.AboLimit('Limit')
    assert cv_abgleich.main(db=db, frage=frage, einbetten=_einbetten, heute='2026-11-24') == 0
    assert sorted(o for o, _ in db.ergebnisse) == ['admin-1', 'admin-1', 'admin-2', 'admin-2']
    assert all(d['weg'] == 'schaetzung' for _, d in db.ergebnisse)
    assert len(aufrufe) == 1  # nur das erste Konto fragt Claude, das zweite läuft im Modus nur_schaetzen
    log = capsys.readouterr().out
    assert log.count('Abbruch: Limit') == 1 and '4 geschätzt' in log


def _limit(prompt, bilder=()):
    raise claude_cli.AboLimit('Limit')


def _mit_profil(db, cv):
    d = next(x for x in db.docs if x['id'] == cv)
    d['profil'] = {'text_hash': cv_abgleich._profil_hash(d['cv_text']['hash']), 'aussagen': _profil_antwort()}


def test_schaetzung_ohne_profil_wird_uebersprungen(capsys):
    db = FakeDB(stellen=0)
    db.schaetz = _schaetz_stellen(2)
    assert cv_abgleich.main(db=db, frage=_limit, einbetten=_einbetten, heute='2026-11-24') == 0
    assert not db.ergebnisse and 'Schätzung übersprungen: Profil fehlt' in capsys.readouterr().out


def test_schaetzung_gemischt_nutzt_nur_cv_mit_profil():
    db = FakeDB(stellen=0, cvs=('cv1', 'cv2'))
    _mit_profil(db, 'cv1')
    db.schaetz = _schaetz_stellen(1)
    cv_abgleich.main(db=db, frage=_limit, einbetten=_einbetten, heute='2026-11-24')
    (_, d), = db.ergebnisse
    assert d['empfohlen'] == ['cv1'] and d['geprueft'] == ['cv1'] and d['cv_hashes'] == {'cv1': 'h-cv1', '__profil_fassung': cv_abgleich.PROFIL_FASSUNG}


def test_schaetzung_speichert_keine_belegtexte():
    db = FakeDB(stellen=0)
    stelle = _schaetz_stellen(1)[0]
    bew = {'cv1': [{'id': 'a1', 'stufe': 'sicher', 'beleg': 'Geheimer Belegtext'}, {'id': 'a2', 'stufe': 'nicht_belegt'}]}
    cv_abgleich._speichere(db, 'o', stelle, bew, ['cv1'], {}, db.docs, {'cv1': {'hash': 'h'}}, weg='schaetzung')
    es = [e for a in db.ergebnisse[0][1]['anforderungen'] for e in a['je_cv'].values()]
    assert es[0]['farbe'] == 'gruen' and all(e['beleg'] is None for e in es) and 'Geheimer' not in json.dumps(db.ergebnisse)


def test_sortwert_fehlende_muss_kennzeichnung_zaehlt_als_muss():
    a = [{'id': 'a0', 'text': 't'}]
    assert cv_abgleich.passung_sortwert(a, {'a0': {'cv1': {'farbe': 'rot'}}}, ['cv1']) >= 1000


def test_sortwert_und_waehle_muss_null_zaehlt_als_muss():
    a = [{'id': 'a0', 'text': 't', 'muss': None}]
    assert cv_abgleich.passung_sortwert(a, {'a0': {'cv1': {'farbe': 'rot'}}}, ['cv1']) >= 1000
    bew = {'cv1': [{'id': 'a0', 'stufe': 'sicher'}], 'cv2': []}
    assert cv_stufe1.waehle(bew, a)[0] == 'cv1'  # kein TypeError, null zählt als Muss


def test_leerer_scan_geht_je_cv_version_nur_einmal_an_claude(monkeypatch):
    db = FakeDB(text='')
    doc = db.docs[0]
    doc['cv_text']['herkunft'] = 'leer'
    db.lade_datei = lambda _pfad: b'%PDF-synthetisch'
    monkeypatch.setattr(cv_abgleich, 'text_lesen', lambda _datei: '')
    anfragen = []
    def frage(_prompt, bilder=()):
        anfragen.append(1)
        return {'text': ''}
    erster = cv_abgleich._cv_text(doc, 'admin-1', db, frage)
    assert anfragen == [1] and erster['herkunft'] == 'leer' and erster['text'] == ''
    doc['cv_text'] = erster
    db.lade_datei = lambda _pfad: (_ for _ in ()).throw(AssertionError('Datei nicht erneut laden'))
    assert cv_abgleich._cv_text(doc, 'admin-1', db, frage) is erster
    assert anfragen == [1]


def test_fehlende_cv_datei_bricht_lauf_und_schaetzung_nicht_ab(capsys):
    db = FakeDB(cvs=('cv1', 'cv2'))
    db.docs[0]['profil'] = {'text_hash': cv_abgleich._profil_hash('h-cv1'), 'aussagen': _profil_antwort()}
    db.docs[1]['cv_text'] = None
    db.docs[1]['storage_pfad'] = 'geheim/privat-name.pdf'
    def lade(_pfad):
        raise datenbank.DatenbankFehler('GET', 'storage', 404)
    db.lade_datei = lade
    claude = Claude()
    assert _lauf(db, claude) == 0
    assert claude.aufrufe == 0 and db.ergebnisse == []  # keine Claude-Zeile ohne vollständige CV-Hashes
    assert db.schaetz_hashes == {'cv1': 'h-cv1', '__profil_fassung': cv_abgleich.PROFIL_FASSUNG}  # Schätzung läuft mit dem ladbaren CV weiter
    log = capsys.readouterr().out
    assert 'CV-Datei' in log and 'privat-name' not in log and 'cv2' not in log


def test_unerwarteter_fehler_eines_kontos_bricht_die_anderen_nicht_ab(capsys):
    class ZweiAdmins(FakeDB):
        def admin_ids(self):
            return [{'user_id': 'admin-1'}, {'user_id': 'admin-2'}]

        def cv_dokumente(self, owner):
            if owner == 'admin-1':
                raise RuntimeError('geheimer-name.pdf')
            return super().cv_dokumente(owner)

        def speichere_ergebnis(self, owner, ziel, **daten):
            self.ergebnisse.append((owner, daten))

    db = ZweiAdmins(stellen=1)
    _mit_profil(db, 'cv1')
    db.schaetz = _schaetz_stellen(1)
    assert cv_abgleich.main(db=db, frage=_limit, einbetten=_einbetten, heute='2026-11-24') == 0
    assert [o for o, _ in db.ergebnisse] == ['admin-2']
    log = capsys.readouterr().out
    assert 'Konto übersprungen (RuntimeError)' in log and 'geheimer-name' not in log


def test_nicht_belegtes_geht_an_claude_zusagbares_bleibt_gruen_ohne_claude():
    # Q463/Q464: auch nicht_belegt prüft Claude (übertragbar?), Haltung/Bereitschaft ist ohne Claude zusagbar.
    db, gesendet = FakeDB(), []
    db.stellen[0]['anforderungen'].append({'id': 'a3', 'text': 'Reisebereitschaft', 'muss': True})

    def claude(prompt, bilder=()):
        if '<cv>' in prompt:
            return _profil_antwort()
        nutzlast = json.loads(prompt[prompt.rindex('<daten>') + 7:prompt.rindex('</daten>')])
        gesendet.extend(a['id'] for s in nutzlast for anf in s['grenzfaelle'].values() for a in anf)
        return [{'stelle': 0, 'id': 'a2', 'cv': 'cv1', 'farbe': 'gruen', 'grund': 'uebertragbar',
                 'beleg': 'Datenbankabfragen regelmäßig erstellt.', 'begruendung': 'übertragbar: Abfragen schreiben'}]
    _lauf(db, claude)
    assert sorted(gesendet) == ['a1', 'a2']
    je = {a['id']: a['je_cv']['cv1'] for a in db.ergebnisse[0][1]['anforderungen']}
    assert je['a2']['grund'] == 'uebertragbar' and je['a2']['farbe'] == 'gruen'
    assert je['a3'] == cv_abgleich.ZUSAGBAR


@pytest.mark.parametrize('eintrag,erwartet', [
    ({'farbe': 'gruen', 'grund': 'zusagbar', 'beleg': None, 'begruendung': 'kannst du zusagen'}, 'zusagbar'),
    ({'farbe': 'gruen', 'grund': 'uebertragbar', 'beleg': 'Datenbankabfragen regelmäßig erstellt.', 'begruendung': 'übertragbar: SQL'}, 'uebertragbar'),
    ({'farbe': 'gruen', 'grund': 'uebertragbar', 'beleg': 'Datenbankabfragen regelmäßig erstellt.', 'begruendung': ''}, 'nicht_pruefbar'),
    ({'farbe': 'gruen', 'grund': 'uebertragbar', 'beleg': None, 'begruendung': 'übertragbar: erfunden'}, 'nicht_pruefbar'),
    ({'farbe': 'gruen', 'grund': 'uebertragbar', 'beleg': 'nicht im CV', 'begruendung': 'übertragbar: x'}, 'nicht_pruefbar')])
def test_neue_gruengruende_nur_mit_pflichtangaben(eintrag, erwartet):
    assert cv_abgleich._eintrag(eintrag, GEHEIM_CV)['grund'] == erwartet


def test_schaetzung_zusagbar_gruen_sonst_gelb_nicht_belegt():
    db = FakeDB(stellen=0)
    db.schaetz = _schaetz_stellen(1)
    db.schaetz[0]['anforderungen'].append({'id': 'a3', 'text': 'Reisebereitschaft', 'muss': True})
    _lauf(db, Claude())
    je = {a['id']: a['je_cv']['cv1'] for a in db.ergebnisse[0][1]['anforderungen']}
    assert je['a3']['grund'] == 'zusagbar' and je['a2'] == {**cv_abgleich.GELB_NICHT_BELEGT, 'beleg': None}


def test_begruendung_wird_auf_500_zeichen_gekuerzt():
    # Migration 037 lehnt längere Begründungen ab; sonst ginge das ganze Ergebnis verloren.
    e = {'farbe': 'gruen', 'grund': 'uebertragbar', 'beleg': 'Datenbankabfragen regelmäßig erstellt.',
         'begruendung': '  übertragbar: ' + 'ä' * 800}
    assert len(cv_abgleich._eintrag(e, GEHEIM_CV)['begruendung']) == 500
