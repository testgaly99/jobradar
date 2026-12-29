import csv
import json
import socket
from datetime import date, timedelta
from types import SimpleNamespace

import pytest

from scraper import karriere_suche as k
from scraper.claude_cli import AboLimit, ClaudeFehler, UngueltigeAntwort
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


def test_buendel_fuenf_grenze_achtzig_und_rang(tmp_path):
    firmen = [{**FIRMA, 'name': f'Firma{i:02}', 'rang': 90-i} for i in range(85)]
    assert k.kandidaten(firmen, {})[0]['name'] == 'Firma84'
    pfad, db, _, _ = umgebung(tmp_path, firmen)
    laengen = []
    def frage(prompt, **kw):
        laengen.append(len(json.loads(prompt.split('\n')[-1])))
        return []
    assert k.main('oeffentlich', frage=frage, db=db, korrektur_pfad=pfad) == 0
    assert laengen == [5] * 16


def test_wikidata_nur_fuer_die_auswahl_und_fortschritt_sichtbar(tmp_path, capsys):
    ohne_website = [{**FIRMA, 'name': f'Firma{i:02}', 'website': ''} for i in range(85)]
    pfad, db, _, _ = umgebung(tmp_path, [], ohne_website)
    gefragt = []
    assert k.main('privat', frage=lambda *a, **kw: [], db=db, korrektur_pfad=pfad,
                  identitaeten=lambda namen, **kw: gefragt.extend(namen) or {}) == 0
    assert len(gefragt) == k.GRENZE  # 09.12.: Wikidata für alle privaten Firmen fraß die 90 Minuten
    out = capsys.readouterr().out
    assert 'Karriere-Suche: 80 Firmen ausgewählt' in out and 'Bündel 16 von 16' in out and 'Firma' not in out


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
    assert len(aufrufe) == 3


def test_nicht_eindeutig_privat_diagnose_ohne_datei(tmp_path):
    pfad, db, patches, diagnosen = umgebung(tmp_path, [], [FIRMA])
    assert k.main('privat', frage=lambda *a, **kw: [], db=db, korrektur_pfad=pfad) == 0
    assert db.staende['Beispiel']['versuche'] == 1
    assert not patches and not pfad.exists()


def test_zweiter_lauf_sucht_firma_81_statt_dieselben_achtzig(tmp_path):
    firmen = [{**FIRMA, 'name': f'Firma{i:02}'} for i in range(81)]
    pfad, db, _, _ = umgebung(tmp_path, firmen)
    prompts = []
    def frage(prompt, **kw):
        prompts.append(json.loads(prompt.split('\n')[-1]))
        return []
    for _ in range(2):
        assert k.main('oeffentlich', frage=frage, db=db, korrektur_pfad=pfad) == 0
    assert len(prompts) == 17 and prompts[-1][0]['name'] == 'Firma80'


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
    assert not patches and db.staende['Beispiel']['versuche'] == 1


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
    assert not patches and db.staende['Beispiel Technik']['versuche'] == 1


def test_oeffentlicher_treffer_rueckt_ans_ende_der_schlange(tmp_path):
    # Sonst stünde ein Fund, den die Einrichtung nicht lesen kann, jede Nacht wieder ganz vorn.
    pfad, db, _, _ = umgebung(tmp_path, [FIRMA])
    assert k.main('oeffentlich', frage=lambda *a, **kw: [ANTWORT], db=db, korrektur_pfad=pfad, holen=belege) == 0
    assert pfad.exists() and db.staende['Beispiel']['am'] == date.today().isoformat()


def test_sperre_gilt_auch_fuer_www_und_vereinigt_alte_und_neue_hosts():
    from scraper.einrichtung import host_pruefung, sperrhosts
    f = {**FIRMA, 'website': 'https://firma.example', 'status_grund': 'lehnt Abruf ab (403)'}
    with pytest.raises(Exception):
        host_pruefung(sperrhosts(f))('https://www.firma.example/jobs')
    assert k.pruefe_antwort([{**ANTWORT, 'website': 'https://www.firma.example', 'careers_url': 'https://www.firma.example/jobs',
                              'quelle': 'https://www.firma.example/karriere'}], [{**f, 'website': 'https://www.firma.example'}]) == []
    g = {**f, 'website': 'https://neu.example', 'careers_url': 'https://neu.example/jobs', '_suchstand': {'gesperrte_hosts': ['alt.example']}}
    assert sperrhosts(g) == {'alt.example', 'neu.example'}


def test_vermerkte_karrieresperre_sperrt_die_lesbare_website_nicht():
    from scraper.einrichtung import sperrhosts
    f = {**FIRMA, 'website': 'https://www.firma.example', 'careers_url': 'https://jobs.firma.example/', 'status_grund': 'robots.txt verbietet Abruf'}
    assert sperrhosts({**f, '_suchstand': {'gesperrte_hosts': ['jobs.firma.example']}}) == {'jobs.firma.example'}
    assert sperrhosts(f) == {'jobs.firma.example', 'firma.example'}  # ohne Vermerk bleibt unklar, wer abgelehnt hat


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
    ('Knorr Bremse', '<p>Knorr-Bremse</p>', True),
    ('Check 24', '<p>CHECK24</p>', True),
    ('Arcelor-Mittal', '<p>ArcelorMittal</p>', True),
    ('Işbank', '<p>İşbank</p>', True),
    ('H&Z', '<p>H&amp;Z</p>', True),
    ('Wave', '<p>Microwave</p>', False),
    ('Check 24', '<p>Check in 24 Stunden</p>', False),
    ('Müller GmbH', '<p>M&uuml;ller</p>', True),
    ('S&T AG', '<p>St. Gallen</p>', False),   # Kurznamen nur wörtlich
    ('S&T AG', '<p>S&amp;T</p>', True),
    ('C&A', '<p>ca. 5 Tage</p>', False),
])
def test_name_auf_seite_gross_klein_und_kurze_namen(name, text, erwartet):
    assert k._name_auf_seite(name, text) is erwartet


def test_lies_chatgpt_sammelt_alle_kandidaten_je_firma(tmp_path):
    kopf = 'name,feld,wert,quelle\r\n'
    (tmp_path / 'korrekturen-teil-2.csv').write_bytes(('\ufeff' + kopf
        + 'Zwei,careers_url,https://jobs.zwei.example,https://zwei.example/karriere\r\n').encode('utf-8'))
    (tmp_path / 'korrekturen-teil-1.csv').write_bytes((kopf
        + '"Eins, AG",website,https://eins.example,https://eins.example/impressum\r\n'
        + '"Eins, AG",careers_url,https://eins.example/jobs,https://eins.example/karriere\r\n'
        + '"Eins, AG",careers_url,https://jobs.eins.example,https://eins.example\r\n'
        + '"Eins, AG",alias,EINS,\r\n'
        + 'NurWebsite,website,https://nur.example,https://nur.example\r\n').encode('utf-8'))
    (tmp_path / 'korrekturen-teil-3.csv').write_bytes(('name,feld,wert,quelle,beleg\r\n'
        + 'Zwei,careers_url,https://zwei.example/jobs,https://zwei.example,websuche\r\n').encode('utf-8'))
    assert k.lies_chatgpt(tmp_path) == [
        {'name': 'Eins, AG', 'website': 'https://eins.example', 'alias': ['EINS'], 'kandidaten': [
            ('https://eins.example/jobs', 'https://eins.example/karriere', ''), ('https://jobs.eins.example', 'https://eins.example', '')]},
        {'name': 'NurWebsite', 'website': 'https://nur.example', 'alias': [], 'kandidaten': []},
        {'name': 'Zwei', 'website': None, 'alias': [], 'kandidaten': [
            ('https://jobs.zwei.example', 'https://zwei.example/karriere', ''), ('https://zwei.example/jobs', 'https://zwei.example', 'websuche')]}]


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
    assert db.staende['Privat'] == {'am': '2026-12-20', 'versuche': 0, 'gesperrte_hosts': [], 'abgelehnt': []}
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
        return SimpleNamespace(text='<p>nichts</p>', content=b'<p>nichts</p>', url=url)  # HTML auch statt der Sitemap
    assert k.chatgpt(chatgpt_ordner(tmp_path, zeilen), db=db, holen=holen, korrektur_pfad=pfad, ausgabe=tmp_path / 'aus.csv') == 0
    assert patches == [] and not (tmp_path / 'aus.csv').exists() and aufrufe == [
        'https://fremd.example', 'https://fremd.example/sitemap.xml', 'https://unbelegt.example/karriere', 'https://boards.greenhouse.io/unbelegt',
        'https://unbelegt.example', 'https://unbelegt.example/sitemap.xml']  # zuletzt Menü und Sitemap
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
        assert 'jobs.' not in url, 'auf gesperrtem Host darf nichts abgerufen werden'
        return SimpleNamespace(text='<p>nichts</p>', content=b'<p>nichts</p>', url=url)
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


# --- P197 (28.12.2026): Die Suche gibt nie auf ---

def eingaben(prompt):
    return json.loads(prompt.split('\n')[-1])


def test_keine_offene_firma_faellt_dauerhaft_heraus(tmp_path):
    """40 Tage mit einem Lauf je Tag und nie einem Fund: Jede Firma kommt immer wieder dran, jedes Mal mit anderer Suchart."""
    namen = [f'Firma{i:03}' for i in range(200)]
    besonders = [{'status_grund': 'mehrere Portale: lever, personio'}, {'status_grund': 'irgendein neuer Grund'},
                 {'website': 'https://www.stepstone.de/firma', 'status_grund': 'Website ist ein Jobportal (nicht abgerufen)'},
                 {'website': '', 'status_grund': 'keine Website bekannt'}, {'careers_url': 'https://beispiel.example/jobs'}, GESPERRT]
    privat = [{**FIRMA, **(besonders[i] if i < len(besonders) else {}), 'name': n} for i, n in enumerate(namen)]
    pfad, db, _, _ = umgebung(tmp_path, [], privat)
    gesucht = {n: [] for n in namen}
    start = date(2027, 1, 1)
    for tag in range(40):
        def frage(prompt, **kw):
            for e in eingaben(prompt):
                gesucht[e['name']].append((tag, e['suchhinweis']))
            return []
        assert k.main('privat', frage=frage, db=db, korrektur_pfad=pfad, heute=start + timedelta(days=tag), identitaeten=KEINE_IDENTITAET) == 0
    for n, liste in gesucht.items():
        tage = [t for t, _ in liste]
        assert len(tage) >= 4 and tage[0] <= 3 and all(7 <= b - a <= 10 for a, b in zip(tage, tage[1:])), (n, tage)
        assert len({h for _, h in liste[:4]}) == 4, n


def test_nie_gesuchte_zuerst_dann_aelteste_suche_und_ohne_adresse_vor_mit_adresse():
    def f(name, am=None, **felder):
        return {**FIRMA, 'name': name, '_suchstand': {'am': am} if am else {}, **felder}
    firmen = [f('Jung', '2026-12-20'), f('Alt', '2026-12-11'), f('NieMit', careers_url='https://a.example/jobs', rang=1), f('Nie'),
              f('Gestern', '2026-12-27'), f('Siebter', '2026-12-21')]
    assert [x['name'] for x in k.kandidaten(firmen, {}, date(2026, 12, 28))] == ['Nie', 'NieMit', 'Alt', 'Jung', 'Siebter']


def test_ratenbegrenzung_bleibt_bei_der_einrichtung():
    assert k.kandidaten([{**FIRMA, 'status_grund': 'Ratenbegrenzung, später erneut'}], {}) == []


def test_alter_eintrag_ohne_zaehler_gilt_als_ein_versuch(tmp_path):
    pfad, db, _, _ = umgebung(tmp_path, [], [FIRMA])
    db.staende['Beispiel'] = {'hash': 'alt', 'am': '2026-12-15', 'gesperrte_hosts': ['alt.example']}
    hinweise = []
    k.main('privat', frage=lambda p, **kw: hinweise.append(eingaben(p)[0]['suchhinweis']) or [], db=db, korrektur_pfad=pfad, heute=date(2026, 12, 28))
    assert hinweise == [k.SUCHHINWEISE[1]]
    assert db.staende['Beispiel'] == {'am': '2026-12-28', 'versuche': 2, 'gesperrte_hosts': ['alt.example'], 'abgelehnt': []}


def test_abgelehnte_adressen_gehen_mit_ausser_bei_der_normalen_suche(tmp_path):
    pfad, db, patches, _ = umgebung(tmp_path, [], [FIRMA])
    gesehen = []
    def frage(prompt, **kw):
        e = eingaben(prompt)[0]
        gesehen.append(e.get('schon_geprueft'))
        # einmal am Beleg gescheitert, einmal an der Regel (fremde Domain)
        fremd = {} if len(gesehen) % 2 else {'website': 'https://namensvetter.example'}
        return [{**ANTWORT, 'careers_url': f'https://jobs{len(gesehen)}.beispiel.example', **fremd}]
    def holen(url):
        raise OSError('synthetisch: nicht abrufbar')
    for n in range(8):
        assert k.main('privat', frage=frage, db=db, korrektur_pfad=pfad, heute=date(2027, 1, 1) + timedelta(days=7 * n), holen=holen) == 0
    adresse = lambda *n: [f'https://jobs{i}.beispiel.example' for i in n]
    assert gesehen[:5] == [None, adresse(1), adresse(1, 2), adresse(1, 2, 3), None]
    assert gesehen[7] == adresse(3, 4, 5, 6, 7) and not patches  # höchstens fünf, die neuesten


def test_ungueltiges_buendel_rueckt_ans_ende_ohne_versuch(tmp_path):
    firmen = [{**FIRMA, 'name': f'Firma{i:02}'} for i in range(11)]
    pfad, db, _, _ = umgebung(tmp_path, [], firmen)
    def frage(prompt, **kw):
        if len(eingaben(prompt)) == 5:
            raise UngueltigeAntwort('synthetisch')
        return []
    assert k.main('privat', frage=frage, db=db, korrektur_pfad=pfad, heute=date(2026, 12, 28)) == 0
    assert (db.staende['Firma00']['am'], db.staende['Firma00']['versuche']) == ('2026-12-28', 0)
    assert db.staende['Firma10']['versuche'] == 1


# ausfall("claude", "ungueltig")
def test_nur_ungueltige_antworten_machen_den_lauf_rot(tmp_path, capsys):
    pfad, db, _, _ = umgebung(tmp_path, [], [FIRMA])
    def frage(*a, **kw):
        raise UngueltigeAntwort('synthetisch')
    assert k.main('privat', frage=frage, db=db, korrektur_pfad=pfad) == 1
    assert 'keine einzige gültige Antwort' in capsys.readouterr().out


# ausfall("claude", "limit")
def test_abo_limit_behaelt_fertige_buendel_und_laesst_den_rest_vorn(tmp_path):
    firmen = [{**FIRMA, 'name': f'Firma{i:02}'} for i in range(11)]
    pfad, db, _, _ = umgebung(tmp_path, [], firmen)
    def frage(prompt, **kw):
        if len(eingaben(prompt)) < 5:
            raise AboLimit('synthetisch')
        return []
    assert k.main('privat', frage=frage, db=db, korrektur_pfad=pfad) == 1
    assert len(db.staende) == 10 and 'Firma10' not in db.staende


# ausfall("claude", "ausfall")
# ausfall("supabase", "5xx")
@pytest.mark.parametrize('wo', ['claude', 'supabase'])
def test_dienstausfall_ist_rot_und_verliert_keine_firma(tmp_path, wo):
    pfad, db, patches, _ = umgebung(tmp_path, [], [FIRMA])
    def frage(*a, **kw):
        if wo == 'claude':
            raise ClaudeFehler('synthetisch')
        return []
    if wo == 'supabase':
        def kaputt(*a):
            raise OSError('502')
        db.speichere_suchstand = kaputt
    assert k.main('privat', frage=frage, db=db, korrektur_pfad=pfad) == 1
    assert not db.staende and not patches


def test_ein_haengendes_buendel_blockiert_die_suche_nicht(tmp_path):
    firmen = [{**FIRMA, 'name': f'Firma{i:02}'} for i in range(11)]
    pfad, db, _, _ = umgebung(tmp_path, [], firmen)
    def frage(prompt, **kw):
        if 'Firma00' in prompt:
            raise ClaudeFehler('Zeitüberschreitung')
        return []
    assert k.main('privat', frage=frage, db=db, korrektur_pfad=pfad, heute=date(2026, 12, 28)) == 0
    assert db.staende['Firma10']['versuche'] == 1
    assert (db.staende['Firma00']['am'], db.staende['Firma00']['versuche']) == ('2026-12-28', 0)  # ans Ende, Versuch zählt nicht


def test_drei_haengende_buendel_kosten_nicht_jede_nacht_die_ganze_suche(tmp_path):
    firmen = [{**FIRMA, 'name': f'Firma{i:02}'} for i in range(20)]
    pfad, db, _, _ = umgebung(tmp_path, [], firmen)
    def frage(prompt, **kw):
        if any(f'Firma{i:02}' in prompt for i in range(15)):
            raise ClaudeFehler('Zeitüberschreitung')
        return []
    assert k.main('privat', frage=frage, db=db, korrektur_pfad=pfad, heute=date(2026, 12, 28)) == 1
    assert k.main('privat', frage=frage, db=db, korrektur_pfad=pfad, heute=date(2026, 12, 29)) == 0
    assert db.staende['Firma19']['versuche'] == 1


def test_403_einer_firma_sperrt_das_bewerbersystem_nicht_fuer_andere(tmp_path):
    privat = [{**FIRMA, 'name': n, 'website': f'https://{n.lower()}.example'} for n in ('Alfa', 'Beta')]
    pfad, db, patches, _ = umgebung(tmp_path, [FIRMA], privat)
    zeilen = [[n, 'careers_url', f'https://boards.greenhouse.io/{n.lower()}', f'https://{n.lower()}.example/'] for n in ('Alfa', 'Beta')]
    def holen(url):
        if url.endswith('/alfa'):
            raise http_fehler(403)
        return SimpleNamespace(text='<title>Jobs bei Beta</title><a href="https://beta.example/">Start</a>', content=b'', url=url)
    assert k.chatgpt(chatgpt_ordner(tmp_path, zeilen), db=db, holen=holen, korrektur_pfad=pfad) == 0
    assert [p[0] for p in patches] == ['Beta'] and db.staende['Beta']['gesperrte_hosts'] == []


def test_sperrgrund_verwechselt_zwei_abrufe_nicht():
    try:
        try:
            raise socket.gaierror('alte Website weg')
        except OSError:
            raise http_fehler(403)
    except OSError as e:
        assert k._sperrgrund(e) == 'lehnt Abruf ab (403)'


def test_403_gilt_im_lauf_fuer_den_ganzen_host():
    aufrufe = []
    def holen(url):
        aufrufe.append(url)
        raise http_fehler(403)
    hole = k._absagen_merken(holen)
    for url in ('https://www.beispiel.example/a', 'https://beispiel.example/b'):
        with pytest.raises(OSError):
            hole(url)
    assert aufrufe == ['https://www.beispiel.example/a']


def test_zeitbudget_beginnt_kein_neues_buendel(tmp_path, capsys):
    pfad, db, _, _ = umgebung(tmp_path, [], [FIRMA])
    def frage(*a, **kw):
        raise AssertionError('nach Fristende darf nicht gesucht werden')
    assert k.main('privat', frage=frage, db=db, korrektur_pfad=pfad, budget_min=0) == 0
    assert not db.staende and 'Zeitbudget erreicht' in capsys.readouterr().out


NUR_WEBSITE = {'name': 'Beispiel', 'website': 'https://beispiel.example', 'careers_url': '', 'quelle': ''}
START = 'https://beispiel.example/'
IMPRESSUM = '<a href="/impressum">Impressum</a>'


@pytest.mark.parametrize('tabelle, erwartet', [
    ({START: '<title>Beispiel | Startseite</title>'}, True),
    ({START: '<title>Willkommen</title>' + IMPRESSUM, START + 'impressum': '<p>Beispiel GmbH</p>'}, True),
    ({START: '<title>Tageszeitung</title><p>Beispiel meldet Gewinn</p>' + IMPRESSUM, START + 'impressum': '<p>Verlag</p>'}, False),
    ({START: '<title>Willkommen</title>'}, False),
    ({}, False),
])
def test_firma_ohne_website_website_allein_ist_ein_fund(tmp_path, tabelle, erwartet):
    pfad, db, patches, _ = umgebung(tmp_path, [], [OHNE])
    assert k.main('privat', frage=lambda *a, **kw: [NUR_WEBSITE], db=db, korrektur_pfad=pfad, holen=seiten(tabelle), identitaeten=KEINE_IDENTITAET) == 0
    assert patches == ([('Beispiel', {'website': 'https://beispiel.example', 'status_grund': '', 'status': 'offen'})] if erwartet else [])


def test_unbelegte_karriereseite_laesst_die_belegte_website_uebrig(tmp_path):
    pfad, db, patches, _ = umgebung(tmp_path, [], [OHNE])
    a = {**ANTWORT, 'careers_url': 'https://boards.greenhouse.io/fremde'}
    assert k.main('privat', frage=lambda *x, **kw: [a], db=db, korrektur_pfad=pfad, holen=seiten({START: '<title>Beispiel</title>'}),
                  identitaeten=KEINE_IDENTITAET) == 0
    assert patches == [('Beispiel', {'website': 'https://beispiel.example', 'status_grund': '', 'status': 'offen'})]
    assert db.staende['Beispiel']['abgelehnt'] == ['https://boards.greenhouse.io/fremde']


def test_website_allein_ist_bei_bekannter_website_kein_fund():
    assert k.pruefe_antwort([NUR_WEBSITE], [FIRMA]) == []


def test_oeffentlicher_website_fund_schreibt_nur_die_website(tmp_path):
    pfad, db, _, _ = umgebung(tmp_path, [OHNE])
    assert k.main('oeffentlich', frage=lambda *a, **kw: [NUR_WEBSITE], db=db, korrektur_pfad=pfad, heute=date(2026, 12, 28),
                  holen=seiten({START: '<title>Beispiel</title>'}), identitaeten=KEINE_IDENTITAET) == 0
    assert pfad.read_text(encoding='utf-8') == ('name,feld,wert,quelle\nBeispiel,website,https://beispiel.example,'
                                                'Claude-Websuche 2026-12-28: https://beispiel.example\n')


def test_log_nennt_treffer_je_suchart(tmp_path, capsys):
    pfad, db, _, _ = umgebung(tmp_path, [], [FIRMA, {**FIRMA, 'name': 'Zweite'}])
    db.staende['Zweite'] = {'am': '2026-12-01', 'versuche': 2}
    k.main('privat', frage=lambda *a, **kw: [ANTWORT], db=db, korrektur_pfad=pfad, heute=date(2026, 12, 28), holen=belege)
    assert 'Treffer je Suchart: normal 1/1, Landessprache 0/0, Bewerbersystem 0/1, Konzern 0/0' in capsys.readouterr().out


# --- 28.12.2026: Recherche-Import (jede Firma braucht eine Karriereseite) ---

def recherche(tmp_path, firma, zeilen, seiten, staende=None):
    """seiten: Adresse -> Text oder Ausnahme; alles andere ist 404. Liefert (patches, abgerufene Adressen)."""
    pfad, db, patches, _ = umgebung(tmp_path, [FIRMA], [{**FIRMA, **firma}])
    db.staende.update(staende or {})
    ordner = tmp_path / 'recherche'
    ordner.mkdir()
    with open(ordner / 'korrekturen-teil-1.csv', 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f)
        w.writerow(['name', 'feld', 'wert', 'quelle', 'beleg'])
        w.writerows([firma['name'], *z] for z in zeilen)
    aufrufe = []
    def holen(url):
        aufrufe.append(url)
        inhalt = seiten.get(url, seiten.get(url.rstrip('/'), http_fehler(404)))
        if isinstance(inhalt, Exception):
            raise inhalt
        return inhalt if isinstance(inhalt, SimpleNamespace) else SimpleNamespace(text=inhalt, url=url)
    assert k.chatgpt(ordner, db=db, holen=holen, heute=date(2026, 12, 28), korrektur_pfad=pfad) == 0
    return patches, aufrufe, db


def http_fehler(status, url=None):
    e = OSError(f'HTTP {status}')
    e.response = SimpleNamespace(status_code=status, url=url)
    return e


def test_recherche_nimmt_den_ersten_belegbaren_kandidaten(tmp_path):
    patches, aufrufe, _ = recherche(tmp_path, {'name': 'Muster'}, [
        ['website', 'https://beispiel.example', '', ''],
        ['careers_url', 'https://beispiel.example/karriere', 'https://beispiel.example/', ''],
        ['careers_url', 'https://jobs.beispiel.example/', 'https://beispiel.example/', ''],
        ['careers_url', 'https://beispiel.example/nie', 'https://beispiel.example/', '']],
        {'https://beispiel.example': '<p>Start</p>', 'https://jobs.beispiel.example': '<h1>Stellen</h1>'})
    assert [p[1]['careers_url'] for p in patches] == ['https://jobs.beispiel.example/']
    assert aufrufe.count('https://beispiel.example/') == 1  # dieselbe Seite je Firma nur einmal abrufen
    assert 'https://beispiel.example/nie' not in aufrufe


@pytest.mark.parametrize('startseite,careers,ersetzt', [
    ('<title>Muster</title>', '', True),        # neue Website nennt die Firma
    ('<title>Andere</title>', '', False),       # Namensvetter bleibt draußen
    ('<title>Muster</title>', 'https://falsch.example/jobs', False),  # bekannte Karriereseite schützt die Website
])
def test_recherche_ersetzt_falsche_website_nur_mit_namen(tmp_path, startseite, careers, ersetzt):
    patches, _, _ = recherche(tmp_path, {'name': 'Muster', 'website': 'https://falsch.example', 'careers_url': careers}, [
        ['website', 'https://muster.example', '', ''],
        ['careers_url', 'https://muster.example/karriere', 'https://muster.example/', '']],
        {'https://muster.example': startseite, 'https://muster.example/karriere': '<h1>Stellen</h1>'})
    assert bool(patches) is ersetzt
    if ersetzt:
        assert patches[0][1]['website'] == 'https://muster.example' and patches[0][1]['careers_url'] == 'https://muster.example/karriere'
        assert patches[0][1]['wikidata_id'] is None  # die Kennung gehörte zum Namensvetter


@pytest.mark.parametrize('seite,start,beleg,erwartet', [
    ('<title>Muster - Startseite</title>', '', '', False),                       # Website antwortet auf jede Adresse mit der Startseite
    ('<title>Lavora con noi | Muster</title>', '', '', True),
    ('<title>Muster</title><h2>Offene Stellen</h2>', '', '', True),
    ('<title>Arbeiten bei Muster</title>', '', '', True),
    ('<title>Muster: jetzt bestellen</title><h2>Join our newsletter</h2>', '', '', False),
    ('<title>Muster</title>', '<a href="/karriere">Karriere</a>', '', True),    # die Firma verlinkt sie selbst
    ('<title>Muster</title>', '', 'websuche', True),                             # die Websuche hat sie gezeigt
])
def test_recherche_vermutete_adresse_muss_eine_karriereseite_zeigen(tmp_path, seite, start, beleg, erwartet):
    patches, _, _ = recherche(tmp_path, {'name': 'Muster'}, [['careers_url', 'https://beispiel.example/karriere', 'https://beispiel.example/', beleg]],
                              {'https://beispiel.example': '<title>Muster</title>' + start, 'https://beispiel.example/karriere': seite})
    assert bool(patches) is erwartet


def test_recherche_kurzname_zaehlt_als_firmenname(tmp_path):
    zeilen = [['website', 'https://muster.example', '', ''], ['careers_url', 'https://muster.example/karriere', 'https://muster.example/', '']]
    seiten = {'https://muster.example': '<title>MHL Hafen</title>', 'https://muster.example/karriere': '<h1>Stellen</h1>'}
    firma = {'name': 'MHL Muster Hafen und Logistik', 'website': ''}
    (tmp_path / 'a').mkdir(); (tmp_path / 'b').mkdir()
    assert recherche(tmp_path / 'a', firma, zeilen, seiten)[0] == []
    assert recherche(tmp_path / 'b', firma, zeilen + [['alias', 'MHL', '', '']], seiten)[0][0][1]['careers_url'] == 'https://muster.example/karriere'


def test_recherche_ohne_karriereseite_behaelt_wenigstens_die_website(tmp_path):
    zeilen = [['website', 'https://muster.example', '', ''], ['careers_url', 'https://muster.example/karriere', 'https://muster.example/', '']]
    patches, _, _ = recherche(tmp_path, {'name': 'Muster', 'website': ''}, zeilen, {'https://muster.example': '<title>Muster</title>'})
    assert patches == [('Muster', {'website': 'https://muster.example', 'status_grund': '', 'status': 'offen'})]


@pytest.mark.parametrize('beleg,fehler,erwartet', [
    ('websuche', k.http.VerbotenDurchRobots('x'), 'robots.txt verbietet Abruf'),
    ('websuche', http_fehler(403), 'lehnt Abruf ab (403)'),
    ('websuche', OSError('Timeout'), ''),        # nur gerade nicht erreichbar: die Einrichtung versucht es später
    ('websuche', http_fehler(404), None),        # Seite gibt es nicht
    ('websuche', socket.gaierror('unbekannt'), None),  # Host gibt es nicht
    ('', http_fehler(403), None),                # Vorwissen ohne Fund in der Websuche reicht nicht
])
def test_recherche_gesperrte_karriereseite_nur_mit_fund_in_der_websuche(tmp_path, beleg, fehler, erwartet):
    patches, aufrufe, db = recherche(tmp_path, {'name': 'Muster'}, [
        ['careers_url', 'https://beispiel.example/karriere', 'https://beispiel.example/', beleg]],
        {'https://beispiel.example': fehler, 'https://beispiel.example/karriere': fehler})
    if erwartet is None:
        assert patches == []
    else:
        assert patches == [('Muster', {'website': 'https://beispiel.example', 'careers_url': 'https://beispiel.example/karriere',
                                       'status_grund': erwartet, 'status': 'offen'})]


@pytest.mark.parametrize('firma,website,careers', [
    ({}, 'https://beispiel.example', 'https://jobsammler.example/beispiel'),                                   # fremde Jobseite sperrt
    ({'careers_url': 'https://beispiel.example/karriere'}, 'https://beispiel.example', 'https://jobs.beispiel.example/'),  # Bekanntes bleibt
    ({}, 'https://namensvetter.example', 'https://namensvetter.example/jobs'),                                 # Titel nennt andere Firma
])
def test_recherche_gesperrte_adresse_braucht_firmenbezug(tmp_path, firma, website, careers):
    patches, _, _ = recherche(tmp_path, {'name': 'Muster', **firma}, [
        ['website', website, '', ''], ['careers_url', careers, website, 'websuche']],
        {careers: http_fehler(403), 'https://beispiel.example': '<title>Muster</title>', 'https://namensvetter.example': '<title>Andere</title>'})
    assert patches == []


def test_recherche_kandidat_ohne_quelle_verdeckt_den_richtigen_nicht(tmp_path):
    patches, _, _ = recherche(tmp_path, {'name': 'Muster', 'website': ''}, [
        ['website', 'https://muster.example', '', ''],
        ['careers_url', 'https://muster.example/alt', '', ''],
        ['careers_url', '', 'https://muster.example/', ''],
        ['careers_url', 'https://muster.example/karriere', 'https://muster.example/', '']],
        {'https://muster.example': '<title>Muster</title>', 'https://muster.example/karriere': '<h1>Karriere bei Muster</h1>'})
    assert patches[0][1]['careers_url'] == 'https://muster.example/karriere'


def test_recherche_lesbare_adresse_schlaegt_gesperrte(tmp_path):
    patches, _, _ = recherche(tmp_path, {'name': 'Muster'}, [
        ['careers_url', 'https://beispiel.example/karriere', 'https://beispiel.example/', 'websuche'],
        ['careers_url', 'https://jobs.beispiel.example/', 'https://beispiel.example/', '']],
        {'https://beispiel.example/karriere': http_fehler(403), 'https://beispiel.example': '<p>Muster</p>', 'https://jobs.beispiel.example': '<h1>Jobs bei Muster</h1>'})
    assert [(p[1]['careers_url'], p[1]['status_grund']) for p in patches] == [('https://jobs.beispiel.example/', '')]


def test_recherche_gespeicherte_sperre_wird_nie_abgerufen_und_bleibt(tmp_path):
    firma = {'name': 'Muster', 'status_grund': 'lehnt Abruf ab (403)'}
    patches, aufrufe, db = recherche(tmp_path, firma, [
        ['careers_url', 'https://beispiel.example/karriere', 'https://beispiel.example/', 'websuche']], {})
    assert aufrufe == []
    assert patches == [('Muster', {'website': 'https://beispiel.example', 'careers_url': 'https://beispiel.example/karriere',
                                   'status_grund': 'lehnt Abruf ab (403)', 'status': 'offen'})]
    assert db.staende['Muster']['gesperrte_hosts'] == ['beispiel.example']


@pytest.mark.parametrize('careers,text,erwartet', [
    ('https://beispielkarriere.jobs/', '<h1>Jobs</h1><p>Beispiel</p><a href="https://beispiel.example/">Start</a>', True),
    ('https://beispielkarriere.jobs/', '<h1>Jobs</h1><p>Beispiel</p>', False),   # ohne Rücklink
    ('https://beispielkarriere.jobs/', '<p>Andere</p><a href="https://beispiel.example/">Start</a>', False),
    ('https://jobsammler.jobs/', '<p>Beispiel</p><a href="https://beispiel.example/">Start</a>', False),  # Firmenprofil einer Jobseite
])
def test_recherche_karriere_domain_mit_markenname(tmp_path, careers, text, erwartet):
    # rabobank.com sperrt Abrufe, rabobank.jobs nennt die Firma und verlinkt zurück
    patches, _, _ = recherche(tmp_path, {'name': 'Beispiel AG', 'status_grund': 'lehnt Abruf ab (403)'}, [
        ['careers_url', careers, 'https://beispiel.example/', '']], {careers: text})
    assert bool(patches) is erwartet


@pytest.mark.parametrize('ziel,text,erwartet', [
    ('https://jobs.ashbyhq.com/beispiel', '<title>Beispiel Jobs</title>', True),         # Bewerbersystem ohne Rücklink
    ('https://jobs.ashbyhq.com/anders', '<title>Andere Jobs</title>', False),            # nennt eine andere Firma
    ('https://jobsammler.example/beispiel', '<title>Beispiel Jobs</title>', False),      # irgendeine fremde Seite
    ('https://beispiel.example/', '<title>Beispiel</title>', False),                     # Karriereseite gibt es nicht mehr
])
def test_recherche_eigene_adresse_leitet_zum_bewerbersystem(tmp_path, ziel, text, erwartet):
    adresse = 'https://beispiel.example/careers'
    patches, _, _ = recherche(tmp_path, {'name': 'Beispiel AG'}, [['careers_url', adresse, adresse, 'websuche']],
                              {adresse: SimpleNamespace(text=text, url=ziel), 'https://beispiel.example': '<p>Start</p>'})
    assert [p[1].get('careers_url') for p in patches] == ([adresse] if erwartet else [])


@pytest.mark.parametrize('name,website,beleg,erwartet', [
    ('Milch der Sonne', 'https://milchdersonne.example', 'websuche', True),   # Name steht nur in der Domain
    ('Milch der Sonne', 'https://milchdersonne.example', '', False),          # geratene Adresse: Domain allein reicht nicht
    ('Milch der Sonne', 'https://sonnenmilch.example', 'websuche', False),
    ('Abc', 'https://abc.example', 'websuche', False),                        # Kurzname: zu viele Namensvetter
])
def test_recherche_javascript_seite_ohne_namen_im_quelltext(tmp_path, name, website, beleg, erwartet):
    adresse = website + '/jobs/'
    patches, _, _ = recherche(tmp_path, {'name': name, 'website': ''}, [['website', website, '', ''], ['careers_url', adresse, adresse, beleg]],
                              {adresse: '<title>Karriere</title><div id="root"></div>', website: '<div id="root"></div>'})
    assert [p[1].get('careers_url') for p in patches] == ([adresse] if erwartet else [])


def test_recherche_nennt_weiterleitung_und_fehlertext(tmp_path, capsys):
    a, b = 'https://beispiel.example/careers', 'https://beispiel.example/jobs'
    recherche(tmp_path, {'name': 'Muster'}, [['careers_url', a, a, 'websuche'], ['careers_url', b, b, 'websuche']],
              {a: SimpleNamespace(text='<p>x</p>', url='https://neu.example/jobs'), b: ValueError('HTTP-Antwort zu groß')})
    aus = capsys.readouterr().out
    assert f'{a}: Beleg, leitet auf neu.example' in aus and f'{b}: Beleg, ValueError: HTTP-Antwort zu groß' in aus


@pytest.mark.parametrize('adresse,seite,erwartet', [
    ('https://jobs.ashbyhq.com/muster', '<div id="root"></div>', ''),                 # Bewerbersystem ohne Namen und Rücklink im Quelltext
    ('https://neu.example/karriere', http_fehler(403), 'lehnt Abruf ab (403)'),
    ('https://neu.example/karriere', k.http.RobotsNichtErreichbar('x'), ''),          # nur gerade nicht erreichbar
    ('https://neu.example/karriere', http_fehler(404), None),                         # Seite gibt es nicht mehr
    ('https://neu.example/karriere', SimpleNamespace(text='x', url='https://neu.example/'), None),  # führt nur noch auf die Startseite
])
def test_recherche_von_hand_gepruefte_adresse_braucht_keinen_beleg_auf_der_seite(tmp_path, adresse, seite, erwartet):
    # Die alte Website gehört einem Namensvetter, die neue ist tot: Beides verhinderte bisher jeden Fund.
    patches, aufrufe, _ = recherche(tmp_path, {'name': 'Muster', 'website': 'https://falsch.example'}, [
        ['website', 'https://neu.example', '', ''], ['careers_url', adresse, 'https://neu.example/', 'geprueft']],
        {adresse: seite, 'https://neu.example': socket.gaierror('unbekannt')})
    assert [(p[1].get('careers_url'), p[1]['status_grund']) for p in patches] == ([] if erwartet is None else [(adresse, erwartet)])
    assert 'https://falsch.example/' not in aufrufe


def test_recherche_von_hand_geprueft_ueberschreibt_keine_bekannte_karriereseite(tmp_path, capsys):
    patches, aufrufe, _ = recherche(tmp_path, {'name': 'Muster', 'careers_url': 'https://beispiel.example/karriere'}, [
        ['careers_url', 'https://jobs.beispiel.example/', 'https://beispiel.example/', 'geprueft']], {'https://jobs.beispiel.example': '<h1>Jobs</h1>'})
    assert patches == [] and aufrufe == [] and 'übersprungen 1' in capsys.readouterr().out


def test_recherche_von_hand_geprueft_achtet_gespeicherte_sperre(tmp_path):
    firma = {'name': 'Muster', 'status_grund': 'robots.txt verbietet Abruf'}
    patches, aufrufe, _ = recherche(tmp_path, firma, [['careers_url', 'https://beispiel.example/karriere', 'https://beispiel.example/', 'geprueft']], {})
    assert aufrufe == [] and [(p[1]['careers_url'], p[1]['status_grund']) for p in patches] == [('https://beispiel.example/karriere', 'robots.txt verbietet Abruf')]


HAUS = 'https://beispiel.example'


@pytest.mark.parametrize('link,ziel', [
    ('<a href="/lavora-con-noi">Lavora con noi</a>', HAUS + '/lavora-con-noi'),
    ('<a class="x" href="/p/17"><span>Nous recrutons&nbsp;!</span></a>', HAUS + '/p/17'),              # nur der Text verrät es
    ('<a href="/careers.aspx"><img src="x.png"></a>', HAUS + '/careers.aspx'),                         # nur die Adresse verrät es
    ('<a href="https://muster.bamboohr.com/careers">Open positions</a>', 'https://muster.bamboohr.com/careers'),
    ('<a href="http://beispiel.example/jobs">Jobs</a>', HAUS + '/jobs'),
    ('<a href="/blog/career-tips">5 career tips</a>', None),                                            # Artikel
    ('<a href="/lavori">Lavori</a><a href="/notice">Mode d’emploi</a>', None),                          # Projekte, Gebrauchsanleitung
    ('<a href="#">Karriere</a><a href="/">Karriere</a>', None),                                         # Aufklappmenü
    ('<a href="https://www.linkedin.com/company/muster/jobs">Jobs</a>', None),                          # Portale nie
    ('<a href="https://www.instagram.com/muster_karriere">Karriere</a>', None),                         # soziale Netze nie
    ('<a href="https://de.linkedin.com/a">Jobs</a><a href="https://facebook.com/b">Jobs</a><a href="https://x.kununu.com/c">Jobs</a><a href="/k">Jobs</a>', HAUS + '/k'),
    ('<a href="https://x.com/MusterCareers">Careers</a><a href="https://www.threads.net/@muster">Jobs</a><a href="https://whatsapp.com/channel/muster">Jobs</a>', None),
    ('<a href="/team/dev">Senior Developer Jobs</a><a href="/karriere">Karriere</a>', HAUS + '/karriere'),  # der Menüpunkt vor dem Anreißer
    ('<a href="/karriere"><img src="x"></a><a href="/team/dev">Senior Developer Jobs</a><a href="/karriere">Karriere</a>', HAUS + '/karriere'),  # Bild zuerst
    ('<a href="/frage">Frage stellen</a><a href="/k">Unsere Stellenangebote</a>', HAUS + '/k'),
    ('<a href="/p/17"><li>Karriere</li></a>', HAUS + '/p/17'),
    ('<a href="/p/17">Stellenangebote (öffnet in neuem Fenster)</a>', HAUS + '/p/17'),
    ('<a href="/p/17"><svg><style>.a{fill:none;stroke:#000;stroke-width:2px;}</style></svg>Karriere</a>', HAUS + '/p/17'),
    ('<a href="/stellenangebot.pdf">Stellenangebot</a>', None),                                         # eine einzelne Anzeige
    ('<a href="/produkte">Produkte<li><a href="/karriere">Karriere</a>', HAUS + '/karriere'),           # <a> nicht geschlossen
    ('<a href="/offres-d\'emploi">Offres</a>', HAUS + "/offres-d'emploi"),
    ('<a href=/?page_id=17>Karriere</a>', HAUS + '/?page_id=17'),
    ('<!--[if lt IE 9]><script src="x"></script><![endif]--><a href="/karriere">Karriere</a>', HAUS + '/karriere'),  # Kommentar muss zugehen
    ('<![ endif]--><![abc]><a href="/karriere">Karriere</a>', HAUS + '/karriere'),                      # ließ früher den ganzen Lauf abstürzen
])
def test_recherche_liest_den_karriere_link_im_menue(tmp_path, link, ziel):
    patches, aufrufe, _ = recherche(tmp_path, {'name': 'Muster'}, [['website', HAUS, '', '']],
                                    {HAUS: '<p>Willkommen</p>' + link, HAUS + '/team/dev': 'x', **({ziel: '<p>x</p>'} if ziel else {})})
    assert [p[1]['careers_url'] for p in patches] == ([ziel] if ziel else [])
    assert not any(w in u for u in aufrufe for w in ('linkedin', 'blog', 'instagram', 'facebook', 'kununu', 'x.com', 'threads', 'whatsapp', '.pdf'))


@pytest.mark.parametrize('erwartet,texte', [
    (True, ['HQ Careers', 'Jobangebote anzeigen', 'Stellen', 'Jobportal', 'Arbeiten bei uns', 'Working at Muster', 'Work for us', 'View opportunities', 'Hiring Now',
            'Join our team', 'Carrière', 'Nous rejoindre', 'Rejoignez-nous', 'Offres d’emploi', 'Lavora con noi', 'Trabaja con nosotros', 'Vacatures', 'Karjera', 'Kariéra',
            'Ledige stillinger', 'Lediga jobb', 'Avoimet työpaikat', 'İnsan Kaynakları', '招贤纳士', 'Job', 'Jobbe med oss', 'Postula a nuestras vacantes',
            'Trabalhe conosco', 'Karijera', 'Cariere', 'Karriär', 'Karrier', 'Stellenausschreibungen', 'Offene Stellen', 'Jobs, Stellen', 'Zu den Stellen',
            'Praca', 'Praca u nas', 'Oferty pracy', 'Kariérní příležitosti', 'Karierne priložnosti', 'Job-Angebote', 'Dein Job bei uns', 'Job hos os', 'Carriera',
            'Lavorare in Muster', 'Carreras', 'Trabaja en Muster', 'Emprego', 'Vagas', 'Travailler chez Muster', 'Employment', 'Volná místa', 'Állások',
            'Karrierlehetőségek', 'Lediga tjänster', 'Työpaikat', 'Locuri de muncă', 'Кариери', 'Καριέρα', 'ΚΑΡΙΕΡΑ', 'Karjäär', 'Nos emplois', 'offres emploi',
            'Jobausschreibungen', 'Mitarbeiter gesucht', 'Offerte di lavoro', 'Opportunità di lavoro', 'Bolsa de trabajo', 'Trabajar en Muster', 'Werken voor Muster',
            'Rekrutacja', 'Volné pozice', 'Práce u nás', 'Pracovní příležitosti', 'Állásajánlatok', 'Nyitott pozíciók', 'Arbeta hos oss', 'Arbejd hos os', 'Joburi',
            'Töihin meille', 'Zaposlitev', 'Zaposlenje', 'Θέσεις εργασίας', 'Vakances']),
    (False, ['Lavori', 'Trabajos', 'Mode d’emploi', 'Work with us', 'Join our newsletter', 'Rejoindre la newsletter', 'Stellenwert der Pflege', 'Bestellen', 'Herstellen',
             'Recruiting-Software', 'Carrier', 'Vacances', 'Karierte Hemden', 'Modes d’emploi', 'Modo de empleo', 'Our work for clients', 'Working at heights',
             'Antrag stellen', 'Frage stellen', 'Stellen Sie eine Frage', 'Conditions d’emploi', 'Précautions d’emploi', 'Prêt à l’emploi', 'Emploi du temps',
             'Working At Heights', 'Karriereberatung', 'Rejoignez-nous sur Instagram', 'Employment law', 'Espace professionnel recruteur', 'ESN / Recruteurs',
             'Nos carrières de granit', 'Senior Developer Job', 'Business opportunities', 'Investment opportunities', 'Our team', 'Unternehmen']),
])
def test_karriere_link_woerter(erwartet, texte):
    assert [x for x in texte if bool(k._KARRIERELINK.search(x)) != erwartet] == []


@pytest.mark.parametrize('ziel,erwartet', [
    (http_fehler(404), None), (SimpleNamespace(text='x', url=HAUS + '/'), None), (http_fehler(403), 'lehnt Abruf ab (403)'),
    (http_fehler(503), None), (OSError('Timeout'), None), (k.http.RechtlichGesperrt('x'), ''),  # Ausfall ist kein Fund, Workday schon
    (SimpleNamespace(text='x', url=HAUS + '/de/'), None), (SimpleNamespace(text='x', url='https://geparkt.example/lander'), None),
    *((SimpleNamespace(text='x', url=HAUS + u), None) for u in ('/home', '/de/home', '/index.html', '/start', '/404', '/de/404')),
    *((SimpleNamespace(text='x', url=u), '') for u in (
        'https://karriere.beispiel.example/', 'https://muster.jobs.personio.de/', 'https://muster.recruitee.com/', 'https://muster.softgarden.io/',
        'https://muster.teamtailor.com/jobs', 'https://muster.bamboohr.com/careers', 'https://apply.workable.com/muster/', 'https://konzern.example/de/karriere',
        'https://recruitingapp-1.umantis.com/Jobs/All', 'https://beispiel.dvinci-hr.com/', 'https://x.pi-asp.de/bewerber-web/'))])
@pytest.mark.parametrize('beleg', ['menue', 'geprueft'])
def test_recherche_karriere_adresse_muss_zu_einer_seite_fuehren(tmp_path, ziel, erwartet, beleg):
    zeile = ['website', HAUS, '', ''] if beleg == 'menue' else ['careers_url', HAUS + '/karriere', HAUS + '/', 'geprueft']
    if beleg == 'geprueft' and (isinstance(ziel, OSError) and ziel.args[0] != 'HTTP 404' or 'geparkt' in getattr(ziel, 'url', '')):
        pytest.skip('von Hand geprüft: Ausfall zählt, fremder Host auch')
    patches, _, _ = recherche(tmp_path, {'name': 'Muster'}, [zeile], {HAUS: '<a href="/karriere">Karriere</a>', HAUS + '/karriere': ziel})
    assert [p[1]['status_grund'] for p in patches if p[1].get('careers_url')] == ([] if erwartet is None else [erwartet])


def test_recherche_menue_startseite_mit_eigenem_namen_ist_keine_karriereseite(tmp_path):
    seite = SimpleNamespace(text='<a href="/karriere">Karriere</a>', url=HAUS + '/willkommen')
    assert recherche(tmp_path, {'name': 'Muster'}, [['website', HAUS, '', '']], {HAUS: seite, HAUS + '/karriere': seite})[0] == []


@pytest.mark.parametrize('fehler,adresse,grund,gesperrt', [
    (lambda u: k.http.VerbotenDurchRobots(u), 'https://muster.teamtailor.com/jobs', 'robots.txt verbietet Abruf', ['muster.teamtailor.com']),
    (lambda u: http_fehler(403, u), 'https://muster.teamtailor.com/jobs', 'lehnt Abruf ab (403)', ['muster.teamtailor.com']),
    (lambda u: http_fehler(403, u), 'https://geparkt.example/lander', None, None)])
def test_recherche_absage_nach_weiterleitung_sperrt_nicht_die_eigene_website(tmp_path, fehler, adresse, grund, gesperrt):
    patches, _, db = recherche(tmp_path, {'name': 'Muster'}, [['website', HAUS, '', '']], {HAUS: '<a href="/karriere">Karriere</a>', HAUS + '/karriere': fehler(adresse)})
    assert [(p[1]['careers_url'], p[1]['status_grund']) for p in patches] == ([(adresse, grund)] if grund else [])
    if grund:
        assert db.staende['Muster']['gesperrte_hosts'] == gesperrt
        assert k.sperrhosts({'website': HAUS, 'careers_url': adresse, 'status_grund': grund, '_suchstand': db.staende['Muster']}) == set(gesperrt)


def test_recherche_menue_link_steht_erst_auf_der_ueber_uns_seite(tmp_path, capsys):
    patches, _, _ = recherche(tmp_path, {'name': 'Muster'}, [['website', HAUS, '', ''], ['careers_url', HAUS + '/jobs', HAUS + '/', '']], {
        HAUS: '<a href="/ueber-uns">Über uns</a>', HAUS + '/ueber-uns': '<a href="/k">Offene Stellen</a>', HAUS + '/k': 'x'})
    assert [p[1]['careers_url'] for p in patches] == [HAUS + '/k']
    assert f'übernommen (Menü): Muster | {HAUS}/k' in capsys.readouterr().out


@pytest.mark.parametrize('text,erwartet', [
    ('<title>Muster GmbH</title>', 'https://neu.example/karriere'), ('<title>Andere Firma</title>', None),
    ('<title>Verzeichnis</title><p>Neu dabei: Muster</p>', None)])
def test_recherche_menue_einer_neuen_website_nur_wenn_sie_die_firma_nennt(tmp_path, text, erwartet):
    patches, _, _ = recherche(tmp_path, {'name': 'Muster', 'website': ''}, [['website', 'https://neu.example', '', '']], {
        'https://neu.example': f'{text}<a href="/karriere">Karriere</a>', 'https://neu.example/karriere': 'x'})
    assert [p[1].get('careers_url') for p in patches] == ([erwartet] if erwartet else [])


@pytest.mark.parametrize('firma,text,erwartet', [
    ({'website': HAUS}, 'x', 'robots.txt verbietet Abruf'),
    ({'website': ''}, 'Muster', 'robots.txt verbietet Abruf'), ({'website': ''}, 'Andere Firma', None)])
def test_recherche_menue_link_auf_gesperrten_host_wird_nie_abgerufen(tmp_path, firma, text, erwartet):
    ziel = 'https://jobs.beispiel.example/alle'
    patches, aufrufe, _ = recherche(tmp_path, {'name': 'Muster', **firma}, [['website', HAUS, '', '']],
                                    {HAUS: f'<title>{text}</title><a href="{ziel}">Karriere</a>'}, {'Muster': {'gesperrte_hosts': ['jobs.beispiel.example']}})
    assert [p[1]['status_grund'] for p in patches if p[1].get('careers_url') == ziel] == ([erwartet] if erwartet else [])
    assert not any('jobs.' in u for u in aufrufe)


def test_recherche_menue_karriere_unteradresse_leitet_zur_startseite(tmp_path):
    jobs = 'https://jobs.beispiel.example/'
    patches, _, _ = recherche(tmp_path, {'name': 'Muster'}, [['website', HAUS, '', '']],
                              {HAUS: f'<a href="{jobs}">Jobs</a>', jobs: SimpleNamespace(text='x', url='https://www.beispiel.example/')})
    assert patches == []


def test_recherche_menue_uebersteht_kaputte_seiten(tmp_path):
    class Kaputt(SimpleNamespace):
        url = HAUS
        text = property(lambda self: b'x'.decode('undefined'))  # charset=undefined im Antwortkopf
    for i, seite in enumerate((Kaputt(), SimpleNamespace(text='<a href="/x">' * 8000, url=HAUS), SimpleNamespace(text='<a href="' * 1200, url=HAUS))):
        (tmp_path / str(i)).mkdir()
        start = k.time.monotonic()
        patches, _, _ = recherche(tmp_path / str(i), {'name': 'Muster'}, [['website', HAUS, '', '']], {HAUS: seite})
        assert patches == [] and k.time.monotonic() - start < 5


def test_recherche_menue_nur_wenn_keine_adresse_bekannt_ist(tmp_path):
    seiten = {HAUS: '<a href="/karriere">Karriere</a>', HAUS + '/karriere': '<h1>Karriere</h1>', HAUS + '/jobs': '<h1>Jobs</h1>'}
    firma, website = {'name': 'Muster', 'careers_url': HAUS + '/stellen'}, ['website', HAUS, '', '']
    assert recherche(tmp_path, firma, [website], seiten)[:2] == ([], [])
    (tmp_path / 'b').mkdir()
    patches, _, _ = recherche(tmp_path / 'b', {'name': 'Muster'}, [website, ['careers_url', HAUS + '/jobs', HAUS + '/', 'geprueft']], seiten)
    assert [p[1]['careers_url'] for p in patches] == [HAUS + '/jobs']


def test_nachtsuche_darf_ab_dem_zweiten_versuch_eine_falsche_website_ersetzen(tmp_path):
    private = {**FIRMA, 'name': 'Muster', 'website': 'https://falsch.example', 'hauptsitz': 'Oslo'}
    fund = {'name': 'Muster', 'website': 'https://muster.example', 'careers_url': 'https://muster.example/jobs', 'quelle': 'https://muster.example'}
    holen = lambda url: SimpleNamespace(text='<title>Muster</title><a href="/jobs">Jobs</a>', url=url)
    prompts = []
    def frage(prompt, **kw):
        prompts.append(prompt)
        return [fund]
    for versuche, ersetzt in ((0, False), (1, True)):
        ordner = tmp_path / str(versuche)
        ordner.mkdir()
        pfad, db, patches, _ = umgebung(ordner, [FIRMA], [private])
        db.staende['Muster'] = {'am': '2026-12-01', 'versuche': versuche}
        assert k.main('privat', frage=frage, db=db, korrektur_pfad=pfad, holen=holen, heute=date(2026, 12, 28)) == 0
        assert bool(patches) is ersetzt
    assert patches[0][1]['wikidata_id'] is None
    assert '"hauptsitz": "Oslo"' in prompts[0] and '"website_unsicher": true' in prompts[1] and 'website_unsicher": true' not in prompts[0]


def test_recherche_von_hand_geprueft_412_ist_eine_automatische_absage(tmp_path):
    """Chinesische Schutzsysteme antworten Programmen mit 412 (zhaopin.cnpc.com.cn): Die Seite gibt es, nur nicht für uns."""
    zeilen = [['website', HAUS, '', ''], ['careers_url', HAUS + '/zhaopin', HAUS + '/', 'geprueft']]
    patches, _, db = recherche(tmp_path, {'name': 'Muster'}, zeilen, {HAUS + '/zhaopin': http_fehler(412)})
    assert [(p[1]['careers_url'], p[1]['status_grund']) for p in patches] == [(HAUS + '/zhaopin', '')]
    assert db.staende['Muster']['gesperrte_hosts'] == []


def karte(*adressen, index=False):
    eintrag, wurzel = ('sitemap', 'sitemapindex') if index else ('url', 'urlset')
    inhalt = ''.join(f'<{eintrag}><loc>{a}</loc></{eintrag}>' for a in adressen)
    return SimpleNamespace(content=f'<?xml version="1.0"?><{wurzel} xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{inhalt}</{wurzel}>'.encode(), text='')


@pytest.mark.parametrize('adressen,ziel', [
    ([HAUS + '/pages/kontakt', HAUS + '/pages/lavora-con-noi'], HAUS + '/pages/lavora-con-noi'),
    ([HAUS + '/a/jobs', HAUS + '/b/jobs', HAUS + '/unternehmen/karriere-bei-muster'], HAUS + '/unternehmen/karriere-bei-muster'),
    ([HAUS + '/careers/junior-dev', HAUS + '/bilder/jobs/team-foto'], None),                 # keine Adresse erfinden, die nicht gelistet ist
    ([HAUS + '/blog/karriere', HAUS + '/news/jobs', HAUS + '/produkte'], None),
    (['https://fremd.example/jobs'], None)])
def test_recherche_liest_die_sitemap_wenn_das_menue_nichts_zeigt(tmp_path, capsys, adressen, ziel):
    seiten = {HAUS: '<a href="/a">A</a>', HAUS + '/sitemap.xml': karte(HAUS + '/sitemap_products_1.xml', HAUS + '/sitemap_pages_1.xml', 'https://fremd.example/s.xml', index=True),
              HAUS + '/sitemap_pages_1.xml': karte(*adressen), **({ziel: 'x'} if ziel else {})}
    patches, aufrufe, _ = recherche(tmp_path, {'name': 'Muster'}, [['website', HAUS, '', '']], seiten)
    assert [p[1]['careers_url'] for p in patches] == ([ziel] if ziel else [])
    assert aufrufe.index(HAUS + '/sitemap_pages_1.xml') < aufrufe.index(HAUS + '/sitemap_products_1.xml') and not any('fremd' in u for u in aufrufe)
    assert f'Menü ohne Karriere-Link: Muster | 1 Links; Sitemap {sum(HAUS in a for a in adressen)} Adressen' in capsys.readouterr().out


def test_recherche_sagt_warum_das_menue_nichts_bringt(tmp_path, capsys):
    for i, (seite, grund) in enumerate((('<a href="https://www.welcometothejungle.com/fr/companies/muster">Recrutement</a>', 'Portal www.welcometothejungle.com; 1 Links; Sitemap: OSError: HTTP 404'),
                                        (http_fehler(403), 'OSError: HTTP 403; Sitemap: OSError: HTTP 403'))):
        (tmp_path / str(i)).mkdir()
        _, aufrufe, _ = recherche(tmp_path / str(i), {'name': 'Muster'}, [['website', HAUS, '', '']], {HAUS: seite})
        assert f'Menü ohne Karriere-Link: Muster | {grund}' in capsys.readouterr().out
        assert not any('jungle' in u for u in aufrufe)


def test_recherche_liest_die_sitemap_nicht_wenn_das_menue_reicht(tmp_path, capsys):
    _, aufrufe, _ = recherche(tmp_path, {'name': 'Muster'}, [['website', HAUS, '', '']], {HAUS: '<a href="/k">Karriere</a>', HAUS + '/k': 'x'})
    assert not any('sitemap' in u for u in aufrufe) and 'ohne Karriere-Link' not in capsys.readouterr().out


def test_sitemap_mit_unbekannter_kodierung_bricht_nicht_ab():
    xml = b'<?xml version="1.0" encoding="quatsch"?><urlset><url><loc>https://beispiel.example/jobs</loc></url></urlset>'
    assert [x.text for x in k.sitemap.xml_aus(xml).iter('loc')] == ['https://beispiel.example/jobs']


def test_sitemap_bilder_dateien_und_schlagwortseiten_sind_keine_karriereseiten():
    xml = f"""<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">
        <url><loc>{HAUS}/ueber-uns</loc><image:image><image:loc>{HAUS}/uploads/karriere.jpg</image:loc></image:image></url>
        <url><loc>{HAUS}/uploads/stellenangebot.pdf</loc></url><url><loc>{HAUS}/tag/jobs</loc></url><url><loc>{HAUS}/products/print-jobs</loc></url></urlset>"""
    notiz = []
    assert k._aus_sitemap(HAUS, lambda u: None, lambda u: SimpleNamespace(content=xml.encode(), url=u), notiz) == [] and notiz == ['Sitemap 4 Adressen']


def aus_sitemap(inhalt):
    return k._aus_sitemap(HAUS, lambda u: None, lambda u: SimpleNamespace(content=inhalt, url=u), [])


def test_sitemap_nimmt_nur_adressen_die_im_ganzen_eine_karriereseite_nennen():
    gut = ['/karriere', '/careers/', '/careers-2', '/de/jobs', '/de/unternehmen/karriere', '/ueber-uns/stellenangebote', '/pages/lavora-con-noi', '/pages/nous-recrutons', '/jobs-und-karriere',
           '/karriere-bei-muster', '/offene-stellen', '/qui-sommes-nous/recrutement', '/about-us/careers', '/company/open-positions', '/karriere.html', '/join-our-team', '/offres-d-emploi',
           '/lavora-con-noi', '/trabaja-con-nosotros', '/vacatures', '/kariera', '/en-gb/about/jobs', '/stellen', '/nous-rejoindre', '/we-are-hiring', '/unternehmen/karriere/']
    schlecht = ['/karrieretag-an-der-hochschule', '/aktuelles/unser-azubi-startet-seine-karriere', '/blogs/stories/jobs-fair', '/produkt/print-jobs', '/collections/careers',
                '/referenzen/karriereportal-stadtwerke', '/leistungen/stellenanzeigen', '/tags/karriere', '/a/jobs', '/jobs-to-be-done', '/news/careers', '/karriere-coaching',
                '/recrutement-de-patients', '/espace-recruteur', '/fragen-stellen', '/bilder/jobs', '/karriere.jpg', '/print-jobs', '/team/dev']
    treffer = lambda pfad: bool(aus_sitemap(karte(HAUS + pfad).content))
    assert [p for p in gut if not treffer(p)] == [] and [p for p in schlecht if treffer(p)] == []


def test_sitemap_kaputt_riesig_oder_http(monkeypatch):
    import gzip
    voll = gzip.compress(karte(HAUS + '/jobs').content)
    assert aus_sitemap(voll) == [HAUS + '/jobs'] and aus_sitemap(karte(HAUS.replace('https', 'http') + '/jobs').content) == [HAUS + '/jobs']
    for kaputt in (voll[:-12], voll[:12] + b'\xff\xff\xff' + voll[15:]):  # brach mit EOFError oder zlib.error den ganzen Lauf ab
        assert aus_sitemap(kaputt) == []
    start = k.time.monotonic()
    assert aus_sitemap(b'<urlset>&' + b'<loc>' * 40000 + b'</urlset>') == [] and aus_sitemap(karte(*[HAUS + f'/p/{i}' for i in range(150000)]).content) == []
    assert k.time.monotonic() - start < 20
