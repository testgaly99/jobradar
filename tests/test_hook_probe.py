from scraper import hook_probe


class Antwort:
    def __init__(self, status, daten=None):
        self.status_code, self.daten = status, daten or {}
        self.ok = 200 <= status < 300

    def json(self):
        return self.daten


def fakes(signup, admin, loeschen=200):
    aufrufe = []

    def post(url, **kw):
        aufrufe.append(('post', url))
        return signup if url.endswith('/signup') else admin

    def delete(url, **kw):
        aufrufe.append(('delete', url))
        return Antwort(loeschen)
    return post, delete, aufrufe


def test_hook_lehnt_ab_und_admin_konto_wird_geloescht(capsys):
    post, delete, aufrufe = fakes(Antwort(403, {'msg': hook_probe.ABLEHNUNG}), Antwort(200, {'id': 'u1'}))
    assert hook_probe.pruefe('https://x', 'k', post, delete) == []
    assert ('delete', 'https://x/auth/v1/admin/users/u1') in aufrufe
    assert 'example.com' not in capsys.readouterr().out


def test_durchgelassene_registrierung_ist_fehler_und_wird_geloescht():
    post, delete, aufrufe = fakes(Antwort(200, {'id': 'u2'}), Antwort(200, {'id': 'u3'}))
    fehler = hook_probe.pruefe('https://x', 'k', post, delete)
    assert any(f.startswith('P2') for f in fehler)
    assert ('delete', 'https://x/auth/v1/admin/users/u2') in aufrufe


def test_fremde_ablehnung_und_gescheiterte_admin_anlage_sind_fehler():
    post, delete, aufrufe = fakes(Antwort(429, {'msg': 'rate limit'}), Antwort(422))
    fehler = hook_probe.pruefe('https://x', 'k', post, delete)
    assert [f[:2] for f in fehler] == ['P2', 'P1']
    assert not [a for a in aufrufe if a[0] == 'delete']
