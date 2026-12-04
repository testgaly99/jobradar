"""Rundenbasiertes RAPTOR (vorwärts) auf einem Regionsauszug.

Runde k = Ankünfte mit höchstens k Fahrten; danach werden Umsteige-Fußwege
einmal entspannt. Umstiege = Fahrten - 1.
"""
from scraper.gtfs_region import Fahrplan

# shortcut: keine Mindest-Umsteigezeit und Fahrten ohne Routenbündelung, bei Bedarf nachrüsten


def fruehste_ankuenfte(fp: Fahrplan, start: str, ab_s: int, bis_s: int, max_umstiege: int = 4) -> dict:
    """Früheste Ankunft je Haltestelle: {stop_id: (ankunft_s, umstiege)}."""
    beste = {start: ab_s}
    ergebnis = {start: (ab_s, 0)}
    markiert = {start}

    def fuss(quellen, runde):
        for a in list(quellen):
            for b, sek in fp.umstiege.get(a, ()):
                if beste[a] + sek < beste.get(b, bis_s + 1) and beste[a] + sek <= bis_s:
                    beste[b] = beste[a] + sek
                    ergebnis[b] = (beste[b], runde - 1)
                    markiert.add(b)

    fuss({start}, 1)
    for runde in range(1, max_umstiege + 2):
        vorher, markiert_vorher, markiert = dict(beste), markiert, set()
        for fahrt in fp.fahrten:
            eingestiegen = False
            for stop, an, ab in fahrt:
                if eingestiegen and an < beste.get(stop, bis_s + 1) and an <= bis_s:
                    beste[stop] = an
                    ergebnis[stop] = (an, runde - 1)
                    markiert.add(stop)
                if stop in markiert_vorher and vorher[stop] <= ab:
                    eingestiegen = True
        if not markiert:
            break
        fuss(set(markiert), runde)
    return ergebnis


def pendel_minuten(fp: Fahrplan, start: str, ziel_stops: dict, bis_s: int = 9 * 3600,
                   ab_s: int = 6 * 3600) -> tuple[int, int] | None:
    """Kürzeste Tür-zu-Tür-Zeit (Minuten, Umstiege) mit Ankunft im Büro bis `bis_s`.

    `ziel_stops` = {stop_id: Fußweg zum Büro in Sekunden}. Probiert alle Abfahrten
    ab `start` zwischen `ab_s` und `bis_s`, späteste zuerst; None, wenn nichts passt.
    Die 180-Minuten-Grenze (-> unbekannt) gehört in den nächtlichen Lauf, nicht hierher.
    """
    abfahrten = sorted({ab for f in fp.fahrten for s, _, ab in f if s == start and ab_s <= ab <= bis_s},
                       reverse=True)
    bester = None
    for ab in abfahrten:
        for stop, (an, umst) in fruehste_ankuenfte(fp, start, ab, bis_s).items():
            if stop in ziel_stops and an + ziel_stops[stop] <= bis_s:
                kandidat = (-(-(an + ziel_stops[stop] - ab) // 60), umst)  # aufrunden auf ganze Minuten
                bester = kandidat if bester is None or kandidat < bester else bester
    return bester
