"""Plan 6a, Task 1: Anforderungs-Abschnitte einer Anzeige in einzelne Punkte zerlegen (ohne KI)."""
import hashlib
import json
import re
from pathlib import Path

REGELN = json.loads((Path(__file__).resolve().parents[1] / 'web/lib/cv-regeln.json').read_text(encoding='utf-8'))
_SOLL = re.compile(r'(?<!\w)(?:' + '|'.join(re.escape(w) for w in REGELN['soll_woerter']) + r')(?!\w)', re.I)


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
        soll = bool(_SOLL.search(titel))
        if ausgeschlossen or not (_anforderungstitel(titel) or soll):
            continue
        aktiv = True
        for punkt in a.get('punkte') or []:
            if not isinstance(punkt, str) or not punkt.strip():
                continue
            text = punkt.strip()
            if text.endswith(':'):
                ausgeschlossen = any(w in text.lower() for w in REGELN['anforderungs_ausschluss'])
                soll = bool(_SOLL.search(text))
                aktiv = not ausgeschlossen and (_anforderungstitel(text) or soll)
                continue
            schluessel, trenner, _ = text.partition(':')
            if not aktiv or (trenner and schluessel.strip().lower() in REGELN['rahmen_schluessel']):
                continue
            muss = not (soll or _SOLL.search(punkt))
            if punkt in gesehen:
                gesehen[punkt]['muss'] |= muss
                continue
            eintrag = {'id': hashlib.sha1(punkt.encode('utf-8')).hexdigest()[:10], 'text': punkt, 'muss': muss}
            gesehen[punkt] = eintrag
            liste.append(eintrag)
    return liste


def pruefsumme(liste):
    return hashlib.sha256(json.dumps(liste, ensure_ascii=False, sort_keys=True).encode('utf-8')).hexdigest()
