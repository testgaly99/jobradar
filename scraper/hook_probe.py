"""Live-Probe Hook „Before User Created“ (Design erlaubte Adressen, P1/P2 = STATUS P76–P80). Nur per Knopf auf Actions.

Legt höchstens Wegwerf-Konten @example.com an und löscht sie sofort wieder; Ausgabe ohne Adressen und Schlüssel.
"""
import os
import secrets
import sys

import requests

ABLEHNUNG = 'Diese Adresse ist nicht freigeschaltet.'  # Text aus supabase/migrations/039_erlaubte_adressen.sql


def _json(r):
    try:
        daten = r.json()
    except ValueError:
        return {}
    return daten if isinstance(daten, dict) else {}


def _wegwerf():
    return f'hook-probe-{secrets.token_hex(6)}@example.com', secrets.token_urlsafe(18)


def pruefe(url, key, post=requests.post, delete=requests.delete):
    """Gibt die Liste der Fehler zurück (leer = Hook arbeitet wie geplant)."""
    h = {'apikey': key, 'Authorization': f'Bearer {key}'}
    fehler = []

    def loeschen(uid):
        d = delete(f'{url}/auth/v1/admin/users/{uid}', headers=h, timeout=30)
        print(f'  Wegwerf-Konto gelöscht: HTTP {d.status_code}')
        return d.ok

    # P2: Eine Registrierung mit nicht erlaubter Adresse muss der Hook selbst ablehnen.
    email, pw = _wegwerf()
    r = post(f'{url}/auth/v1/signup', headers=h, json={'email': email, 'password': pw}, timeout=30)
    b = _json(r)
    print(f'P2 Registrierung nicht erlaubte Adresse: HTTP {r.status_code}, '
          f'Code {b.get("error_code") or b.get("code")}, Text {b.get("msg") or b.get("message")}')
    if r.ok:
        fehler.append('P2: Registrierung wurde nicht abgelehnt')
        uid = b.get('id') or (b.get('user') or {}).get('id')
        if uid and not loeschen(uid):
            fehler.append('P2: durchgelassenes Konto nicht gelöscht, bitte im Dashboard entfernen')
    elif ABLEHNUNG not in str(b):
        fehler.append('P2: abgelehnt, aber nicht mit dem Text des Hooks')

    # P1: Die Admin-Anlage (Wegwerf-Konten der Live-Tests) löst den Hook nicht aus.
    email, pw = _wegwerf()
    r = post(f'{url}/auth/v1/admin/users', headers=h,
             json={'email': email, 'password': pw, 'email_confirm': True}, timeout=30)
    print(f'P1 Admin-Anlage Wegwerf-Konto: HTTP {r.status_code}')
    if not r.ok:
        fehler.append('P1: Admin-Anlage abgelehnt')
    elif not loeschen(_json(r).get('id')):
        fehler.append('P1: Wegwerf-Konto nicht gelöscht, bitte im Dashboard entfernen')
    return fehler


def main():
    fehler = pruefe(os.environ['SUPABASE_URL'].rstrip('/'), os.environ['SUPABASE_SERVICE_KEY'])
    for f in fehler:
        print('FEHLER', f)
    print('Hook-Probe bestanden' if not fehler else 'Hook-Probe nicht bestanden')
    sys.exit(1 if fehler else 0)


if __name__ == '__main__':
    main()
