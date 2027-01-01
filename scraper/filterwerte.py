"""Filterwerte je Stelle per Regeln (keine KI): aus Steckbrief, Groq-Ergebnis (`ki`) und Anzeigentext. Ohne Angabe None."""
import math
import re
from collections import Counter
from datetime import date
from zlib import crc32

from scraper.abschnitte import als_text
from scraper.filter import erfahrungslevel
from scraper.gehalt_schaetzung import schaetze
from scraper.steckbrief import MAX_ERFAHRUNGSJAHRE, erfahrungsjahre
from scraper.titel_vergleich import norm_titel_streng

# Wie proJahr in web/lib/steckbrief.ts: Monat x 12, Stunde x 2.080 (40 h x 52 Wochen).
_JAHRES_FAKTOR = {"Jahr": 1, "Monat": 12, "Stunde": 2080}

# Stufen 1 Ausbildung, 2 Bachelor, 3 Master, 4 Promotion. "Berufserfahrung" steht nicht in der Liste und senkt daher nie.
# Diplom zählt nur als 2: lieber eine Stelle zu viel zeigen als eine passende verstecken (Uni-Diplom = Master, FH = Bachelor).
_ABSCHLUSS = [(4, r"promotion|doktor|\bph\.?\s?d\b|doctorate"),
              (3, r"\bmaster\b|\bm\.?\s?sc\b|magister|staatsexamen"),
              (2, r"bachelor|\bb\.?\s?sc\b|diplom"),
              # "Hochschul-/Universitäts-/akademische Ausbildung" ist ein Studium, keine Berufsausbildung
              (1, r"(?<!hochschul)(?<!universitäts)(?<!akademische )ausbildung|vocational|apprenticeship|\blehre\b")]
_STUDIUM = r"studium|studier|hochschul|universit|akademisch|\bdegree\b"  # ohne Stufe = Bachelor, aber nur, wenn keine Stufe >= 2 genannt ist


def abschluss_stufe(text):
    """Niedrigste genannte Alternative ("Master oder Promotion" = 3); None ohne Angabe."""
    klein = (text or "").lower()
    stufen = [s for s, muster in _ABSCHLUSS if re.search(muster, klein)]
    if re.search(_STUDIUM, klein) and not any(s >= 2 for s in stufen):
        stufen.append(2)
    return min(stufen) if stufen else None


# Vorläufiges Studium-Urteil aus dem Anzeigentext, solange die KI nicht geurteilt hat (Q1143). Text und Titel klein geschrieben.
# Breit: schon ein Hinweis auf ein Studium verhindert „nein“. Eng: nur eine echte Voraussetzung ergibt „ja“.
# Wortlisten statt eines großen Musters und kein \b am Musteranfang: sonst 320 statt 50 s je 40.000 Texte.
STUDIUM_NEIN_JE_LAUF = 1000  # „nein“ löscht die Stelle am nächsten Tag: ein Fehler soll nach einer Portion auffallen
STUDIUM_MIN_ZEICHEN = 200
_STUDIUM_BREIT = ("bachelor", "master", "dipl", "magister", "staatsexamen", "promotion", "doktor", "doctorate", "studium", "studien", "studier",
                  "student", "studies", "hochschul", "universit", "akademi", "degree", "approbation", "facharzt", "ingenieur", "jurist")
_STUDIUM_KURZ = [re.compile(m) for m in (r"m\.?\s?sc\b", r"b\.?\s?sc\b", r"ph\.?\s?d\b")]
_SOZIALBERUF = re.compile(r"(?:sozial|kindheits|heil)\w*pädagog(?!isch)")  # Studienberufe, oft neben einer Ausbildung genannt
_STUDIUM_ENG = ("bachelor", "magister", "staatsexamen", "doctorate", "studium", "hochschulabschluss", "hochschulbildung",
                "universitätsabschluss", "approbation", "volljurist")
_STUDIUM_ENG_MUSTER = re.compile(r"master(?:-|\b)(?!\s*data)|diplom(?!at)|(?:university|academic|master.?s?|completed|a|your) degree"
                                 r"|degree (?:in|or)\b")
_AUSBILDUNG_BREIT = re.compile(r"ausbildung(?<!hochschulausbildung)(?<!universitätsausbildung)(?<!akademische ausbildung)|vocational"
                               r"|apprenticeship|professional training|lehre(?<=\blehre)\b")
_AUSBILDUNG_ENG = re.compile(r"berufsausbildung|(?:abgeschlossene[nr]?|abgeschl\.|(?:kaufm(?:ä|ae)nnisch|technisch|handwerklich|gewerblich"
                             r"|anerkannt|einschlägig|fundiert)e[nr]?)\W+(?:\w+\W+){0,3}(?!facharzt|hochschul|universit)\w*ausbildung\b"
                             r"|ausbildung\W+(?:als|zum|zur)\b|(?:completed|finished|successful\w*)\W+(?:\w+\W+){0,3}(?:vocational|apprenticeship)"
                             r"|vocational (?:training|education|qualification) (?:as|in)\b|apprenticeship as\b")
# Q1145: „oder vergleichbare Qualifikation“ entscheidet die KI
_GLEICH_WORTE = ("vergleichbar", "gleichwertig", "ähnlich", "äquivalent", "comparable", "equivalent", "similar")
_GLEICHWERTIG = f"(?:{'|'.join(_GLEICH_WORTE)})"
_VERGLEICHBAR = re.compile(_GLEICHWERTIG + r"\w*\W+(?:\w+\W+){0,2}(?:qualifi|abschluss|\w*ausbildung|weiterbildung|aus-|beruf|education)"
                           r"|\b(?:oder|bzw\.?|or)\W+(?:etwas\W+)?" + _GLEICHWERTIG + r"(?:e[srnm]?)?\s*(?:[.,;:)\n]|$|abgeschlossen)")
# Sicherheitsfachkraft ist eine Zusatzausbildung für Ingenieure, Techniker und Meister (§ 7 ASiG)
_TITEL_SCHUTZ = re.compile(r"arzt|ärzt|ingenieur|engineer|jurist|anwalt|anwält|referendar|wissenschaftl|professor|psycholog|apotheker"
                           r"|architekt|consultant|scientist|pädagog|lehrkraft|lehrer|dozent|sprachmittler|arbeitssicherheit|sifa")


def studium_regel(titel, text):
    """„ja“ (Studium verlangt, keine Ausbildung genannt), „nein“ (nur Ausbildung verlangt) oder None = entscheidet die KI."""
    if len(text or "") < STUDIUM_MIN_ZEICHEN:
        return None
    klein = text.lower()
    kurz = any(m.search(klein) for m in _STUDIUM_KURZ)
    if kurz or any(w in klein for w in _STUDIUM_BREIT):
        if _AUSBILDUNG_BREIT.search(klein):
            return None
        return "ja" if kurz or any(w in klein for w in _STUDIUM_ENG) or _STUDIUM_ENG_MUSTER.search(klein) else None
    if not any(w in klein for w in ("ausbildung", "vocational", "apprenticeship")) or not _AUSBILDUNG_ENG.search(klein):
        return None
    if "pädagog" in klein and _SOZIALBERUF.search(klein) or any(w in klein for w in _GLEICH_WORTE) and _VERGLEICHBAR.search(klein):
        return None
    return None if _TITEL_SCHUTZ.search((titel or "").lower()) else "nein"


def jahresgehalt(gehalt):
    """(min, max) als Jahresbrutto in EUR; sonst (None, None). Ungültige Angaben verwirft auch die Website."""
    ok = (isinstance(gehalt, dict) and gehalt.get("waehrung") == "EUR" and gehalt.get("zeitraum") in _JAHRES_FAKTOR
          and all(isinstance(gehalt.get(k), (int, float)) and gehalt[k] > 0 for k in ("min", "max"))
          and gehalt["min"] <= gehalt["max"])
    if not ok:
        return None, None
    faktor = _JAHRES_FAKTOR[gehalt["zeitraum"]]
    return tuple(math.floor(gehalt[k] * faktor + 0.5) for k in ("min", "max"))  # wie Math.round


_TAGE = r"(?<![\d.,])(\d{1,3})(?![\d.,]\d)"
_URLAUB = [re.compile(_TAGE + r"\s*(?:tage|tagen|days)?\s*(?:(?:bezahlten?|paid|annual|jährlich\w*)\s+)?"
                      r"(?:jahres)?urlaub(?:stage)?|" + _TAGE + r"\s*(?:days\s+(?:of\s+)?)?(?:paid\s+)?"
                      r"(?:annual leave|vacation|holiday|pto)", re.I),
           re.compile(r"urlaubstage\s*:?\s*" + _TAGE, re.I),
           re.compile(r"urlaub\s+von\s+" + _TAGE, re.I)]


def urlaubstage(text):
    for muster in _URLAUB:
        for m in muster.finditer(text or ""):
            n = int(next(g for g in m.groups() if g))
            if 15 <= n <= 40:
                return n
    return None


def befristet(text, ki):
    """True bei "befristet"/"fixed-term" (auch aus dem Groq-Feld rahmen), False bei "unbefristet", sonst None."""
    t = " ".join([text or "", *((ki or {}).get("rahmen") or [])]).lower()
    if re.search(r"(?<!un)befristet|fixed[- ]term", t):
        return True
    return False if re.search(r"unbefristet|permanent (?:position|contract|role|employment)|open-ended", t) else None


def _tage(heute, datum):
    return (date.fromisoformat(heute) - date.fromisoformat(datum[:10])).days


def geschlossen_index(geschlossene):
    """(Firma, norm_titel_streng) -> Schließdaten; einmal je Lauf, statt jede offene mit jeder geschlossenen zu vergleichen."""
    index = {}
    for g in geschlossene:
        index.setdefault((g["unternehmen"], norm_titel_streng(g["titel"] or "")), []).append(g["geschlossen_am"])
    return index


def ghost_gruende(stelle, geschlossene, heute):
    """`lange_online`: offen und vor mehr als 60 Tagen erstmals gesehen. `wieder_neu`: gleiche Firma und gleicher
    Titel (norm_titel_streng) war in den letzten 180 Tagen geschlossen (`geschlossene`: geschlossen_index)."""
    gruende = []
    if stelle.get("status") == "offen" and stelle.get("erstmals_gesehen") and _tage(heute, stelle["erstmals_gesehen"]) > 60:
        gruende.append("lange_online")
    titel = norm_titel_streng(stelle.get("titel") or "")
    if titel and any(0 <= _tage(heute, am) <= 180 for am in geschlossene.get((stelle.get("unternehmen"), titel), ())):
        gruende.append("wieder_neu")
    return gruende


def filterwerte(stelle, heute, geschlossene):
    sb, ki = stelle.get("steckbrief") or {}, stelle.get("ki") or {}
    text = stelle.get("text") or als_text(stelle.get("abschnitte"))
    g_min, g_max = jahresgehalt(sb.get("gehalt"))
    jahre = sb.get("erfahrung_jahre")
    korrektur = {}
    if not text:  # offene Stelle ohne Inhalt (z. B. später gekürzt): gespeicherte Werte behalten statt aus "" neu zu rechnen
        jahre = stelle.get("f_erfahrung")
    elif isinstance(jahre, (int, float)) and jahre > MAX_ERFAHRUNGSJAHRE:
        # Bekannte Sitemap-Stellen werden nicht neu geladen. Ihren Steckbrief mit dem gespeicherten Text korrigieren.
        jahre = erfahrungsjahre(text)
        korrektur = {"steckbrief": {**sb, "erfahrung_jahre": jahre}, "erfahrungslevel": erfahrungslevel(stelle["titel"], jahre)}
    return {
        **korrektur, "f_gehalt_min": g_min, "f_gehalt_max": g_max, "f_erfahrung": jahre,
        "f_abschluss": abschluss_stufe(ki.get("abschluss")),
        "f_fuehrung": {"ja": True, "nein": False}.get(ki.get("fuehrung")), "f_vertrieb": ki.get("vertrieb"),
        "f_buerotage": ki.get("buerotage"), "f_remote_gebiet": ki.get("remote_gebiet"),
        "f_workation": ki.get("workation"),
        "f_befristet": befristet(text, ki) if text else stelle.get("f_befristet"),
        "f_urlaubstage": urlaubstage(text) if text else stelle.get("f_urlaubstage"),
        "f_variabel": ki.get("variabel"), "f_vermittler": ki.get("vermittler"),
        # [] (nicht zutreffend/unbekannt) = ohne Angabe; nur bei Beratung/Dienstleister (Anleitung), Groq hält sich nicht immer daran
        "f_kundenbranche": (ki.get("kundenbranche") or None) if ki.get("geschaeftsmodell") in ("beratung", "dienstleister") else None,
        "f_ghost": ghost_gruende(stelle, geschlossene, heute)}


def dubletten(stellen):
    """Je Stelle-id {"dublette_von", "gruppe_staedte", "gruppe_remote"}. Gruppe = gleiche Firma + gleicher
    norm_titel_streng, alle offen. Haupteintrag = frühestes erstmals_gesehen, dann kleinste id; nur er bekommt
    die Vereinigung der Städte und das ODER der Remote-Angaben, damit der Stadt-Filter keinen Treffer verliert."""
    erg = {s["id"]: {"dublette_von": None, "gruppe_staedte": None, "gruppe_remote": False} for s in stellen}
    gruppen = {}
    for s in stellen:
        titel = norm_titel_streng(s.get("titel") or "")
        if s.get("status") == "offen" and titel:
            gruppen.setdefault((s.get("unternehmen"), titel), []).append(s)
    for mitglieder in gruppen.values():
        if len(mitglieder) < 2:
            continue
        haupt, *rest = sorted(mitglieder, key=lambda s: (s.get("erstmals_gesehen") or "", s["id"]))
        for s in rest:
            erg[s["id"]]["dublette_von"] = haupt["id"]
        erg[haupt["id"]].update(
            gruppe_staedte=sorted({c for s in mitglieder for c in s.get("staedte") or []}) or None,
            gruppe_remote=any(s.get("remote") for s in mitglieder))
    return erg


def geschaeftsmodell(werte):
    """Häufigster Nicht-null-Wert bei mindestens 2 Werten; Gleichstand oder weniger Werte = None."""
    zaehler = Counter(w for w in werte if w)
    top = zaehler.most_common(2)
    if sum(zaehler.values()) < 2 or (len(top) > 1 and top[0][1] == top[1][1]):
        return None
    return top[0][0]


def familie_ergaenzen(eigentuemer, kis):
    """"familie" kommt dazu, wenn mindestens eine Anzeige der Firma ausdrücklich familienunternehmen: true hat."""
    ist = any(k and k.get("familienunternehmen") is True for k in kis)
    return eigentuemer + ["familie"] if ist and "familie" not in eigentuemer else eigentuemer


# Spalten aus Migration 033 und 009 (studium), die aenderungen() schreibt (gelesen werden sie zum Vergleich).
SPALTEN = ("f_gehalt_min", "f_gehalt_max", "f_erfahrung", "f_abschluss", "f_fuehrung", "f_vertrieb", "f_buerotage",
           "f_remote_gebiet", "f_workation", "f_befristet", "f_urlaubstage", "f_variabel", "f_vermittler",
           "f_kundenbranche", "f_ghost", "dublette_von", "gruppe_staedte", "gruppe_remote",
           "f_schaetz_min", "f_schaetz_max", "f_schaetz_quelle", "f_schaetz_anzahl", "studium")


def aenderungen(stellen, geschlossene, heute):
    """Je Stellen-ID nur abweichende Filterwerte, Dubletten, Gehaltsschätzungen, Erfahrungskorrekturen und Studium per Regel."""
    index = geschlossen_index(geschlossene)
    werte = {s["id"]: filterwerte(s, heute, index) for s in stellen}
    for i, d in dubletten(stellen).items():
        werte[i].update(d)
    # Dubletten nicht mitzählen: eine Anzeige in drei Städten sind nicht "3 Anzeigen derselben Firma".
    mit_angabe = [{**s, **werte[s["id"]]} for s in stellen
                  if werte[s["id"]]["f_gehalt_min"] is not None and werte[s["id"]]["dublette_von"] is None]
    erg, nein = {}, 0
    for s in sorted(stellen, key=lambda s: crc32(s["id"].encode())):  # gemischt: die ersten „nein“ sollen nicht alle von Firmen mit A kommen
        w = werte[s["id"]]
        g = schaetze({**s, **w}, mit_angabe) or {}
        w.update({f"f_schaetz_{k}": g.get(k) for k in ("min", "max", "quelle", "anzahl")})
        text = s.get("text") or als_text(s.get("abschnitte"))
        if text and s.get("ki") is None and s.get("studium") in (None, "ja"):  # die KI hat Vorrang; gekürzter Text ändert nichts
            urteil = studium_regel(s.get("titel"), text)
            nein += urteil == "nein"
            if urteil != "nein" or nein <= STUDIUM_NEIN_JE_LAUF:
                w["studium"] = urteil
        diff = {k: v for k, v in w.items() if s.get(k) != v}
        if diff:
            erg[s["id"]] = diff
    return erg


def firmenwerte(firmen, stellen, wikidata, korrekturen):
    """Je Firmenname die geänderten Spalten eigentuemer/geschaeftsmodell. `firmen`: gespeicherte Zeilen (name,
    wikidata_id, eigentuemer, geschaeftsmodell); `wikidata`: wikidata_id -> Arten, nur für noch nie gefragte Firmen
    (eigentuemer null); `korrekturen` (firmen_korrekturen.csv) haben immer Vorrang. Ohne jeden Beleg bleibt null."""
    kis = {}
    for s in stellen:
        kis.setdefault(s.get("unternehmen"), []).append(s.get("ki") or {})
    erg = {}
    for f in firmen:
        k = kis.get(f["name"], [])
        eig = f.get("eigentuemer")
        if eig is None:
            eig = wikidata.get(f.get("wikidata_id"))
        neu = {"eigentuemer": familie_ergaenzen(eig or [], k) or eig,
               "geschaeftsmodell": geschaeftsmodell([x.get("geschaeftsmodell") for x in k]),
               **korrekturen.get(f["name"], {})}
        diff = {key: v for key, v in neu.items() if f.get(key) != v}
        if diff:
            erg[f["name"]] = diff
    return erg
