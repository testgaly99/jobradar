"""Supabase per PostgREST (Service-Key). Jeder HTTP-Aufruf geht durch _req, damit Tests ihn ersetzen koennen."""
import hashlib
import json
import os
import socket
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import requests
from requests.adapters import HTTPAdapter
from urllib3.connection import HTTPConnection
from scraper.abschnitte import als_text
from scraper.fehler import DatenbankFehler, kurzfehler
from scraper.sprachniveau import rang
from scraper.zeitgrenze import hoechstens

BATCH = 500
SEITE = 1000
ANFRAGE_S = 300  # Gesamtdauer einer Anfrage; timeout=60 begrenzt nur die Stille
CHUNK = 40  # ids pro in.(...)-Abfrage, haelt die URL kurz
WACH = {socket.TCP_KEEPIDLE: 60, socket.TCP_KEEPINTVL: 15, socket.TCP_KEEPCNT: 4}  # nach 60 s Stille fragen, nach 2 min gilt sie als tot


class _Wach(HTTPAdapter):
    """Ruht eine Verbindung minutenlang (langsame Firma, Claude-Aufruf), vergisst sie das Netz stumm: Die nächste Anfrage
    hinge 60 s und scheiterte. Lebenszeichen halten sie wach und melden eine tote, bevor sie wieder benutzt wird."""
    def init_poolmanager(self, *args, **kw):
        super().init_poolmanager(*args, **kw, socket_options=[
            *HTTPConnection.default_socket_options, (socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1),
            *((socket.IPPROTO_TCP, option, wert) for option, wert in WACH.items())])


_SITZUNG = requests.Session()  # P201: hält die Verbindung offen; eine neue je Anfrage kostete ein Vielfaches der Abfrage selbst
_SITZUNG.mount("https://", _Wach())
ANFRAGEN = 0  # Anfragen seit Laufbeginn (run.lauf setzt zurück); bei parallelen Firmen nur ungefähr


def _lade_env(pfad=Path(__file__).parent.parent / ".env"):
    # Setzt nur Variablen, die noch nicht gesetzt sind (CI-Secrets gewinnen).
    if not pfad.exists():
        return
    for zeile in pfad.read_text(encoding="utf-8-sig").splitlines():
        zeile = zeile.strip()
        if zeile and not zeile.startswith("#") and "=" in zeile:
            k, v = zeile.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip("\"'"))


def _req(method, pfad, **kw):
    global ANFRAGEN
    ANFRAGEN += 1
    _lade_env()
    url, key = os.environ["SUPABASE_URL"].rstrip("/"), os.environ["SUPABASE_SERVICE_KEY"]
    headers = {"apikey": key, "Authorization": f"Bearer {key}", **kw.pop("headers", {})}
    try:
        r = hoechstens(ANFRAGE_S, _SITZUNG.request, method, f"{url}/rest/v1/{pfad}", headers=headers, timeout=60, **kw)
    except requests.RequestException as e:
        raise DatenbankFehler(method, pfad, getattr(getattr(e, "response", None), "status_code", None),
                              ursache=type(e).__name__) from None
    if not r.ok:
        try:
            daten = r.json()
        except ValueError:
            daten = None
        code = daten.get("code") if isinstance(daten, dict) else None
        raise DatenbankFehler(method, pfad, r.status_code, code,
                              meldung=daten.get("message") if isinstance(daten, dict) else None) from None
    try:
        return r.json() if r.text else None
    except ValueError as e:
        raise DatenbankFehler(method, pfad, r.status_code, ursache=type(e).__name__) from None


def _upsert(tabelle, zeilen, konflikt):
    for i in range(0, len(zeilen), BATCH):
        _req("POST", tabelle, params={"on_conflict": konflikt}, json=zeilen[i:i + BATCH],
             headers={"Prefer": "resolution=merge-duplicates,return=minimal"})


_spalten = None  # None = noch nicht geprueft (run.lauf setzt es pro Lauf zurueck)


def _spalten_da():
    """Einmal pro Lauf: gibt es abschnitte/land/steckbrief schon (Migration 005)? PostgREST antwortet sonst mit 400."""
    global _spalten
    if _spalten is None:
        try:
            _req("GET", "jobs", params={"select": "abschnitte,land,steckbrief", "limit": 0})
            _spalten = True
        except RuntimeError as e:
            if ": 400 " not in str(e):
                raise
            _spalten = False
            print("Hinweis: Spalten abschnitte/land/steckbrief fehlen (Migration 005 offen), werden nicht geschrieben.")
    return _spalten


_deutsch = None  # None = noch nicht geprueft (run.lauf setzt es pro Lauf zurueck)


def deutsch_spalte_da():
    """Einmal pro Lauf: gibt es jobs.deutsch_stufe schon (Migration 013)? PostgREST antwortet sonst mit 400."""
    global _deutsch
    if _deutsch is None:
        try:
            _req("GET", "jobs", params={"select": "deutsch_stufe", "limit": 0})
            _deutsch = True
        except RuntimeError as e:
            if ": 400 " not in str(e):
                raise
            _deutsch = False
            print("Hinweis: Spalte jobs.deutsch_stufe fehlt (Migration 013 offen), Deutschniveau nicht gespeichert.")
    return _deutsch


# Anzeigentext liegt nur noch in den Abschnitten, wenn es welche gibt (Design 6.1): Warteschlangen fragen nach "irgendein Inhalt".
# Leere Anzeigen (abschnitte = [] bzw. text = '') zählen nicht, sonst bliebe die Stelle jede Nacht in der KI-Warteschlange (R7).
_MIT_INHALT = {"or": "(abschnitte.neq.[],text.neq.)"}

# Beim Schließen ohne Bewerbung geleert; gleiche Spaltenliste wie Migration 050. KI-Spalten, text_hash, dublette_von bleiben.
# Nebenwirkung (gewollt): anforderungs_hash → null löst Trigger 018 aus, der die cv_ergebnisse dieser Stelle löscht.
MINI_NOTIZ = {"text": None, "abschnitte": None, "steckbrief": None, "anforderungsliste": None, "anforderungs_hash": None,
              "beschreibung_kurz": None, "arbeitsorte": []}


def stellen_ohne_deutsch(limit=2000):
    """Offene Stellen mit Inhalt (Text oder Abschnitte), deren Steckbrief noch kein Deutschniveau hat (alle wurden vor dem Lesen geholt, dann geschrieben)."""
    zeilen = []
    while len(zeilen) < limit:
        teil = _req("GET", "jobs", params={"select": "id,text,abschnitte,steckbrief", "status": "eq.offen", **_MIT_INHALT,
                                           "steckbrief->deutsch": "is.null", "order": "id",
                                           "limit": min(SEITE, limit - len(zeilen)),
                                           **({"id": f"gt.{zeilen[-1]['id']}"} if zeilen else {})})  # wie _alle_zeilen
        zeilen += teil
        if len(teil) < SEITE:
            break
    return zeilen


def setze_deutsch(job_id, steckbrief, stufe):
    _req("PATCH", "jobs", params={"id": f"eq.{job_id}"}, json={"steckbrief": steckbrief, "deutsch_stufe": stufe})


# --- Plan 6a: Anforderungslisten und CV-Abgleich (Migration 018) ---
_anforderung = None


def anforderung_spalte_da():
    """Einmal pro Lauf: gibt es jobs.anforderungs_hash schon (Migration 018)? Sonst 400."""
    global _anforderung
    if _anforderung is None:
        try:
            _req("GET", "jobs", params={"select": "anforderungs_hash", "limit": 0})
            _anforderung = True
        except RuntimeError as e:
            if ": 400 " not in str(e):
                raise
            _anforderung = False
            print("Hinweis: Spalte jobs.anforderungs_hash fehlt (Migration 018 offen), Anforderungslisten nicht gespeichert.")
    return _anforderung


def anforderungen_stellen():
    # abschnitte NULL = vom Platzwart gekürzt: aus nichts keine Liste berechnen (sonst Hash-Wechsel und Neuberechnung jede Nacht)
    return _alle_zeilen('jobs', {'select': 'id,abschnitte,anforderungs_hash', 'status': 'eq.offen', 'abschnitte': 'not.is.null', 'order': 'id'})


def anforderungen_bewerbungen():
    """Bewerbungen ohne Stelle (Q111): Anforderungen aus dem gegliederten Snapshot."""
    admins = {a['user_id'] for a in admin_ids()}
    zeilen = _alle_zeilen('applications', {'select': 'id,owner_id,snapshot_abschnitte,anforderungs_hash', 'job_id': 'is.null', 'order': 'id'})
    return sorted(zeilen, key=lambda z: z.get('owner_id') not in admins)  # Admin-Konten zuerst (Q307)


def setze_anforderungen(tabelle, zeilen_id, liste, pruefsumme):
    if tabelle not in ('jobs', 'applications'):
        raise ValueError('Ungültige Tabelle')
    _req('PATCH', tabelle, params={'id': f'eq.{zeilen_id}'}, json={'anforderungsliste': liste, 'anforderungs_hash': pruefsumme})


def hat_cv_einwilligung(owner, fassung):
    return bool(_req('GET', 'cv_einwilligung', params={'select': 'owner_id', 'owner_id': f'eq.{owner}', 'fassung': f'eq.{fassung}', 'limit': 1}))


def cv_dokumente(owner):
    """CV-Versionen eines Kontos mit gespeichertem Text und Profil (None, wenn noch nicht vorhanden)."""
    docs = _alle_zeilen('documents', {'select': 'id,name,storage_pfad,standard', 'owner_id': f'eq.{owner}',
                                      'art': 'eq.cv', 'order': 'id'})
    texte = {z['dokument_id']: z for z in _alle_zeilen('cv_texte', {'select': 'dokument_id,text,herkunft,hash',
                                                                     'owner_id': f'eq.{owner}', 'order': 'dokument_id'})}
    profile = {z['dokument_id']: z for z in _alle_zeilen('cv_profile', {'select': 'dokument_id,text_hash,aussagen',
                                                                        'owner_id': f'eq.{owner}', 'order': 'dokument_id'})}
    for d in docs:
        d['cv_text'] = texte.get(d['id'])
        d['profil'] = profile.get(d['id'])
    return docs


def lade_datei(pfad):
    """Datei aus dem privaten Speicher (Bucket dokumente) mit dem Service-Schlüssel; nur in den Arbeitsspeicher."""
    from urllib.parse import quote
    _lade_env()
    url, key = os.environ["SUPABASE_URL"].rstrip("/"), os.environ["SUPABASE_SERVICE_KEY"]
    try:
        r = requests.get(f"{url}/storage/v1/object/dokumente/{quote(pfad)}",
                         headers={"apikey": key, "Authorization": f"Bearer {key}"}, timeout=60)
    except requests.RequestException as e:
        raise DatenbankFehler('GET', 'storage', None, ursache=type(e).__name__) from None
    if not r.ok:
        raise DatenbankFehler('GET', 'storage', r.status_code)
    return r.content


def speichere_cv_text(dokument_id, owner, eintrag, vorher_hash):
    """Automatisch ausgelesenen Text speichern, solange die Ausgangszeile noch leer ist."""
    ziel = {'dokument_id': f'eq.{dokument_id}', 'owner_id': f'eq.{owner}'}
    daten = {**eintrag, 'geaendert': datetime.now(timezone.utc).isoformat()}
    if vorher_hash is None:
        try:
            _req('POST', 'cv_texte', params={'on_conflict': 'dokument_id'},
                 headers={'Prefer': 'resolution=ignore-duplicates'},
                 json={'dokument_id': dokument_id, 'owner_id': owner, **daten})
        except DatenbankFehler as e:
            if e.code == '23503':  # Der Lebenslauf ist während des Auslesens gelöscht worden.
                return None
            raise
    else:
        _req('PATCH', 'cv_texte', params={**ziel, 'herkunft': 'eq.leer', 'hash': f'eq.{vorher_hash}'}, json=daten)
    zeilen = _req('GET', 'cv_texte', params={**ziel, 'select': 'text,herkunft,hash', 'limit': 1})
    return zeilen[0] if zeilen else None


def speichere_profil(dokument_id, owner, text_hash, aussagen):
    _req('POST', 'cv_profile', params={'on_conflict': 'dokument_id'}, headers={'Prefer': 'resolution=merge-duplicates'},
         json={'dokument_id': dokument_id, 'owner_id': owner, 'text_hash': text_hash, 'aussagen': aussagen})


def _neueste_zuerst(spalten):
    """Offene, sichtbare Stellen mit Anforderungsliste. Sortiert wird hier: nach Datum blättern kostete die Datenbank ~19 s je Seite."""
    zeilen = _alle_zeilen('jobs', {'select': spalten, 'status': 'eq.offen', 'sichtbar': 'eq.true',
                                   'anforderungs_hash': 'not.is.null', 'order': 'id'})
    return sorted(zeilen, key=lambda j: j.get('erstmals_gesehen') or '', reverse=True)


def stellen_fuer_abgleich(owner, grenze):
    """Gemerkte Stellen zuerst (mit Stelle über deren Liste, ohne Stelle über die Bewerbung), dann offene Stellen mit
    Titel-Stichwort; nur sichtbare Firmen; ohne gültiges Ergebnis (cv_abgleich.offen)."""
    from scraper.cv_abgleich import offen
    from scraper.digest import passt
    kandidaten = []
    gemerkt = _alle_zeilen('applications', {'select': 'id,job_id,anforderungsliste,anforderungs_hash',
                                            'owner_id': f'eq.{owner}', 'status': 'eq.gemerkt', 'order': 'erstellt_am,id'})
    stellen = {}
    ids = [a['job_id'] for a in gemerkt if a.get('job_id')]
    for i in range(0, len(ids), 100):
        for j in _alle_zeilen('jobs', {'select': 'id,anforderungsliste,anforderungs_hash', 'id': 'in.(' + ','.join(
                '"' + x.replace('"', '') + '"' for x in ids[i:i + 100]) + ')'}):
            stellen[j['id']] = j
    for a in gemerkt:
        if a.get('job_id') and a['job_id'] in stellen:
            j = stellen[a['job_id']]
            kandidaten.append({'job_id': j['id'], 'anforderungen': j.get('anforderungsliste') or [],
                               'anforderungs_hash': j.get('anforderungs_hash')})
        elif not a.get('job_id'):
            kandidaten.append({'application_id': a['id'], 'anforderungen': a.get('anforderungsliste') or [],
                               'anforderungs_hash': a.get('anforderungs_hash')})
    _, woerter = wunsch_und_stichwoerter(owner)
    if woerter:
        sichtbar = sichtbare_firmen(owner)
        for j in _neueste_zuerst('id,unternehmen,titel,erstmals_gesehen,anforderungsliste,anforderungs_hash'):
            if j.get('unternehmen') in sichtbar and passt(j, set(), woerter):
                kandidaten.append({'job_id': j['id'], 'anforderungen': j.get('anforderungsliste') or [],
                                   'anforderungs_hash': j.get('anforderungs_hash')})
    vorhanden = _alle_zeilen('cv_ergebnisse', {'select': 'id,job_id,application_id,weg', 'owner_id': f'eq.{owner}', 'order': 'id'})
    return offen(kandidaten, vorhanden, grenze)


def speichere_ergebnis(owner, ziel, **daten):
    """Teilindizes: bedingt aktualisieren oder einfügen, ohne Löschfenster gegenüber Browser-Tabs."""
    (feld, wert), = ziel.items()
    if feld not in ('job_id', 'application_id'):
        raise ValueError('Ungültiges Ziel')
    zeile = {'owner_id': owner, feld: wert, **daten, 'erstellt': datetime.now(timezone.utc).isoformat()}
    filter_ = {'owner_id': f'eq.{owner}', feld: f'eq.{wert}'}
    if daten.get('weg') == 'schaetzung':  # Rang: claude > browser > schaetzung; nur Schätzungen ersetzen.
        filter_['weg'] = 'in.(schaetzung,browser-vorlaeufig)'
    elif daten.get('weg') != 'claude':
        filter_['weg'] = 'neq.claude'  # Auch eine inzwischen fertige Claude-Zeile schützen.
    for _ in range(3):
        try:
            if _req('PATCH', 'cv_ergebnisse', params=filter_, headers={'Prefer': 'return=representation'}, json=zeile):
                return
            _req('POST', 'cv_ergebnisse', headers={'Prefer': 'return=minimal'}, json=zeile)
            return
        except DatenbankFehler as e:
            if e.status == 409 and e.code == '23505':
                if daten.get('weg') != 'claude':
                    return  # Eine konkurrierende fertige Zeile bleibt erhalten.
                continue  # Browser hat inzwischen eingefügt: Claude gewinnt mit dem nächsten PATCH.
            if e.status == 400 and e.code in ('42703', 'PGRST204') and 'passung_sortwert' in zeile:
                zeile.pop('passung_sortwert')  # Migration027 fehlt: bisheriger Rückfall bleibt.
                continue
            raise
    raise RuntimeError('CV-Ergebnis wegen paralleler Änderungen nicht gespeichert')


def stellen_fuer_schaetzung(owner, cv_hashes):
    """Offene, sichtbare Stellen sichtbarer Firmen mit Anforderungsliste, die noch kein Claude-Ergebnis und keine aktuelle
    Schätzung haben; neueste zuerst. Veraltet: Anforderungen geändert oder ein aktueller CV fehlt/anders in der Schätzung."""
    sichtbar = sichtbare_firmen(owner)
    ergebnisse = {z['job_id']: z for z in _alle_zeilen('cv_ergebnisse', {
        'select': 'id,job_id,weg,anforderungs_hash,cv_hashes', 'owner_id': f'eq.{owner}', 'job_id': 'not.is.null', 'order': 'id'})}
    aus = []
    for j in _neueste_zuerst('id,unternehmen,erstmals_gesehen,anforderungsliste,anforderungs_hash'):
        e = ergebnisse.get(j['id'])
        if j.get('unternehmen') in sichtbar and j.get('anforderungsliste') and (
                e is None or (e['weg'] in ('schaetzung', 'browser-vorlaeufig') and (e.get('anforderungs_hash') != j['anforderungs_hash'] or any(
                    (e.get('cv_hashes') or {}).get(c) != h for c, h in cv_hashes.items())))):
            aus.append({'job_id': j['id'], 'anforderungen': j['anforderungsliste'], 'anforderungs_hash': j['anforderungs_hash']})
    return aus


def ki_spalten_da():
    """Gibt es jobs.ki schon (Migration 009)? Sonst antwortet PostgREST mit 400."""
    try:
        _req("GET", "jobs", params={"select": "ki", "limit": 0})
        return True
    except RuntimeError as e:
        if ": 400 " not in str(e):
            raise
        print("Hinweis: Spalte jobs.ki fehlt (Migration 009 offen), KI-Auswertung übersprungen.")
        return False


_ki_version = None  # None = noch nicht geprueft (run.lauf setzt es pro Lauf zurueck)


def ki_version_da():
    """Einmal pro Lauf: gibt es jobs.ki_version (Migration 033)? Ohne sie kein Nachholen alter Auswertungen."""
    global _ki_version
    if _ki_version is None:
        try:
            _req("GET", "jobs", params={"select": "ki_version", "limit": 0})
            _ki_version = True
        except RuntimeError as e:
            if ": 400 " not in str(e):
                raise
            _ki_version = False
            print("Hinweis: Spalte jobs.ki_version fehlt (Migration 033 offen), alte Auswertungen werden nicht nachgeholt.")
    return _ki_version


def ki_kandidaten():
    """Offene, sichtbare Stellen mit Inhalt (Text oder Abschnitte), seitenweise gelesen (ausgeblendete kosten kein Kontingent,
    Dubletten auch nicht: die Website zeigt bei ihnen die Auswertung des Haupteintrags).
    Mit Migration 033 auch ki_version; ohne fehlt der Schlüssel, dann bildet ki.warteschlange keine Gruppe 3."""
    spalten = ("id,text_hash,ki_hash,ki_modell,erstmals_gesehen,ort,remote" + (",ki_version" if ki_version_da() else "")
               + (",entfernung_km" if rollieren_da() else ""))
    return _alle_zeilen("jobs", {"select": spalten, "status": "eq.offen", "sichtbar": "eq.true", "dublette_von": "is.null",
                                 **_MIT_INHALT, "order": "id"})


def lade_anzeige(job_id):
    """(text, abschnitte) einer Stelle; (None, None), wenn es sie nicht gibt. Ohne gespeicherten Text (nur Abschnitte)
    kommt der Text aus den Abschnitten."""
    z = _req("GET", "jobs", params={"select": "text,abschnitte", "id": f"eq.{job_id}"})
    return (z[0]["text"] or als_text(z[0]["abschnitte"]) or None, z[0]["abschnitte"]) if z else (None, None)


def speichere_ki(job_id, ergebnis, modell, text_hash, version):
    """ergebnis=None (Fehler): nur Modell/Hash vermerken. studium/taetigkeit liegen in eigenen Spalten.
    Ausgeblendet wird nur über nein_ausblenden (kennt die Whitelist). version (Anleitung) auch bei Fehler,
    sonst holt das Nachholen dieselbe kaputte Anzeige jede Nacht erneut."""
    patch = {"ki": None, "ki_modell": modell, "ki_hash": text_hash}
    if ki_version_da():
        patch["ki_version"] = version
    if ergebnis:
        patch["ki"] = {k: v for k, v in ergebnis.items() if k not in ("studium", "taetigkeit")}
        patch["studium"], patch["taetigkeit"] = ergebnis["studium"], ergebnis["taetigkeit"]
    _req("PATCH", "jobs", params={"id": f"eq.{job_id}"}, json=patch)


def titel_kandidaten():
    """Offene, sichtbare Stellen, die weder Titel-Vorprüfung noch volle KI-Auswertung hatten (Plan 2026-12-03)."""
    return _alle_zeilen("jobs", {"select": "id,titel,unternehmen", "status": "eq.offen", "sichtbar": "eq.true",
                                 "studium": "is.null", "ki_modell": "is.null", "order": "id"})


def speichere_titel(ids, nein):
    """Ergebnis der Titel-Vorprüfung: immer ki_modell='titel', bei „nein“ zusätzlich studium='nein'.
    Nur Stellen ohne volle Auswertung (ki_modell is null)."""
    patch = {"ki_modell": "titel", **({"studium": "nein"} if nein else {})}
    for i in range(0, len(ids), CHUNK):
        _req("PATCH", "jobs", params={"id": _in(ids[i:i + CHUNK]), "ki_modell": "is.null"}, json=patch)


def _mit_bewerbung(ids):
    """Die Stellen-IDs aus ids, zu denen es eine Bewerbung gibt (auch „Gemerkt“)."""
    mit_bewerbung = set()
    for i in range(0, len(ids), CHUNK):
        angefragt = ids[i:i + CHUNK]
        offset = 0
        while True:
            r = _objektliste(_req("GET", "applications", params={
                "select": "job_id", "job_id": _in(angefragt), "order": "job_id",
                "limit": SEITE, "offset": offset,
            }), "Bewerbungsantwort")
            for a in r:
                if not isinstance(a.get("job_id"), str) or a["job_id"] not in angefragt:
                    raise ValueError("Ungültige Bewerbungszuordnung")
                mit_bewerbung.add(a["job_id"])
            if len(r) < SEITE:
                break
            offset += len(r)
    return mit_bewerbung


def titel_ausblenden(ausgeschlossen):
    """Offene, sichtbare Stellen, deren Titel `ausgeschlossen` trifft, ausblenden (P41: Titelliste wirkt auch auf den
    Bestand). Stellen mit Bewerbung bleiben. Gibt die Anzahl zurück."""
    treffer = [z["id"] for z in _alle_zeilen("jobs", {"select": "id,titel", "status": "eq.offen", "sichtbar": "eq.true",
                                                       "order": "id"}) if ausgeschlossen(z.get("titel") or "")]
    mit_bewerbung = _mit_bewerbung(treffer)  # einmal vorab, nie je Treffer
    weg = [i for i in treffer if i not in mit_bewerbung]
    for i in range(0, len(weg), CHUNK):
        _req("PATCH", "jobs", params={"id": _in(weg[i:i + CHUNK])}, json={"sichtbar": False})
    return len(weg)


def nein_ausblenden():
    """Blendet offene Stellen mit studium=nein aus, außer bei Whitelist-Firmen (Migration 011). Gibt die Anzahl zurück.
    Ohne Migration 011: alte Regel ohne Whitelist."""
    try:
        return _req("POST", "rpc/nein_ausblenden", json={}) or 0
    except RuntimeError as e:
        if ": 404 " not in str(e) and "PGRST202" not in str(e):
            raise
        print("Hinweis: nein_ausblenden fehlt (Migration 011 offen), alte Regel ohne Whitelist.")
    r = _req("PATCH", "jobs", params={"studium": "eq.nein", "status": "eq.offen", "sichtbar": "eq.true", "select": "id"},
             json={"sichtbar": False}, headers={"Prefer": "return=representation"})
    return len(r or [])


def nein_loeschen():
    """Löscht offene „nein“-Stellen ohne Bewerbung (außer Whitelist) und merkt ihre Seiten als verworfen (Migration 053);
    übrige „nein“ werden ausgeblendet. Gibt die Anzahl gelöschter Stellen zurück. Ohne Migration 053: nur ausblenden."""
    try:
        return _req("POST", "rpc/nein_loeschen", json={}) or 0
    except RuntimeError as e:
        fehlt = ": 404 " in str(e) or "PGRST202" in str(e)
        if fehlt:
            print("Hinweis: nein_loeschen fehlt (Migration 053 offen), „nein“ wird nur ausgeblendet.")
        ausgeblendet = nein_ausblenden()  # bei jedem Fehler (z. B. Zeitlimit): Ausblenden fällt nie aus
        if not fehlt:
            raise
        return ausgeblendet


def bewerbungen_ohne_firma():
    z = _req("GET", "applications", params={"select": "id,snapshot_text", "firma": "is.null", "titel": "is.null"})
    return [a for a in z if a["snapshot_text"]]


def setze_firma_titel(app_id, firma, titel):
    # firma/titel=is.null: hat der Nutzer inzwischen selbst etwas eingetragen, bleibt das unberührt
    _req("PATCH", "applications", params={"id": f"eq.{app_id}", "firma": "is.null", "titel": "is.null"}, json={"firma": firma, "titel": titel})


def firmen_ohne_logo():
    """Namen aller Firmen ohne logo_url. Fehlt die Spalte (Migration 006 offen), Hinweis und leere Menge."""
    try:
        zeilen = _req("GET", "companies", params={"select": "name,logo_url"})
    except RuntimeError as e:
        if ": 400 " not in str(e):
            raise
        print("Hinweis: Spalte companies.logo_url fehlt (Migration 006 offen), Logos übersprungen.")
        return set()
    return {z["name"] for z in zeilen if not z["logo_url"]}


def setze_logo(name, url):
    _req("PATCH", "companies", params={"name": f"eq.{name}"}, json={"logo_url": url})


def _in(werte):
    return "in.(" + ",".join('"' + w.replace("\\", "\\\\").replace('"', '\\"') + '"' for w in werte) + ")"


def _objektliste(antwort, kontext):
    if not isinstance(antwort, list) or not all(isinstance(z, dict) for z in antwort):
        raise ValueError(f"Ungültige {kontext}")
    return antwort


ORT_FELDER = ("ort", "staedte", "arbeitsorte")  # Grundlage von entfernung_km (scraper/entfernung.py); mit Migration 056 im Bestand gelesen


def _bestand(firma):
    bestand = {}
    while True:
        teil = _objektliste(_req("GET", "jobs", params={
            "unternehmen": f"eq.{firma}", "select": "id,status,erstmals_gesehen,sichtbar,titel" + (",gekuerzt_am," + ",".join(ORT_FELDER) if rollieren_da() else ""),
            "order": "id", "limit": SEITE, "offset": len(bestand),
        }), "Bestandsantwort")
        for z in teil:
            id_, datum = z.get("id"), z.get("erstmals_gesehen", "")
            if (not isinstance(id_, str) or not id_.startswith(firma + ":") or id_ == firma + ":"
                    or id_ in bestand or z.get("status") not in ("offen", "geschlossen")
                    or (datum is not None and (not isinstance(datum, str) or not datum.strip()))):
                raise ValueError("Ungültige Bestandszeile")
            bestand[id_] = z
        if len(teil) < SEITE:
            return bestand


def lade_offene(firma):
    return {i: z for i, z in _bestand(firma).items() if z["status"] == "offen"}


_firmen_quellen = None


def firmen_quellen_da():
    global _firmen_quellen
    if _firmen_quellen is None:
        try:
            _req('GET', 'companies', params={'select': 'website,wikidata_id,quellen,status,status_grund', 'limit': 0})
            _firmen_quellen = True
        except RuntimeError as e:
            if ': 400 ' not in str(e):
                raise
            _firmen_quellen = False
            print('Hinweis: Migration 014 offen, Firmenquellen werden nicht geschrieben.')
    return _firmen_quellen


_herkunft = None


def herkunft_da():
    global _herkunft
    if _herkunft is None:
        try:
            _req('GET','companies',params={'select':'herkunft','limit':0})
            _herkunft = True
        except RuntimeError as e:
            if ': 400 ' not in str(e):
                raise
            _herkunft = False
    return _herkunft


_zusatzfirmen = None


def zusatzfirmen_da():
    global _zusatzfirmen
    if _zusatzfirmen is None:
        try:
            _req('GET', 'companies', params={'select': 'fuer_alle', 'limit': 0})
            _zusatzfirmen = True
        except RuntimeError as e:
            if ': 400 ' not in str(e):
                raise
            _zusatzfirmen = False
    return _zusatzfirmen


_verworfene = None


def abdruck(ext_id):
    """Kurzer Schlüssel einer Seite: erste 8 Byte von sha256, vorzeichenbehaftet (gleich wie public.abdruck, Migration 053)."""
    return int.from_bytes(hashlib.sha256(ext_id.encode("utf-8")).digest()[:8], "big", signed=True)


class Abdruecke(frozenset):
    """Menge von Fingerabdrücken; `ext_id in menge` vergleicht abdruck(ext_id), damit Adapter unverändert bleiben."""

    def __contains__(self, ext_id):
        return isinstance(ext_id, str) and super().__contains__(abdruck(ext_id))


def verworfene_da():
    """Einmal pro Lauf: gibt es verworfene_seiten schon (Migration 053)? PostgREST meldet eine fehlende Tabelle mit 404 (PGRST205)."""
    global _verworfene
    if _verworfene is None:
        try:
            _req("GET", "verworfene_seiten", params={"select": "schluessel", "limit": 0})
            _verworfene = True
        except RuntimeError as e:
            if ": 400 " not in str(e) and ": 404 " not in str(e):
                raise
            _verworfene = False
    return _verworfene


# So lange werden geladene, aber verworfene Seiten nicht neu geladen (Q501/Q850: im Mittel 90 Tage). Jede Seite hat ihre
# eigene, feste Frist zwischen den Grenzen, sonst läuft alles auf einmal ab, was in derselben Woche verworfen wurde (P201).
VERWORFEN_MIN, VERWORFEN_MAX = 60, 120


def lade_verworfene(firma, heute):
    tag = date.fromisoformat(heute)
    zeilen = []
    while True:
        teil = _objektliste(_req("GET", "verworfene_seiten", params={
            "firma": f"eq.{firma}", "verworfen_am": f"gte.{tag - timedelta(days=VERWORFEN_MAX)}", "select": "schluessel,verworfen_am",
            "order": "schluessel", "limit": SEITE, "offset": len(zeilen),
        }), "Verworfene-Antwort")
        zeilen += teil
        if len(teil) < SEITE:
            return Abdruecke(z["schluessel"] for z in zeilen if (tag - date.fromisoformat(z["verworfen_am"])).days
                             < VERWORFEN_MIN + z["schluessel"] % (VERWORFEN_MAX - VERWORFEN_MIN + 1))


def merke_verworfene(firma, ext_ids, heute):
    ids = sorted({abdruck(i) for i in ext_ids})
    if ids:
        _upsert("verworfene_seiten", [{"firma": firma, "schluessel": i, "verworfen_am": heute} for i in ids], "firma,schluessel")
    return len(ids)


def bereinige_verworfene(vor, firma=None):
    _req("DELETE", "verworfene_seiten", params={"verworfen_am": f"lt.{vor}", **({"firma": f"eq.{firma}"} if firma else {})})


def privatisiere_bestand(namen):
    return _req('POST', 'rpc/bestand_privatisieren', json={'p_firmen': namen}) is True


def dateifirmen_portale():
    """Name und Portal jeder Dateifirma in der DB (für die Portal-Vorprüfung in sync_companies)."""
    return [f for f in _alle_zeilen('companies', {'select': 'name,ats_typ,ats_id', 'herkunft': 'eq.datei', 'order': 'name'})
            if f.get('ats_typ') and f.get('ats_id')]


def db_firmen(status=None):
    if not herkunft_da():
        return []
    if zusatzfirmen_da():
        rows = _objektliste(_req('POST', 'rpc/firmen_fuer_nachtlauf', json={}), 'DB-Firmenantwort')
        result = []
        for f in rows:
            if type(f.get('fuer_alle')) is not bool or type(f.get('nutzer')) is not int or f['nutzer'] < 0:
                raise ValueError('Ungültige DB-Firmensichtbarkeit')
            if status is None or f.get('status') == status:
                result.append(dict(f, aktiv='ja' if f.get('aktiv') is True else 'nein'))
        return result
    result=[]
    while True:
        params={'select':'name,careers_url,ats_typ,ats_id,mitarbeitende_ca,groesse_klasse,kategorie,hauptsitz,aktiv,website,wikidata_id,quellen,status,status_grund,herkunft',
                'herkunft':'neq.datei','order':'name','offset':len(result),'limit':SEITE}
        if status is not None:
            params['status']='eq.'+status
        teil=_objektliste(_req('GET','companies',params=params),'DB-Firmenantwort')
        result.extend(dict(f,aktiv='ja' if f.get('aktiv') is True else 'nein') for f in teil)
        if len(teil)<SEITE:
            return result


_diagnose = None
_suchspalten = None


def diagnose_da():
    global _diagnose
    if _diagnose is None:
        try:
            _req('GET', 'firmen_diagnose', params={'select': 'name', 'limit': 0})
            _diagnose = True
        except DatenbankFehler as e:
            if e.code not in ('PGRST205', '42P01'):
                raise
            _diagnose = False
    return _diagnose


def setze_diagnose(name, code):
    if diagnose_da():
        _upsert('firmen_diagnose', [{'name': name, 'diagnose': code, 'geaendert_am': date.today().isoformat()}], 'name')


def loesche_diagnose(name):
    if diagnose_da():
        # Dauerhafte Hostsperren und Suchfortschritt bleiben auch nach erfolgreicher Einrichtung erhalten.
        if suchspalten_da():
            _req('PATCH', 'firmen_diagnose', params={'name': 'eq.' + name}, json={'diagnose': None})
        else:
            _req('DELETE', 'firmen_diagnose', params={'name': 'eq.' + name})


def suchspalten_da():
    # Spalte `suche` (Migration 040) selbst prüfen: ein DELETE würde sonst die dauerhaften Sperrhosts mitlöschen.
    global _suchspalten
    if _suchspalten is None:
        try:
            _req('GET', 'firmen_diagnose', params={'select': 'suche', 'limit': 0})
            _suchspalten = True
        except DatenbankFehler as e:
            if e.code not in ('PGRST205', '42P01', '42703', 'PGRST204'):
                raise
            _suchspalten = False
    return _suchspalten


def firmen_diagnosen():
    if not diagnose_da():
        return {}
    return {r['name']: r['diagnose'] for r in _alle_zeilen('firmen_diagnose', {'select': 'name,diagnose', 'order': 'name'})}


def suchstaende():
    global _suchspalten
    try:
        rows = _alle_zeilen('firmen_diagnose', {'select': 'name,suche', 'order': 'name'})
    except DatenbankFehler as e:
        if e.code not in ('PGRST205', '42P01', '42703', 'PGRST204'):
            raise
        _suchspalten = False
        return None
    _suchspalten = True
    return {r['name']: r.get('suche') or {} for r in rows}


def speichere_suchstand(name, diagnose, stand):
    _upsert('firmen_diagnose', [{'name': name, 'diagnose': diagnose, 'suche': stand,
                               'geaendert_am': date.today().isoformat()}], 'name')


def oeffentliche_firmennamen():
    return {r['name'] for r in _alle_zeilen('companies', {'select': 'name', 'herkunft': 'eq.datei', 'order': 'name'})}


def firmen_raenge():
    result = {}
    for r in _alle_zeilen('ranking_firmen', {'select': 'unternehmen,rang', 'order': 'ausgabe_id,unternehmen'}):
        if r.get('rang') is not None:
            result[r['unternehmen']] = min(result.get(r['unternehmen'], r['rang']), r['rang'])
    return result


def listen_je_firma():
    result = {}
    for r in _alle_zeilen('ranking_firmen', {'select': 'unternehmen,ranking_ausgaben(liste_id)', 'order': 'ausgabe_id,unternehmen'}):
        result.setdefault(r['unternehmen'], set()).add(r['ranking_ausgaben']['liste_id'])
    return result


def setze_einrichtung(name, felder):
    erlaubt={'careers_url','ats_typ','ats_id','status','status_grund','aktiv','website','wikidata_id'}
    patch={k:v for k,v in felder.items() if k in erlaubt}
    if 'aktiv' in patch:
        patch['aktiv']=patch['aktiv'] in ('ja',True)
    if 'wikidata_id' in patch:
        patch['wikidata_id']=patch['wikidata_id'] or None  # '' ist nicht null: verletzte companies_wikidata_id_unique
    params={'name':'eq.'+name,'herkunft':'neq.datei'}
    try:
        _req('PATCH','companies',params=params,json=patch)
    except DatenbankFehler as e:
        # Wikidata-ID gehört schon einer anderen Firma (wie sync_companies): ohne sie speichern statt den Lauf zu kippen
        if e.code!='23505' or not patch.get('wikidata_id'):
            raise
        patch.pop('wikidata_id')
        _req('PATCH','companies',params=params,json=patch)


def sync_companies(firmen):
    def zahl(x):
        try:
            return int(str(x).strip())
        except ValueError:
            return None
    erweitert = firmen_quellen_da()
    mit_herkunft = herkunft_da()
    mit_sichtbarkeit = mit_herkunft and zusatzfirmen_da()
    konflikt = []
    privat_ids = {}
    if mit_herkunft:
        # Gleicher Name wie eine DB-Firma, aber anderes oder fehlendes Portal: nur diese Dateizeile
        # überspringen. Ein Abbruch würde jede Nacht alle Firmen stoppen.
        privat={f['name']: f for f in db_firmen()}
        for firma in firmen:
            alt=privat.get(firma['name'])
            if alt and not (mit_sichtbarkeit and firma.get('ats_typ') and firma.get('ats_id')
                            and firma['ats_typ']==alt.get('ats_typ') and firma['ats_id']==alt.get('ats_id')):
                konflikt.append(firma['name'])
        # Gleiches Portal unter mehreren Namen (ein Konzern aus mehreren Listen, z. B. „Bayer AG“/„BAYER“):
        # die Datenbank erlaubt ein Portal nur unter einem Namen und bräche sonst den ganzen Lauf ab.
        # shortcut: der erste Name in companies.csv gewinnt; Ranglisten der übrigen Namen fehlen an seinen Stellen, Upgrade: Namens-Aliasse.
        belegt = {(f.get('ats_typ'), f.get('ats_id')): n for n, f in privat.items() if f.get('ats_typ') and f.get('ats_id')}
        # Auch Portale der Dateifirmen in der DB: zieht Zeile A auf ein neues Portal um, darf Zeile B ihr altes erst im
        # nächsten Lauf übernehmen, denn sync_dateifirmen prüft je Zeile und A zieht womöglich erst danach um (16.12., Lauf rot).
        for f in dateifirmen_portale():
            belegt.setdefault((f['ats_typ'], f['ats_id']), f['name'])
        for firma in firmen:
            if firma['name'] not in konflikt and firma.get('ats_typ') and firma.get('ats_id') and \
                    belegt.setdefault((firma['ats_typ'], firma['ats_id']), firma['name']) != firma['name']:
                konflikt.append(firma['name'])
                # Die übersprungene Zeile hielt in der DB oft die Wikidata-Kennung, die jetzt der gewählte Name trägt (409 23505).
                _req('PATCH','companies',params={'name':'eq.'+firma['name'],'herkunft':'eq.datei'},
                     json={'wikidata_id':None,'careers_url':firma['careers_url']})
        firmen = [f for f in firmen if f['name'] not in konflikt]
        # Private Daten bleiben unberührt: hält eine Privatfirma die Kennung, schreibt die Dateizeile keine.
        privat_ids = {f['wikidata_id']: n for n, f in privat.items() if f.get('wikidata_id')}
    zeilen = [{
        "name": f["name"], "careers_url": f["careers_url"], "ats_typ": f["ats_typ"], "ats_id": f["ats_id"],
        "mitarbeitende_ca": zahl(f["mitarbeitende_ca"]), "groesse_klasse": f["groesse_klasse"],
        "kategorie": f["kategorie"], "hauptsitz": f["hauptsitz"],
        "aktiv": f["aktiv"] == "ja" and f.get('status', 'aktiv') == 'aktiv',
        **({'herkunft':'datei'} if mit_herkunft else {}),
        **({'fuer_alle':True} if mit_sichtbarkeit else {}),
        **({k: f.get(k) or (list() if k == 'quellen' else 'aktiv' if k == 'status' else None)
            for k in ('website', 'wikidata_id', 'quellen', 'status', 'status_grund')} if erweitert else {}),
    } for f in firmen]
    # Zeilen ohne Wikidata-Kennung zuerst: wandert eine Kennung zwischen zwei Dateifirmen, ist sie frei,
    # bevor die neue Zeile sie nimmt (Unique-Index prüft je Zeile). shortcut: ein Ringtausch A↔B scheitert weiter, Upgrade: Freigabe in sync_dateifirmen.
    for z in zeilen:
        if privat_ids.get(z.get('wikidata_id'), z['name']) != z['name']:
            z['wikidata_id'] = None
    zeilen.sort(key=lambda z: bool(z.get('wikidata_id')))
    if mit_herkunft:
        if zeilen:
            try:
                _req('POST','rpc/sync_dateifirmen',json={'p_firmen':zeilen})
            except DatenbankFehler as e:
                if e.code != 'P0001':
                    raise
                # Eine abgelehnte Zeile darf nie den ganzen Lauf stoppen (Nutzer 16.12.): einzeln schreiben,
                # nur die abgelehnten überspringen; sie zählen im Bericht als Konflikt.
                for z in zeilen:
                    try:
                        _req('POST','rpc/sync_dateifirmen',json={'p_firmen':[z]})
                    except DatenbankFehler as einzel:
                        if einzel.code != 'P0001':
                            raise
                        konflikt.append(z['name'])
                        print(f'Hinweis: Firmenzeile abgelehnt, übersprungen: {kurzfehler(einzel)}')  # Grund ohne Namen
    else:
        _upsert('companies',zeilen,'name')
    return konflikt


def importiere_ausgabe(daten):
    from scraper.rankings import pruefe_ausgabe
    if isinstance(daten,dict) and isinstance(daten.get('liste'),dict) and daten['liste'].get('id')=='epa-patente':
        if 'sichtbarkeit' not in daten.get('ausgabe',{}):
            daten={**daten,'ausgabe':{**daten['ausgabe'],'sichtbarkeit':'admin','freigegeben':True}}
        elif daten['ausgabe']['sichtbarkeit']!='admin':
            raise ValueError('Eingeschränkte Quelle darf nur für Admins importiert werden')
    bekannte, offset = set(), 0
    while True:
        teil = _objektliste(_req('GET', 'companies', params={'select': 'name', 'order': 'name',
                                                           'limit': SEITE, 'offset': offset}), 'Firmenantwort')
        bekannte.update(z['name'] for z in teil)
        offset += len(teil)
        if len(teil) < SEITE:
            break
    zeilen = pruefe_ausgabe(daten, bekannte)
    if not herkunft_da():
        # Migration 014 kennt keine Sichtbarkeit: eingeschränkte Ausgaben nie freigeben.
        for a in zeilen['ranking_ausgaben']:
            if a.pop('sichtbarkeit','angemeldet') == 'admin':
                a['freigegeben'] = False
        for l in zeilen['ranking_listen']:
            l.pop('kategorie',None)
    # Ein REST-Aufruf, eine Datenbanktransaktion: nie halbe Ausgaben sichtbar.
    _req('POST', 'rpc/importiere_ranking_ausgabe', json={'p_daten': zeilen})


def bereinige_ausgaben():
    _req('POST', 'rpc/bereinige_ranking_ausgaben', json={})


def links_fuer_lauf():
    def alle(tabelle, spalten, ordnung):
        zeilen = []
        while True:
            teil = _objektliste(_req('GET', tabelle, params={
                'select': spalten, 'order': ordnung, 'limit': SEITE, 'offset': len(zeilen)}), 'Linksammlung')
            zeilen.extend(teil)
            if len(teil) < SEITE:
                return zeilen
    links = alle('stoebern_links', 'id,titel,url,art,neue_ausgabe_seit', 'id')
    jahre = {}
    for z in alle('ranking_ausgaben', 'liste_id,jahr', 'liste_id,jahr'):
        jahre[z['liste_id']] = max(jahre.get(z['liste_id'], 0), z['jahr'])
    return [{**z, 'letztes_jahr': jahre.get('hand-link-' + str(z['id']))} for z in links]


def schreibe_linksammlung(aenderungen, neue):
    erlaubt = {'id', 'url', 'titel', 'geprueft_am', 'neue_ausgabe_seit', 'neue_ausgabe_jahr'}
    if any(not z.keys() <= erlaubt or type(z.get('id')) is not int for z in aenderungen):
        raise ValueError('Ungültige Linkfelder')
    if any(z.keys() != {'titel', 'url'} for z in neue):
        raise ValueError('Ungültige neue Links')
    _req('POST', 'rpc/aktualisiere_linksammlung', json={'p_aenderungen': aenderungen, 'p_neue': neue})


def setze_link(id, felder):
    if 'id' in felder:
        raise ValueError('Linknummer nicht änderbar')
    schreibe_linksammlung([{'id': id, **felder}], [])


def neuer_stoebern_link(titel, url):
    schreibe_linksammlung([], [{'titel': titel, 'url': url}])


def _schliesse(ids, mit_bewerbung):
    """Stellen schließen; mit Bewerbung (vorher gelesen: _mit_bewerbung) bleiben Text und Sichtbarkeit erhalten."""
    # shortcut: setzt die Spalten der Migrationen 018/036 voraus, sobald Migration 005 da ist (ist live lange so); sonst nur der Text
    mini = MINI_NOTIZ if _spalten_da() else {"text": None}
    for liste, patch in (([i for i in ids if i not in mit_bewerbung],
                          {"status": "geschlossen", "sichtbar": False, **mini}),
                         ([i for i in ids if i in mit_bewerbung], {"status": "geschlossen"})):
        for i in range(0, len(liste), CHUNK):
            _req("PATCH", "jobs", params={"id": _in(liste[i:i + CHUNK])}, json=patch)


def unzugeordnete_offene(seit):
    """Offene Stellen ohne erkanntes Land, erstmals gesehen ab `seit`; behalten wurden sie nur über die Ersatzregeln des Filters."""
    return _alle_zeilen("jobs", {"select": "id,unternehmen,titel,ort,text,abschnitte", "status": "eq.offen", "land": "eq.",
                                 "remote": "eq.false", "erstmals_gesehen": "gte." + seit, "order": "id"})


def ohne_land():
    """Offene Stellen ohne erkanntes Land; dazu alle mit „United States“/„USA“ im Ort (Namensvettern wie Hanover galten bis 30.12.2026 als Deutschland)."""
    return _alle_zeilen("jobs", {"select": "id,unternehmen,titel,ort,land,url,remote,text,abschnitte", "status": "eq.offen", "order": "id",
                                 "or": '(land.eq."",land.is.null,ort.ilike.*United States*,ort.ilike.*USA*)'})


def schliesse_ausland(firma, ids, heute):
    """Zu Unrecht behaltene Auslandsstellen schließen (mit Bewerbung bleiben sie erhalten) und ihre Seiten als verworfen merken."""
    _schliesse(ids, _mit_bewerbung(ids))
    if verworfene_da():
        merke_verworfene(firma, [i[len(firma) + 1:] for i in ids], heute)


def schliesse_verstummte(heute, tage=14):
    """Firmen, von denen seit `tage` Tagen keine offene Stelle bestätigt wurde (gesperrt, nicht erreichbar, nicht mehr
    abgerufen): ihre offenen Stellen schließen. Wieder lesbare Firmen öffnen sie über schreibe(). Gibt (Firmen, Stellen) zurück."""
    grenze = (date.fromisoformat(heute) - timedelta(days=tage)).isoformat()
    je_firma = {}
    for z in _alle_zeilen("jobs", {"select": "id,unternehmen", "status": "eq.offen", "zuletzt_gesehen": "lte." + grenze, "order": "id"}):
        je_firma.setdefault(z["unternehmen"], []).append(z["id"])
    stumm = [f for f in je_firma if not _req("GET", "jobs", params={
        "select": "id", "unternehmen": "eq." + f, "status": "eq.offen", "zuletzt_gesehen": "gt." + grenze, "limit": 1})]
    ids = [i for f in stumm for i in je_firma[f]]
    _schliesse(ids, _mit_bewerbung(ids))
    return len(stumm), len(ids)


def schreibe(firma, neue, heute, unveraendert=(), schliessen=True):
    """Gibt (Anzahl neuer, Anzahl geschlossener Stellen) zurueck. `unveraendert`: ext_ids, nur zuletzt_gesehen wird gesetzt.
    `schliessen=False`: nicht gesehene Stellen bleiben offen (Lauf hat Einzelstellen übersprungen)."""
    alt = _bestand(firma)
    zeilen, neue_spalten = [], _spalten_da()
    mit_deutsch = neue_spalten and deutsch_spalte_da()
    mit_arbeitsorten = any('arbeitsorte' in n for n in neue) and arbeitsorte_spalte_da()
    for n in neue:
        id_ = f"{firma}:{n['ext_id']}"
        sbr = n.get("steckbrief")
        if not mit_deutsch and isinstance(sbr, dict):
            # Ohne Spalte (Migration 013) kein steckbrief.deutsch speichern: sonst übersieht das Nachrüsten die Stelle später
            sbr = {k: v for k, v in sbr.items() if k != "deutsch"}
        zeilen.append({
            "id": id_, "unternehmen": firma,
            **{k: n[k] for k in ("titel", "ort", "staedte", "remote", "arbeitsmodell", "vertragsart", "abteilung",
                                 "erfahrungslevel", "url", "beschreibung_kurz")},
            # Text nur ohne Abschnitte speichern (sonst doppelt); ohne Abschnitt-Spalte (Migration 005) bleibt er erhalten.
            "text": None if neue_spalten and n.get("abschnitte") else (n["text"] or None),
            "text_hash": hashlib.sha256(n["text"].encode("utf-8")).hexdigest(),
            "erstmals_gesehen": alt[id_]["erstmals_gesehen"] if id_ in alt else heute,
            "zuletzt_gesehen": heute, "status": "offen",
            # Ausgeblendete offene Stellen (KI „Studium: nein“, Titelliste) bleiben ausgeblendet, solange der Titel gleich ist
            # (Titel-Vorprüfung und KI lesen Ausgeblendete nicht); neuer Titel oder wieder geöffnet → sichtbar.
            "sichtbar": not (id_ in alt and alt[id_]["status"] == "offen" and alt[id_].get("sichtbar") is False
                             and alt[id_].get("titel") == n["titel"]),
            **({"abschnitte": n.get("abschnitte"), "land": n.get("land", ""),
                                                  "steckbrief": sbr} if neue_spalten else {}),
            **({"deutsch_stufe": rang((sbr or {}).get("deutsch"))} if mit_deutsch else {}),
            **({'arbeitsorte': n.get('arbeitsorte', [])} if mit_arbeitsorten else {}),  # Sammel-Upsert: gleiche Felder je Zeile
        })
        if (alt.get(id_) or {}).get("gekuerzt_am"):  # vom Platzwart gekürzt: Text bleibt leer, text_hash bleibt neu
            zeilen[-1].update(text=None, abschnitte=None)
    gesehen = {z["id"] for z in zeilen}
    # Ort geändert: entfernung_km leeren, damit _entfernung_nachruesten (liest nur is.null) neu rechnet (Final-Review M1).
    # Eigener PATCH statt Feld im Upsert: der Sammel-Upsert braucht gleiche Felder je Zeile.
    umgezogen = [z["id"] for z in zeilen if z["id"] in alt
                 and any(k in z and z[k] != alt[z["id"]].get(k) for k in ORT_FELDER)] if rollieren_da() else []
    unv = [i for i in (f"{firma}:{e}" for e in unveraendert) if i in alt]
    gesehen_alle = gesehen | set(unv)
    fehlend = [i for i, z in alt.items() if schliessen and z["status"] == "offen" and i not in gesehen_alle]
    mit_bewerbung = _mit_bewerbung(fehlend)
    # Erst nach allen kritischen Schutzlesungen schreiben; keine HTTP-Transaktion behaupten.
    _upsert("jobs", zeilen, "id")
    for i in range(0, len(unv), CHUNK):
        _req("PATCH", "jobs", params={"id": _in(unv[i:i + CHUNK])}, json={"zuletzt_gesehen": heute})
    for i in range(0, len(umgezogen), CHUNK):
        _req("PATCH", "jobs", params={"id": _in(umgezogen[i:i + CHUNK])}, json={"entfernung_km": None})
    _schliesse(fehlend, mit_bewerbung)
    return sum(1 for i in gesehen if i not in alt), len(fehlend)


JE_KONTO = 5  # Q307: höchstens so viele Einträge je weiterem Konto und Nacht


def _gerecht(params, limit):
    """Admin-Konten zuerst, dann höchstens JE_KONTO je weiterem Konto: Markierungen setzt jedes Konto selbst,
    deshalb darf keines die anderen verdrängen (Sicherheitsprüfung 2026-11-25, Befund 6)."""
    admins = [a['user_id'] for a in admin_ids()]
    eigene = _req('GET', 'applications', params={**params, 'owner_id': _in(admins), 'limit': limit}) if admins else []
    aus, je, voll, gesehen = list(eigene)[:limit], {}, set(admins), set()
    for _ in range(20):  # jede volle Runde macht mind. ein Konto „voll“; 20 Runden als harte Grenze
        if len(aus) >= limit:
            break
        andere = _req('GET', 'applications', params={**params, **({'owner_id': 'not.' + _in(sorted(voll))} if voll else {}), 'limit': 500})
        for z in andere:
            o = z.get('owner_id')
            if len(aus) >= limit or z['id'] in gesehen or o in voll:
                continue
            gesehen.add(z['id'])
            aus.append(z)
            je[o] = je.get(o, 0) + 1
            if je[o] >= JE_KONTO:
                voll.add(o)  # in der nächsten Abfrage ausgeschlossen: viele alte Einträge eines Kontos verdrängen niemanden
        if len(andere) < 500:
            break
    return aus


def bewerbungen_zum_nachruesten(limit=50):
    """Bewerbungen aus Firmenseiten (Link-Schnellstart). Ohne Migration 012 antwortet PostgREST mit 400: dann nichts."""
    try:
        return _gerecht({"select": "id,owner_id,link,firma", "nachruesten": "eq.true", "order": "erstellt_am,id"}, limit)
    except RuntimeError as e:
        if ": 400 " not in str(e):
            raise
        print("Hinweis: Migration 012 offen, Nachrüsten übersprungen.")
        return []


def fuelle_leere(app_id, felder):
    """Nur leere Felder füllen (je Feld mit Filter is.null): was der Nutzer eingetragen hat, bleibt unberührt."""
    for k, v in felder.items():
        if v:
            _req("PATCH", "applications", params={"id": f"eq.{app_id}", k: "is.null"}, json={k: v})


def setze_nachgeruestet(app_id, patch):
    _req("PATCH", "applications", params={"id": f"eq.{app_id}"}, json={**patch, "nachruesten": False})


_ORIGINAL_FELDER = ('id,owner_id,geaendert_am,firma,titel,standort,link,portal_link,job_id,'
                    'original_suche,original_wahl,original_vorschlaege')


def bewerbungen_original_offen(limit=20):
    try:
        return _gerecht({'select': _ORIGINAL_FELDER, 'original_suche': 'eq.offen', 'job_id': 'is.null',
                         'order': 'erstellt_am,id'}, min(20, max(0, limit)))
    except RuntimeError as exc:
        if ': 400 ' not in str(exc) or not any(code in str(exc) for code in ('42703', 'PGRST204')):
            raise
        print('Hinweis: Migration 020 offen, Original-Suche übersprungen.')
        return []


def bewerbung_original(app_id, owner):
    rows = _req('GET', 'applications', params={'select': _ORIGINAL_FELDER, 'id': 'eq.'+app_id,
                    'owner_id': 'eq.'+owner, 'limit': 1})
    return rows[0] if rows else None


def setze_original(app_id, patch, owner, stand):
    return _req('POST', 'rpc/setze_original', json={'p_id': app_id, 'p_owner': owner,
                'p_stand': stand, 'p_patch': patch})


def speichere_lauf(bericht, lauf_id=None):
    """Ohne lauf_id neue Zeile (Rückgabe: ihre id); mit lauf_id dieselbe Zeile ergänzen (PATCH per id, kein Schema nötig)."""
    if lauf_id is not None:
        _req("PATCH", "laeufe", params={"id": f"eq.{lauf_id}"}, json={"bericht": bericht})
        return lauf_id
    zeilen = _req("POST", "laeufe", headers={"Prefer": "return=representation"}, json={"datum": bericht["stand"], "bericht": bericht})
    return zeilen[0]["id"]


def letzte_laeufe(n=7):
    if type(n) is not int or not 1 <= n <= 100:
        raise ValueError('Ungültige Laufanzahl')
    rows = _objektliste(_req('GET', 'laeufe', params={'select':'datum,bericht', 'order':'datum.desc,id.desc', 'limit':n}), 'Laufantwort')
    result=[]
    for r in rows:
        if not isinstance(r.get('bericht'),dict):
            raise ValueError('Ungültiger Laufbericht')
        result.append({**r['bericht'],'stand':r['datum']})
    return result


def ergaenze_lauf(datum, felder):
    date.fromisoformat(datum)
    if not isinstance(felder,dict) or 'stand' in felder or 'firmen' in felder:
        raise ValueError('Ungültige Ergänzung')
    rows = _objektliste(_req('GET','laeufe',params={'select':'datum,bericht','datum':'eq.'+datum,'limit':1}), 'Laufantwort')
    if not rows or not isinstance(rows[0].get('bericht'),dict):
        raise ValueError('Lauf zum Ergänzen fehlt')
    _req('PATCH','laeufe',params={'datum':'eq.'+datum},json={'bericht':{**rows[0]['bericht'],**felder}})


def _alle_zeilen(tabelle, params):
    """Alle Zeilen, seitenweise. Nach id sortiert geht es hinter der letzten id weiter: mit offset sortiert Postgres je Seite
    die ganze Tabelle (30.12.2026: 37 s statt 0,9 s, KI-Auswertung ausgefallen) und überspringt Zeilen, wenn vorne welche wegfallen."""
    nach_id = params.get('order')=='id' and 'id' not in params and not {'id','*'}.isdisjoint(params['select'].split(','))
    result=[]
    while True:
        ab={'id':f"gt.{result[-1]['id']}"} if nach_id and result else {'offset':len(result)}
        teil=_objektliste(_req('GET',tabelle,params={**params,**ab,'limit':SEITE}), 'Datenantwort')
        result.extend(teil)
        if len(teil)<SEITE:
            return result


def gemerkte_job_ids():
    """Stellen, die irgendein Konto gemerkt hat: beim Nachholen alter Auswertungen zuerst (Q122). Nur Kennungen."""
    return {a["job_id"] for a in _alle_zeilen("applications", {"select": "job_id", "status": "eq.gemerkt",
                                                                 "job_id": "not.is.null", "order": "id"})}


def filter_stellen(spalten):
    """Offene, sichtbare Stellen mit allem, was filterwerte/dubletten/schaetze brauchen, und den gespeicherten
    Filterspalten zum Vergleich (Migration 033). Ausgeblendete zählen nirgends mit, auch nicht als Dublette.
    shortcut: liest jede Nacht alle Anzeigentexte (wie anforderungen_stellen); Upgrade: Prüfsummen-Spalte, wenn der Datenverkehr knapp wird."""
    return _alle_zeilen("jobs", {"select": ",".join(("id,unternehmen,titel,status,erstmals_gesehen,staedte,remote,"
                                                      "erfahrungslevel,land,steckbrief,ki,text,abschnitte", *spalten)),
                                 "status": "eq.offen", "sichtbar": "eq.true", "order": "id"})


def geschlossene_notizen(heute, tage=180):
    """Geschlossene Stellen (auch Mini-Notizen) der letzten `tage` für den Ghost-Grund wieder_neu;
    geschlossen_am = zuletzt gesehen (am Tag danach war die Anzeige weg)."""
    ab = (date.fromisoformat(heute) - timedelta(days=tage)).isoformat()
    return _alle_zeilen("jobs", {"select": "id,unternehmen,titel,geschlossen_am:zuletzt_gesehen", "status": "eq.geschlossen",
                                 "zuletzt_gesehen": f"gte.{ab}", "order": "id"})


def firmen_werte():
    return _alle_zeilen("companies", {"select": "name,wikidata_id,eigentuemer,geschaeftsmodell", "order": "name"})


def schreibe_werte(tabelle, schluessel, patches, stopp=lambda: False):
    """patches: Schlüsselwert -> nur die geänderten Spalten; gleiche Änderungen gehen gebündelt in einen PATCH. Lehnt die
    Datenbank ein Bündel ab (4xx, z. B. Prüfregel aus 033), folgen seine Zeilen einzeln; eine abgelehnte Zeile wird gezählt
    und übersprungen, sonst blockierte sie jede Nacht alle späteren. Netz-, Server-, Zugangs- und Limitfehler brechen ab.
    Meldet stopp() die Frist, bleibt der Rest für den nächsten Lauf. Gibt die Zahl geschriebener Zeilen zurück."""
    gruppen = {}
    for wert, patch in patches.items():
        gruppen.setdefault(json.dumps(patch, sort_keys=True), (patch, []))[1].append(wert)
    buendel = [(patch, werte[i:i + CHUNK]) for patch, werte in gruppen.values() for i in range(0, len(werte), CHUNK)]
    geschrieben = abgelehnt = 0
    while buendel and not stopp():
        patch, werte = buendel.pop(0)
        try:
            _req("PATCH", tabelle, params={schluessel: _in(werte) if len(werte) > 1 else f"eq.{werte[0]}"}, json=patch)
            geschrieben += len(werte)
        except DatenbankFehler as e:
            if not (e.status and 400 <= e.status < 500) or e.status in (401, 403, 429):
                raise
            if len(werte) > 1:
                buendel += [(patch, [wert]) for wert in werte]
            else:
                abgelehnt += 1
    if abgelehnt:  # nur die Anzahl: Firmennamen gehören nicht ins öffentliche Protokoll
        print(f"Hinweis: {abgelehnt} Zeilen in {tabelle} von der Datenbank abgelehnt, übrige geschrieben.")
    return geschrieben


def admin_ids():
    return _alle_zeilen('admins',{'select':'user_id,telegram_chat_id','order':'user_id'})


def erinnerungs_daten(owner):
    """(Einstellung oder None, offene Bewerbungen mit Verlauf) dieses Admins; None, wenn Migration 032 fehlt."""
    try:
        apps=_alle_zeilen('applications',{'select':'id,firma,titel,status,beworben_am,nachfass_erledigt_am,angebot_antwort_bis',
                                          'owner_id':'eq.'+owner,'status':'in.(beworben,angebot)','order':'id'})
        zeilen=_alle_zeilen('erinnerung_einstellungen',{'select':'nachfass_an,nachfass_tage','owner_id':'eq.'+owner,'order':'owner_id'})
        events=_alle_zeilen('application_events',{'select':'application_id,datum,neuer_status','owner_id':'eq.'+owner,
                                                  'neuer_status':'eq.beworben','order':'id'})
    except DatenbankFehler as e:
        if e.code in ('42703','PGRST204','42P01','PGRST205'):
            return None
        raise
    for a in apps:
        a['ereignisse']=[z for z in events if z['application_id']==a['id']]
    return (zeilen[0] if zeilen else None),apps


def digest_fenster(owner, initial):
    date.fromisoformat(initial)
    result=_req('POST','rpc/digest_fenster',json={'p_owner':owner,'p_initial':initial})
    if not isinstance(result,dict) or not isinstance(result.get('gesendet_ids'),list) or not all(isinstance(i,str) for i in result['gesendet_ids']):
        raise ValueError('Ungültiges Digest-Fenster')
    date.fromisoformat(result['ab'])
    return result


def digest_erfolg(owner, ids, ab):
    date.fromisoformat(ab)
    if not isinstance(ids,list) or not all(isinstance(i,str) and i for i in ids):
        raise ValueError('Ungültige Digest-Zuordnung')
    if _req('POST','rpc/digest_erfolg',json={'p_owner':owner,'p_ids':ids,'p_ab':ab}) is not True:
        raise ValueError('Digest-Versand wurde nicht gespeichert')


def neue_stellen_seit(datum):
    date.fromisoformat(datum)
    return _alle_zeilen('jobs',{'select':'id,unternehmen,titel,ki_version,dublette_von','status':'eq.offen','sichtbar':'eq.true',
                               'erstmals_gesehen':'gt.'+datum,'order':'id'})


def wunsch_und_stichwoerter(owner):
    wunsch=_alle_zeilen('wunschfirmen',{'select':'unternehmen','owner_id':'eq.'+owner,'order':'unternehmen'})
    woerter=_alle_zeilen('abgleich_stichwoerter',{'select':'begriff','owner_id':'eq.'+owner,'order':'id'})
    return {z['unternehmen'] for z in wunsch},[z['begriff'] for z in woerter]


def sichtbare_firmen(owner):
    firmen=_alle_zeilen('companies',{'select':'name','fuer_alle':'eq.true','aktiv':'eq.true','order':'name'})
    eigene=_alle_zeilen('firmen_sichtbar',{'select':'unternehmen','owner_id':'eq.'+owner,'order':'unternehmen'})
    return {z['name'] for z in firmen}|{z['unternehmen'] for z in eigene}


def speichere_firmen_gesundheit(datum, rows):
    date.fromisoformat(datum)
    berichte=[]
    for r in rows:
        if not isinstance(r,dict) or not isinstance(r.get('name'),str) or not r['name'].strip():
            raise ValueError('Ungültiger Firmenbericht')
        z={'name':r['name'], 'fehler':str(r.get('fehler') or '')[:1000]}
        for k in ('gefunden','gefiltert','neu','geschlossen'):
            wert=r.get(k,0)
            if type(wert) is not int or wert<0:
                raise ValueError('Ungültige Firmenzahl')
            z[k]=wert
        z['uebersprungen']={k:v for k,v in (r.get('uebersprungen') or {}).items()
                           if k in {'ohne Titel','ohne URL','ungültige ID','doppelte ID','kein Objekt','ungültige Markierung','unbekannte ID'}
                           and type(v) is int and v>=0}
        berichte.append(z)
    _req('POST','rpc/speichere_firmen_gesundheit',json={'p_datum':datum,'p_berichte':berichte})


def lade_firmen_gesundheit(datum=None):
    params={'select':'datum,bericht','order':'datum.desc,unternehmen'}
    if datum is not None:
        date.fromisoformat(datum)
        params['datum']='eq.'+datum
    else:
        params['datum']='gte.'+(date.today()-timedelta(days=7)).isoformat()
    return _alle_zeilen('firmen_gesundheit',params)


def snapshot_nachruesten():
    """Einmal pro Lauf: Bewerbungen ohne gegliederten Snapshot bekommen ihn aus der Stelle. Darf den Lauf nie scheitern lassen."""
    try:
        n = _req("POST", "rpc/snapshot_nachruesten", json={})
        print(f"Snapshots nachgerüstet: {n}")
    except RuntimeError as e:
        if ": 404 " in str(e) or "PGRST202" in str(e):
            print("Hinweis: snapshot_nachruesten fehlt (Migration 005 offen), übersprungen.")
        else:
            print(f"Hinweis: snapshot_nachruesten fehlgeschlagen: {kurzfehler(e)}")
    except Exception as e:  # Netzwerk o. Ä.: Lauf geht trotzdem weiter
        print(f"Hinweis: snapshot_nachruesten fehlgeschlagen: {kurzfehler(e)}")


_arbeitsorte = None  # None = noch nicht geprueft (run.lauf setzt es pro Lauf zurueck)


def arbeitsorte_spalte_da():
    """Einmal pro Lauf: gibt es jobs.arbeitsorte schon (Migration 036)?"""
    global _arbeitsorte
    if _arbeitsorte is None:
        try:
            _req('GET', 'jobs', params={'select': 'arbeitsorte', 'limit': 0})
            _arbeitsorte = True
        except DatenbankFehler as e:
            if e.code not in ('42703', 'PGRST204'):
                raise
            _arbeitsorte = False
    return _arbeitsorte


_rollieren = None


def rollieren_da():
    """Einmal pro Lauf: gibt es jobs.gekuerzt_am / entfernung_km schon (Migration 056)?"""
    global _rollieren
    if _rollieren is None:
        try:
            _req('GET', 'jobs', params={'select': 'gekuerzt_am', 'limit': 0})
            _rollieren = True
        except DatenbankFehler as e:
            if e.code not in ('42703', 'PGRST204'):
                raise
            _rollieren = False
    return _rollieren


def platzwart(weiter):
    """Platzwart (Migration 056): kürzt bei Platznot den Text der am weitesten entfernten Stellen; Antwort als dict."""
    return _req('POST', 'rpc/platzwart', json={'p_weiter': weiter})


def ortsverzeichnis():
    return {z['ort']: (z['lat'], z['lon']) for z in _alle_zeilen('ortsverzeichnis', {'select': 'ort,lat,lon', 'order': 'ort'})}


def ohne_entfernung():
    return _alle_zeilen('jobs', {'select': 'id,ort,staedte,arbeitsorte', 'status': 'eq.offen', 'entfernung_km': 'is.null', 'order': 'id'})


def setze_entfernungen(je_km):
    """{km: [ids]} → ein PATCH je km-Wert und CHUNK ids; Anzahl der Stellen."""
    for km, ids in je_km.items():
        for i in range(0, len(ids), CHUNK):
            _req('PATCH', 'jobs', params={'id': _in(ids[i:i + CHUNK])}, json={'entfernung_km': km})
    return sum(len(ids) for ids in je_km.values())


def pendel_daten():
    try:
        _req('GET', 'pendelzeiten', params={'select': 'stadt,eingaben_hash', 'limit': 0})
        starts = _alle_zeilen('pendel_start', {'select': '*', 'order': 'owner_id'})
        if not starts:
            return {k: [] for k in ('starts', 'jobs', 'firmen', 'sichtbarkeit', 'standorte', 'suchen', 'zeiten')}
        jobs = _alle_zeilen('jobs', {'select': 'id,unternehmen,ort,staedte,remote,url,arbeitsorte',
                                    'status': 'eq.offen', 'sichtbar': 'eq.true', 'order': 'id'})
    except DatenbankFehler as e:
        if e.code in ('42703', 'PGRST204', '42P01', 'PGRST205'):
            return None
        raise
    return {'starts': starts, 'jobs': jobs,
        'firmen': _alle_zeilen('companies', {'select': 'name,careers_url,fuer_alle,aktiv', 'aktiv': 'eq.true', 'order': 'name'}),
        'sichtbarkeit': _alle_zeilen('firmen_sichtbar', {'select': 'owner_id,unternehmen', 'order': 'owner_id,unternehmen'}),
        'standorte': _alle_zeilen('firmen_standorte', {'select': '*', 'order': 'id'}),
        'suchen': _alle_zeilen('firmen_standort_suche', {'select': '*', 'order': 'firma,stadt'}),
        'zeiten': _alle_zeilen('pendelzeiten', {'select': '*', 'order': 'owner_id,job_id'})}


def schreibe_haltestellen(zeilen):
    alt = {z['id'] for z in _alle_zeilen('pendel_haltestellen', {'select': 'id', 'order': 'id'})}
    _upsert('pendel_haltestellen', zeilen, 'id')
    weg = sorted(alt - {z['id'] for z in zeilen})
    for i in range(0, len(weg), CHUNK):
        _req('DELETE', 'pendel_haltestellen', params={'id': _in(weg[i:i + CHUNK])})


def pendel_start_ids():
    return {z['haltestelle_id'] for z in _alle_zeilen('pendel_start', {'select': 'haltestelle_id', 'order': 'haltestelle_id'})}


def pendel_haltestellen_da():
    return bool(_objektliste(_req('GET', 'pendel_haltestellen', params={'select': 'id', 'limit': 1}), 'Haltestellenantwort'))


def speichere_pendel_standort(zeile):
    rows = _objektliste(_req('POST', 'firmen_standorte', params={'on_conflict': 'firma,stadt,adresse'}, json=zeile,
        headers={'Prefer': 'resolution=ignore-duplicates,return=representation'}), 'Standortantwort')
    if not rows:
        rows = _objektliste(_req('GET', 'firmen_standorte', params={
            'select': '*', **{k: 'eq.' + zeile[k] for k in ('firma', 'stadt', 'adresse')}, 'limit': 1}), 'Standortantwort')
    if len(rows) != 1 or 'id' not in rows[0]:
        raise ValueError('Standort wurde nicht gespeichert')
    return rows[0]


def verorte_hand_standort(standort, lat, lon, tag):
    rows = _objektliste(_req('PATCH', 'firmen_standorte', params={
        'id': 'eq.' + str(standort['id']), 'quelle': 'eq.hand', 'lat': 'is.null', 'lon': 'is.null',
        **{k: 'eq.' + standort[k] for k in ('firma', 'stadt', 'adresse')}},
        json={'lat': lat, 'lon': lon, 'gefunden_am': tag}, headers={'Prefer': 'return=representation'}), 'Handstandortantwort')
    return rows[0] if rows else None


def speichere_pendel_suche(firma, stadt, ergebnis, tag):
    _upsert('firmen_standort_suche', [{'firma': firma, 'stadt': stadt, 'versucht_am': tag, 'ergebnis': ergebnis}], 'firma,stadt')


def loesche_pendelzeiten(owner, ids):
    for i in range(0, len(ids), CHUNK):
        _req('DELETE', 'pendelzeiten', params={'owner_id': 'eq.' + owner, 'job_id': _in(ids[i:i + CHUNK])})


def speichere_pendelzeiten(owner, start, standorte, zeilen):
    antwort = _req('POST', 'rpc/speichere_pendelzeiten', json={
        'p_owner': owner, 'p_start': start, 'p_standorte': standorte, 'p_zeilen': zeilen})
    if type(antwort) is not bool:
        raise ValueError('Ungültige Pendelantwort')
    return antwort
