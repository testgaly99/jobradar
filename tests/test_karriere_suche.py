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
    return pfad, db, patches, diagnosen


def test_privat_schreibt_nur_private_und_setzt_neu(tmp_path):
    private = {**FIRMA, 'name': 'Privat'}
    pfad, db, patches, diagnosen = umgebung(tmp_path, [FIRMA], [private, FIRMA])
    def frage(prompt, **kw):
        assert kw == {'websuche': True}
        assert 'Privat' in prompt and '"name": "Beispiel"' not in prompt
        return [{**ANTWORT, 'name': 'Privat'}]
    assert k.main('privat', frage=frage, db=db, korrektur_pfad=pfad) == 0
    assert patches == [('Privat', {'website': ANTWORT['website'], 'careers_url': ANTWORT['careers_url'], 'status_grund': ''})]
    assert not pfad.exists() and not diagnosen


def test_oeffentlich_nie_private_und_vorhandene_korrekturen_bleiben(tmp_path, capsys):
    pfad, db, patches, _ = umgebung(tmp_path, [FIRMA], [{**FIRMA, 'name': 'Privat'}])
    pfad.write_text('name,feld,wert,quelle\nBeispiel,kategorie,Technik,Hand\n', encoding='utf-8')
    def frage(prompt, **kw):
        assert 'Privat' not in prompt
        return [ANTWORT, {**ANTWORT, 'name': 'Privat'}]
    assert k.main('oeffentlich', frage=frage, db=db, korrektur_pfad=pfad, heute=date(2026, 12, 6)) == 0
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


def test_limit_schreibt_aktuelles_buendel_nicht(tmp_path):
    pfad, db, patches, diagnosen = umgebung(tmp_path, [FIRMA])
    def limit(*a, **k):
        raise AboLimit('synthetisch')
    assert k.main('oeffentlich', frage=limit, db=db, korrektur_pfad=pfad) == 1
    assert not pfad.exists() and not patches and not diagnosen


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
    assert diagnosen == [('Beispiel', 'claude_nicht_eindeutig')]
    assert not patches and not pfad.exists()
