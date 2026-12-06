"""Rundenbasiertes RAPTOR (vorwärts) auf einem Regionsauszug.

Runde k = Ankünfte mit k Fahrten; danach werden Umsteige-Fußwege einmal (nicht
verkettet) entspannt. Umstiege = Fahrten - 1. Je Runde werden nur Fahrten
gescannt, die eine in der Vorrunde verbesserte Haltestelle bedienen
(Index Haltestelle -> (Fahrt, Position)).

`pendel_minuten` rechnet als Bereichs-RAPTOR (rRAPTOR): Abfahrten von spät nach
früh; die Bestzeiten je Runde (`lab[stop][k]` = früheste Ankunft mit höchstens k
Fahrten) bleiben zwischen den Abfahrten erhalten, so dass eine frühere Abfahrt nur
noch Verbesserungen sucht. Je Runde statt einer Bestzeit je Haltestelle, damit eine
spätere Abfahrt mit vielen Fahrten eine frühere mit weniger Fahrten nicht blockiert.
Abfahrten zählen auch an Nachbarhaltestellen von `start` (DELFI: eine ID je Steig),
abzüglich des Fußwegs dorthin.

Bekannte Vereinfachungen (bewusst): Mindest-Umsteigezeit 0 Min. (leicht optimistisch);
Fahrten werden einzeln statt als Routenbündel gescannt.
"""
from scraper.gtfs_region import Fahrplan


def _index(fp: Fahrplan) -> dict:
    idx: dict = {}
    for i, fahrt in enumerate(fp.fahrten):
        for pos, (stop, _, _) in enumerate(fahrt):
            idx.setdefault(stop, []).append((i, pos))
    return idx


def _abfahrt(fp, idx, start, d, bis_s, max_fahrten, lab, pruefe_budget=lambda: None):
    """Eine Abfahrt `d` rechnen; `lab` bleibt über Abfahrten erhalten."""
    def besser(stop, zeit, k, neu):
        l = lab.get(stop)
        if l is None:
            l = lab[stop] = [bis_s + 1] * (max_fahrten + 1)
        if zeit < l[k]:
            neu[stop] = zeit
            while k <= max_fahrten and zeit < l[k]:  # l fällt mit k, gilt auch für mehr Fahrten
                l[k] = zeit
                k += 1

    def fuss(quellen, k, neu):
        for a, zeit in quellen.items():  # eingefrorene Quellen: keine Ketten A->B->C
            for b, sek in fp.umstiege.get(a, ()):
                besser(b, zeit + sek, k, neu)

    markiert: dict = {}
    besser(start, d, 0, markiert)
    fuss(dict(markiert), 0, markiert)
    for runde in range(1, max_fahrten + 1):
        pruefe_budget()
        einstieg: dict = {}  # Fahrt -> früheste Position, an der eingestiegen werden kann
        for stop, zeit in markiert.items():
            for i, pos in idx.get(stop, ()):
                if zeit <= fp.fahrten[i][pos][2] <= bis_s and pos < einstieg.get(i, pos + 1):
                    einstieg[i] = pos
        neu: dict = {}
        for i, pos in einstieg.items():
            for stop, an, _ in fp.fahrten[i][pos + 1:]:
                if an > bis_s:
                    break  # Zeiten einer Fahrt steigen, danach kommt nichts mehr rechtzeitig an
                besser(stop, an, runde, neu)
        if not neu:
            break
        fuss(dict(neu), runde, neu)
        markiert = neu


def fruehste_ankuenfte(fp: Fahrplan, start: str, ab_s: int, bis_s: int, max_umstiege: int = 4) -> dict:
    """Früheste Ankunft je Haltestelle: {stop_id: (ankunft_s, umstiege)}."""
    lab: dict = {}
    _abfahrt(fp, _index(fp), start, ab_s, bis_s, max_umstiege + 1, lab)
    # Umstiege = wenigste Fahrten, mit denen die früheste Ankunft erreicht wird, minus 1
    return {s: (l[-1], max(l.index(l[-1]) - 1, 0)) for s, l in lab.items() if l[-1] <= bis_s}


def pendel_minuten_alle(fp: Fahrplan, start: str, ziele: dict, bis_s: int = 9 * 3600,
                        ab_s: int = 6 * 3600, max_umstiege: int = 4, *, pruefe_budget=lambda: None) -> dict:
    """Wie `pendel_minuten`, aber für mehrere Ziele in einem Durchlauf.

    `ziele` = {schluessel: {stop_id: Fußweg zum Büro in Sekunden}}; Ergebnis
    {schluessel: (Minuten, Umstiege) | None}. Die Abfahrtsschleife hängt nicht vom Ziel ab.
    """
    idx, lab = _index(fp), {}
    bester = dict.fromkeys(ziele)
    abfahrten = sorted({fp.fahrten[i][pos][2] - sek for nb, sek in [(start, 0), *fp.umstiege.get(start, ())]
                        for i, pos in idx.get(nb, ()) if ab_s <= fp.fahrten[i][pos][2] - sek <= bis_s},
                       reverse=True)
    for ab in abfahrten:
        pruefe_budget()
        _abfahrt(fp, idx, start, ab, bis_s, max_umstiege + 1, lab, pruefe_budget)
        for key, ziel_stops in ziele.items():
            for stop, fuss_s in ziel_stops.items():
                for k, an in enumerate(lab.get(stop, ())):
                    if an + fuss_s <= bis_s:
                        # Bestzeit einer späteren Abfahrt ist für `ab` nur länger, daher nie das Minimum
                        kandidat = (-(-(an + fuss_s - ab) // 60), max(k - 1, 0))  # aufrunden auf Minuten
                        if bester[key] is None or kandidat < bester[key]:
                            bester[key] = kandidat
    return bester


def pendel_minuten(fp: Fahrplan, start: str, ziel_stops: dict, bis_s: int = 9 * 3600,
                   ab_s: int = 6 * 3600, max_umstiege: int = 4) -> tuple[int, int] | None:
    """Kürzeste Tür-zu-Tür-Zeit (Minuten, Umstiege) mit Ankunft im Büro bis `bis_s`.

    `ziel_stops` = {stop_id: Fußweg zum Büro in Sekunden}. Probiert alle Abfahrten
    ab `start` (und ab dessen Nachbarhaltestellen, minus Fußweg) zwischen `ab_s` und
    `bis_s`, späteste zuerst; None, wenn nichts passt. Bei gleicher Minutenzahl
    gewinnt die Verbindung mit weniger Umstiegen.
    Die 180-Minuten-Grenze (-> unbekannt) gehört in den nächtlichen Lauf, nicht hierher.
    """
    return pendel_minuten_alle(fp, start, {0: ziel_stops}, bis_s, ab_s, max_umstiege)[0]
