"""Wiederholbare Chrome-Prüfung am isolierten Server, nur künstliche Daten."""
import base64
import json
import sys
import time
import uuid
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
from persoenlich import pruefe_persoenlich
from bewerben import pruefe_bewerben
from nutzerfilter import pruefe_nutzerfilter
from pendeln import pruefe_pendeln
from adressen import pruefe_adressen
from sicherheit import pruefe_sicherheit
from google import pruefe_google

expect.set_options(timeout=30000)

BASE = "http://localhost:3002"
LOG = Path(sys.argv[1])
STARTZEILE = len(LOG.read_text().splitlines()) if LOG.exists() else 0

def b64(value):
    return base64.urlsafe_b64encode(json.dumps(value).encode()).decode().rstrip("=")

def session(context, mode="normal"):
    now = int(time.time())
    uid = str(uuid.uuid5(uuid.NAMESPACE_URL, "offline:" + mode)) if mode.startswith(("tracker-", "dokument-", "export-", "konto-", "import-", "bewerben-")) else "00000000-0000-4000-8000-000000000001"
    email = "offline-admin@example.invalid" if mode.startswith(("konto-admin-", "handliste-", "pendel-admin-", "google-admin-", "adressen-")) else "offline@example.invalid"
    claims = {"sub": uid, "aud": "authenticated", "role": "authenticated",
              "email": email, "mode": mode, "iat": now, "exp": now + 3600, "iss": "https://offline.example.invalid/auth/v1"}
    context.offline_claims = claims
    token = b64({"alg": "HS256", "typ": "JWT"}) + "." + b64(claims) + "." + b64("offline")
    value = {"access_token": token, "refresh_token": "offline", "token_type": "bearer", "expires_in": 3600,
             "expires_at": now + 3600, "user": {"id": claims["sub"], "email": claims["email"]}}
    context.add_cookies([{"name": "sb-offline-auth-token", "value": "base64-" + b64(value), "url": BASE}])

def context(browser, width, java_script_enabled=True):
    ctx = browser.new_context(viewport={"width": width, "height": 900}, java_script_enabled=java_script_enabled)
    def route(r):
        url = r.request.url
        if url.startswith(BASE + "/"):
            return r.continue_()
        claims = getattr(ctx, "offline_claims", {})
        if url == "https://offline.example.invalid/rest/v1/rpc/registrierung_offen":
            # Gast-Aufruf der Anmeldeseite; Standard geschlossen, die Probe stellt ctx.offline_registrierung_offen um.
            return r.fulfill(status=200, json=bool(getattr(ctx, "offline_registrierung_offen", False)), headers={"access-control-allow-origin": "*"})
        if url == "https://offline.example.invalid/auth/v1/user" and claims:
            return r.fulfill(status=200, json={"id": claims["sub"], "email": claims["email"], "aud": "authenticated", "role": "authenticated"})
        if url.startswith("https://offline.example.invalid/storage/v1/object/") and claims.get("mode", "").startswith(("dokument-", "bewerben-")):
            method = r.request.method
            with LOG.open("a", encoding="utf-8") as log:
                log.write(json.dumps({"mode": claims["mode"], "ereignis": "browser-speicher", "methode": method, "pfad": url.split("offline.example.invalid", 1)[1]}) + "\n")
            if method == "POST" and "/object/dokumente/" in url:
                return r.fulfill(status=500, json={"message": "synthetischer Uploadfehler"}) if claims["mode"].startswith("dokument-uploadfehler-") else r.fulfill(status=200, json={"Key": "dokumente/offline.pdf"})
            if method == "DELETE" and url.endswith("/object/dokumente"):
                return r.fulfill(status=200, json=[])
            if method == "GET" and "/object/sign/dokumente/" in url:
                return r.fulfill(status=200, body=b"%PDF-1.4\n% rein synthetisches Browserbeispiel\n%%EOF", headers={"content-type": "application/pdf", "content-disposition": 'attachment; filename="synthetisch.pdf"'})
        return r.abort()
    ctx.route("**/*", route)
    return ctx

with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome", headless=True)
    try:
        for width in [1280, 390]:
            pruefe_google(browser,width,context,session,BASE,LOG)
            pruefe_sicherheit(browser, width, context, session, BASE, LOG)
            pruefe_pendeln(browser, width, context, session, BASE, LOG)
            guest = context(browser, width)
            page = guest.new_page()
            page.goto(BASE + "/stellen?liste=test-a")
            expect(page.locator("#stellenliste > li")).to_have_count(3)
            expect(page.locator('input[name="liste"]')).to_have_count(0)
            page.goto(BASE + page.get_by_role("link", name="Datenanalyse", exact=True).get_attribute("href"))  # Gast-Detailseite: Kasten weitere Einträge (Q973)
            expect(page.get_by_role("heading", name="Weitere Einträge dieser Stelle", exact=True)).to_be_visible()
            expect(page.get_by_role("link", name="Hamburg", exact=True)).to_be_visible()
            guest.close()
            zeit = context(browser, width)
            session(zeit, "zeit-" + str(width))
            zp = zeit.new_page()
            zp.goto(BASE + "/stellen?sort=groesse")
            expect(zp.get_by_role("status").filter(has_text="Datenbank antwortet gerade langsam")).to_be_visible()
            expect(zp.locator("#stellenliste > li")).to_have_count(3)
            expect(zp.get_by_text("Stellen konnten nicht geladen werden")).to_have_count(0)
            zeit.close()
            user = context(browser, width)
            session(user)
            page = user.new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(BASE + "/admin/firmen")
            expect(page.get_by_role("heading", name="404", exact=True)).to_be_visible()
            page.goto(BASE + "/stellen")
            expect(page.locator("#stellenliste > li")).to_have_count(3)
            if width < 900:
                page.locator('details.filterblock > summary').click()
            page.get_by_text("Einzelne Liste", exact=True).click()
            page.locator('input[name="liste"][value="test-a"]').check()
            expect(page.locator("#stellenliste > li")).to_have_count(2)
            # Die Liste liest Anzeigen inzwischen inline; hier ausdrücklich die eigene Detailseite prüfen.
            detail = page.get_by_role("link", name="Datenanalyse", exact=True).get_attribute("href")
            assert detail and detail.startswith("/stellen/"), detail
            page.goto(BASE + detail)
            expect(page.get_by_role("heading", name="Datenanalyse", exact=True)).to_be_visible()
            expect(page.get_by_role("region", name="Steckbrief", exact=True).get_by_text("Senior (ab 0 Jahren)", exact=True)).to_be_visible()
            page.goto(BASE + "/stellen?liste=veraltet")
            expect(page.get_by_role("status")).to_contain_text("nicht mehr verfügbar")
            expect(page.locator("#stellenliste > li")).to_have_count(0)
            for ranking in [False, True]:
                page.goto(BASE + "/stellen?sort=groesse" + ("&liste=test-b" if ranking else ""))
                expect(page.locator("#stellenliste > li")).to_have_count(50)
                expect(page.locator("#stellenliste > li").first).to_contain_text("Größentest 0:0")
                page.get_by_role("link", name="Weiter", exact=True).click()
                expect(page.locator("#stellenliste > li").first).to_contain_text("Größentest 0:50")
                expect(page.locator("#stellenliste > li").nth(7)).to_contain_text("Größentest 1:0")
                page.get_by_role("link", name="Weiter", exact=True).click()
                expect(page.locator("#stellenliste > li")).to_have_count(12)
                expect(page.locator("#stellenliste > li").last).to_contain_text("Größentest 99:0")
                expect(page.get_by_text("Seite 3 von 3", exact=True)).to_be_visible()
            assert not errors, errors
            user.close()
            print(f"OK {width}px: Gast, Filter, Detailseite, ungültige Auswahl; Größe über drei Seiten mit/ohne Ranking")
            for fall in ["merken-fehler", "merken-leer", "beworben-konflikt"]:
                probe = context(browser, width)
                session(probe, f"{fall}-{width}")
                seite = probe.new_page()
                seite.goto(BASE + "/stellen/Testfirma%20A%3A1")
                if fall == "beworben-konflikt":
                    seite.get_by_role("button", name="Ich habe mich beworben", exact=True).click()
                    seite.wait_for_url("**/stellen/**?fehler=**", wait_until="domcontentloaded", timeout=30000)
                    expect(seite.get_by_role("alert").filter(has_text="Der Status konnte nicht gespeichert werden")).to_be_visible()
                    expect(seite.get_by_role("link", name="Beworben ✓ · Zur Bewerbung", exact=True)).to_be_visible()
                else:
                    seite.get_by_role("button", name="Gemerkt ✓", exact=True).click()
                    if fall == "merken-fehler":
                        seite.wait_for_url("**/stellen/**?fehler=**", wait_until="domcontentloaded", timeout=30000)
                        expect(seite.get_by_role("alert").filter(has_text="Das Merken konnte nicht zurückgenommen werden")).to_be_visible()
                        expect(seite.get_by_role("button", name="Gemerkt ✓", exact=True)).to_be_visible()
                    else:
                        expect(seite.get_by_role("button", name="Merken", exact=True)).to_be_visible()
                probe.close()
            print(f"OK {width}px: Entmerken-Fehler, erfolgreiches Entmerken, paralleler Statusfortschritt")
            pruefe_persoenlich(browser, width, context, session, BASE, LOG)
            pruefe_bewerben(browser, width, context, session, BASE, LOG)
            pruefe_nutzerfilter(browser, width, context, session, BASE, LOG)
            pruefe_adressen(browser, width, context, session, BASE, LOG)
            hand = context(browser, width)
            session(hand, "handliste-" + str(width))
            hp = hand.new_page()
            hp.goto(BASE + "/admin/ranglisten")
            expect(hp.get_by_role("heading", name="Innovation", exact=True)).to_be_visible()
            expect(hp.locator("p.eingetragen").first).to_contain_text("✓ eingetragen")
            expect(hp.locator('section').filter(has=hp.get_by_role('heading', name='Innovation', exact=True)).locator('p').first).to_have_class('neue-ausgabe')
            expect(hp.locator('p.neue-ausgabe')).to_have_count(2)
            expect(hp.locator('p.neue-ausgabe').first).to_contain_text('Neue Ausgabe – eintragen')
            expect(hp.locator('a[href="?link=10#listentext"]')).to_be_visible()
            expect(hp.get_by_text('Neue Ausgabe – eintragen (Jahr unklar)', exact=True)).to_be_visible()
            expect(hp.locator('a[href="?link=12#listentext"]')).to_have_count(0)
            expect(hp.locator('a[href="?link=9#listentext"]')).to_have_count(0)
            stand = hp.locator('details').filter(has=hp.get_by_text('Beispiel-Liste A – Ausgabe 2026: 1 von 2 aktiv', exact=True))
            stand.locator('summary').focus()
            hp.keyboard.press('Enter')
            expect(stand).to_have_attribute('open', '')
            expect(stand).to_contain_text('Testfirma A – aktiv')
            expect(stand).to_contain_text('Bewerbersystem Avature erkannt, noch kein Adapter')
            assert hp.evaluate('document.documentElement.scrollWidth <= window.innerWidth'), 'Firmenstand erzeugt Überbreite'
            hp.locator('a[href="?link=7#listentext"]').click()
            expect(hp.locator('form input:not([type="hidden"])')).to_have_count(0)
            hp.get_by_label("Listentext", exact=True).fill("1. Zeta AG\n2. Alpha AG")
            hp.get_by_role("button", name="Vorschau", exact=True).click()
            expect(hp.locator("table tbody tr")).to_have_count(2)
            hp.get_by_role("button", name="Speichern", exact=True).click()
            expect(hp.get_by_role("status")).to_contain_text("Liste gespeichert")
            hp.goto(BASE + "/admin/ranglisten?link=8")
            hp.get_by_label("Listentext", exact=True).fill("1. Zeta AG")
            hp.get_by_role("button", name="Vorschau", exact=True).click()
            expect(hp.get_by_role("status")).to_contain_text("Kategorie fehlt")
            hp.goto(BASE + "/stellen?sort=rangliste")
            expect(hp.locator(".listen-block")).to_have_count(1)
            expect(hp.locator(".kachel-stufen").first).to_contain_text("Innovation · Top 3")
            expect(hp.locator(".kachel-name").first).to_have_text("Testfirma A")
            # Aufgeklappte Firma zeigt dieselben Karten wie „Empfohlen“ (Q493)
            hp.locator(".kachel > summary").first.click()
            karte = hp.locator(".kachel .stellenliste .stelle").first
            expect(karte.locator("h2 a")).to_be_visible()
            expect(karte.get_by_role("button", name="Merken", exact=True)).to_be_visible()
            expect(karte.get_by_role("button", name="Bewerbung anlegen", exact=True)).to_be_visible()
            assert hp.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), "Kacheln erzeugen horizontalen Überlauf"
            hand.close()
            alt = context(browser, width)
            session(alt, 'handliste-ohne-035-' + str(width))
            ap = alt.new_page()
            ap.goto(BASE + '/admin/ranglisten')
            expect(ap.get_by_role('heading', name='Ranglisten', exact=True)).to_be_visible()
            expect(ap.locator('p.neue-ausgabe')).to_have_count(0)
            expect(ap.locator('a[href="?link=7#listentext"]')).to_be_visible()
            ap.get_by_text('Beispiel-Liste A – Ausgabe 2026: 1 von 2 aktiv', exact=True).click()
            expect(ap.get_by_text('Karriereseite nicht gefunden', exact=False).last).to_be_visible()
            expect(ap.get_by_text('Bewerbersystem Avature erkannt, noch kein Adapter', exact=False)).to_have_count(0)
            alt.close()
            print(f"OK {width}px: Hand-Liste nur Text, Vorschau, synthetisches Speichern, fehlende Kategorie")
        records = [json.loads(line) for line in LOG.read_text().splitlines()[STARTZEILE:]]
        assert not any("ranking_" in r.get("pfad", "") and r["mode"] == "gast" for r in records)
        gast_jobs = [r for r in records if r["mode"] == "gast" and r.get("pfad") == "/rest/v1/jobs" and r.get("methode") == "GET" and "select=id," in r.get("suche", "") and "sichtbar=eq.true" in r.get("suche", "")
                     and "select=id,text_hash" not in r["suche"]]  # KI-Stand im Admin-Bereich: Server-Schlüssel, steht hier auch als „gast“
        assert gast_jobs and all("dublette_von=is.null" in r["suche"] for r in gast_jobs), gast_jobs  # Q869: auch Gäste sehen nur Haupteinträge
        gast_dubl = [r for r in records if r["mode"] == "gast" and r.get("pfad") == "/rest/v1/jobs" and "dublette_von=eq." in r.get("suche", "")]
        assert gast_dubl and all("select=id,ort,staedte,remote&" in r["suche"] for r in gast_dubl), gast_dubl  # Q973: Gäste fragen weitere Einträge nur mit lesbaren Spalten ab
        assert any("select=" in r.get("suche", "") and "dublette_von" in r["suche"].split("&")[0] for r in records if r["mode"] == "gast" and r.get("pfad") == "/rest/v1/jobs"), "Gast fragt dublette_von der Detailseite nicht ab"
        assert not any(r["mode"].startswith("merken-fehler-") and r.get("methode") == "DELETE" for r in records)
        konflikte = [r for r in records if r.get("ereignis") == "statusupdate"]
        assert len(konflikte) == 2 and all(r["status"] == "im_gespraech" and not r["passend"] for r in konflikte)
    finally:
        browser.close()
