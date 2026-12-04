"""Was heute erinnert wird (Digest). Gleiche Regel wie web/lib/erinnerungen.ts, aber ohne Vorschau:
beide prüfen tests/fixtures/erinnerungen.json. Telegram zeigt nur Firma, Stelle und Datum."""
from datetime import date, timedelta

STANDARD = {'nachfass_an': True, 'nachfass_tage': 30}


def beworben_seit(ereignisse, beworben_am):
    tage = sorted(e['datum'][:10] for e in ereignisse if e.get('neuer_status') == 'beworben')
    return tage[-1] if tage else beworben_am


def nachfass_faellig(a, e, heute):
    e = e or STANDARD
    if not e['nachfass_an'] or a['status'] != 'beworben' or a.get('nachfass_erledigt_am') or not a.get('beworben_seit'):
        return None
    seit = date.fromisoformat(a['beworben_seit'])
    datum = seit + timedelta(days=e['nachfass_tage'])
    return {'datum': datum.isoformat(), 'tage': (heute - seit).days} if datum == heute else None


def antwortfrist_faellig(a, heute):
    if a['status'] != 'angebot' or not a.get('angebot_antwort_bis'):
        return None
    frist = date.fromisoformat(a['angebot_antwort_bis'])
    return {'datum': (frist - timedelta(days=2)).isoformat(), 'frist': a['angebot_antwort_bis']} if frist == heute else None


def faellig_eintraege(bewerbungen, einstellung, heute):
    out = []
    for b in bewerbungen:
        a = {**b, 'beworben_seit': beworben_seit(b.get('ereignisse') or [], b.get('beworben_am'))}
        for art, treffer in (('nachfassen', nachfass_faellig(a, einstellung, heute)), ('antwortfrist', antwortfrist_faellig(a, heute))):
            if treffer:
                out.append({'art': art, 'firma': b.get('firma') or '', 'titel': b.get('titel') or '', 'datum': heute.isoformat()})
    return out


def faellig_text(eintraege):
    if not eintraege:
        return ''
    zeilen = [f"Heute Antwortfrist: {e['firma']}" if e['art'] == 'antwortfrist' else f"Nachfassen: {e['firma']} – {e['titel']}"
              for e in eintraege]
    return 'Fällig heute:\n' + '\n'.join(zeilen)
