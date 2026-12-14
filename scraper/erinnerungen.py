"""Offline-Anzeigen und fällige Hand-Quellen; unabhängig vom Google-Zugang."""
import calendar
import csv
from datetime import date
import os
from pathlib import Path
from urllib.parse import quote

from scraper import db, telegram
from scraper.google_kalender import LAUFEND, basis_url


def offline_meldungen(bewerbungen_mit_job):
    return [a for a in bewerbungen_mit_job if a.get('status') in LAUFEND and not a.get('offline_gemeldet')
            and isinstance(a.get('job'), dict) and a['job'].get('status') == 'geschlossen'
            and a['job'].get('zuletzt_gesehen')]


def hand_faellig(quellen, letzte_ausgaben, gemeldet, heute):
    out = []
    for q in quellen:
        ident = q['liste_id']
        letzte = letzte_ausgaben.get(ident)
        meldung = gemeldet.get(ident)
        if meldung and (not letzte or letzte <= meldung):
            continue
        if letzte:
            monat = letzte.year * 12 + letzte.month - 1 + int(q['rhythmus_monate'])
            jahr, monat = divmod(monat, 12)
            monat += 1
            faellig = date(jahr, monat, min(letzte.day, calendar.monthrange(jahr, monat)[1]))
            if heute < faellig:
                continue
        out.append(ident)
    return out


def main(*, db_module=None, store_factory=None, sende=None, heute=None):
    db_module, sende, heute = db_module or db, sende or telegram.sende, heute or date.today()
    zahlen = {'offline': 0, 'quellen': 0, 'fehler': 0}
    try:
        # Täglicher öffentlicher Workflow verwendet bislang SEITE_URL, privater Google-Lauf APP_URL.
        if not os.environ.get('APP_URL') and os.environ.get('SEITE_URL'):
            os.environ['APP_URL'] = os.environ['SEITE_URL']
        basis = basis_url()
        if store_factory is None:
            from scraper.google_store import GoogleStore
            store_factory = GoogleStore
        with (Path(__file__).parents[1] / 'data/hand_quellen.csv').open(encoding='utf-8', newline='') as stream:
            quellen = list(csv.DictReader(stream))
        ausgaben = db_module._alle_zeilen('ranking_ausgaben', {'select': 'liste_id,veroeffentlicht_am',
            'freigegeben': 'eq.true', 'order': 'veroeffentlicht_am.desc,id'})
        letzte = {}
        for a in ausgaben:
            ident, datum = a['liste_id'], date.fromisoformat(a['veroeffentlicht_am'])
            if ident not in letzte or datum > letzte[ident]:
                letzte[ident] = datum
        for admin in db_module.admin_ids():
            chat, owner = admin.get('telegram_chat_id'), admin['user_id']
            if not chat:
                continue
            try:
                store = store_factory(owner)
                for a in offline_meldungen(store.offline_applications()):
                    datum = date.fromisoformat(a['job']['zuletzt_gesehen'][:10])
                    text = f"Anzeige offline: {a['firma']} ({a['titel']}) seit {datum:%d.%m.}: {basis}/bewerbungen?id={quote(a['id'], safe='')}"
                    if sende(text, chat=chat):
                        store.mark_offline(a['id'], datum.isoformat())
                        zahlen['offline'] += 1
                marks = db_module._alle_zeilen('hand_quelle_gemeldet', {'select': 'liste_id,gemeldet_am',
                    'owner_id': 'eq.' + owner, 'order': 'liste_id'})
                gemeldet = {m['liste_id']: date.fromisoformat(m['gemeldet_am']) for m in marks}
                for ident in hand_faellig(quellen, letzte, gemeldet, heute):
                    name = 'EIC-Liste' if ident == 'eic' else ident
                    if sende(f'{name} fällig – Anleitung öffnen: {basis}/konto', chat=chat):
                        db_module._req('POST', 'hand_quelle_gemeldet', params={'on_conflict': 'owner_id,liste_id'},
                            json={'owner_id': owner, 'liste_id': ident, 'gemeldet_am': heute.isoformat()},
                            headers={'Prefer': 'resolution=merge-duplicates,return=minimal'})
                        zahlen['quellen'] += 1
            except Exception:
                zahlen['fehler'] += 1
    except Exception:
        zahlen['fehler'] += 1
    print(f"Erinnerungen: {zahlen['offline']} Anzeigen, {zahlen['quellen']} Quellen, {zahlen['fehler']} Fehler")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
