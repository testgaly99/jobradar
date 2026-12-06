from datetime import date, datetime, timedelta, timezone


def test_domains_normalisieren_ohne_portale_ats_und_freemail():
    from scraper.google_mails import domains_fuer
    assert domains_fuer({'link': 'https://jobs.lever.co/firma', 'firma_domains': ['Firma-X.example']},
                       [{'email': 'Anna <anna@Firma-X.example>'}, {'email': 'x@gmail.com'}],
                       ['hr@antwort.example'], {'lever.co'}) == ['firma-x.example', 'antwort.example']
    assert domains_fuer({'link': 'https://www.firma.example/jobs'}, [], [], set()) == ['firma.example']


def test_anfrage_exakt_und_suchoperatoren_im_firmennamen_werden_entfernt():
    from scraper.google_mails import anfrage
    assert anfrage({'firma': 'Firma "X"'}, ['firma.example'], {'lever.co'}, date(2026, 12, 1)) == (
        'after:2026/12/01 (from:(firma.example) OR (from:(lever.co) "Firma X"))')
    assert anfrage({'firma': 'Firma X'}, [], {'lever.co'}, date(2026, 12, 1)) == (
        'after:2026/12/01 (from:(lever.co) "Firma X")')


def test_laufende_bewerbungen_und_helferfenster():
    from scraper.google_mails import laufend
    now = datetime(2026, 12, 6, tzinfo=timezone.utc)
    assert laufend({'status': 'beworben'}, now)
    assert laufend({'status': 'eingang_bestaetigt'}, now)
    assert laufend({'status': 'gemerkt', 'helfer_geoeffnet_am': (now-timedelta(days=3)).isoformat()}, now)
    assert not laufend({'status': 'gemerkt'}, now)
    assert not laufend({'status': 'gemerkt', 'helfer_geoeffnet_am': (now-timedelta(days=15)).isoformat()}, now)
    assert not laufend({'status': 'abgeschlossen'}, now)


def test_sammeln_speichert_einmal_mit_allen_kandidaten_und_sicherem_zeitfenster():
    from scraper.google_mails import sammle
    class Store:
        letzter_lauf = '2026-12-05T10:00:00+00:00'
        jetzt = datetime(2026, 12, 6, tzinfo=timezone.utc)
        def bekannte_mail_ids(self): return {'bekannt'}
        def kontakte(self, app): return []
        def mail_absender(self, app): return []
        def speichere_domains(self, app, domains): pass
        def speichere_mail(self, mail): self.mail = mail
    class Api:
        def suche(self, token, q):
            assert 'after:2026/12/04' in q
            return ['bekannt', 'neu']
        def hole(self, token, id):
            assert id == 'neu'
            return {'gmail_id': id, 'thread_id': 'thread', 'von': 'hr@firma.example', 'betreff': 'Einladung',
                    'text': 'Einladung', 'datum': datetime(2026, 12, 5, tzinfo=timezone.utc)}
    store = Store()
    apps = [{'id': 'a', 'firma': 'Firma X', 'status': 'beworben'},
            {'id': 'b', 'firma': 'Firma X', 'status': 'angebot'},
            {'id': 'c', 'firma': 'Firma X', 'status': 'abgeschlossen'}]
    assert sammle('test', apps, store, Api()) == 1
    assert store.mail['application_id'] is None
    assert store.mail['kandidaten'] == ['a', 'b']
    assert isinstance(store.mail['datum'], str)
