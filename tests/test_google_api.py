import base64
from datetime import datetime, timezone

import pytest


class Response:
    def __init__(self, data=None, status=200):
        self.data, self.status_code = data, status

    def json(self):
        return self.data


def b64(text):
    return base64.urlsafe_b64encode(text.encode()).decode().rstrip('=')


def message(payload):
    payload['headers'] = [{'name': 'From', 'value': 'Recruiting <hr@firma.example>'},
                          {'name': 'Subject', 'value': '=?UTF-8?B?RWlubGFkdW5nIMOk?='}]
    return {'id': 'a1', 'threadId': 'b1', 'internalDate': '1796547600000', 'payload': payload}


def test_refresh_und_invalid_grant(monkeypatch):
    from scraper import google_api as api
    monkeypatch.setenv('GOOGLE_CLIENT_ID', 'nur-test')
    monkeypatch.setenv('GOOGLE_CLIENT_SECRET', 'nur-test')
    def post(url, **kw):
        assert url == 'https://oauth2.googleapis.com/token'
        assert kw['data']['grant_type'] == 'refresh_token'
        assert kw['timeout'] == 30
        assert kw['allow_redirects'] is False
        return Response({'access_token': 'nur-kuenstlich'})
    assert api.access_token('kuenstlich', post=post) == 'nur-kuenstlich'
    with pytest.raises(api.Unterbrochen):
        api.access_token('kuenstlich', post=lambda *a, **k: Response({'error': 'invalid_grant'}, 400))


def test_suche_alle_seiten_ohne_duplikate():
    from scraper import google_api as api
    calls = []
    def get(url, **kw):
        calls.append(kw)
        assert kw['headers']['Authorization'] == 'Bearer kuenstlich'
        return Response({'messages': [{'id': 'a1'}], 'nextPageToken': 'weiter'} if len(calls) == 1 else
                        {'messages': [{'id': 'a1'}, {'id': 'a2'}]})
    assert api.suche('kuenstlich', 'from:firma.example', get=get) == ['a1', 'a2']
    assert calls[1]['params']['pageToken'] == 'weiter'

def test_kurzlebiges_access_token_expired_ist_keine_widerrufene_verbindung():
    from scraper import google_api as api
    with pytest.raises(api.GoogleFehler) as e:
        api.suche('test', 'test', get=lambda *a, **k: Response({'error': 'expired'}, 401))
    assert not isinstance(e.value, api.Unterbrochen)


def test_suche_zyklus_und_kaputte_objekte_sind_keine_leere_mailbox():
    from scraper import google_api as api
    for data in ({'messages': [{}]}, {'messages': [], 'nextPageToken': 'immer'}, []):
        with pytest.raises(api.GoogleFehler):
            api.suche('test', 'test', get=lambda *a, **k: Response(data))


def test_multipart_bevorzugt_klartext_und_ignoriert_anhaenge():
    from scraper import google_api as api
    payload = {'mimeType': 'multipart/mixed', 'parts': [
        {'mimeType': 'text/html', 'body': {'data': b64('<p>HTML</p>')}},
        {'mimeType': 'text/plain', 'body': {'data': b64('Grüße\nInterview')}},
        {'mimeType': 'text/plain', 'filename': 'privat.txt', 'body': {'data': b64('NICHT LESEN')}}]}
    result = api.hole('test', 'a1', get=lambda *a, **k: Response(message(payload)))
    assert result['text'] == 'Grüße\nInterview'
    assert result['betreff'] == 'Einladung ä'
    assert result['datum'].tzinfo is not None
    assert result['gmail_id'] == 'a1'


def test_html_entfernt_scripts_und_tags():
    from scraper import google_api as api
    result = api.hole('test', 'a1', get=lambda *a, **k: Response(message(
        {'mimeType': 'text/html', 'body': {'data': b64('<style>hidden</style><p>Hallo &amp; Grüße</p><script>hidden</script>')}})))
    assert 'Hallo & Grüße' in result['text']
    assert '<' not in result['text'] and 'hidden' not in result['text']


def test_mail_charset_und_anhang_disposition_werden_beachtet():
    from scraper import google_api as api
    payload = {'mimeType': 'multipart/mixed', 'parts': [
        {'mimeType': 'text/plain', 'headers': [{'name': 'Content-Type', 'value': 'text/plain; charset=iso-8859-1'}],
         'body': {'data': base64.urlsafe_b64encode('Grüße'.encode('iso-8859-1')).decode()}},
        {'mimeType': 'text/plain', 'headers': [{'name': 'Content-Disposition', 'value': ' attachment; filename=x.txt'}],
         'body': {'data': b64('nicht lesen')}}]}
    result = api.hole('test', 'a1', get=lambda *a, **k: Response(message(payload)))
    assert result['text'] == 'Grüße'


def test_mehr_als_200_mails_verhindern_stilles_ueberspringen():
    from scraper import google_api as api
    with pytest.raises(api.GoogleFehler, match='Suchlimit'):
        api.suche('test', 'test', get=lambda *a, **k: Response({'messages': [{'id': str(i)} for i in range(201)]}))


def test_http_fehler_geben_keine_maildaten_oder_tokens_aus():
    from scraper import google_api as api
    def get(*a, **k):
        raise RuntimeError('SECRET body und token')
    with pytest.raises(api.GoogleFehler) as e:
        api.hole('SECRET', 'a1', get=get)
    assert 'SECRET' not in str(e.value)


def test_termine_nur_hauptkalender_und_alle_seiten():
    from scraper import google_api as api
    urls = []
    def get(url, **kw):
        urls.append(url)
        assert '/calendars/primary/events' in url
        assert kw['params']['singleEvents'] == 'true'
        return Response({'items': [{'id': str(len(urls))}], **({'nextPageToken': 'weiter'} if len(urls) == 1 else {})})
    now = datetime.now(timezone.utc)
    assert len(api.termine('test', now, now, get=get)) == 2
    assert all('calendarList' not in url for url in urls)


def test_kalender_nur_markierte_ereignisse_und_keine_primary_schreibvorgaenge():
    from scraper import google_api as api
    def get(url, **kw):
        return Response({'items': [{'id': '1'}, {'id': '2', 'extendedProperties': {'private': {'jobradar': 'interview:1'}}}]})
    assert [x['id'] for x in api.kalender_termine('test', 'created@example.com', get=get)] == ['2']
    with pytest.raises(ValueError):
        api.loesche('test', 'primary', '1', delete=lambda *a, **k: Response({}, 404))
    api.loesche('test', 'created@example.com', '1', delete=lambda *a, **k: Response({}, 404))


def test_schon_widerrufenes_token_wird_idempotent_getrennt():
    from scraper import google_api as api
    assert api.widerrufe('test', post=lambda *a, **k: Response({'error': 'invalid_token'}, 400)) is None
    with pytest.raises(api.GoogleFehler):
        api.widerrufe('test', post=lambda *a, **k: Response({'error': 'invalid_request'}, 400))
