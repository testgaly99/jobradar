"""Rundenbasiertes RAPTOR (vorwärts) auf einem Regionsauszug.

Runde k = Ankünfte mit k Fahrten; danach werden Umsteige-Fußwege einmal (nicht
verkettet) entspannt. Umstiege = Fahrten - 1. Je Runde werden nur Fahrten
gescannt, die eine in der Vorrunde verbesserte Haltestelle bedienen
(Index Haltestelle -> (Fahrt, Position)).

`pendel_minuten` rechnet als Bereichs-RAPTOR (wie rRAPTOR): Abfahrten von `start`
von spät nach früh, die Bestzeiten bleiben zwischen den Abfahrten erhalten, so
dass eine frühere Abfahrt nur noch Verbesserungen sucht.

Bekannte Vereinfachungen (bewusst): Abfahrten gibt es nur ab `start` selbst, nicht
ab Nachbarhaltestellen; Mindest-Umsteigezeit 0 Min. (leicht optimistisch); Fahrten
werden einzeln statt als Routenbündel gescannt.
"""
from scraper.gtfs_region import Fahrplan


def _index(fp: Fahrplan) -> dict:
    idx: dict = {}
    for i, fahrt in enumerate(fp.fahrten):
        for pos, (stop, _, _) in enumerate(fahrt):
            idx.setdefault(stop, []).append((i, pos))
    return idx


def _abfahrt(fp, idx, start, d, bis_s, max_fahrten, beste, ergebnis):
    """Eine Abfahrt `d` rechnen; `beste`/`ergebnis` bleiben über Abfahrten erhalten."""
    def besser(stop, zeit, umstiege, neu):
        if zeit <= bis_s and zeit < beste.get(stop, bis_s + 1):
            beste[stop] = zeit
            ergebnis[stop] = (zeit, umstiege)
            neu[stop] = zeit

    def fuss(quellen, umstiege, neu):
        for a, zeit in quellen.items():  # eingefrorene Quellen: keine Ketten A->B->C
            for b, sek in fp.umstiege.get(a, ()):
                besser(b, zeit + sek, umstiege, neu)

    beste[start] = d
    ergebnis[start] = (d, 0)
    markiert = {start: d}
    fuss(dict(markiert), 0, markiert)
    for runde in range(1, max_fahrten + 1):
        einstieg: dict = {}  # Fahrt -> früheste Position, an der eingestiegen werden kann
        for stop, zeit in markiert.items():
            for i, pos in idx.get(stop, ()):
                if fp.fahrten[i][pos][2] >= zeit and pos < einstieg.get(i, pos + 1):
                    einstieg[i] = pos
        neu: dict = {}
        for i, pos in einstieg.items():
            for stop, an, _ in fp.fahrten[i][pos + 1:]:
                besser(stop, an, runde - 1, neu)
        if not neu:
            break
        fuss(dict(neu), runde - 1, neu)
        markiert = neu


def fruehste_ankuenfte(fp: Fahrplan, start: str, ab_s: int, bis_s: int, max_umstiege: int = 4) -> dict:
    """Früheste Ankunft je Haltestelle: {stop_id: (ankunft_s, umstiege)}."""
    beste, ergebnis = {}, {}
    _abfahrt(fp, _index(fp), start, ab_s, bis_s, max_umstiege + 1, beste, ergebnis)
    return ergebnis


def pendel_minuten(fp: Fahrplan, start: str, ziel_stops: dict, bis_s: int = 9 * 3600,
                   ab_s: int = 6 * 3600, max_umstiege: int = 4) -> tuple[int, int] | None:
    """Kürzeste Tür-zu-Tür-Zeit (Minuten, Umstiege) mit Ankunft im Büro bis `bis_s`.

    `ziel_stops` = {stop_id: Fußweg zum Büro in Sekunden}. Probiert alle Abfahrten
    ab `start` zwischen `ab_s` und `bis_s`, späteste zuerst; None, wenn nichts passt.
    Die 180-Minuten-Grenze (-> unbekannt) gehört in den nächtlichen Lauf, nicht hierher.
    """
    abfahrten = sorted({ab for f in fp.fahrten for s, _, ab in f if s == start and ab_s <= ab <= bis_s},
                       reverse=True)
    idx, beste, ergebnis = _index(fp), {}, {}
    bester = None
    for ab in abfahrten:
        _abfahrt(fp, idx, start, ab, bis_s, max_umstiege + 1, beste, ergebnis)
        for stop, fuss_s in ziel_stops.items():
            if stop in ergebnis and ergebnis[stop][0] + fuss_s <= bis_s:
                an, umst = ergebnis[stop]
                # veraltete Bestzeit einer späteren Abfahrt ist nur länger, daher nie das Minimum
                kandidat = (-(-(an + fuss_s - ab) // 60), umst)  # aufrunden auf Minuten
                bester = kandidat if bester is None or kandidat < bester else bester
    return bester
