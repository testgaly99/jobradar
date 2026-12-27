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

KORREKTUREN = 'data/firmen_korrekturen.csv'  # nur vom Mandantenlisten-Lauf (Q663): angehängte, geprüfte Zeilen
ERLAUBT = {'data/companies.csv', 'data/einrichtung_stand.json', 'data/karriereseite_nicht_gefunden.md'}  # Einrichtung (einrichtung.yml prüft dieselben Pfade)
ERLAUBT_ALLE = ERLAUBT | {KORREKTUREN}
KORREKTUR_FELDER = {'careers_url', 'ats_typ', 'ats_id', 'website'}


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
    if typ in {'ashby', 'greenhouse', 'lever', 'personio'}:
        return isinstance(kennung, str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,199}', kennung) is not None
    if typ == 'recruitee':
        return isinstance(kennung, str) and re.fullmatch(r'[A-Za-z0-9.-]+', kennung) is not None and _oeffentliche_adresse('https://' + kennung)
    return typ in {'sitemap', 'liste', 'phenom', 'eightfold'} and _oeffentliche_adresse(kennung)


def korrektur_gruende(alt, neu, namen):
    """Gründe gegen geänderte Korrekturzeilen (alt/neu = Dateitext): nur angehängte, gültige Zeilen bekannter Firmen."""
    g = []
    zeilen = lambda text: list(csv.reader(io.StringIO((text or '').lstrip(chr(0xfeff)))))
    a, n = zeilen(alt), zeilen(neu)
    ab = max(len(a), 1)  # fehlte die Datei, zählt die Kopfzeile nicht als angehängt
    if n[:len(a)] != a or len(n) <= ab or n[0] != ['name', 'feld', 'wert', 'quelle']:
        return ['Korrekturen: vorhandene Zeilen verändert oder nichts angehängt']
    ats = {}
    for z in n[ab:]:
        if len(z) != 4 or not all(z) or z[0] not in namen or z[1] not in KORREKTUR_FELDER:
            return ['Korrekturen: ungültige Zeile']
        name, feld, wert, _ = z
        if feld in ('careers_url', 'website') and not _oeffentliche_adresse(wert):
            g.append('Korrekturen: ungültige oder nicht öffentliche Adresse')
        if feld in ('ats_typ', 'ats_id'):
            ats.setdefault(name, {})[feld] = wert
    for k in ats.values():
        if set(k) != {'ats_typ', 'ats_id'} or k['ats_typ'] not in {'ashby', 'greenhouse', 'lever', 'personio', 'recruitee'} or not _ats_erlaubt(k):
            g.append('Korrekturen: ungültige ATS-Angabe')
    return g


def gruende(geaendert, alt, neu, korrekturen=None):
    """Liste der Gründe gegen eine automatische Übernahme; leer = übernehmen.

    korrekturen = (alter Text, neuer Text) von data/firmen_korrekturen.csv, nötig sobald sie geändert wurde."""
    g = []
    if KORREKTUREN in geaendert:
        g += korrektur_gruende(*korrekturen, {f.get('name', '').strip() for f in neu}) if korrekturen else ['Korrekturen nicht lesbar']
    fremd = sorted(set(geaendert) - ERLAUBT_ALLE)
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
        if pfad not in ERLAUBT_ALLE:
            print('Nicht automatisch übernommen: andere Dateien geändert')
            return 1
        baum = _git('ls-tree', '-z', kopf, '--', pfad, kandidat=kandidat).removesuffix('\0')
        if not baum.startswith('100644 blob ') or baum.partition('\t')[2] != pfad:
            print('Nicht automatisch übernommen: Datendatei fehlt oder ist keine normale Datei')
            return 1
    korrekturen = None
    if KORREKTUREN in geaendert:
        try:
            alt_k = _git('show', f'{basis}:{KORREKTUREN}', kandidat=kandidat)
        except subprocess.CalledProcessError:
            alt_k = ''
        korrekturen = (alt_k, _git('show', f'{kopf}:{KORREKTUREN}', kandidat=kandidat))
    alt = list(csv.DictReader(io.StringIO(_git('show', f'{basis}:data/companies.csv', kandidat=kandidat))))
    neu = list(csv.DictReader(io.StringIO(_git('show', f'{kopf}:data/companies.csv', kandidat=kandidat).lstrip('\ufeff'))))
    g = gruende(geaendert, alt, neu, korrekturen)
    for grund in g:
        print('Nicht automatisch übernommen:', grund)
    return 1 if g else 0


if __name__ == '__main__':
    sys.exit(main(*sys.argv[1:]))
