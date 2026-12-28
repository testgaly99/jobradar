import csv
import hashlib
import json
from datetime import date
from types import SimpleNamespace

import pytest

from scraper import einrichtung, karriere_suche as k
from scraper.claude_cli import AboLimit, UngueltigeAntwort
from scraper.ranglisten_holen import schreibe_firmen


FIRMA = {'name': 'Beispiel', 'website': 'https://beispiel.example', 'status': 'offen',
         'status_grund': 'Karriereseite nicht gefunden'}
ANTWORT = {'name': 'Beispiel', 'website': 'https://beispiel.example',
           'careers_url': 'https://jobs.beispiel.example', 'quelle': 'https://beispiel.example/karriere'}


@pytest.mark.parametrize('felder', [
    {'website': 'https://namensvetter.example'},
    {'careers_url': 'https://linkedin.com/jobs'},
    {'careers_url': 'https://127.0.0.1/'},
    {'quelle': ''}, {'quelle': 'https://fremde.example/beleg'},
    {'name': 'Unbekannt'}, {'careers_url': 'http://jobs.beispiel.example'},
])
def test_fremde_domain_und_ungueltige_antwort_verworfen(felder):
    assert k.pruefe_antwort([{**ANTWORT, **felder}], [FIRMA]) == []


def test_belegtes_bewerbersystem_und_sperrhost():
    a = {**ANTWORT, 'careers_url': 'https://boards.greenhouse.io/beispiel'}
    assert k.pruefe_antwort([a], [FIRMA]) == [a]
    gesperrt = {**FIRMA, 'status_grund': 'lehnt Abruf ab (403)'}
    assert k.pruefe_antwort([ANTWORT], [gesperrt]) == [ANTWORT]
    assert k.pruefe_antwort([{**ANTWORT, 'careers_url': FIRMA['website']}], [gesperrt]) == []


def test_website_mit_http_wird_als_https_gelesen():
    # 28.12.2026: 12 öffentliche Firmen (Atoss, Kontron …) scheiterten nur an http:// in unserer eigenen Website-Spalte
    assert k.pruefe_antwort([{**ANTWORT, 'website': 'http://beispiel.example'}], [{**FIRMA, 'website': 'http://beispiel.example'}]) == [ANTWORT]


def umgebung(tmp_path, firmen, privat=()):
    pfad = tmp_path / 'firmen_korrekturen.csv'
    schreibe_firmen(tmp_path / 'companies.csv', firmen)
    patches, diagnosen = [], []
    db = SimpleNamespace(db_firmen=lambda: list(privat), firmen_diagnosen=lambda: {},
                         setze_einrichtung=lambda *a: patches.append(a),
                         setze_diagnose=lambda *a: diagnosen.append(a),
                         firmen_raenge=lambda: {})
    db.staende = {}
    db.suchstaende = lambda: db.staende
    db.oeffentliche_firmennamen = lambda: {f['name'] for f in firmen}
    db.speichere_suchstand = lambda name, code, stand: db.staende.__setitem__(name, stand)
    return pfad, db, patches, diagnosen


def belege(url):
    return SimpleNamespace(text='<a href="https://jobs.beispiel.example">Stellen</a>', url=url)


def test_privat_schreibt_nur_private_und_setzt_neu(tmp_path):
    private = {**FIRMA, 'name': 'Privat'}
    pfad, db, patches, diagnosen = umgebung(tmp_path, [FIRMA], [private, FIRMA])
    def frage(prompt, **kw):
        assert kw == {'websuche': True}
        assert 'Privat' in prompt and '"name": "Beispiel"' not in prompt
        return [{**ANTWORT, 'name': 'Privat'}]
    assert k.main('privat', frage=frage, db=db, korrektur_pfad=pfad, holen=belege) == 0
    assert patches == [('Privat', {'website': ANTWORT['website'], 'careers_url': ANTWORT['careers_url'], 'status_grund': '', 'status': 'offen'})]
    assert not pfad.exists() and not diagnosen


def test_oeffentlich_nie_private_und_vorhandene_korrekturen_bleiben(tmp_path, capsys):
    pfad, db, patches, _ = umgebung(tmp_path, [FIRMA], [{**FIRMA, 'name': 'Privat'}])
    pfad.write_text('name,feld,wert,quelle\nBeispiel,kategorie,Technik,Hand\n', encoding='utf-8')
    def frage(prompt, **kw):
        assert 'Privat' not in prompt
        return [ANTWORT, {**ANTWORT, 'name': 'Privat'}]
    assert k.main('oeffentlich', frage=frage, db=db, korrektur_pfad=pfad, heute=date(2026, 12, 6), holen=belege) == 0
    rows = list(csv.DictReader(pfad.open(encoding='utf-8')))
    assert len(rows) == 3 and rows[0]['feld'] == 'kategorie'
    assert {r['name'] for r in rows} == {'Beispiel'}
    assert rows[-1]['quelle'] == 'Claude-Websuche 2026-12-06: ' + ANTWORT['quelle']
    assert not patches
    out = capsys.readouterr().out
    assert 'Beispiel' not in out and 'https' not in out


def test_buendel_zehn_grenze_vierzig_und_rang(tmp_path):
    firmen = [{**FIRMA, 'name': f'Firma{i:02}', 'rang': 50-i} for i in range(45)]
    assert k.kandidaten(firmen, {})[0]['name'] == 'Firma44'
    pfad, db, _, _ = umgebung(tmp_path, firmen)
    laengen = []
    def frage(prompt, **kw):
        laengen.append(len(json.loads(prompt.split('\n')[-1])))
        return []
    assert k.main('oeffentlich', frage=frage, db=db, korrektur_pfad=pfad) == 0
    assert laengen == [10, 10, 10, 10]


def test_wikidata_nur_fuer_die_auswahl_und_fortschritt_sichtbar(tmp_path, capsys):
    ohne_website = [{**FIRMA, 'name': f'Firma{i:02}', 'website': ''} for i in range(45)]
    pfad, db, _, _ = umgebung(tmp_path, [], ohne_website)
    gefragt = []
    assert k.main('privat', frage=lambda *a, **kw: [], db=db, korrektur_pfad=pfad,
                  identitaeten=lambda namen, **kw: gefragt.extend(namen) or {}) == 0
    assert len(gefragt) == k.GRENZE  # 09.12.: Wikidata für alle privaten Firmen fraß die 90 Minuten
    out = capsys.readouterr().out
    assert 'Karriere-Suche: 40 Firmen ausgewählt' in out and 'Bündel 4 von 4' in out and 'Firma' not in out


def test_wikidata_nicht_erneut_fuer_keine_website_bekannt_und_statistik_im_log(tmp_path, capsys):
    """09.12.: 594 von 606 Firmen ohne Website hatten Wikidata schon in der Einrichtung hinter sich -> 12,6 min Vorlauf."""
    schon = {**FIRMA, 'name': 'Schon', 'website': '', 'status_grund': 'keine Website bekannt'}
    neu = {**FIRMA, 'name': 'Neu', 'website': '', 'status_grund': ''}
    pfad, db, _, _ = umgebung(tmp_path, [], [schon, neu])
    gefragt = []

    def identitaeten(namen, statistik):
        gefragt.extend(namen)
        statistik.update(abfragen=3, fehler=1, gewartet=65, sekunden=70)
        return {}
    assert k.main('privat', frage=lambda *a, **kw: [], db=db, korrektur_pfad=pfad, identitaeten=identitaeten) == 0
    assert gefragt == ['Neu']
    assert 'Karriere-Suche: Wikidata 3 Abfragen, 1 fehlgeschlagen, 65 s gewartet, 70 s' in capsys.readouterr().out


def test_limit_schreibt_aktuelles_buendel_nicht(tmp_path):
    pfad, db, patches, diagnosen = umgebung(tmp_path, [FIRMA])
    def limit(*a, **k):
        raise AboLimit('synthetisch')
    assert k.main('oeffentlich', frage=limit, db=db, korrektur_pfad=pfad) == 1
    assert not pfad.exists() and not patches and not diagnosen and not db.staende


def test_ungueltiges_json_ueberspringt_buendel(tmp_path):
    firmen = [{**FIRMA, 'name': f'Firma{i:02}'} for i in range(11)]
    pfad, db, _, _ = umgebung(tmp_path, firmen)
    aufrufe = []
    def frage(*a, **kw):
        aufrufe.append(1)
        if len(aufrufe) == 1:
            raise UngueltigeAntwort('synthetisch')
        return []
    assert k.main('oeffentlich', frage=frage, db=db, korrektur_pfad=pfad) == 0
    assert len(aufrufe) == 2


def test_nicht_eindeutig_privat_diagnose_ohne_datei(tmp_path):
    pfad, db, patches, diagnosen = umgebung(tmp_path, [], [FIRMA])
    assert k.main('privat', frage=lambda *a, **kw: [], db=db, korrektur_pfad=pfad) == 0
    assert db.staende['Beispiel']['hash']
    assert not patches and not pfad.exists()


def test_zweiter_lauf_sucht_firma_41_statt_dieselben_vierzig(tmp_path):
    firmen = [{**FIRMA, 'name': f'Firma{i:02}'} for i in range(41)]
    pfad, db, _, _ = umgebung(tmp_path, firmen)
    prompts = []
    def frage(prompt, **kw):
        prompts.append(json.loads(prompt.split('\n')[-1]))
        return []
    for _ in range(2):
        assert k.main('oeffentlich', frage=frage, db=db, korrektur_pfad=pfad) == 0
    assert len(prompts) == 5 and prompts[-1][0]['name'] == 'Firma40'


def test_http_firmenbezug_wird_nicht_umgangen():
    f = {**FIRMA, 'website': 'http://beispiel.example'}
    assert k.pruefe_antwort([{**ANTWORT, 'website': 'https://fremde.example', 'quelle': 'https://fremde.example/karriere'}], [f]) == []


def test_fremdes_board_ohne_tatsaechlichen_link_wird_nicht_gespeichert(tmp_path):
    pfad, db, patches, _ = umgebung(tmp_path, [], [FIRMA])
    antwort = {**ANTWORT, 'careers_url': 'https://boards.greenhouse.io/fremde'}
    assert k.main('privat', frage=lambda *a, **kw: [antwort], db=db, korrektur_pfad=pfad,
                  holen=lambda u: SimpleNamespace(text='<p>Kontakt</p>', url=u)) == 0
    assert not patches


def test_oeffentliche_namenskollision_wird_nicht_gesucht(tmp_path):
    pfad, db, _, _ = umgebung(tmp_path, [FIRMA])
    db.oeffentliche_firmennamen = lambda: set()
    assert k.main('oeffentlich', frage=lambda *a, **k: pytest.fail('Privater Namensvetter wurde gesucht'), db=db, korrektur_pfad=pfad) == 0


def test_bekannte_http_website_bleibt_identitaetsbeleg():
    assert k.pruefe_antwort([ANTWORT], [{**FIRMA,'website':'http://beispiel.example'}]) == [ANTWORT]


def test_privat_sperrhost_wird_vor_neuer_adresse_dauerhaft_gesichert(tmp_path):
    f={**FIRMA,'website':'https://jobs.beispiel.example','status_grund':'lehnt Abruf ab (403)'}
    pfad,db,patches,_=umgebung(tmp_path,[],[f])
    a={**ANTWORT,'website':f['website'],'careers_url':'https://karriere.beispiel.example','quelle':'https://karriere.beispiel.example'}
    def speichern(*args):
        assert db.staende['Beispiel']['gesperrte_hosts']==['jobs.beispiel.example']
        patches.append(args)
    db.setze_einrichtung=speichern
    assert k.main('privat',frage=lambda *args,**kw:[a],db=db,korrektur_pfad=pfad,holen=belege)==0
    assert patches and db.staende['Beispiel']['gesperrte_hosts']==['jobs.beispiel.example']


def test_fehlende_website_nur_mit_unabhaengiger_identitaetsquelle(tmp_path):
    pfad,db,patches,_=umgebung(tmp_path,[],[{**FIRMA,'website':''}])
    assert k.main('privat',frage=lambda *args,**kw:[ANTWORT],db=db,korrektur_pfad=pfad,holen=belege,
                  identitaeten=lambda namen, **kw:{"Beispiel":{"website":FIRMA["website"]}})==0
    assert patches


def test_tatsaechlich_verlinktes_firmenboard_wird_uebernommen(tmp_path):
    pfad,db,patches,_=umgebung(tmp_path,[],[FIRMA])
    a={**ANTWORT,'careers_url':'https://boards.greenhouse.io/beispiel'}
    assert k.main('privat',frage=lambda *args,**kw:[a],db=db,korrektur_pfad=pfad,
                  holen=lambda u:SimpleNamespace(text='<a href="https://boards.greenhouse.io/beispiel">Stellen</a>',url=u))==0
    assert patches[0][1]['careers_url']==a['careers_url']


def test_robots_nicht_erreichbar_ist_nur_nicht_belegt_und_bricht_den_lauf_nicht_ab(tmp_path):
    from scraper import http
    pfad, db, patches, _ = umgebung(tmp_path, [], [FIRMA])
    def holen(url):
        raise http.RobotsNichtErreichbar('synthetisch')
    assert k.belegt(ANTWORT, FIRMA, holen) is False
    assert k.main('privat', frage=lambda *a, **kw: [ANTWORT], db=db, korrektur_pfad=pfad, holen=holen) == 0
    assert not patches and db.staende['Beispiel']['hash']


@pytest.mark.parametrize('felder, diagnosen', [
    ({'status': 'portal_nicht_unterstuetzt'}, {}),
    ({'status': 'keine_stellen_de'}, {}),
    ({'status': 'offen'}, {'Beispiel': 'anbieter_workday'}),
    ({'status': 'offen'}, {'Beispiel': 'keine_stellen_de'}),
    ({'website': 'https://www.stepstone.de/firma'}, {}),
])
def test_kandidaten_nur_firmen_die_einen_treffer_bekommen_koennen(felder, diagnosen):
    assert k.kandidaten([{**FIRMA, **felder}], diagnosen) == []


def test_kandidaten_ohne_website_und_leerer_status_bleiben():
    ohne = {**FIRMA, 'website': '', 'status': ''}
    zweite = {**FIRMA, 'name': 'Zeta', 'website': '', 'status': None}
    assert k.kandidaten([zweite, ohne], {}) == [ohne, zweite]


# Q634: Firma ohne bekannte Website; Claudes Fund zählt nur mit Gegenprobe (Belegseite abrufbar, Firmenname auf Seite/Impressum).
OHNE = {**FIRMA, 'website': ''}
KEINE_IDENTITAET = lambda namen, **kw: {}


def seiten(tabelle, aufrufe=None):
    def holen(url):
        if aufrufe is not None:
            aufrufe.append(url)
        if url not in tabelle:
            raise OSError('synthetisch: nicht abrufbar')
        return SimpleNamespace(text=tabelle[url], url=url)
    return holen


def privat_lauf(tmp_path, firma, holen):
    pfad, db, patches, _ = umgebung(tmp_path, [], [firma])
    assert k.main('privat', frage=lambda *a, **kw: [{**ANTWORT, 'name': firma['name']}], db=db, korrektur_pfad=pfad,
                  holen=holen, identitaeten=KEINE_IDENTITAET) == 0
    return db, patches


KARRIERE = '<a href="https://jobs.beispiel.example">Stellen</a>'


def test_ohne_website_beleg_mit_firmenname_auf_seite_wird_vorschlag(tmp_path):
    db, patches = privat_lauf(tmp_path, {**OHNE, 'name': 'Beispiel GmbH'},
                              seiten({ANTWORT['quelle']: '<h1>BEISPIEL - Karriere</h1>' + KARRIERE}))
    assert patches and patches[0][1]['website'] == ANTWORT['website']


def test_ohne_website_name_nur_im_impressum_reicht(tmp_path):
    aufrufe = []
    holen = seiten({ANTWORT['quelle']: KARRIERE + '<a href="/impressum">Impressum</a>',
                    'https://beispiel.example/impressum': '<p>Beispiel GmbH, Musterweg 1</p>'}, aufrufe)
    db, patches = privat_lauf(tmp_path, OHNE, holen)
    assert patches and aufrufe == [ANTWORT['quelle'], 'https://beispiel.example/impressum']


@pytest.mark.parametrize('tabelle', [
    {ANTWORT['quelle']: KARRIERE + '<p>Willkommen bei Anderer Name</p>'},                      # Name fehlt (Namensvetter)
    {ANTWORT['quelle']: KARRIERE + '<p>Beispiel</p>'},                                          # nur Namensteil
    {ANTWORT['quelle']: KARRIERE + '<a href="https://fremd.example/impressum">Impressum</a>',  # Impressum auf fremder Domain
     'https://fremd.example/impressum': '<p>Beispiel Technik</p>'},
    {},                                                                                         # Belegseite nicht abrufbar
])
def test_ohne_website_ohne_gegenprobe_kein_treffer(tmp_path, tabelle):
    db, patches = privat_lauf(tmp_path, {**OHNE, 'name': 'Beispiel Technik'}, seiten(tabelle))
    assert not patches and db.staende['Beispiel Technik']['hash']


def test_oeffentlicher_treffer_schreibt_keinen_suchstand_vor_dem_pr(tmp_path):
    pfad, db, _, _ = umgebung(tmp_path, [FIRMA])
    assert k.main('oeffentlich', frage=lambda *a, **kw: [ANTWORT], db=db, korrektur_pfad=pfad, holen=belege) == 0
    assert pfad.exists() and 'Beispiel' not in db.staende


def test_sperre_gilt_auch_fuer_www_und_vereinigt_alte_und_neue_hosts():
    from scraper.einrichtung import host_pruefung, sperrhosts
    f = {**FIRMA, 'website': 'https://firma.example', 'status_grund': 'lehnt Abruf ab (403)'}
    with pytest.raises(Exception):
        host_pruefung(sperrhosts(f))('https://www.firma.example/jobs')
    assert k.pruefe_antwort([{**ANTWORT, 'website': 'https://www.firma.example', 'careers_url': 'https://www.firma.example/jobs',
                              'quelle': 'https://www.firma.example/karriere'}], [{**f, 'website': 'https://www.firma.example'}]) == []
    g = {**f, 'website': 'https://neu.example', 'careers_url': 'https://neu.example/jobs', '_suchstand': {'gesperrte_hosts': ['alt.example']}}
    assert sperrhosts(g) == {'alt.example', 'neu.example'}


def test_impressum_weiterleitung_auf_fremde_domain_gilt_nicht(tmp_path):
    # N2: holen(impressum) landet nach Weiterleitung auf einer fremden Domain, die den Namen nennt.
    def holen(url):
        if url == ANTWORT['quelle']:
            return SimpleNamespace(text=KARRIERE + '<a href="/impressum">Impressum</a>', url=url)
        return SimpleNamespace(text='<p>Beispiel GmbH</p>', url='https://fremd.example/impressum')
    db, patches = privat_lauf(tmp_path, OHNE, holen)
    assert not patches


@pytest.mark.parametrize('name,text,erwartet', [
    ('Beispiel AG', '<p>BEISPIEL</p>', True),
    ('Beispiel SE', '<p>beispiel</p>', True),
    ('Beispiel AG & Co. KG', '<p>BeIsPiEl</p>', True),
    ('AB GmbH', '<p>AB</p>', False),   # Kern unter 3 Zeichen
    ('X SE', '<p>X</p>', False),
])
def test_name_auf_seite_gross_klein_und_kurze_namen(name, text, erwartet):
    assert k._name_auf_seite(name, text) is erwartet


def test_lies_chatgpt_eine_antwort_je_firma(tmp_path):
    kopf = 'name,feld,wert,quelle\r\n'
    (tmp_path / 'korrekturen-teil-2.csv').write_bytes(('﻿' + kopf
        + 'Zwei,careers_url,https://jobs.zwei.example,https://zwei.example/karriere\r\n').encode('utf-8'))
    (tmp_path / 'korrekturen-teil-1.csv').write_bytes((kopf
        + '"Eins, AG",website,https://eins.example,https://eins.example/impressum\r\n'
        + '"Eins, AG",careers_url,https://eins.example/jobs,https://eins.example/karriere\r\n'
        + 'NurWebsite,website,https://nur.example,https://nur.example\r\n').encode('utf-8'))
    assert k.lies_chatgpt(tmp_path) == [
        {'name': 'Eins, AG', 'website': 'https://eins.example', 'careers_url': 'https://eins.example/jobs', 'quelle': 'https://eins.example/karriere'},
        {'name': 'Zwei', 'website': None, 'careers_url': 'https://jobs.zwei.example', 'quelle': 'https://zwei.example/karriere'}]


def chatgpt_ordner(tmp_path, zeilen):
    ordner = tmp_path / 'chatgpt'
    ordner.mkdir()
    with open(ordner / 'korrekturen-teil-1.csv', 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['name', 'feld', 'wert', 'quelle'])
        w.writerows(zeilen)
    return ordner


def chatgpt_zeile(name, website=None):
    host = f'https://{name.lower()}.example'
    zeilen = [[name, 'website', website, host]] if website else []
    return zeilen + [[name, 'careers_url', host + '/jobs', host + '/karriere']]


def chatgpt_seite(url):
    return SimpleNamespace(text='<a href="' + url.replace('/karriere', '/jobs') + '">Stellen</a>', url=url)


def test_chatgpt_privat_in_db_oeffentlich_als_korrekturzeilen(tmp_path, capsys):
    private = {**FIRMA, 'name': 'Privat'}
    ohne = {**FIRMA, 'name': 'OhneWebsite', 'website': ''}
    pfad, db, patches, _ = umgebung(tmp_path, [FIRMA], [private, ohne])
    ordner = chatgpt_ordner(tmp_path, [
        ['Beispiel', 'careers_url', 'https://jobs.beispiel.example', ANTWORT['quelle']],
        ['Privat', 'careers_url', ANTWORT['careers_url'], ANTWORT['quelle']],
        ['OhneWebsite', 'website', 'https://ohne.example', 'https://ohne.example'],
        ['OhneWebsite', 'careers_url', 'https://ohne.example/jobs', 'https://ohne.example/karriere']])
    def holen(url):
        if 'ohne.example' in url:
            return SimpleNamespace(text='<p>OhneWebsite</p><a href="/jobs">Stellen</a>', url=url)
        return belege(url)
    assert k.chatgpt(ordner, db=db, holen=holen, heute=date(2026, 12, 20), korrektur_pfad=pfad, ausgabe=tmp_path / 'aus.csv') == 0
    assert patches == [('Privat', {'website': ANTWORT['website'], 'careers_url': ANTWORT['careers_url'], 'status_grund': '', 'status': 'offen'}),
                       ('OhneWebsite', {'website': 'https://ohne.example', 'careers_url': 'https://ohne.example/jobs', 'status_grund': '', 'status': 'offen'})]
    assert db.staende['Privat']['hash'] == k.such_hash({**private, 'careers_url': ANTWORT['careers_url']})
    assert (tmp_path / 'aus.csv').read_text(encoding='utf-8-sig') == 'name,feld,wert,quelle\nBeispiel,website,https://beispiel.example,ChatGPT 2026-12-20: https://beispiel.example/karriere\nBeispiel,careers_url,https://jobs.beispiel.example,ChatGPT 2026-12-20: https://beispiel.example/karriere\n'
    assert not pfad.exists()  # data/firmen_korrekturen.csv bleibt unberührt
    assert 'ChatGPT-Import: geprüft 3, privat 2, öffentlich 1, abgelehnt 0, übersprungen 0, vertagt 0' in capsys.readouterr().out


def test_chatgpt_lehnt_ab_und_ueberspringt(tmp_path, capsys):
    def f(name, **felder):
        return {**FIRMA, 'name': name, 'website': f'https://{name.lower()}.example', **felder}
    privat = [f('Fremd'), f('Unbelegt'), f('Aktiv', status='aktiv'), f('Fertig', careers_url='https://fertig.example/jobs'),
              f('Genauer', careers_url='https://genauer.example/jobs/suche'), f('Workday')]
    pfad, db, patches, _ = umgebung(tmp_path, [FIRMA], privat)
    db.firmen_diagnosen = lambda: {'Workday': 'anbieter_workday'}
    zeilen = [['Fremd', 'careers_url', 'https://fremd.example/jobs', 'https://fremde.example/karriere']]
    zeilen.append(['Unbelegt', 'careers_url', 'https://boards.greenhouse.io/unbelegt', 'https://unbelegt.example/karriere'])
    for name in ('Aktiv', 'Fertig', 'Genauer', 'Workday', 'Unbekannt'):
        zeilen += chatgpt_zeile(name)
    aufrufe = []
    def holen(url):
        aufrufe.append(url)
        return SimpleNamespace(text='<p>nichts</p>', url=url)
    assert k.chatgpt(chatgpt_ordner(tmp_path, zeilen), db=db, holen=holen, korrektur_pfad=pfad, ausgabe=tmp_path / 'aus.csv') == 0
    assert patches == [] and not (tmp_path / 'aus.csv').exists() and aufrufe == ['https://unbelegt.example/karriere', 'https://boards.greenhouse.io/unbelegt']
    out = capsys.readouterr().out
    for zeile in ('abgelehnt (Regel): Fremd', 'abgelehnt (Beleg): Unbelegt', 'übersprungen (aktiv): Aktiv', 'übersprungen (eingetragen): Fertig',
                  'übersprungen (genauer bekannt): Genauer',
                  'übersprungen (unbekannt): Unbekannt', 'übersprungen (vergeben): Workday'):
        assert 'ChatGPT-Import ' + zeile in out
    assert 'geprüft 7, privat 0, öffentlich 0, abgelehnt 2, übersprungen 5, vertagt 0' in out


def test_chatgpt_budget_vertagt(tmp_path, capsys):
    pfad, db, patches, _ = umgebung(tmp_path, [FIRMA], [{**FIRMA, 'name': 'Privat', 'website': 'https://privat.example'}])
    def holen(url):
        raise AssertionError('nach Fristende darf nichts abgerufen werden')
    assert k.chatgpt(chatgpt_ordner(tmp_path, chatgpt_zeile('Privat')), db=db, holen=holen, korrektur_pfad=pfad, budget_min=0) == 0
    assert patches == [] and 'vertagt 1' in capsys.readouterr().out


# ausfall("firmenseite", "robots")
# ausfall("firmenseite", "403")
# ausfall("firmenseite", "timeout")
def test_chatgpt_firmenseite_ausfall_nur_diese_firma(tmp_path, capsys):
    privat = [{**FIRMA, 'name': n, 'website': f'https://{n.lower()}.example'} for n in 'ABC']
    pfad, db, patches, _ = umgebung(tmp_path, [FIRMA], privat)
    zeilen = [z for n in 'ABC' for z in chatgpt_zeile(n)]
    def holen(url):
        if 'a.example' in url:
            raise k.http.VerbotenDurchRobots(url)
        if 'b.example' in url:
            raise OSError('403')
        return chatgpt_seite(url)
    assert k.chatgpt(chatgpt_ordner(tmp_path, zeilen), db=db, holen=holen, korrektur_pfad=pfad) == 0
    assert [p[0] for p in patches] == ['C']
    out = capsys.readouterr().out
    assert 'abgelehnt (Beleg, VerbotenDurchRobots): A' in out and 'abgelehnt (Beleg, OSError): B' in out


# ausfall("supabase", "5xx")
def test_chatgpt_supabase_ausfall_bricht_ab(tmp_path, capsys):
    pfad, db, _, _ = umgebung(tmp_path, [FIRMA], [{**FIRMA, 'name': 'Privat', 'website': 'https://privat.example'}])
    def kaputt(*a):
        raise OSError('502')
    db.setze_einrichtung = kaputt
    assert k.chatgpt(chatgpt_ordner(tmp_path, chatgpt_zeile('Privat')), db=db, holen=chatgpt_seite, korrektur_pfad=pfad) == 1
    assert 'ChatGPT-Import fehlgeschlagen' in capsys.readouterr().out


def test_chatgpt_gespeicherter_sperrhost_wird_beachtet_und_bleibt(tmp_path, capsys):
    pfad, db, patches, _ = umgebung(tmp_path, [FIRMA], [{**FIRMA, 'name': 'Privat'}])
    db.staende['Privat'] = {'gesperrte_hosts': ['jobs.beispiel.example']}
    def holen(url):
        raise AssertionError('auf gesperrtem Host darf nichts abgerufen werden')
    ordner = chatgpt_ordner(tmp_path, [['Privat', 'careers_url', 'https://jobs.beispiel.example', ANTWORT['quelle']]])
    assert k.chatgpt(ordner, db=db, holen=holen, korrektur_pfad=pfad) == 0
    assert patches == [] and 'ChatGPT-Import abgelehnt (Regel): Privat' in capsys.readouterr().out
    # anderer gültiger Host wird übernommen, der alte Sperrhost bleibt gespeichert
    neu = 'https://karriere.beispiel.example'
    (tmp_path / 'zwei').mkdir()
    ordner = chatgpt_ordner(tmp_path / 'zwei', [['Privat', 'careers_url', neu, ANTWORT['quelle']]])
    assert k.chatgpt(ordner, db=db, holen=lambda u: SimpleNamespace(text=f'<a href="{neu}">Stellen</a>', url=u), korrektur_pfad=pfad) == 0
    assert patches and patches[0][1]['careers_url'] == neu
    assert 'jobs.beispiel.example' in db.staende['Privat']['gesperrte_hosts']


def test_chatgpt_leerer_ordner_schlaegt_fehl(tmp_path, capsys):
    pfad, db, _, _ = umgebung(tmp_path, [FIRMA])
    leer = tmp_path / 'leer'
    leer.mkdir()
    assert k.chatgpt(leer, db=db, holen=chatgpt_seite, korrektur_pfad=pfad) == 1
    assert 'ChatGPT-Import fehlgeschlagen; keine Korrekturzeilen in' in capsys.readouterr().out


def test_such_hash_haengt_nicht_an_suchversion(monkeypatch):
    firma = {'name': 'Muster GmbH', 'website': 'https://muster.example', 'careers_url': ''}
    erwartet = hashlib.sha256(json.dumps(['Muster GmbH', 'https://muster.example', '', 2], ensure_ascii=False).encode()).hexdigest()
    monkeypatch.setattr(einrichtung, 'SUCHVERSION', 99)
    monkeypatch.setattr(k, 'SUCHVERSION', 99, raising=False)  # falls wieder direkt importiert
    assert k.SUCHHASH_VERSION == 2
    assert k.such_hash(firma) == erwartet


GESPERRT = {**FIRMA, 'website': 'https://www.beispiel.example', 'status_grund': 'lehnt Abruf ab (403)'}
A_GESPERRT = {**ANTWORT, 'website': 'https://www.beispiel.example', 'quelle': 'https://www.beispiel.example/karriere'}


def nur_karriereseite(text, ziel=None):
    """Hauptdomain gesperrt: jeder Abruf dort ist ein Fehler im Test, nur die Karriereseite antwortet."""
    def holen(url):
        assert 'www.beispiel.example' not in url, 'gesperrter Host wurde abgerufen'
        return SimpleNamespace(text=text, url=ziel or url)
    return holen


def test_gesperrte_hauptdomain_karriereseite_der_eigenen_domain_reicht(tmp_path):
    pfad, db, patches, _ = umgebung(tmp_path, [], [GESPERRT])
    assert k.main('privat', frage=lambda *a, **kw: [A_GESPERRT], db=db, korrektur_pfad=pfad,
                  holen=nur_karriereseite('<h1>Offene Stellen</h1>')) == 0
    assert patches[0][1]['careers_url'] == ANTWORT['careers_url']
    assert db.staende['Beispiel']['gesperrte_hosts'] == ['beispiel.example']


@pytest.mark.parametrize('text, erwartet', [
    ('<h1>Jobs bei Beispiel</h1><a href="https://www.beispiel.example/impressum">Impressum</a>', True),
    ('<h1>Jobs bei Beispiel</h1>', False),                                                  # Namensvetter: kein Link zur Firma
    ('<h1>Jobs bei Andere</h1><a href="https://www.beispiel.example">Partner</a>', False),  # Link, aber anderer Name
])
def test_gesperrte_hauptdomain_fremdes_board_braucht_name_und_link(text, erwartet):
    a = {**A_GESPERRT, 'careers_url': 'https://boards.greenhouse.io/beispiel'}
    assert k.belegt(a, GESPERRT, nur_karriereseite(text)) is erwartet


def test_nicht_erreichbare_hauptdomain_nutzt_ebenfalls_die_karriereseite():
    def holen(url):
        if 'www.' in url:
            raise OSError('Timeout')
        return SimpleNamespace(text='<h1>Stellen</h1>', url=url)
    assert k.belegt(A_GESPERRT, {**GESPERRT, 'status_grund': 'Website nicht erreichbar'}, holen) is True


def test_karriereseite_die_auf_gesperrten_host_weiterleitet_gilt_nicht():
    assert k.belegt(A_GESPERRT, GESPERRT, nur_karriereseite('x', 'https://www.beispiel.example/jobs')) is False


def test_ohne_bekannte_website_kein_ersatzbeleg():
    def holen(url):
        if 'www.' in url:
            raise OSError('403')
        return SimpleNamespace(text='<h1>Beispiel</h1>', url=url)
    assert k.belegt(A_GESPERRT, {**FIRMA, 'website': ''}, holen) is False


# 28.12.2026: Der ChatGPT-Import verwarf 161 Vorschläge am Beleg, 66 davon mit Belegseite = Karriereseite (Weiterleitung, JavaScript-Menü).
EIGENE = {**ANTWORT, 'careers_url': 'https://beispiel.example/karriere'}


def umleitend(tabelle):
    def holen(url):
        if url not in tabelle:
            raise OSError('synthetisch: nicht abrufbar')
        ziel, text = tabelle[url]
        return SimpleNamespace(text=text, url=ziel)
    return holen


@pytest.mark.parametrize('website, quelle, seiten_, erwartet', [
    # Belegseite = Karriereseite, die Firma leitet nur auf die Sprachfassung um
    (FIRMA['website'], '/karriere', {'/karriere': ('/de/karriere/', '<h1>Jobs</h1>')}, True),
    ('', '/karriere', {'/karriere': ('/de/karriere/', '<h1>Beispiel: Jobs</h1>')}, True),
    ('', '/karriere', {'/karriere': ('/de/karriere/', '<h1>Andere: Jobs</h1>')}, False),       # Namensvetter bleibt draußen
    # Startseite nennt die Karriereseite nicht wörtlich: anderer Link, Zusatz ?utm=, JavaScript-Menü
    (FIRMA['website'], '', {'': ('', '<a href="/de/karriere/">Jobs</a>'), '/karriere': ('/de/karriere/', '')}, True),
    (FIRMA['website'], '', {'': ('', '<a href="/karriere?utm=nav">Jobs</a>'), '/karriere': ('/karriere', '')}, True),
    (FIRMA['website'], '', {'': ('', '<div id="app"></div>'), '/karriere': ('/karriere', '')}, True),
    # Seite gibt es nicht mehr: nicht abrufbar oder Umleitung auf die Startseite
    (FIRMA['website'], '', {'': ('', '')}, False),
    (FIRMA['website'], '', {'': ('', ''), '/karriere': ('/', '<h1>Willkommen</h1>')}, False),
])
def test_karriereseite_auf_eigener_domain_braucht_keinen_woertlichen_link(website, quelle, seiten_, erwartet):
    basis = 'https://beispiel.example'
    tabelle = {basis + u: (basis + z, text) for u, (z, text) in seiten_.items()}
    assert k.belegt({**EIGENE, 'quelle': basis + quelle}, {**FIRMA, 'website': website}, umleitend(tabelle)) is erwartet


@pytest.mark.parametrize('firmenseite, erwartet', [
    ('<a href="https://beispiel.careers/jobs">Karriere</a>', True),   # Lufthansa -> lufthansagroup.careers
    ('<a href="https://beispiel.careers/">Karriere</a>', False),
    ('<p>Beispiel</p>', False),
    (None, False),                                                    # Firmenseite nicht abrufbar
])
def test_eigene_karriere_domain_nur_mit_woertlichem_link_der_firmenseite(firmenseite, erwartet):
    a = {**ANTWORT, 'careers_url': 'https://beispiel.careers/jobs'}
    # Die fremde Seite nennt Firma und Firmenlink: Das kann jedes Firmenprofil einer Jobseite und zählt deshalb nicht.
    tabelle = {a['careers_url']: (a['careers_url'], '<h1>Beispiel</h1><a href="https://beispiel.example">Website</a>')}
    if firmenseite is not None:
        tabelle[a['quelle']] = (a['quelle'], firmenseite)
    assert k.pruefe_antwort([a], [FIRMA]) == [a]
    assert k.belegt(a, FIRMA, umleitend(tabelle)) is erwartet


def test_karriereseite_die_auf_fremde_domain_umleitet_gilt_nicht():
    tabelle = {ANTWORT['quelle']: (ANTWORT['quelle'], ''), ANTWORT['careers_url']: ('https://fremd.example/jobs', '<h1>Beispiel</h1>')}
    assert k.belegt(ANTWORT, FIRMA, umleitend(tabelle)) is False


def test_gesperrte_firmen_werden_einmal_neu_gesucht_und_nur_einmal(tmp_path):
    alt = hashlib.sha256(json.dumps(['Beispiel', GESPERRT['website'], None, 2], ensure_ascii=False).encode()).hexdigest()
    assert k.kandidaten([{**GESPERRT, '_suchstand': {'hash': alt}}], {}) and not k.kandidaten([{**FIRMA, 'website': GESPERRT['website'], '_suchstand': {'hash': alt}}], {})
    pfad, db, _, _ = umgebung(tmp_path, [], [GESPERRT])
    assert k.main('privat', frage=lambda *a, **kw: [], db=db, korrektur_pfad=pfad, holen=belege) == 0
    assert not k.kandidaten([{**GESPERRT, '_suchstand': db.staende['Beispiel']}], {})


def test_treffer_bei_gesperrter_firma_loest_nach_der_einrichtung_keine_neue_suche_aus(tmp_path):
    pfad, db, patches, _ = umgebung(tmp_path, [], [GESPERRT])
    k.main('privat', frage=lambda *a, **kw: [A_GESPERRT], db=db, korrektur_pfad=pfad, holen=nur_karriereseite('<h1>Stellen</h1>'))
    danach = {**GESPERRT, **patches[0][1], 'status_grund': 'Karriereseite nicht gefunden', '_suchstand': db.staende['Beispiel']}
    assert k.kandidaten([danach], {}) == []


def test_log_nennt_vorschlaege_ohne_beleg_nur_als_zahl(tmp_path, capsys):
    pfad, db, _, _ = umgebung(tmp_path, [], [FIRMA])
    k.main('privat', frage=lambda *a, **kw: [{**ANTWORT, 'careers_url': 'https://boards.greenhouse.io/beispiel'}], db=db, korrektur_pfad=pfad,
           holen=lambda u: SimpleNamespace(text='', url=u))
    aus = capsys.readouterr().out
    assert 'Geprüft: 1 Gefunden: 0 Vorschläge ohne Beleg: 1' in aus and 'Beispiel' not in aus


@pytest.mark.parametrize('bekannt, fund, neu', [
    ('', 'https://jobs.beispiel.example', True),
    ('https://www.beispiel.example/karriere', 'https://jobs.beispiel.example', True),
    ('https://jobs.beispiel.example/de/', 'https://jobs.beispiel.example/de/suche', True),   # genauer als bisher
    ('https://jobs.beispiel.example/de/suche', 'https://jobs.beispiel.example/deutschland', True),
    ('https://jobs.beispiel.example/', 'https://jobs.beispiel.example', False),
    ('https://jobs.beispiel.example/de/suche?land=DE', 'https://jobs.beispiel.example/de/suche', False),
    ('https://jobs.beispiel.example/de/suche?land=DE', 'https://jobs.beispiel.example/', False),
])
def test_bekannte_oder_ungenauere_adresse_ersetzt_nichts(tmp_path, bekannt, fund, neu):
    firma = {**FIRMA, 'name': 'Privat', 'careers_url': bekannt}
    pfad, db, patches, _ = umgebung(tmp_path, [FIRMA], [firma])
    seite = lambda url: SimpleNamespace(text=f'<a href="{fund}">Stellen</a>', url=url)
    assert k.main('privat', frage=lambda *a, **kw: [{**ANTWORT, 'name': 'Privat', 'careers_url': fund}], db=db, korrektur_pfad=pfad, holen=seite) == 0
    assert bool(patches) == neu


def test_frueher_ersetzte_korrektur_kommt_nicht_zurueck(tmp_path, capsys):
    """PR #214 (27.12.2026): Die Suche schlug eine Adresse vor, die eine spätere Korrektur schon ersetzt hatte."""
    pfad, db, _, _ = umgebung(tmp_path, [FIRMA])
    alt = ('name,feld,wert,quelle\nBeispiel,careers_url,https://jobs.beispiel.example,Suche\n'
           'Beispiel,careers_url,https://suche.beispiel.example/liste,Hand\n')
    pfad.write_text(alt, encoding='utf-8')
    assert k.main('oeffentlich', frage=lambda *a, **kw: [ANTWORT], db=db, korrektur_pfad=pfad, holen=belege) == 0
    assert pfad.read_text(encoding='utf-8') == alt
    assert 'Schon bekannt: 1' in capsys.readouterr().out
