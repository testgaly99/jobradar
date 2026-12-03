"""Darf der nächtliche Einrichtungsvorschlag ohne Nutzer übernommen werden? (Q411, ersetzt Q299 teilweise)

Nur reine Datenänderungen; Jobportale, unlesbare Firmenliste und starke Einbrüche halten den Vorschlag
für den Nutzer offen. Falsche Tochterfirmen erkennt das nicht: dafür die wöchentliche Claude-Stichprobe.
"""
import csv
import io
import subprocess
import sys
from urllib.parse import urlsplit

from scraper.http import ist_portal

ERLAUBT = {'data/companies.csv', 'data/einrichtung_stand.json', 'data/karriereseite_nicht_gefunden.md'}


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
        for url in (f.get('careers_url'), f.get('ats_id')):
            host = urlsplit(url or '').hostname
            if host and ist_portal(host):
                g.append(f'Jobportal bei {f["name"]}: {host}')
    return g


def _git(*args):
    return subprocess.run(['git', *args], check=True, capture_output=True, text=True, encoding='utf-8').stdout


def main(basis='origin/main'):
    geaendert = [z for z in _git('diff', '--name-only', f'{basis}...HEAD').splitlines() if z]
    alt = list(csv.DictReader(io.StringIO(_git('show', f'{basis}:data/companies.csv'))))
    with open('data/companies.csv', encoding='utf-8-sig', newline='') as d:
        neu = list(csv.DictReader(d))
    g = gruende(geaendert, alt, neu)
    for grund in g:
        print('Nicht automatisch übernommen:', grund)
    return 1 if g else 0


if __name__ == '__main__':
    sys.exit(main(*sys.argv[1:]))
