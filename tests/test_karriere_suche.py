import csv
import json
from datetime import date
from types import SimpleNamespace

import pytest

from scraper import karriere_suche as k
from scraper.claude_cli import AboLimit, UngueltigeAntwort
from scraper.ranglisten_holen import schreibe_firmen


FIRMA = {'name': 'Beispiel', 'website': 'https://beispiel.example', 'status': 'offen',
         'status_grund': 'Karriereseite nicht gefunden'}
ANTWORT = {'name': 'Beispiel', 'website': 'https://beispiel.example',
           'careers_url': 'https://jobs.beispiel.example', 'quelle': 'https://beispiel.example/karriere'}


@pytest.mark.parametrize('felder', [
    {'careers_url': 'https://fremde.example/jobs'},
    {'website': 'https://namensvetter.example'},
    {'careers_url': 'https://linkedin.com/jobs'},
    {'careers_url': 'https://boards.greenhouse.io.evil.example/beispiel'},
    {'careers_url': 'https://127.0.0.1/'},
    {'quelle': ''}, {'quelle': 'https://fremde.example/beleg'},
    {'name': 'Unbekannt'}, {'website': 'http://beispiel.example'},
])
def test_fremde_domain_und_ungueltige_antwort_verworfen(felder):
    assert k.pruefe_antwort([{**ANTWORT, **felder}], [FIRMA]) == []


def test_belegtes_bewerbersystem_und_sperrhost():
    a = {**ANTWORT, 'careers_url': 'https://boards.greenhouse.io/beispiel'}
    assert k.pruefe_antwort([a], [FIRMA]) == [a]
    gesperrt = {**FIRMA, 'status_grund': 'lehnt Abruf ab (403)'}
    assert k.pruefe_antwort([ANTWORT], [gesperrt]) == [ANTWORT]
    assert k.pruefe_antwort([{**ANTWORT, 'careers_url': FIRMA['website']}], [gesperrt]) == []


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
