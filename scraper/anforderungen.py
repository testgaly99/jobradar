"""Plan 6a, Task 1: Anforderungs-Abschnitte einer Anzeige in einzelne Punkte zerlegen (ohne KI)."""
import hashlib
import json
import re
from pathlib import Path

REGELN = json.loads((Path(__file__).resolve().parents[1] / 'web/lib/cv-regeln.json').read_text(encoding='utf-8'))
_SOLL = re.compile(r'(?<!\w)(?:' + '|'.join(re.escape(w) for w in REGELN['soll_woerter']) + r')(?!\w)', re.I)
_RAHMEN_ANFORDERUNG = re.compile(REGELN['rahmen_anforderung'], re.I)
_ANFORDERUNGS_VERB = re.compile(r'(?<!\w)(?:' + '|'.join(re.escape(w) for w in REGELN['anforderungs_verben']) + r')(?!\w)', re.I)


def _anforderungstitel(titel):
    titel = titel.lower()
    if any(w in titel for w in REGELN['anforderungs_ausschluss']):
        return False
    # „Profil“ allein meint den Bewerber, nicht das Unternehmensprofil.
    return bool(re.search(r'\bprofil\b', titel) or any(
        w in titel for w in REGELN['anforderungs_titel'] if w != 'profil'))


def zerlege(abschnitte):
    """[{"titel", "punkte"}] -> [{"id", "text", "muss"}]; nur Abschnitte mit Anforderungs-Titel, doppelte Punkte einmal."""
    liste, gesehen = [], {}
    for a in abschnitte or []:
        titel = str(a.get('titel', '')).lower()
        ausgeschlossen = any(w in titel for w in REGELN['anforderungs_ausschluss'])
        abschnitt_soll = bool(_SOLL.search(titel))
        if ausgeschlossen or not (_anforderungstitel(titel) or abschnitt_soll):
            continue
        aktiv = True
        einleitung_soll = False
        for punkt in a.get('punkte') or []:
            if not isinstance(punkt, str) or not punkt.strip():
                continue
            text = punkt.strip()
            if text.endswith(':'):
                anforderung = bool(_ANFORDERUNGS_VERB.search(text))
                ausgeschlossen = not anforderung and (text[:-1].strip().lower() == 'rahmen' or any(
                    w in text.lower() for w in REGELN['anforderungs_ausschluss'] + REGELN['rahmen_einleitungen']))
                einleitung_soll = bool(_SOLL.search(text))
                if ausgeschlossen:
                    aktiv = False
                elif anforderung or _anforderungstitel(text) or einleitung_soll:
                    aktiv = True
                continue
            schluessel, trenner, _ = text.partition(':')
            if trenner and schluessel.strip().lower() in REGELN['rahmen_schluessel']:
                continue
            # Sprache und Reisebereitschaft stehen oft unter „Wissenswertes“, sind aber Anforderungen (Q463–Q465).
            if not aktiv and not _RAHMEN_ANFORDERUNG.search(text):
                continue
            muss = not (abschnitt_soll or einleitung_soll or _SOLL.search(punkt))
            if punkt in gesehen:
                gesehen[punkt]['muss'] |= muss
                continue
            eintrag = {'id': hashlib.sha1(punkt.encode('utf-8')).hexdigest()[:10], 'text': punkt, 'muss': muss}
            gesehen[punkt] = eintrag
            liste.append(eintrag)
    return liste


def pruefsumme(liste):
    return hashlib.sha256(json.dumps(liste, ensure_ascii=False, sort_keys=True).encode('utf-8')).hexdigest()
