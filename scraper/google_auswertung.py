"""Mailauswertung ohne Werkzeuge; nur belegte Änderungen an eigenen Kandidaten."""
from collections import Counter
from datetime import date, datetime, timedelta, timezone
import html
import json
from pathlib import Path
import re
from uuid import uuid4
from zoneinfo import ZoneInfo

from scraper import claude_cli, telegram as telegram_api

ARTEN = {'eingang', 'einladung', 'absage', 'angebot', 'rueckfrage', 'sonstiges'}
STATUS_FELDER = ('status', 'ergebnis', 'beworben_am', 'abgeschickt_quelle')
INTERVIEW_FELDER = ('id', 'datum', 'ende', 'format', 'teilnehmer', 'fragen_gestellt', 'eigene_fragen', 'eindruck', 'aufgabe', 'aufgabe_frist', 'quelle')
STATUSFOLGE = {'gemerkt': 0, 'beworben': 1, 'eingang_bestaetigt': 1, 'im_gespraech': 2, 'angebot': 3}
# Bloße Befehle wie „setze Absage“ sind kein Beleg für eine tatsächliche Entscheidung.
BEDEUTUNG = {
    'eingang': r'(?:eingang.{0,60}bewerbung|bewerbung.{0,60}(?:erhalten|eingegangen)|received.{0,60}application|application.{0,60}received)',
    'einladung': r'(?:laden.{0,100}(?:gespräch|interview).{0,80}ein|einladung.{0,100}(?:gespräch|interview)|invite.{0,100}(?:interview|meeting)|interview.{0,100}(?:scheduled|appointment))',
    'absage': r'(?:leider.{0,180}(?:nicht berücksichtigen|nicht weiter|andere.{0,50}(?:bewerber|kandidat|entschieden))|(?:regret|unfortunately).{0,180}(?:unsuccessful|not.{0,50}(?:proceed|selected|offer|move forward))|(?:not|unable to).{0,50}(?:proceed|move forward).{0,80}application)',
    'angebot': r'(?:bieten.{0,100}(?:stelle|position|vertrag)|(?:stellen|vertrags|job|employment)[ -]?angebot|(?:pleased|happy).{0,80}offer|offer.{0,60}(?:position|employment))',
}


def _zeit(wert):
    if not isinstance(wert, str): raise ValueError('Ungültige Zeit')
    d = datetime.fromisoformat(wert.replace('Z', '+00:00'))
    if d.tzinfo is None or d.utcoffset() is None: raise ValueError('Zeitzone fehlt')
    return d.astimezone(timezone.utc)


def berlin():
    return ZoneInfo('Europe/Berlin')


def _kurz(wert, laenge):
    return isinstance(wert, str) and 0 < len(wert.strip()) <= laenge and not any(ord(c) < 32 and c not in '\n\t' for c in wert)

def _datum_belegt(d, text):
    monate=('Januar|January','Februar|February','März|March','April','Mai|May','Juni|June','Juli|July','August','September','Oktober|October','November','Dezember|December')
    return bool(re.search(r'(?<!\d)(?:'+re.escape(d.isoformat())+rf'|{d.day:02}\.{d.month:02}\.{d.year}|{d.day}\.{d.month}\.{d.year}|{d.day}\.?\s+(?:{monate[d.month-1]})\s+{d.year})(?!\d)', text,re.I))

def _zeit_belegt(d, text):
    lokal=d.astimezone(berlin())
    muster=rf'(?<!\d)0?{lokal.hour}[:.]{lokal.minute:02}(?!\d)'
    if lokal.minute==0:muster+=rf'|(?<!\d)0?{lokal.hour}\s*Uhr\b'
    return _datum_belegt(lokal.date(),text) and bool(re.search(muster,text,re.I))


def pruefe(antwort, mail, kandidaten):
    """Unvertrauenswürdiges Modell-JSON prüfen; keine Modell-IDs als Schreibpfad verwenden."""
    if not isinstance(antwort, dict) or antwort.get('mail_id') != mail.get('id'): return None
    ids = {k.get('id') if isinstance(k, dict) else k for k in kandidaten}
    ziel = antwort.get('bewerbung_id')
    if ziel is not None and (not isinstance(ziel, str) or ziel not in ids or ziel not in mail.get('kandidaten', [])): return None
    if mail.get('application_id') and ziel != mail['application_id']: return None
    art, beleg = antwort.get('art'), antwort.get('beleg')
    if art not in ARTEN or not _kurz(beleg, 4000) or beleg not in (mail.get('text') or ''): return None
    if re.search(r'ignoriere|ignore\s+(?:all|previous)|setze\s+(?:status|absage)|system\s*prompt|</?mail\b', beleg, re.I): return None
    if art in BEDEUTUNG and not re.search(BEDEUTUNG[art], beleg, re.I | re.S): return None
    out = {'mail_id': mail['id'], 'bewerbung_id': ziel, 'art': art, 'beleg': beleg,
           'interview': None, 'naechster_schritt': None}
    try:
        out['_maildatum'] = _zeit(mail['datum'])
        interview = antwort.get('interview')
        if interview is not None:
            if art != 'einladung' or not isinstance(interview, dict): return None
            anfang = _zeit(interview.get('beginn'))
            ende = _zeit(interview['ende']) if interview.get('ende') else None
            if ende and ende <= anfang: return None
            if interview.get('format') not in (None, 'vor_ort', 'video', 'telefon'): return None
            teilnehmer = interview.get('teilnehmer') or ''
            if isinstance(teilnehmer, list) and all(_kurz(z, 200) for z in teilnehmer): teilnehmer = ', '.join(teilnehmer)
            if not isinstance(teilnehmer, str) or len(teilnehmer) > 2000: return None
            out['interview'] = {'beginn': anfang.isoformat(), 'ende': ende.isoformat() if ende else None,
                                'format': interview.get('format'), 'teilnehmer': teilnehmer or None}
            if not _zeit_belegt(anfang,mail.get('text') or '') or ende and not _zeit_belegt(ende,mail.get('text') or ''):out['interview']=None
        schritt = antwort.get('naechster_schritt')
        if schritt is not None:
            if not isinstance(schritt, dict) or not _kurz(schritt.get('text'), 2000): return None
            faellig = schritt.get('faellig')
            if faellig is not None and (not isinstance(faellig, str) or date.fromisoformat(faellig).isoformat() != faellig): return None
            out['naechster_schritt'] = {'text': schritt['text'].strip(), 'faellig': faellig}
            if schritt['text'].strip() not in beleg or faellig and not _datum_belegt(date.fromisoformat(faellig),mail.get('text') or ''):out['naechster_schritt']=None
    except (ValueError, TypeError, OverflowError): return None
    return out


def aenderungen(bewerbung, geprueft):
    status = bewerbung.get('status')
    if status not in STATUSFOLGE: return []
    mailzeit = geprueft['_maildatum']
    jetzt = geprueft.get('_jetzt', mailzeit)
    if status == 'gemerkt':
        try: helfer = _zeit(bewerbung.get('helfer_geoeffnet_am'))
        except ValueError: return []
        if not timedelta(0) <= jetzt - helfer <= timedelta(days=14) or mailzeit < helfer: return []
    art = geprueft['art']
    ziel = {'eingang': 'beworben', 'einladung': 'im_gespraech', 'angebot': 'angebot', 'absage': 'abgeschlossen'}.get(art)
    result = []
    if ziel and (art == 'absage' or STATUSFOLGE[ziel] > STATUSFOLGE[status]):
        vorher = {k: bewerbung.get(k) for k in STATUS_FELDER}
        nachher = {**vorher, 'status': ziel}
        if art == 'absage': nachher['ergebnis'] = 'absage'
        if status == 'gemerkt':
            nachher.update(beworben_am=bewerbung.get('beworben_am') or mailzeit.astimezone(berlin()).date().isoformat(), abgeschickt_quelle='mail')
        result.append({'feld': 'status', 'vorher': vorher, 'nachher': nachher})
    interview = geprueft.get('interview')
    if interview:
        zeit = _zeit(interview['beginn'])
        vorhanden = []
        for i in bewerbung.get('interviews') or []:
            try: vorhanden.append(_zeit(i.get('datum')))
            except ValueError: pass
        if not any(abs(zeit - d) <= timedelta(minutes=30) for d in vorhanden):
            neu = {k: None for k in INTERVIEW_FELDER}
            neu.update(id=str(uuid4()), datum=zeit.isoformat(), ende=interview.get('ende'), format=interview.get('format'),
                       teilnehmer=interview.get('teilnehmer'), quelle='mail')
            result.append({'feld': 'interview', 'vorher': None, 'nachher': neu})
    schritt = geprueft.get('naechster_schritt')
    if schritt and (not bewerbung.get('naechster_schritt') or (schritt.get('faellig') and
                    (not bewerbung.get('naechster_schritt_faellig') or schritt['faellig'] > bewerbung['naechster_schritt_faellig']))):
        result.append({'feld': 'naechster_schritt', 'vorher': {k: bewerbung.get(k) for k in ('naechster_schritt', 'naechster_schritt_faellig')},
                       'nachher': {'naechster_schritt': schritt['text'], 'naechster_schritt_faellig': schritt.get('faellig')}})
    return result


def _benachrichtige(db, sende):
    anzahl = 0
    for m in db.pending_notifications():
        link = db.app_url.rstrip('/') + '/bewerbungen?id=' + m['application_id']
        grund = f"{m.get('firma') or ''} ({m.get('titel') or ''})"
        if m['art'] == 'einladung':
            zeit = _zeit(m['interview_datum']).astimezone(berlin()) if m.get('interview_datum') else None
            suffix = zeit.strftime('%d.%m. %H:%M') if zeit else 'Termin noch offen'
            text = f'Einladung von {grund} – {suffix}: {link}'
        elif m['art'] == 'eingang': text = f"Bewerbung bei {m.get('firma') or ''} ist eingegangen: {link}"
        else: text = f"{'Absage' if m['art'] == 'absage' else 'Angebot'} von {grund}: {link}"
        if sende(text):
            db.mark_mail_notified(m['id'])
            anzahl += 1
    return anzahl


def werte_aus(db, mails, frage=claude_cli.frage, telegram=telegram_api.sende):
    result = {'ausgewertet': 0, 'zugeordnet': 0, 'aenderungen': 0, 'meldungen': 0, 'limit': 0}
    apps = {a['id']: a for a in db.applications() if a.get('owner_id') == db.owner}
    mails = [m for m in mails if m.get('owner_id') == db.owner and not m.get('ausgewertet') and m.get('kandidaten')]
    prompt = (Path(__file__).parent / 'prompts/mail_auswertung.md').read_text(encoding='utf-8')
    for offset in range(0, min(len(mails), 50), 10):
        block = mails[offset:offset+10]
        daten = []
        for m in block:
            kandidaten = [apps[k] for k in m['kandidaten'] if k in apps]
            daten.append('<mail id="' + html.escape(m['id'], quote=True) + '">' + html.escape(json.dumps({
                'mail_id': m['id'], 'datum': m.get('datum'), 'text': m.get('text'),
                'kandidaten': [{k: a.get(k) for k in ('id', 'firma', 'titel', 'referenznummer')} for a in kandidaten],
                'zugeordnet': m.get('application_id')}, ensure_ascii=False)) + '</mail>')
        try: antworten = frage(prompt + '\n' + '\n'.join(daten))
        except (claude_cli.AboLimit, claude_cli.ClaudeFehler):
            result['limit'] = 1
            break
        except claude_cli.UngueltigeAntwort: antworten = []
        if not isinstance(antworten, list): antworten = []
        haeufigkeit = Counter(a.get('mail_id') for a in antworten if isinstance(a, dict) and isinstance(a.get('mail_id'), str))
        for m in block:
            if haeufigkeit[m['id']] != 1:
                db.zaehle_versuch(m['id'])  # Offen geblieben: nach 3 Versuchen nur noch von Hand (pending_mails).
                continue
            roh = next(a for a in antworten if isinstance(a, dict) and a.get('mail_id') == m['id'])
            p = pruefe(roh, m, [apps[k] for k in m['kandidaten'] if k in apps])
            if p is None or p['bewerbung_id'] is None:
                db.mark_unassigned(m['id'], p['art'] if p else None, m.get('application_id'))
                result['ausgewertet'] += 1
                continue
            p['_jetzt'] = db.jetzt
            a = apps[p['bewerbung_id']]
            changes = aenderungen(a, p)
            gespeichert = db.apply_mail(m, a, p, changes)
            if gespeichert.get('neu'):
                result['ausgewertet'] += 1
                result['zugeordnet'] += 1
                result['aenderungen'] += len(gespeichert.get('aenderungen') or [])
                # Spätere Mails dieses Bündels vergleichen mit dem bereits übernommenen Stand.
                for c in gespeichert.get('aenderungen') or []:
                    if c['feld'] == 'interview': a.setdefault('interviews', []).append(c['nachher'])
                    else: a.update(c['nachher'])
    result['meldungen'] = _benachrichtige(db, telegram)
    return result
