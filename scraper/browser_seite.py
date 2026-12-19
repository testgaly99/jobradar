"""Eine Firmen-Karriereseite in einem echten Browser lesen (Playwright), nur wenn die Anzeige erst per JavaScript erscheint
(CLAUDE.md 9). Ehrlicher User-Agent, robots.txt gilt, jede Anfrage (auch Weiterleitungen und Nachladen) wird vorher geprüft.
Meldungen nennen nie die Adresse: die Protokolle des Nachtlaufs sind öffentlich."""
import json
import os
import re

import requests

from scraper import http

MAX_TEXT = 50_000
WARTEN_MS = 45_000
# Für Titel, Text und JSON-LD unnötig; jede Datei würde sonst einzeln den 1-s-Takt je Domain durchlaufen.
UNNOETIG = {'image', 'font', 'media', 'stylesheet', 'manifest'}


_BANNER = re.compile(r"cookie|privacy|datenschutz|consent|einwilligung|privatsphäre", re.I)


def waehle_titel(og_titel, h1):
    """og:title vor der ersten Überschrift; Überschriften von Cookie-Bannern zählen nicht (Siemens: „We value your privacy“)."""
    for t in (og_titel, h1):
        t = " ".join((t or "").split())[:300]
        if t and not _BANNER.search(t):
            return t
    return ""


def _jobposting(roh_bloecke):
    for roh in roh_bloecke:
        try:
            daten = json.loads(roh)
        except (TypeError, ValueError):
            continue
        stapel = daten if isinstance(daten, list) else [daten]
        while stapel:
            o = stapel.pop(0)
            if not isinstance(o, dict):
                continue
            typ = o.get("@type")
            if "JobPosting" in (typ if isinstance(typ, list) else [typ]):
                return o
            stapel.extend(o.get("@graph") or [])
    return None


def lies(url, pruefe):
    """Gibt {"jobposting": dict|None, "titel": str, "text": str, "links": [hrefs]} zurück oder wirft (Adresse verboten, robots.txt, Zeit)."""
    from playwright.sync_api import sync_playwright  # nur im Lauf installiert; Tests spritzen lies() ein

    pruefe(url)
    adresse, basis = http._adresse(url)
    with http.zielschutz(pruefe, gepinnt=True):
        if not http._darf(basis, adresse, pruefe):
            raise http.VerbotenDurchRobots("robots.txt")
    def filter_(route):
        try:
            if route.request.method != 'GET' or route.request.resource_type in UNNOETIG:
                return route.abort()
            pruefe(route.request.url)
            # Browser-DNS darf die vorherige Zielprüfung nicht durch eine zweite Auflösung umgehen.
            try:
                with http.zielschutz(pruefe, gepinnt=True):
                    antwort = http.hole(route.request.url)
            except requests.HTTPError as e:
                # Seite selbst mit 4xx/5xx: Status durchreichen, damit lies() „HTTP 404“ meldet statt eines Browserfehlers
                if e.response is None or not route.request.is_navigation_request():
                    raise
                antwort = e.response
            ende = getattr(antwort, 'url', route.request.url)
            if http._adresse(ende)[0] != http._adresse(route.request.url)[0]:
                return route.fulfill(status=302, headers={'location': ende}, body=b'')
            headers = {k: v for k, v in antwort.headers.items()
                       if k.lower() not in {'content-encoding', 'transfer-encoding', 'connection', 'content-length'}}
            return route.fulfill(status=antwort.status_code, headers=headers, body=antwort.content)
        except Exception:
            return route.abort()

    with sync_playwright() as p:
        # lokal ohne Playwright-Chromium: JOBRADAR_BROWSER_KANAL=chrome nutzt das installierte Chrome
        browser = p.chromium.launch(headless=True, channel=os.environ.get("JOBRADAR_BROWSER_KANAL") or None)
        try:
            context = browser.new_context(user_agent=http.USER_AGENT, locale="de-DE", service_workers='block')
            context.route("**/*", filter_)
            context.route_web_socket("**/*", lambda ws: ws.close())
            seite = context.new_page()
            antwort = seite.goto(adresse, wait_until="load", timeout=WARTEN_MS)
            if antwort is None or antwort.status >= 400:
                raise ValueError(f"HTTP {antwort.status if antwort else '-'}")
            pruefe(seite.url)  # Endadresse nach Weiterleitungen
            try:
                seite.wait_for_load_state("networkidle", timeout=8_000)
            except Exception:
                pass  # manche Seiten laden dauernd nach; der Text steht meist schon da
            jp = _jobposting(seite.eval_on_selector_all('script[type="application/ld+json"]', "e => e.map(x => x.textContent)"))
            haupt = seite.query_selector("main") or seite.query_selector("article") or seite.query_selector("body")
            text = " ".join((haupt.inner_text() if haupt else "").split())[:MAX_TEXT]
            h1 = seite.query_selector("h1")
            og = seite.query_selector('meta[property="og:title"]')
            titel = waehle_titel(og.get_attribute("content") if og else "", h1.inner_text() if h1 else "")
            links = seite.eval_on_selector_all("a[href]", "e => e.map(x => x.href)")
            return {"jobposting": jp, "titel": titel, "text": text, "links": links}
        finally:
            browser.close()
