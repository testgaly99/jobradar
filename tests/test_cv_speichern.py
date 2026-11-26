"""Offline-Transportgrenzen: kein DELETE-Fenster zwischen Nachtlauf und Browser."""
from scraper import db


def test_nachtlauf_laesst_browser_kein_loeschfenster(monkeypatch):
    zeile = {'id': 4, 'weg': 'browser-vorlaeufig', 'erstellt': 'alt'}
    def anfrage(verb, pfad, **kw):
        assert verb != 'DELETE', 'Vorläufige Ergebnisse nicht vor Claude löschen'
        if verb == 'PATCH':
            zeile.update(kw['json'])
            return [dict(zeile)]
        raise AssertionError('Kein Insert bei vorhandener Zeile nötig')
    monkeypatch.setattr(db, '_req', anfrage)
    db.speichere_ergebnis('synthetischer-owner', {'job_id': 'synthetisch:1'}, weg='claude')
    assert zeile['weg'] == 'claude' and zeile['erstellt'] != 'alt'


def test_claude_gewinnt_wenn_browser_zwischen_patch_und_insert_einfuegt(monkeypatch):
    zeile = {}
    def anfrage(verb, pfad, **kw):
        if verb == 'PATCH':
            if not zeile:
                return []
            zeile.update(kw['json'])
            return [dict(zeile)]
        if verb == 'POST':
            zeile.update(id=8, weg='browser-vorlaeufig')
            raise db.DatenbankFehler('POST', 'cv_ergebnisse', 409, '23505')
        raise AssertionError('Niemals Löschen')
    monkeypatch.setattr(db, '_req', anfrage)
    db.speichere_ergebnis('synthetischer-owner', {'application_id': 'synthetisch-app'}, weg='claude')
    assert zeile['weg'] == 'claude'


def test_schaetzung_ueberschreibt_keinen_inzwischen_fertigen_claude(monkeypatch):
    zeile = {'id': 4, 'weg': 'claude'}
    def anfrage(verb, pfad, **kw):
        if verb == 'PATCH':
            assert kw['params'].get('weg') == 'in.(schaetzung,browser-vorlaeufig)'
            return []
        if verb == 'POST':
            raise db.DatenbankFehler('POST', 'cv_ergebnisse', 409, '23505')
        raise AssertionError('Niemals Löschen')
    monkeypatch.setattr(db, '_req', anfrage)
    db.speichere_ergebnis('synthetischer-owner', {'job_id': 'synthetisch:1'}, weg='schaetzung')
    assert zeile['weg'] == 'claude'


def test_schaetzung_ueberschreibt_kein_browser_ergebnis(monkeypatch):
    zeile = {'id': 5, 'weg': 'browser', 'erstellt': 'alt'}
    def anfrage(verb, pfad, **kw):
        if verb == 'PATCH':
            erlaubt = kw['params']['weg'][4:-1].split(',')
            if zeile['weg'] not in erlaubt:
                return []
            zeile.update(kw['json'])
            return [dict(zeile)]
        if verb == 'POST':
            raise db.DatenbankFehler('POST', 'cv_ergebnisse', 409, '23505')
        raise AssertionError('Niemals Löschen')
    monkeypatch.setattr(db, '_req', anfrage)
    db.speichere_ergebnis('synthetischer-owner', {'job_id': 'synthetisch:1'}, weg='schaetzung')
    assert zeile['weg'] == 'browser' and zeile['erstellt'] == 'alt'
    zeile['weg'] = 'browser-vorlaeufig'  # Eine vorläufige Admin-Zeile darf die Schätzung ersetzen.
    db.speichere_ergebnis('synthetischer-owner', {'job_id': 'synthetisch:1'}, weg='schaetzung')
    assert zeile['weg'] == 'schaetzung'
