"""Darf der nächtliche Einrichtungsvorschlag ohne Nutzer übernommen werden? (Q411, ersetzt Q299 teilweise)

Nur reine Datenänderungen; Jobportale, unlesbare Firmenliste und starke Einbrüche halten den Vorschlag
für den Nutzer offen. Falsche Tochterfirmen erkennt das nicht: dafür die wöchentliche Claude-Stichprobe.
"""
import csv
import io
import ipaddress
import re
import subprocess
import sys
from urllib.parse import urlsplit

from scraper.http import _adresse, ist_portal

ERLAUBT = {'data/companies.csv', 'data/einrichtung_stand.json', 'data/karriereseite_nicht_gefunden.md'}


def _oeffentliche_adresse(url):
    # Ohne DNS-Abruf: die tatsächliche öffentliche Ziel-IP wird beim HTTP-Zugang geprüft.
    try:
        norm, _ = _adresse(url)
        teile = urlsplit(norm)
        if teile.scheme != 'https' or teile.port not in (None, 443) or ist_portal(teile.hostname):
            return False
        host = teile.hostname.rstrip('.')
        try:
            ip = ipaddress.ip_address(host)
        except ValueError:
            return ('.' in host and re.fullmatch(r'[a-z0-9.-]+', host) is not None
                    and re.fullmatch(r'[a-z][a-z0-9-]*', host.rsplit('.', 1)[1]) is not None
                    and not host.endswith(('.local', '.localhost', '.internal', '.lan', '.home')))
        return ip.is_global and not ip.is_reserved and not ip.is_multicast
    except (ValueError, TypeError, UnicodeError):
        return False


def _ats_erlaubt(firma):
    typ, kennung = firma.get('ats_typ'), firma.get('ats_id', '')
    if typ in {'ashby', 'greenhouse', 'personio'}:
        return isinstance(kennung, str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,199}', kennung) is not None
    if typ == 'recruitee':
        return isinstance(kennung, str) and re.fullmatch(r'[A-Za-z0-9.-]+', kennung) is not None and _oeffentliche_adresse('https://' + kennung)
    return typ in {'sitemap', 'liste', 'phenom'} and _oeffentliche_adresse(kennung)


def gruende(geaendert, alt, neu):
    """Liste der Gründe gegen eine automatische Übernahme; leer = übernehmen."""
    g = []
    fremd = sorted(set(geaendert) - ERLAUBT)
    if fremd:
        g.append('Andere Dateien geändert: ' + ', '.join(fremd))
    namen = [f.get('name', '').strip() for f in neu]
    if not neu or '' in namen or len(set(namen)) != len(namen):
        g.append('Firmenliste leer oder mit leeren/doppelten Namen')
    aktiv = lambda fs: sum(f.get('aktiv') == 'ja' for f in fs)
    if aktiv(neu) < 0.9 * aktiv(alt):
        g.append(f'Aktive Firmen fallen von {aktiv(alt)} auf {aktiv(neu)}')
    for f in neu:
        if f.get('aktiv') != 'ja':
            continue
        if not _oeffentliche_adresse(f.get('careers_url')) or not _ats_erlaubt(f):
            g.append('Ungültige oder nicht öffentliche Karriere-/ATS-Adresse')
    return g


def _git(*args, kandidat='.'):
    return subprocess.run(['git', *args], cwd=kandidat, check=True, capture_output=True, text=True, encoding='utf-8').stdout


def main(basis='origin/main', kandidat='.', kopf='HEAD'):
    geaendert = [z for z in _git('diff', '--name-only', '--no-renames', '-z', basis, kopf, kandidat=kandidat).split('\0') if z]
    for pfad in geaendert:
        if pfad not in ERLAUBT:
            print('Nicht automatisch übernommen: andere Dateien geändert')
            return 1
        baum = _git('ls-tree', '-z', kopf, '--', pfad, kandidat=kandidat).removesuffix('\0')
        if not baum.startswith('100644 blob ') or baum.partition('\t')[2] != pfad:
            print('Nicht automatisch übernommen: Datendatei fehlt oder ist keine normale Datei')
            return 1
    alt = list(csv.DictReader(io.StringIO(_git('show', f'{basis}:data/companies.csv', kandidat=kandidat))))
    neu = list(csv.DictReader(io.StringIO(_git('show', f'{kopf}:data/companies.csv', kandidat=kandidat).lstrip('\ufeff'))))
    g = gruende(geaendert, alt, neu)
    for grund in g:
        print('Nicht automatisch übernommen:', grund)
    return 1 if g else 0


if __name__ == '__main__':
    sys.exit(main(*sys.argv[1:]))
