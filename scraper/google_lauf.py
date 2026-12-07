"""Stündlicher Google-Abgleich im privaten Repo; keine persönlichen Inhalte im Protokoll."""
import argparse
from datetime import datetime, timedelta, timezone
import os

from scraper import claude_cli, db, telegram
from scraper import google_briefing, google_kalender


def _ohne_fragen(store, jetzt):
    """Interviews der nächsten 26 h ohne Fragen, unabhängig vom Hinweis (gleiche Bedingung für Vorprüfung und Lauf)."""
    apps = {a['id']: a for a in store.applications() if a.get('status') in google_kalender.LAUFEND}
    return [(i, apps[i['application_id']]) for i in google_briefing.im_fenster(store.interviews(), jetzt)
            if i.get('application_id') in apps and not store.briefing(i['id'])]


def _bedarf(store, token, api, jetzt, kalender_id=None):
    from scraper.google_mails import anfrage, domains_fuer, lade_ats_domains, laufend
    if store.pending_mails():
        return True
    if _ohne_fragen(store, jetzt):
        return True
    ats = lade_ats_domains()
    bekannt = store.bekannte_mail_ids()
    seit = (google_kalender.zeit(store.letzter_lauf) - timedelta(days=1)).date() if store.letzter_lauf else (jetzt - timedelta(days=30)).date()
    apps = store.applications()
    for app in apps:
        if not laufend(app, jetzt):
            continue
        domains = domains_fuer(app, store.kontakte(app['id']), store.mail_absender(app['id']), ats)
        if set(api.suche(token, anfrage(app, domains, ats, seit))) - bekannt:
            return True
    ignoriert = store.ignored_calendar_events()
    termine = [e for e in api.termine(token, jetzt, jetzt + timedelta(hours=48)) if e.get('id') not in ignoriert]
    neu = google_kalender.erkenne(termine, apps, kalender_id=kalender_id)
    return bool(google_briefing.faellig(neu, set(), jetzt))


def _kalender(store, token, kalender_id, api, jetzt):
    apps = store.applications()
    ignoriert = store.ignored_calendar_events()
    termine = [e for e in api.termine(token, jetzt, jetzt + timedelta(hours=48)) if e.get('id') not in ignoriert]
    for interview in google_kalender.erkenne(termine, apps, kalender_id=kalender_id):
        app_id = interview.pop('application_id')
        store.apply_calendar(app_id, [{'feld': 'interview', 'vorher': None, 'nachher': interview}])
    apps, interviews = store.calendar_applications(), store.interviews()
    soll = google_kalender.soll_ereignisse(apps, interviews)
    ids = google_kalender.gleiche_ab(token, kalender_id, soll, api.kalender_termine(token, kalender_id), api)
    for i in interviews:
        event_id = ids.get('interview:' + i['id'])
        if i.get('kalender_event_id') != event_id:
            store.calendar_id_patch(i['id'], event_id)


def _briefings(store, frage, sende, chat, jetzt):
    for i, a in _ohne_fragen(store, jetzt):
        try:
            daten = google_briefing.fragen(a, i, store.briefing_cv(a['id']), frage=frage)
        except (claude_cli.AboLimit, claude_cli.ClaudeFehler, claude_cli.UngueltigeAntwort, ValueError):
            continue  # Fehlversuch: nächste Stunde erneut; der Hinweis braucht keine Fragen.
        store.save_briefing(i['id'], daten)
    apps = {a['id']: a for a in store.applications() if a.get('status') in google_kalender.LAUFEND}
    anzahl = 0
    for i, art in google_briefing.faellig(store.interviews(), store.sent_briefings(), jetzt):
        a = apps.get(i.get('application_id'))
        if not a:
            continue
        if chat and sende(google_briefing.nachricht(a, i, art, jetzt), chat=chat):
            # shortcut: Ein Prozessabbruch nach Telegram, vor dieser Marke kann doppelt senden;
            # bei Zustellgarantie wäre ein empfangsseitig idempotenter Kanal nötig.
            store.mark_briefing_sent(i['id'], art)
            anzahl += 1
    return anzahl


def main(argv=None, *, db_module=None, api_module=None, store_factory=None, connections=None,
         oeffne=None, private_key=None, jetzt=None, sende=None, frage=None):
    parser = argparse.ArgumentParser(description='Google-Abgleich (nur privater Hintergrundlauf)')
    parser.add_argument('--braucht-claude', action='store_true')
    args = parser.parse_args(argv)
    jetzt = jetzt or datetime.now(timezone.utc)
    db_module, sende = db_module or db, sende or telegram.sende
    rufe = [0, False]
    def begrenzt(prompt):
        if rufe[0] >= 5 or rufe[1]:
            raise claude_cli.AboLimit('Aufrufbudget erreicht.')
        rufe[0] += 1
        try:
            return (frage or claude_cli.frage)(prompt)
        except (claude_cli.AboLimit, claude_cli.ClaudeFehler):
            rufe[1] = True
            raise
    zahlen = {'mails': 0, 'aenderungen': 0, 'briefings': 0, 'fehler': 0}
    bedarf = False
    try:
        if api_module is None:
            from scraper import google_api as api_module
        if store_factory is None or connections is None:
            from scraper import google_store
            store_factory = store_factory or google_store.GoogleStore
            connections = connections or google_store.connections
        if oeffne is None:
            from scraper.google_token import oeffne
        admins = {a['user_id']: a.get('telegram_chat_id') for a in db_module.admin_ids()}
        for g in connections():
            owner = g.get('owner_id')
            if owner not in admins:
                continue
            store = store_factory(owner, connection=g, jetzt=jetzt)
            store.letzter_lauf, store.jetzt = g.get('letzter_lauf'), jetzt
            chat, expected = admins[owner], g['token_verschluesselt']
            if g.get('status') == 'unterbrochen':
                if not args.braucht_claude and not g.get('gemeldet') and chat and sende(
                        f'{"Google neu verbinden"}: {google_kalender.basis_url()}/konto', chat=chat):
                    store.connection_patch({'gemeldet': True}, expected=expected, expected_status='unterbrochen')
                continue
            if args.braucht_claude and g.get('status') == 'trennen':
                continue
            try:
                refresh = oeffne(expected, private_key if private_key is not None else os.environ.get('GOOGLE_TOKEN_PRIVATE_KEY', ''))
                if g.get('status') == 'trennen':
                    api_module.widerrufe(refresh)
                    store.delete_connection(expected=expected, expected_status='trennen')
                    continue
                token = api_module.access_token(refresh)
                if args.braucht_claude:
                    bedarf = _bedarf(store, token, api_module, jetzt, g.get('kalender_id')) or bedarf
                    continue
                from scraper.google_mails import sammle
                from scraper.google_auswertung import werte_aus
                zahlen['mails'] += sammle(token, store.applications(), store, api_module)
                ergebnis = werte_aus(store, store.pending_mails(), frage=begrenzt,
                    telegram=lambda text: sende(text, chat=chat) if chat else False)
                zahlen['aenderungen'] += ergebnis.get('aenderungen', 0)
                if g.get('kalender_id'):
                    _kalender(store, token, g['kalender_id'], api_module, jetzt)
                zahlen['briefings'] += _briefings(store, begrenzt, sende, chat, jetzt)
                store.connection_patch({'letzter_lauf': jetzt.isoformat()}, expected=expected)
            except api_module.Unterbrochen:
                if not args.braucht_claude:
                    gemeldet = bool(chat and sende(f'Google neu verbinden: {google_kalender.basis_url()}/konto', chat=chat))
                    store.connection_patch({'status': 'unterbrochen', 'gemeldet': gemeldet}, expected=expected, expected_status='ok')
            except Exception:
                zahlen['fehler'] += 1
                if args.braucht_claude:
                    bedarf = True  # Unvollständige Vorprüfung darf die spätere Auswertung nicht sperren.
    except Exception:
        zahlen['fehler'] += 1
        bedarf = True
    if args.braucht_claude:
        print(int(bedarf))
    else:
        print(f"Google: {zahlen['mails']} Mails, {zahlen['aenderungen']} Änderungen, {zahlen['briefings']} Briefings, {zahlen['fehler']} Fehler")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
