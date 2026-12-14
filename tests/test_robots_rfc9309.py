"""P93: robots.txt nach RFC 9309 – längste passende Regel, Gleichstand Allow, eigene Gruppe vor `*`."""
import pytest

from scraper import http

UA = http.USER_AGENT
S = 'https://firma.example'


def darf(text, pfad):
    return http.Robots(text).can_fetch(UA, S + pfad)


@pytest.mark.parametrize('text,pfad,erwartet', [
    # urllib.robotparser nahm die erste Regel: Allow nach Disallow: / galt nie (zu streng) ...
    ('User-agent: *\nDisallow: /\nAllow: /karriere', '/karriere/job-1', True),
    ('User-agent: *\nDisallow: /\nAllow: /karriere', '/intern', False),
    # ... und Allow: / vor einem engeren Disallow gab alles frei (zu locker, rechtlich heikel).
    ('User-agent: *\nAllow: /\nDisallow: /intern', '/intern/x', False),
    ('User-agent: *\nAllow: /\nDisallow: /intern', '/karriere', True),
    ('User-agent: *\nDisallow: /jobs\nAllow: /jobs/de', '/jobs/de/1', True),
    ('User-agent: *\nDisallow: /jobs\nAllow: /jobs/de', '/jobs/en/1', False),
    ('User-agent: *\nAllow: /a\nDisallow: /a', '/a/b', True),  # Gleichstand: Allow
    ('User-agent: *\nDisallow: /*.pdf$', '/x/plan.pdf', False),
    ('User-agent: *\nDisallow: /*.pdf$', '/x/plan.pdf?v=1', True),
    ('User-agent: *\nDisallow: /*?', '/suche?q=1', False),
    ('User-agent: *\nDisallow: /*?', '/suche', True),
    ('User-agent: *\nDisallow:', '/alles', True),  # leeres Disallow: keine Regel
    ('', '/alles', True),
    ('User-agent: anderer\nDisallow: /', '/alles', True),  # fremde Gruppe gilt nicht
    ('User-agent: *\nDisallow: /\n\nUser-agent: Jobradar\nDisallow: /privat', '/karriere', True),  # eigene Gruppe vor *
    ('User-agent: *\nDisallow: /\n\nUser-agent: jobradar\nDisallow: /privat', '/privat/x', False),
    ('User-agent: a\nUser-agent: *\nDisallow: /x # Kommentar', '/x', False),  # mehrere Agenten, Kommentar
    ('User-agent: *\nDisallow: /', '/robots.txt', True),
])
def test_rfc9309(text, pfad, erwartet):
    assert darf(text, pfad) is erwartet


def test_sitemaps_wie_robotparser():
    r = http.Robots('User-agent: *\nDisallow: /x\nSitemap: https://firma.example/s.xml\nsitemap: https://firma.example/t.xml')
    assert r.site_maps() == ['https://firma.example/s.xml', 'https://firma.example/t.xml']
    assert http.Robots('User-agent: *').site_maps() is None
