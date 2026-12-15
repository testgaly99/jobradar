"""SPARQL-Antworten zusammenfassen; Namenssuche nur eindeutig und landgleich."""
import json
from pathlib import Path
import re
from urllib.parse import urlencode

from scraper import http
from scraper.quellen import kandidat

# Wikidata-Daten (CC0) über QLever der Uni Freiburg: query.wikidata.org/sparql und die Wikidata-API verbietet
# robots.txt für Programme (geprüft 2026-11-20); QLever hat keine solche Sperre und kennt keine Standard-Präfixe.
ENDPUNKT = 'https://qlever.dev/api/wikidata'
PRAEFIXE = ''.join(f'PREFIX {k}: <{v}>\n' for k, v in {
    'wd': 'http://www.wikidata.org/entity/', 'wdt': 'http://www.wikidata.org/prop/direct/',
    'p': 'http://www.wikidata.org/prop/', 'ps': 'http://www.wikidata.org/prop/statement/',
    'pq': 'http://www.wikidata.org/prop/qualifier/', 'psv': 'http://www.wikidata.org/prop/statement/value/',
    'wikibase': 'http://wikiba.se/ontology#', 'rdfs': 'http://www.w3.org/2000/01/rdf-schema#',
    'skos': 'http://www.w3.org/2004/02/skos/core#'}.items())
_RECHTSFORM = re.compile(r'[\s,]+(?:AG|SE|GmbH|KGaA|Inc\.?|Ltd\.?|Corp\.?|PLC|S\.?\s?A\.?|N\.?\s?V\.?)$', re.I)
LAENDER = {'DE': 'Q183', 'US': 'Q30', 'GB': 'Q145', 'UK': 'Q145', 'FR': 'Q142',
           'CN': 'Q148', 'KR': 'Q884', 'JP': 'Q17', 'NL': 'Q55', 'CH': 'Q39',
           'SE': 'Q34', 'FI': 'Q33', 'DK': 'Q35', 'IT': 'Q38', 'ES': 'Q29', 'AT': 'Q40'}


def url(text):
    return ENDPUNKT + '?' + urlencode({'query': PRAEFIXE + text, 'format': 'json'})


def abfrage(text, holen=None):
    return json.loads((holen or http.hole)(url(text)).content)


def vorlage(name):
    return (Path(__file__).parent / 'sparql' / (name + '.rq')).read_text(encoding='utf-8')


def _rows(antwort):
    rows = antwort['results']['bindings']
    if not isinstance(rows, list):
        raise ValueError('SPARQL-Antwort ungültig')
    return [{k: v['value'] for k, v in row.items()} for row in rows]


def lies(antwort, liste_id='dax'):
    firmen = {}
    for z in _rows(antwort):
        q = z['firma'].rsplit('/', 1)[-1]
        k = firmen.setdefault(q, kandidat(z.get('name', q), liste_id))
        k['wikidata_id'] = q
        if not k['website'] and z.get('website'):
            k['website'] = z['website']
        if not k['hauptsitz'] and z.get('hauptsitz'):
            k['hauptsitz'] = z['hauptsitz']
        zahl = int(float(z.get('mitarbeitende', '0')))
        k['mitarbeitende'] = max(k['mitarbeitende'] or 0, zahl) or None
        for feld in ('typen', 'branchen'):
            k[feld] = sorted(set(k.get(feld, [])) | {s.rsplit('/', 1)[-1] for s in re.split(r'[|\s]+', z.get(feld, '')) if s})
        k['branche_wd'] = k['branchen'][0] if k['branchen'] else None
    return list(firmen.values())


# shortcut: fester Kurs nur für Euro und US-Dollar (reicht für die Reihenfolge), andere Währungen bleiben ohne Platz;
# genauer erst mit einer offenen Kursquelle.
EUR_JE_EINHEIT = {'Q4916': 1.0, 'Q4917': 0.92}


def _boersenwert(text):
    """Neuester Börsenwert in Euro aus „Datum;Wert;Währung|…“ (Einträge ohne Datum zählen als älteste)."""
    werte = []
    for teil in (text or '').split('|'):
        zeit, wert, einheit = (teil.split(';') + ['', '', ''])[:3]
        if wert and einheit in EUR_JE_EINHEIT:
            werte.append((zeit, float(wert) * EUR_JE_EINHEIT[einheit]))
    return max(werte)[1] if werte else None


def index_mit_rang(antwort, liste_id):
    """Indexmitglieder mit Platz nach Börsenwert (Q492): Platz 1 = höchster Wert, ohne Wert kein Platz."""
    firmen = lies(antwort, liste_id)
    werte = {z['firma'].rsplit('/', 1)[-1]: _boersenwert(z.get('boersenwerte')) for z in _rows(antwort)}
    mit_wert = sorted((k for k in firmen if werte.get(k['wikidata_id'])), key=lambda k: (-werte[k['wikidata_id']], k['name']))
    for rang, k in enumerate(mit_wert, 1):
        k['rang'] = rang
    return firmen


def top_arbeitgeber(antwort, ausschluss, anzahl=200, liste_id='top200-arbeitgeber'):
    behalten = {z['wert'] for z in ausschluss if z['art'] == 'behalten'}
    typen = {z['wert'] for z in ausschluss if z['art'] == 'typ'}
    namen = [z['wert'].casefold() for z in ausschluss if z['art'] == 'name']
    result = [k for k in lies(antwort, liste_id) if k['wikidata_id'] in behalten or
              (not set(k['typen']) & typen and not any(n in k['name'].casefold() for n in namen))]
    result.sort(key=lambda k: (-(k['mitarbeitende'] or 0), k['name']))
    result = result[:min(anzahl, 200)]
    for rang, k in enumerate(result, 1):
        k['rang'] = rang
    return result


def _normal(name):
    name = re.sub(r'(?<!\w)(?:ag|se|gmbh|kgaa|inc|ltd|corp|plc|s\.?\s*a\.?|n\.?\s*v\.?)(?!\w)', ' ', name.casefold())
    return re.sub(r'[^\w]', '', name)


def _schreibweisen(name):
    """Exakte Bezeichnungen für den Abgleich: wie geliefert, in Titel-Schreibweise ("VOLKSWAGEN" -> "Volkswagen"),
    jeweils auch ohne Rechtsform, auf Deutsch und Englisch. JSON-Quoting ist zugleich gültiges SPARQL-Quoting."""
    basis = [name.strip(), name.strip().title()]
    alle = [v for v in dict.fromkeys(basis + [_RECHTSFORM.sub('', b).strip() for b in basis]) if v]
    return ' '.join(f'{json.dumps(v, ensure_ascii=False)}@{sprache}' for v in alle for sprache in ('de', 'en'))


def suche_namen(namen, holen=None):
    """Mehrere Firmen in einer Abfrage; name_zu_id trennt die Treffer danach je Name."""
    return abfrage(vorlage('name_zu_id').replace('{NAMEN}', ' '.join(_schreibweisen(n) for n in namen)), holen)


def suche_name(name, holen=None):
    return suche_namen([name], holen)


def website_zu_name(name, holen=None):
    """Unbekannte Bewerbungsfirma: nur eine eindeutige Organisation und Website.

    Ohne Land wird keine Ranglisten-Zuordnung geraten. Verschiedene Websites
    desselben Eintrags sind ebenfalls mehrdeutig; keine SAMPLE-Auswahl verwenden.
    """
    if not isinstance(name, str) or not name.strip() or len(name) > 300:
        return None
    namen = ' '.join(f'{json.dumps(v, ensure_ascii=False)}@{sprache}'
                     for v in dict.fromkeys((name.strip(), name.strip().title())) for sprache in ('de', 'en'))
    rows = _rows(abfrage('''SELECT DISTINCT ?firma ?website WHERE {
      VALUES ?n { '''+namen+''' }
      ?firma rdfs:label|skos:altLabel ?n .
      ?firma wdt:P31/wdt:P279? ?typ . VALUES ?typ { wd:Q4830453 wd:Q891723 wd:Q6881511 wd:Q783794 }
      OPTIONAL { ?firma wdt:P856 ?website }
    } LIMIT 3''', holen))
    ids = {z.get('firma') for z in rows if z.get('firma')}
    websites = {z.get('website') for z in rows if z.get('website')}
    return next(iter(websites)) if len(ids) == 1 and len(websites) == 1 else None


def name_zu_id(name, land, suche=None):
    rows = _rows((suche or suche_name)(name))
    ziel = LAENDER.get(land, land if re.fullmatch(r'Q\d+', land or '') else None)
    rows = [z for z in rows if (ziel and z.get('land', '').rsplit('/', 1)[-1] == ziel)
            or (land and land in {z.get('iso2'), z.get('iso3')})]
    for normal in (lambda s: s.casefold().strip(), _normal):
        ids = {z['firma'].rsplit('/', 1)[-1] for z in rows
               if any(normal(name) == normal(n) for n in z.get('namen', z.get('name', '')).split('|'))}
        if ids:
            return ids.pop() if len(ids) == 1 else None
    return None


def eigentuemer(antwort):
    """wikidata_id -> Eigentümer-Arten (boersennotiert, konzerntochter, oeffentlich) aus eigentuemer.rq; [] = Wikidata
    belegt keine. "familie" kommt nicht von Wikidata, sondern aus den Anzeigen (filterwerte.familie_ergaenzen)."""
    arten = (('boerse', 'boersennotiert'), ('mutter', 'konzerntochter'), ('staat', 'oeffentlich'))
    return {z['firma'].rsplit('/', 1)[-1]: [art for spalte, art in arten if z.get(spalte)] for z in _rows(antwort)}


def suche_eigentuemer(ids, holen=None):
    """Eine Abfrage für alle Kennungen (nur gültige Q-Nummern gelangen in die Abfrage)."""
    ids = [i for i in ids if re.fullmatch(r'Q\d+', i)]
    return eigentuemer(abfrage(vorlage('eigentuemer').replace('{FIRMEN}', ' '.join(f'wd:{i}' for i in ids)), holen)) if ids else {}
