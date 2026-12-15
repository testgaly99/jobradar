"""Ausgang der Einrichtung: eine Zeitzahl, Logzeilen je Phase, ungepuffertes Log (Paket 6)."""
from pathlib import Path

import yaml

from scraper import db, einrichtung
from scraper.ranglisten_holen import schreibe_firmen

ROOT = Path(__file__).resolve().parent.parent


def test_budget_ist_die_eine_zahl_aus_dem_steckbrief():
    sb = yaml.safe_load((ROOT / 'docs/laeufe.yml').read_text(encoding='utf-8'))
    assert einrichtung.BUDGET_MIN == sb['einrichtung']['grenzen']['budget_min']
    assert einrichtung.BUDGET_S == einrichtung.BUDGET_MIN * 60


def test_logzeilen_je_phase_ohne_namen(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(db, 'herkunft_da', lambda: False)
    schreibe_firmen(tmp_path / 'companies.csv', [dict(name='Geheim Beispiel AG', website='https://beispiel.example', status='offen', quellen=['dax'])])
    einrichtung.lauf(tmp_path, mit_db=False, finden=lambda n: {})
    aus = capsys.readouterr().out
    assert 'Einrichtung öffentlich: Websites-Schritt fertig nach 0 min' in aus
    assert 'Einrichtung öffentlich: Firmen beendet nach 0 min' in aus
    assert 'Geheim' not in aus


def test_schritt_ungepuffert():
    sb = yaml.safe_load((ROOT / '.github/workflows/einrichtung.yml').read_text(encoding='utf-8'))
    schritt = next(s for s in sb['jobs']['einrichtung']['steps'] if s.get('name') == 'Firmen einrichten')
    assert schritt['env']['PYTHONUNBUFFERED'] == '1'


def test_private_logzeilen_wortgleich():
    import io
    import time
    aus = io.StringIO()
    for was in ('privat: Websites-Schritt fertig', 'privat: private Firmen beendet'):
        einrichtung._zeit(time.monotonic(), was, aus)
    assert aus.getvalue() == ('Einrichtung privat: Websites-Schritt fertig nach 0 min\n'
                              'Einrichtung privat: private Firmen beendet nach 0 min\n')
