"""F2 (Q702): ATS-Mandanten aus dem Common-Crawl-Index sammeln → CSV `ats,slug,company_name` für scraper/mandanten.py.

Der Index kennt Adressen wie `acme.jobs.personio.de`; der Slug ist der Mandant. Den Abgleich mit unseren Firmen und die
Gegenprobe macht danach unverändert `mandanten.py` (Name bleibt hier leer, Schlüssel kommt aus dem Slug)."""
import csv
import json
import sys
import time
from urllib.parse import quote, urlsplit

import requests

from scraper import http
from scraper.nachruesten import pruefe_ziel

INDEX = "https://index.commoncrawl.org"
# Index-Seite: „Please do not overload the URL index server“ → wenige Seiten je Lauf; http.hole hält 1 Anfrage/s.
MAX_SEITEN = 30
# Personio-Mandanten gibt es unter .de und .com mit gleichem Slug, eine Abfrage reicht.
MUSTER = {"personio": ("*.jobs.personio.de",), "greenhouse": ("boards.greenhouse.io/*", "job-boards.greenhouse.io/*"),
          "ashby": ("jobs.ashbyhq.com/*",), "recruitee": ("*.recruitee.com",)}
_KEIN_MANDANT = {"", "embed", "www", "app", "api"}


def _slug(ats, url):
    t = urlsplit(url if "://" in url else "https://" + url)
    if ats in ("greenhouse", "ashby"):
        s = t.path.strip("/").split("/")[0]
    else:  # Subdomain vor jobs.personio.de bzw. recruitee.com
        teile = (t.hostname or "").split(".")
        s = teile[0] if len(teile) == (4 if ats == "personio" else 3) else ""
    s = s.lower()
    return None if s in _KEIN_MANDANT else s


def _status(e):
    return getattr(getattr(e, "response", None), "status_code", None)


def _geduldig(holen, url, schlafen):
    """Der Indexserver antwortet unter Last mit 5xx (09.12. zweimal 504 beim ersten Abruf): wenige Versuche, lange Pausen."""
    for versuch in range(3):
        try:
            return holen(url)
        except requests.HTTPError as e:
            if versuch == 2 or not (isinstance(_status(e), int) and _status(e) >= 500):
                raise
            schlafen(60 * (versuch + 1))


def _sammle_index(ats, neu, holen, schlafen):
    slugs, info = set(), dict(index=neu["id"], seiten=0, von=0, adressen=0)
    for m in MUSTER[ats]:
        basis = f"{neu['cdx-api']}?url={quote(m, safe='*/.')}&output=json&fl=url"
        try:
            gesamt = int(_geduldig(holen, basis + "&showNumPages=true", schlafen).json()["pages"])
        except requests.HTTPError as e:
            if _status(e) != 404:
                raise
            gesamt = 0  # 404 = keine Treffer für dieses Muster
        info["von"] += gesamt
        for i in range(min(gesamt, MAX_SEITEN - info["seiten"])):
            # Nur an b"\n" trennen: splitlines() trennt auch an U+2028/U+0085, die JSON-Strings roh enthalten dürfen.
            seite = _geduldig(holen, f"{basis}&page={i}", schlafen).content
            zeilen = [json.loads(z)["url"] for z in seite.split(b"\n") if z.strip()]
            info["seiten"] += 1
            info["adressen"] += len(zeilen)
            slugs |= {s for s in (_slug(ats, u) for u in zeilen) if s}
    return slugs, info


def sammle(ats, holen=http.hole, schlafen=time.sleep):
    """(Slugs, info) für ein ATS; ungültige Slugs fängt später mandanten.baue_board ab."""
    MUSTER[ats]  # unbekanntes ATS sofort, vor jedem Abruf
    indizes = json.loads(holen(f"{INDEX}/collinfo.json").text)[:2]
    for nr, neu in enumerate(indizes):
        try:
            return _sammle_index(ats, neu, holen, schlafen)
        except requests.HTTPError as e:
            # Ein frischer Index ist manchmal noch nicht abfragbar: dann der vorherige Crawl (Mandanten ändern sich selten).
            if nr == len(indizes) - 1 or not (isinstance(_status(e), int) and _status(e) >= 500):
                raise
            print(f"Common Crawl {neu['id']}: HTTP {_status(e)}, weiter mit {indizes[nr + 1]['id']}", flush=True)


def main(ats, pfad, holen=http.hole):
    with http.zielschutz(pruefe_ziel, gepinnt=True):
        slugs, info = sammle(ats, holen)
    with open(pfad, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["ats", "slug", "company_name"])
        w.writerows([ats, s, ""] for s in sorted(slugs))
    print(f"Common Crawl {info['index']}: {len(slugs)} Mandanten ({ats}) aus {info['adressen']} Adressen, "
          f"Seiten {info['seiten']}/{info['von']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(*sys.argv[1:3]))
