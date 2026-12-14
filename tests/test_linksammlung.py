from datetime import date
import json

import pytest

from scraper import claude_cli, linksammlung as l, db

HEUTE = date(2026, 12, 4)
LINK = {'id': 5, 'titel': 'Liste A 2025', 'url': 'https://quelle.example.invalid/alt',
        'art': 'einfuegen', 'neue_ausgabe_seit': None, 'letztes_jahr': 2025}
NEU = {'id': 5, 'url': 'https://quelle.example.invalid/neu', 'jahr': 2026, 'neu': True}


class Daten:
    def __init__(self):
        self.geschrieben = []

    def links_fuer_lauf(self):
        return [LINK]

    def schreibe_linksammlung(self, aenderungen, neue):
        self.geschrieben.append((aenderungen, neue))


@pytest.fixture(autouse=True)
def kein_telegram(monkeypatch):
    monkeypatch.delenv('TELEGRAM_BOT_TOKEN', raising=False)
    monkeypatch.delenv('TELEGRAM_CHAT_ID', raising=False)


def lauf(antwort, tmp_path, daten=None, senden=None):
    katalog = tmp_path / 'katalog.json'
    katalog.write_text(json.dumps(['Liste B']), encoding='utf-8')
    daten = daten or Daten()
    prompts = []
    def frage(prompt, **kw):
        assert kw == {'websuche': True}
        prompts.append(prompt)
        if isinstance(antwort, Exception):
            raise antwort
        return antwort
    code = l.main(frage=frage, db=daten, senden=senden or (lambda _: pytest.fail('Telegram ohne Secrets')),
                  katalog_pfad=katalog, heute=HEUTE)
    return code, daten, prompts


def test_neue_ausgabe(tmp_path, capsys):
    code, daten, prompts = lauf([NEU], tmp_path)
    assert code == 0
    assert daten.geschrieben == [([{'id': 5, 'url': NEU['url'], 'titel': 'Liste A 2026',
        'neue_ausgabe_seit': HEUTE.isoformat(), 'neue_ausgabe_jahr': 2026, 'geprueft_am': HEUTE.isoformat()}], [])]
    assert all(str(v) in prompts[0] for v in [5, LINK['titel'], LINK['url'], 2025])
    ausgabe = capsys.readouterr().out
    assert 'Telegram nicht eingerichtet' in ausgabe
    assert LINK['titel'] not in ausgabe and NEU['url'] not in ausgabe


def test_aenderungen_behalten_funddatum_oder_setzen_zurueck():
    assert l.aenderungen({**LINK, 'neue_ausgabe_seit': '2026-12-01'}, NEU, HEUTE)['neue_ausgabe_seit'] == '2026-12-01'
    alt = l.aenderungen(LINK, {**NEU, 'neu': False}, HEUTE)
    assert alt['neue_ausgabe_seit'] is None and alt['neue_ausgabe_jahr'] is None
    unsicher = l.aenderungen(LINK, {**NEU, 'neu': 'unsicher'}, HEUTE)
    assert unsicher['neue_ausgabe_jahr'] is None and unsicher['titel'] == LINK['titel']
    assert l.pruefe_antwort([{**NEU, 'jahr': None}], [LINK], [], HEUTE)


def test_titel_ohne_jahr():
    assert l.titel_mit_jahr('Liste A', 2026) == 'Liste A'
    assert l.titel_mit_jahr('Liste A 2025', 2026) == 'Liste A 2026'
    assert l.titel_mit_jahr('2025 und 2024', 2026) == '2026 und 2024'


@pytest.mark.parametrize('falsch', [
    {**NEU, 'id': 99}, {**NEU, 'id': True}, {**NEU, 'url': 'http://example.invalid'},
    {**NEU, 'url': 'https://www.indeed.com/x'}, {**NEU, 'jahr': 1999}, {**NEU, 'jahr': 2028},
    {**NEU, 'jahr': True}, {**NEU, 'neu': 1}, {**NEU, 'url': 'https://'},
    {**NEU, 'url': 'https://user:pass@example.invalid'}, {**NEU, 'neu': 'ja'},
])
def test_ungueltige_antwort_schreibt_nichts(falsch, tmp_path):
    code, daten, _ = lauf([NEU, falsch], tmp_path)
    assert code == 1 and not daten.geschrieben


@pytest.mark.parametrize('antwort', [[NEU] * 41, [NEU, NEU], {}, [{'titel': 'Unbekannt', 'url': NEU['url']}]])
def test_ungueltige_struktur_schreibt_nichts(antwort, tmp_path):
    code, daten, _ = lauf(antwort, tmp_path)
    assert code == 1 and not daten.geschrieben


@pytest.mark.parametrize('antwort, grund', [
    ({'links': [{'url': 'https://geheim.example.invalid'}]}, 'Ungültige Einträge (dict, 1)'),
    ([NEU] * 41, 'Ungültige Einträge (list, 41)'), ('geheim', 'Ungültige Einträge (str, -)')])
def test_ungueltige_eintraege_nennen_art_und_zahl_ohne_inhalt(antwort, grund, tmp_path, capsys):
    # Lauf 48294196728 meldete nur „Ungültige Einträge“: kein Hinweis, ob Objekt statt Liste oder zu viele Einträge.
    code, _, _ = lauf(antwort, tmp_path)
    ausgabe = capsys.readouterr().out
    assert code == 1 and grund in ausgabe and 'geheim' not in ausgabe


def test_neuer_katalogtitel(tmp_path):
    code, daten, _ = lauf([{'titel': 'Liste B', 'url': NEU['url']}], tmp_path)
    assert code == 0 and daten.geschrieben == [([], [{'titel': 'Liste B', 'url': NEU['url']}])]


def test_telegram_eine_nachricht_getrennte_gruppen(tmp_path, monkeypatch):
    monkeypatch.setenv('TELEGRAM_BOT_TOKEN', 'synthetisch')
    monkeypatch.setenv('TELEGRAM_CHAT_ID', 'synthetisch')
    daten = Daten()
    daten.links_fuer_lauf = lambda: [LINK, {**LINK, 'id': 6, 'titel': 'Liste C'}]
    nachrichten = []
    code, _, _ = lauf([NEU, {**NEU, 'id': 6, 'neu': 'unsicher', 'jahr': None}], tmp_path, daten, nachrichten.append)
    assert code == 0 and len(nachrichten) == 1
    assert 'Neu:' in nachrichten[0] and 'Unsicher:' in nachrichten[0] and NEU['url'] in nachrichten[0]


@pytest.mark.parametrize('fehler', [claude_cli.AboLimit('privat'), claude_cli.UngueltigeAntwort('privat'), RuntimeError('privat')])
def test_fehler_ohne_private_logs(fehler, tmp_path, capsys):
    code, daten, _ = lauf(fehler, tmp_path)
    assert code == 1 and not daten.geschrieben
    ausgabe = capsys.readouterr().out
    assert 'privat' not in ausgabe and type(fehler).__name__ in ausgabe


def test_pruefgrund_im_log_ohne_adresse(tmp_path, capsys):
    code, _, _ = lauf([{**NEU, 'url': 'http://geheim.example.invalid'}], tmp_path)
    ausgabe = capsys.readouterr().out
    assert code == 1 and 'Ungültige Adresse' in ausgabe and 'geheim' not in ausgabe


STOEBERN = {'id': 7, 'titel': 'Liste B 2025', 'url': 'https://quelle.example.invalid/b',
            'art': 'stoebern', 'neue_ausgabe_seit': None, 'letztes_jahr': None}


def test_stoeberlink_nur_adresse_ohne_jahr_und_markierung(tmp_path, monkeypatch):
    monkeypatch.setenv('TELEGRAM_BOT_TOKEN', 'synthetisch')
    monkeypatch.setenv('TELEGRAM_CHAT_ID', 'synthetisch')
    daten = Daten()
    daten.links_fuer_lauf = lambda: [STOEBERN]
    code, daten, _ = lauf([{**NEU, 'id': 7}], tmp_path, daten, lambda _: pytest.fail('kein Telegram für Stöberlinks'))
    assert code == 0
    assert daten.geschrieben == [([{'id': 7, 'url': NEU['url'], 'geprueft_am': HEUTE.isoformat()}], [])]


def test_katalogtitel_mit_anderem_jahr_gilt_als_vorhanden(tmp_path):
    daten = Daten()
    daten.links_fuer_lauf = lambda: [LINK, STOEBERN]
    katalog = tmp_path / 'katalog.json'
    katalog.write_text(json.dumps(['Liste B 2024', 'Liste C']), encoding='utf-8')
    prompts = []
    def frage(prompt, **kw):
        prompts.append(prompt)
        return [{'titel': 'Liste B 2024', 'url': NEU['url']}]
    code = l.main(frage=frage, db=daten, senden=lambda _: None, katalog_pfad=katalog, heute=HEUTE)
    assert code == 1 and not daten.geschrieben
    assert 'Liste B 2024' not in prompts[0] and 'Liste C' in prompts[0]


def test_neu_ohne_jahr_markiert_unsicher(tmp_path, monkeypatch):
    monkeypatch.setenv('TELEGRAM_BOT_TOKEN', 'synthetisch')
    monkeypatch.setenv('TELEGRAM_CHAT_ID', 'synthetisch')
    nachrichten = []
    code, daten, _ = lauf([{**NEU, 'jahr': None}], tmp_path, senden=nachrichten.append)
    aenderung = daten.geschrieben[0][0][0]
    assert code == 0 and aenderung['titel'] == LINK['titel'] and aenderung['neue_ausgabe_jahr'] is None
    assert aenderung['neue_ausgabe_seit'] == HEUTE.isoformat()
    assert nachrichten[0].startswith('Unsicher:')


@pytest.mark.parametrize('jahr', [2025, 2024])
def test_neu_ohne_neueres_jahr_gilt_als_unsicher(jahr):
    # Q624: „neu“ mit Jahr ≤ letztes_jahr → gelb „Jahr unklar“, Titel bleibt (kein Überschreiben derselben Ausgabe)
    felder = l.aenderungen(LINK, {**NEU, 'jahr': jahr}, HEUTE)
    assert felder['titel'] == LINK['titel'] and felder['neue_ausgabe_jahr'] is None
    assert felder['neue_ausgabe_seit'] == HEUTE.isoformat()


def test_telegram_ohne_chat_id_wird_uebersprungen(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv('TELEGRAM_BOT_TOKEN', 'synthetisch')
    code, daten, _ = lauf([NEU], tmp_path)
    assert code == 0 and daten.geschrieben
    assert 'Telegram nicht eingerichtet' in capsys.readouterr().out


def test_schreibfehler_ohne_telegram(tmp_path):
    daten = Daten()
    def fehler(*args):
        raise RuntimeError('interne Daten')
    daten.schreibe_linksammlung = fehler
    code, _, _ = lauf([NEU], tmp_path, daten)
    assert code == 1


def test_telegram_fehler_nach_erfolgreichem_speichern(tmp_path, monkeypatch):
    monkeypatch.setenv('TELEGRAM_BOT_TOKEN', 'synthetisch')
    monkeypatch.setenv('TELEGRAM_CHAT_ID', 'synthetisch')
    code, daten, _ = lauf([NEU], tmp_path, senden=lambda _: False)
    assert code == 1 and len(daten.geschrieben) == 1


def test_db_laden_und_atomarer_schreibaufruf(monkeypatch):
    aufrufe = []
    def req(method, pfad, **kw):
        aufrufe.append((method, pfad, kw))
        if pfad == 'stoebern_links':
            return [LINK]
        if pfad == 'ranking_ausgaben':
            return [{'liste_id': 'hand-link-5', 'jahr': 2024}, {'liste_id': 'hand-link-5', 'jahr': 2025}]
    monkeypatch.setattr(db, '_req', req)
    assert db.links_fuer_lauf()[0]['letztes_jahr'] == 2025
    db.schreibe_linksammlung([{'id': 5, 'titel': 'Liste A'}], [{'titel': 'Liste B', 'url': NEU['url']}])
    assert aufrufe[-1] == ('POST', 'rpc/aktualisiere_linksammlung', {'json': {
        'p_aenderungen': [{'id': 5, 'titel': 'Liste A'}], 'p_neue': [{'titel': 'Liste B', 'url': NEU['url']}]}})
    with pytest.raises(ValueError):
        db.setze_link(5, {'art': 'einfuegen'})
    db.setze_link(5, {'neue_ausgabe_seit': None})
    assert aufrufe[-1][2]['json']['p_aenderungen'] == [{'id': 5, 'neue_ausgabe_seit': None}]
    db.neuer_stoebern_link('Liste B', NEU['url'])
    assert aufrufe[-1][2]['json']['p_neue'] == [{'titel': 'Liste B', 'url': NEU['url']}]
