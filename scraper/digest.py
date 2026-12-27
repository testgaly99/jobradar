"""Tägliche neue Stellen je Admin, stets vor Auswahl und Zählung nach Sichtbarkeit filtern."""
from datetime import date, timedelta
import json
import os
import re
from urllib.parse import quote, urlsplit

from types import SimpleNamespace

import requests

from scraper import db, telegram
from scraper.lauf import abschliessen, ist_fremd
from scraper.erinnerungen_faellig import faellig_eintraege, faellig_text


def passt(stelle, wunsch, woerter):
    if stelle.get('unternehmen') in wunsch:
        return True
    titel = stelle.get('titel') or ''
    return any(w.strip() and re.search(r'(?<!\w)' + re.escape(w.strip()), titel, re.I)
               for w in woerter if isinstance(w, str))


def text(treffer, rest, basis):
    basis = basis.rstrip('/')
    zeilen = [f"{s['unternehmen']} – {s['titel']}\n{basis}/stellen/{quote(s['id'], safe='')}" for s in treffer[:20]]
    rest = max(0, rest) + max(0, len(treffer)-20)
    if rest:
        zeilen.append(f'{rest} weitere neue Stellen: {basis}/stellen')
    return '\n\n'.join(zeilen)


def _basis(wert):
    try:
        u = urlsplit(wert or '')
        return u.scheme == 'https' and bool(u.hostname) and not u.username and not u.password and not u.query and not u.fragment
    except ValueError:
        return False


LEERZEILE = chr(10) * 2
ABSCHLUSS_TAGE = 3


def _eintrag_ok(e):
    return (isinstance(e, dict) and isinstance(e.get('name'), str) and isinstance(e.get('adresse'), str)
            and isinstance(e.get('ids'), list) and all(isinstance(i, str) for i in e['ids']))


def lade_suchen(pfad):
    try:
        with open(pfad, encoding='utf-8') as f:
            daten = json.load(f)
        if not isinstance(daten, dict):
            raise ValueError
        return {k: [e for e in v if _eintrag_ok(e)] for k, v in daten.items() if isinstance(v, list)}
    except (OSError, TypeError, ValueError):
        print('Hinweis: Suchen-Abgleich fehlt; Digest ohne Suchen.')
        return {}


def suchen_text(suchen, eigene, basis):
    basis = basis.rstrip('/')
    bloecke, gezeigt = [], []
    for s in suchen:
        zeilen = []
        for i in s['ids']:
            if len(zeilen) == 10 or len(gezeigt) + len(zeilen) == 50:
                break
            if i in eigene and i not in gezeigt and i not in zeilen:
                zeilen.append(i)
        if zeilen:
            m = len({i for i in s['ids'] if i in eigene and i not in gezeigt})  # Kandidaten vor den Kappungen
            gezeigt += zeilen
            bloecke.append(f"Suche „{s['name']}“: {len(zeilen)}{f' von {m}' if m > len(zeilen) else ''} neu\n" + '\n'.join(
                f"{eigene[i]['unternehmen']} – {eigene[i]['titel']}\n{basis}/stellen/{quote(i, safe='')}" for i in zeilen)
                + f"\nZur Suche: {basis}{s['adresse']}")
    return LEERZEILE.join(bloecke), gezeigt


def _faellig(owner, heute, hinweis):
    try:
        daten = db.erinnerungs_daten(owner)
    except Exception:  # Erinnerungen dürfen die neuen Stellen im Digest nie verhindern.
        print('Hinweis: Erinnerungen konnten nicht geladen werden.')
        return ''
    if daten is None:
        hinweis[0] = True
        return ''
    return faellig_text(faellig_eintraege(daten[1], daten[0], date.fromisoformat(heute)))


def main(heute=None):
    heute = heute or date.today().isoformat()
    try:
        basis = os.environ.get('SEITE_URL')
        basis_ok=_basis(basis)
        if not basis_ok:
            print('Hinweis: Digest-Adresse nicht eingerichtet; Fenster bleibt erhalten.')
        laeufe = db.letzte_laeufe(2)
        lauf_id = os.environ.get('GITHUB_RUN_ID')
        if lauf_id:
            # Auf GitHub zählt der eigene Lauf, nicht das Datum: ein Lauf über Mitternacht UTC trägt den Stand des Vortags;
            # `heute` bleibt der Kalendertag (Fälligkeiten), `vorher` ergibt sich aus den Laufständen.
            if not laeufe or laeufe[0].get('workflow_lauf') != {'id':lauf_id,'versuch':os.environ.get('GITHUB_RUN_ATTEMPT','1')}:
                print('Hinweis: Kein Bericht dieses Workflow-Laufs für den Digest; nichts gesendet.')
                return 0
        elif not laeufe or laeufe[0].get('stand') != heute:
            print('Hinweis: Kein heutiger Lauf für den Digest; nichts gesendet.')
            return 0
        vorher = next((b['stand'] for b in laeufe[1:] if b.get('stand', '') < heute),
                      (date.fromisoformat(heute)-timedelta(days=1)).isoformat())
        admins = db.admin_ids()
        if not admins:
            print('Hinweis: Keine Digest-Admins eingerichtet.')
            return 0
        abgeschlossen=(date.fromisoformat(heute)-timedelta(days=ABSCHLUSS_TAGE)).isoformat()
        pfad = os.environ.get('SUCHEN_TREFFER')
        alle_suchen = lade_suchen(pfad) if pfad else {}
        cache={}
        hinweis=[False]
        gesendet = nicht_zugestellt = 0
        zugang = eigener = None
        for admin in admins:
            try:
                fenster=db.digest_fenster(admin['user_id'],vorher)
                ab=fenster['ab']
                geliefert=set(fenster['gesendet_ids'])
                if not admin.get('telegram_chat_id') or not basis_ok:
                    continue  # Fenster bleibt auch ohne Versandkonfiguration dauerhaft erhalten.
                if ab not in cache:
                    cache[ab]=db.neue_stellen_seit(ab)
                sichtbar = db.sichtbare_firmen(admin['user_id'])
                eigene = [s for s in cache[ab] if s['unternehmen'] in sichtbar and s['id'] not in geliefert]
                faellig = _faellig(admin['user_id'], heute, hinweis)
                if not eigene and not faellig:
                    db.digest_erfolg(admin['user_id'],[],abgeschlossen)
                    continue
                nachricht = ''
                zeigen = []
                if eigene:
                    such_text, gezeigt = suchen_text(alle_suchen.get(admin['user_id'], []), {s['id']: s for s in eigene}, basis)
                    wunsch, woerter = db.wunsch_und_stichwoerter(admin['user_id'])
                    treffer = [s for s in eigene if s['id'] not in gezeigt and passt(s, wunsch, woerter)]
                    nachricht = text(treffer, len(eigene)-len(gezeigt)-len(treffer), basis)
                    if such_text:
                        kopf = 'Wunschfirmen und Stichwörter' + chr(10) if treffer else ''
                        nachricht = such_text + (LEERZEILE + kopf + nachricht if nachricht else '')
                    # shortcut: unbewertete, nicht gezeigte Stellen zählen bis zu 3 Tage in "weitere" mit; ändern, falls das stört.
                    zeigen = gezeigt + [s['id'] for s in treffer[:20]] + [s['id'] for s in eigene if s.get('ki_version') is not None or s.get('dublette_von')]
                nachricht = (nachricht + LEERZEILE + faellig) if nachricht and faellig else (nachricht or faellig)
                if nachricht and telegram.sende(nachricht, chat=admin['telegram_chat_id']):
                    db.digest_erfolg(admin['user_id'],zeigen,abgeschlossen)
                    gesendet += 1
                elif nachricht and telegram.letzter_fehler is not None:  # „nicht eingerichtet“ ist kein Versandfehler
                    nicht_zugestellt += 1
                    zugang = zugang or (telegram.letzter_fehler if telegram.letzter_fehler in (401, 403) else None)
            except Exception as e:
                print('Hinweis: Ein Digest konnte nicht vollständig abgeschlossen werden.')
                if ist_fremd(e):
                    nicht_zugestellt += 1
                else:
                    eigener = eigener or e
        if hinweis[0]:
            print('Hinweis: Migration 032 offen, Abschnitt „Fällig heute“ entfällt.')
        print(f'Digests gesendet: {gesendet}')
        # Telegram-Fehler: Notiz (der Eintrag bleibt offen, der nächste Lauf sendet erneut); 401/403 = Schlüssel kaputt, rot (Telegram selbst fällt aus)
        fehler = eigener or (requests.HTTPError(response=SimpleNamespace(status_code=zugang)) if zugang else None)
        return abschliessen('digest', gesendet, 0, fehler=fehler, senden=lambda _: None,
                            teilweise=f'{nicht_zugestellt} Telegram-Nachrichten nicht zugestellt' if nicht_zugestellt else '')
    except Exception as e:
        print('Hinweis: Digest konnte nicht vorbereitet werden.')
        return abschliessen('digest', 0, 0, fehler=e, senden=lambda _: None)  # fremd: Notiz, sonst rot
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
