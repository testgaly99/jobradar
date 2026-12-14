"""Groq-Aufruf fuer die Stellen-Zusammenfassung. HTTP laeuft ueber das Argument `post`, damit Tests ihn ersetzen koennen."""
import json
import os
import re
import time
from datetime import date, timedelta
from pathlib import Path

import requests

from . import db
from .fehler import kurzfehler

GROSS = "openai/gpt-oss-120b"
KLEIN = "openai/gpt-oss-20b"  # gleiche Modellfamilie: reasoning_effort/Ausgabegrenze in anfrage() gelten per startswith("openai/gpt-oss")
# Titel-Vorprüfung (Q685, vorläufig): 20b urteilt zuerst, ein „nein“ gilt nur, wenn GROSS es bestätigt (titel_doppelt)
TITEL_MODELL = KLEIN
QWEN = "qwen/qwen3.8-27b"
URL = "https://api.groq.com/openai/v1/chat/completions"
MAX_ZEICHEN = 12000
VERSUCHE = 5
# Jedes Modell hat seinen eigenen, darauf abgestimmten System-Prompt
PROMPTS = {m: (Path(__file__).parent / datei).read_text(encoding="utf-8")
           for m, datei in ((GROSS, "ki_prompt.md"), (QWEN, "ki_prompt_qwen.md"))}
# Teil C (Firma/Titel aus eingefuegter Anzeige): eigener kurzer Prompt, bisher nur fuer das grosse Modell geprueft
# P89/Q695: dasselbe gpt-oss-120b bei Cloudflare Workers AI (10.000 Neurons/Tag gratis), nur öffentliche Anzeigentexte;
# gleiches Modell, also gleiche Anleitung. Genutzt erst, wenn Groq erschöpft/weg ist und beide Secrets gesetzt sind.
CLOUDFLARE = "@cf/openai/gpt-oss-120b"
PROMPTS[CLOUDFLARE] = PROMPTS[GROSS]
PROMPTS_FIRMA = {GROSS: (Path(__file__).parent / "ki_prompt_firma.md").read_text(encoding="utf-8")}
# Titel-Vorprüfung (Plan 2026-12-03, P41): Studium ja/nein/unklar nur aus dem Titel, viele Titel je Anfrage
PROMPT_TITEL = (Path(__file__).parent / "ki_prompt_titel.md").read_text(encoding="utf-8")
# qwen lehnt bei Groq (Free Tier) Anfragen ab, deren erwartete Ausgabe ueber 1000 Tokens/Minute liegt
MAX_AUSGABE = {QWEN: 600}  # ohne Denken reichen ~250-400 Tokens; die Grenze zaehlt voll gegen das Minutenlimit


class Erschoepft(Exception):
    def __init__(self, modell, code=None):
        super().__init__(modell)
        self.modell, self.code = modell, code  # code „TPD“/„RPD“: welches Tageslimit (kurzfehler gibt es aus)


class GroqWeg(Exception):
    def __init__(self, text, status=None, code=None):
        super().__init__(text)
        self.status = status
        self.code = code


class Ungueltig(Exception):
    def __init__(self, text, roh=""):
        super().__init__(text)
        self.roh = roh
        self.diagnose = ""  # nur Zahlen/Codes (z. B. Abbruchgrund), nie Antworttext; darf ins Log


# Version der Anleitung: steigt sie, werden fertige Stellen nachts schrittweise neu ausgewertet (Warteschlange, Gruppe 3).
# 1 = Zusammenfassung; 2 = dazu die Filterfelder (Phase 5); 3 = Studium „oder Ausbildung“/nur wünschenswert = unklar (Q533/Q535), Führung ohne Standardtext.
KI_VERSION = 3
# So viele Bestandsstellen holt Gruppe 3 je Nacht höchstens nach. Eine Auswertung kostet rund 3.400 Tokens (Anleitung
# ~2.300 + Anzeige ~700 + Antwort ~400); der Gratis-Tarif erlaubt ~200.000 am Tag. 20 Stellen = ~68.000 (34 %), also
# bleiben ~132.000 für neue Stellen (~39) und die Titel-Vorprüfung; neue Stellen stehen in der Schlange ohnehin vorn.
NACHHOL_MAX = 20
FEHLER_MAX = 5  # je Lauf erneut versuchte Stellen mit ki_modell "fehler" (ki.warteschlange); 5 × ~3.400 Token ≈ 8 % des Tages
SCHLUESSEL = ("aufgaben", "rahmen", "abschluss", "erfahrung", "muss", "benefits", "studium", "taetigkeit", "sprache")
# Neue Filterfelder: fehlen sie in der Antwort (alte Antworten, qwen-Anleitung), werden sie None.
NEUE_FELDER = ("fuehrung", "vertrieb", "buerotage", "remote_gebiet", "workation", "variabel", "vermittler",
               "familienunternehmen", "geschaeftsmodell", "kundenbranche")
_NEU_ERLAUBT = {"fuehrung": ("ja", "nein"), "vertrieb": ("kein", "etwas", "ueberwiegend"),
                "remote_gebiet": ("de", "eu", "welt"),
                "geschaeftsmodell": ("hersteller", "zulieferer", "dienstleister", "beratung", "handel", "software", "finanz")}
# Nach "## Kategorien" steht die Liste, getrennt durch " · " (Quelle der Wahrheit für Kundenbranchen).
KATEGORIEN = tuple((Path(__file__).parent.parent / "data" / "kategorien.md").read_text(encoding="utf-8")
                   .split("## Kategorien")[1].strip().split(" · "))
MIN_GEKUERZT = 400

# Ueberschriften mit Firmenwerbung oder Rechtstext. Ganze Ueberschrift (fullmatch, klein, ohne Satzzeichen am Ende),
# damit "Kundenkontakt", "Aufgabenvielfalt" oder "Company Benefits" erhalten bleiben.
_WEG = re.compile(
    r"(wir )?über uns|about us|wer wir sind|who we are"
    r"|((das|unser) )?(unternehmen(sprofil)?|firma)|((the|our) )?company( profile)?"
    r"|((our|unser|unsere) )?(datenschutz|privacy|data protection|impressum|chancengleichheit|gleichstellung"
    r"|equal (employment )?opportunit|diversity|diversität).*"
    r"|kontakt|contact( us)?|(ihr|dein|your) (kontakt|contact)|ansprechpartner(in)?"
    # "Über <Firma>" / "About <Company>"; alles zu Stelle, Profil, Aufgaben oder Team bleibt
    r"|(über|about) (?!.*\b(stelle|job|rolle|role|position|praktikum|internship|opportunity|profil|profile"
    r"|aufgaben?|tasks?|team|you|dich|dir|ihnen|ihr|your)\b).+")


def kuerze_fuer_ki(abschnitte: list | None, text: str) -> str:
    """Nur die fuer die Zusammenfassung relevanten Abschnitte. Ganzer Text, wenn es keine Abschnitte gibt, weniger als
    MIN_GEKUERZT Zeichen uebrig bleiben oder mehr als die Haelfte der Punkte wegfiele (Sicherheitsnetz gegen Fehlgriffe)."""
    abschnitte = abschnitte or []
    behalten = [a for a in abschnitte if not _WEG.fullmatch(a["titel"].lower().strip().rstrip(":!?. "))]
    alle, uebrig = (sum(len(a["punkte"]) for a in x) for x in (abschnitte, behalten))
    kurz = "\n\n".join(a["titel"] + ":\n" + "\n".join(f"- {p}" for p in a["punkte"]) for a in behalten)
    return kurz if len(kurz) >= MIN_GEKUERZT and uebrig * 2 >= alle else text


# Die Meldungen gehen bei der Rueckfrage woertlich an Groq, daher kurz und konkret.
def _liste(roh, name, lo, hi):
    v = roh[name]
    if not isinstance(v, list) or not all(isinstance(x, str) and x.strip() for x in v):
        raise Ungueltig(f"{name} muss eine Liste aus nicht-leeren Texten sein.")
    if not lo <= len(v) <= hi:
        raise Ungueltig(f"{name} hat {len(v)} Einträge, erlaubt sind {lo}–{hi}.")
    return [x.strip() for x in v]


def _text(roh, name):
    v = roh[name]
    if v is not None and not (isinstance(v, str) and v.strip()):
        raise Ungueltig(f"{name} muss ein nicht-leerer Text oder null sein.")
    return v and v.strip()


# Fester Streich-Filter (Design Punkt 13): Groq befolgt diese Verbote nicht immer. Nur streichen, nie umschreiben.
_RAHMEN_WEG = re.compile(r"vollzeit|unbefristet|full[- ]?time|permanent|competitive|wettbewerbsfähig|attraktiv", re.I)
_MUSS_WEG = re.compile(r"\b(deutsch|englisch|german|english)\b|deutschkenntnis|englischkenntnis"
                       r"|sprachkenntnis|language|fließend|fluent", re.I)
_ERFAHRUNG_WEG = re.compile(r"\boptional\b", re.I)


def streiche(erg: dict) -> dict:
    erg["rahmen"] = [x for x in erg["rahmen"] if not _RAHMEN_WEG.search(x)]
    erf = (erg["erfahrung"] or "").lower()
    # ganze Saetze, die schon in "erfahrung" stehen, nicht doppelt zeigen (kurze Schlagworte bleiben)
    erg["muss"] = [x for x in erg["muss"] if not _MUSS_WEG.search(x) and not (len(x) >= 20 and x.lower() in erf)]
    if erg["erfahrung"] and _ERFAHRUNG_WEG.search(erg["erfahrung"]):
        erg["erfahrung"] = None
    if erg["studium"] == "nein" and erg["abschluss"] is None and erg["taetigkeit"] == "anspruchsvoll":
        erg["studium"] = "unklar"  # keine Angabe ist nie "nein" (Nutzerregel: unklar wird angezeigt)
    return erg


def _neue_felder(roh):
    erg = {k: roh.get(k) for k in NEUE_FELDER}
    for name, erlaubt in _NEU_ERLAUBT.items():
        if erg[name] is not None and erg[name] not in erlaubt:
            werte = ", ".join(f'"{w}"' for w in erlaubt)
            raise Ungueltig(f"{name} ist {json.dumps(erg[name], ensure_ascii=False)}, erlaubt sind: {werte} oder null.")
    b = erg["buerotage"]
    if b is not None and not (type(b) is int and 0 <= b <= 5):
        raise Ungueltig("buerotage muss eine ganze Zahl von 0 bis 5 oder null sein.")
    for name in ("workation", "variabel", "familienunternehmen"):
        if erg[name] not in (None, True):
            raise Ungueltig(f"{name} ist true oder null.")
    if erg["vermittler"] not in (None, True, False):
        raise Ungueltig("vermittler ist true oder false.")
    k = erg["kundenbranche"]
    if k is not None:
        if not isinstance(k, list) or len(k) > 3 or not all(x in KATEGORIEN for x in k):
            raise Ungueltig("kundenbranche muss eine Liste mit höchstens 3 Einträgen aus der Kategorienliste sein.")
    return erg


def pruefe(roh: dict) -> dict:
    if not isinstance(roh, dict):
        raise Ungueltig("Die Antwort muss ein JSON-Objekt sein.")
    fehlt, zuviel = [k for k in SCHLUESSEL if k not in roh], [k for k in roh if k not in SCHLUESSEL + NEUE_FELDER]
    if fehlt or zuviel:
        raise Ungueltig(f"Falsche Schlüssel (fehlend: {', '.join(fehlt) or '-'}; überzählig: {', '.join(zuviel) or '-'}).")
    erg = {"aufgaben": _liste(roh, "aufgaben", 3, 5), "rahmen": _liste(roh, "rahmen", 0, 4),
           "abschluss": _text(roh, "abschluss"), "erfahrung": _text(roh, "erfahrung"),
           "muss": _liste(roh, "muss", 0, 3), "benefits": _liste(roh, "benefits", 0, 2)}
    for name, erlaubt in (("studium", ("ja", "nein", "unklar")), ("taetigkeit", ("anspruchsvoll", "einfach")),
                          ("sprache", ("de", "en"))):
        if roh[name] not in erlaubt:
            werte = ", ".join(f'"{w}"' for w in erlaubt)
            raise Ungueltig(f"{name} ist {json.dumps(roh[name], ensure_ascii=False)}, erlaubt sind: {werte}.")
        erg[name] = roh[name]
    return streiche({**erg, **_neue_felder(roh)})


# P89 Schritt 0: Token je Modell in diesem Lauf (Groq `usage`); run._ki leert es zu Beginn und meldet es im Bericht
VERBRAUCH = {}
# Ausnahmen, die einen Schritt vorzeitig beendet haben („Rest folgt beim nächsten Lauf“); run.py wertet sie als Teilergebnis oder Zugangsfehler aus
AUSFAELLE = []


def _zaehle(modell, usage, kopf):
    zahl = lambda d, k: d.get(k) if isinstance(d, dict) and isinstance(d.get(k), int) else 0  # Antwort ist fremd
    u = usage if isinstance(usage, dict) else {}
    v = VERBRAUCH.setdefault(modell, {"anfragen": 0, "eingabe": 0, "zwischengespeichert": 0, "ausgabe": 0, "denken": 0})
    v["anfragen"] += 1
    v["eingabe"] += zahl(u, "prompt_tokens")
    v["zwischengespeichert"] += zahl(u.get("prompt_tokens_details"), "cached_tokens")
    v["ausgabe"] += zahl(u, "completion_tokens")
    v["denken"] += zahl(u.get("completion_tokens_details"), "reasoning_tokens")
    if kopf.get("x-ratelimit-limit-requests"):  # Tagesgrenze an Anfragen (zeigt z. B. eine Kürzung der Gratis-Stufe)
        v["anfragen_je_tag"] = str(kopf.get("x-ratelimit-limit-requests"))[:12]


def anfrage(text, modell, post=requests.post, schlaf=time.sleep, prompts=PROMPTS, info=None):
    """Schickt den Text (oder eine fertige Nachrichtenliste ohne System-Prompt) an Groq
    und gibt (rohe Antwort, Modellname laut Groq) zurueck. `info` (dict) bekommt den Abbruchgrund als "finish"."""
    if modell not in prompts:
        raise ValueError(f"Kein System-Prompt für Modell {modell!r} (bekannt: {', '.join(prompts)})")
    db._lade_env()
    nachrichten = [{"role": "user", "content": text[:MAX_ZEICHEN]}] if isinstance(text, str) else text
    body = {"model": modell, "messages": [{"role": "system", "content": prompts[modell]}, *nachrichten],
            "response_format": {"type": "json_object"}, "temperature": 0,
            "max_completion_tokens": MAX_AUSGABE.get(modell, 1500)}
    if "openai/gpt-oss" in modell:  # auch @cf/openai/gpt-oss-120b
        body["reasoning_effort"] = "low"  # qwen denkt ohne die Angabe nicht mit; mit ihr sprengt das Denken die Ausgabegrenze
    url, schluessel = URL, os.environ["GROQ_API_KEY"]
    if modell == CLOUDFLARE:
        konto = os.environ["CLOUDFLARE_ACCOUNT_ID"].strip()  # eingefügte Secrets enden oft mit Zeilenumbruch
        if not re.fullmatch(r"[0-9a-fA-F]{1,64}", konto):  # landet in der Adresse
            raise ValueError("CLOUDFLARE_ACCOUNT_ID ist keine Konto-ID")
        url = f"https://api.cloudflare.com/client/v4/accounts/{konto}/ai/v1/chat/completions"
        schluessel = os.environ["CLOUDFLARE_API_TOKEN"].strip()  # sonst requests: InvalidHeader
    kopf = {"Authorization": f"Bearer {schluessel}"}
    pausen = [5, 15, 30]  # Wartezeiten bei Verbindungsabbruch/Timeout/5xx, danach GroqWeg
    for versuch in range(1, VERSUCHE + 1):
        try:
            r = post(url, headers=kopf, json=body, timeout=60)
            if r.status_code >= 500:
                raise requests.ConnectionError(f"HTTP {r.status_code}")
        except requests.RequestException as e:
            if not pausen:
                raise GroqWeg(type(e).__name__) from e
            schlaf(pausen.pop(0))
            continue
        if r.status_code == 429:
            # nur das Tageslimit beendet die Auswertung; Minutenlimits sind voruebergehend (Cloudflare: Code 3036)
            if re.search(r"per day|\b[TR]PD\b|daily free allocation", r.text, re.I):
                grenze = re.search(r"\b([TR]PD)\b", r.text)
                raise Erschoepft(modell, grenze and grenze.group(1))
            try:
                warte = float(r.headers.get("retry-after", 10))
            except ValueError:
                warte = 10
            if versuch < VERSUCHE:  # nach dem letzten Versuch nicht mehr warten
                schlaf(min(warte, 60))
            continue
        if r.status_code == 413:  # eine einzelne Stelle ist zu gross: ueberspringen (Ungueltig), nicht abbrechen
            raise Ungueltig("Anfrage zu groß für das Modell (HTTP 413).")
        if r.status_code >= 400:
            try:
                fehler = r.json()["error"]
            except (ValueError, KeyError, TypeError, IndexError):
                fehler = {}
            if not isinstance(fehler, dict):
                fehler = {}
            # Groq verwirft Ausgaben, die kein JSON sind, mit 400; das ist eine ungueltige Antwort (Rueckfrage), kein Ausfall
            if fehler.get("code") == "json_validate_failed":
                if not fehler.get("failed_generation"):  # ohne Inhalt gibt es nichts zum Zurueckfragen
                    raise Ungueltig("Groq hat keine Antwort geliefert (json_validate_failed ohne Inhalt).")
                return fehler["failed_generation"], modell
            raise GroqWeg(f"HTTP {r.status_code} {fehler.get('code', '')}".strip(), r.status_code, fehler.get("code"))
        j = r.json()
        _zaehle(modell, j.get("usage"), r.headers)
        if info is not None:
            info["finish"] = j["choices"][0].get("finish_reason")
        return j["choices"][0]["message"]["content"] or "", j.get("model", modell)
    raise GroqWeg("HTTP 429 (Minutenlimit)", 429)  # nie den Rohtext: er enthaelt die Organisations-ID


def _auswerten(roh):
    try:
        return pruefe(json.loads(roh))
    except (ValueError, TypeError) as e:
        raise Ungueltig(f"Die Antwort ist kein gültiges JSON ({e}).", roh) from e
    except Ungueltig as e:
        e.roh = roh
        raise


def frage_groq(text, modell, post=requests.post, schlaf=time.sleep, protokoll=None):
    """Ist die Antwort ungueltig, wird Groq einmal im selben Gespraech mit dem konkreten Fehler zurueckgefragt.
    `protokoll` (Liste) bekommt jede Antwort als (roh, modell), z. B. fuer die Probe-Seite."""
    protokoll = [] if protokoll is None else protokoll
    nachrichten = [{"role": "user", "content": text[:MAX_ZEICHEN]}]
    for runde in range(2):
        try:
            protokoll.append(anfrage(nachrichten, modell, post, schlaf))
        except GroqWeg as e:  # Groq lehnt die Rueckfrage ab (z. B. 400): nur diese Stelle ist kaputt, nicht Groq
            if runde and e.status and 400 <= e.status < 500 and e.status not in (401, 429):
                raise Ungueltig(f"Groq lehnt die Rückfrage ab ({e}).") from e
            raise
        roh = protokoll[-1][0]
        try:
            return _auswerten(roh)
        except Ungueltig as e:
            if runde:
                raise
            nachrichten += [{"role": "assistant", "content": roh},
                            {"role": "user", "content": f"{e} Antworte erneut nur mit dem korrigierten JSON."}]


def firma_titel(text, modell=GROSS, post=requests.post, schlaf=time.sleep):
    """Teil C: (firma, titel) aus einer eingefuegten Anzeige; je None, wenn sie nicht drinsteht."""
    roh = anfrage(text, modell, post, schlaf, prompts=PROMPTS_FIRMA)[0]
    try:
        j = json.loads(roh)
    except (ValueError, TypeError) as e:
        raise Ungueltig("Die Antwort ist kein gültiges JSON.", roh) from e
    if not isinstance(j, dict) or set(j) != {"firma", "titel"}:
        raise Ungueltig("Falsche Schlüssel.", roh)
    if not all(v is None or isinstance(v, str) for v in j.values()):
        raise Ungueltig("firma/titel müssen Text oder null sein.", roh)
    return (j["firma"] or "").strip() or None, (j["titel"] or "").strip() or None


def titel_buendel(eintraege, modell=None, post=requests.post, schlaf=time.sleep):
    """[(titel, firma)] -> ['ja'|'nein'|'unklar'] in derselben Reihenfolge, eine Groq-Anfrage. Passt die Antwort nicht
    Nummer für Nummer, ist das ganze Bündel ungültig (nichts teilweise übernehmen)."""
    text = "\n".join(f"{i}. {' '.join(t.split())[:200]} | {' '.join(f.split())[:200]}" for i, (t, f) in enumerate(eintraege, 1))
    if len(text) > MAX_ZEICHEN:
        raise ValueError("Titel-Bündel zu groß")  # anfrage() würde still kürzen und Nummern verlieren
    modell = modell or TITEL_MODELL
    info = {}
    roh = anfrage(text, modell, post, schlaf, prompts={modell: PROMPT_TITEL}, info=info)[0]
    # finish_reason "length" = Ausgabegrenze erreicht (Antwort abgeschnitten); nur bekannte Codes ins Log
    grund = info.get("finish") if info.get("finish") in ("stop", "length", "content_filter", "tool_calls") else "?"
    try:
        j = json.loads(roh)
    except (ValueError, TypeError) as e:
        u = Ungueltig("Die Antwort ist kein gültiges JSON.", roh)
        u.diagnose = f"finish_reason={grund}, Antwort {len(roh)} Zeichen"
        raise u from e
    nummern = [str(i) for i in range(1, len(eintraege) + 1)]
    if not isinstance(j, dict) or set(j) != set(nummern):
        raise Ungueltig("Die Nummern passen nicht zum Bündel.", roh)
    werte = [j[n] for n in nummern]
    if not set(werte) <= {"ja", "nein", "unklar"}:
        raise Ungueltig("Nur ja, nein oder unklar erlaubt.", roh)
    return werte


# Q442/Q445: volle Auswertung zuerst für München mit Umland und Remote (nur Reihenfolge, kein Filter)
_MUENCHEN = re.compile(
    r"\b(?:München|Munich|Muenchen|Garching|Unterföhring|Ismaning|Unterschleißheim|Oberschleißheim|Grünwald|Pullach"
    r"|Planegg|Martinsried|Gräfelfing|Gilching|Gauting|Germering|Starnberg|Oberhaching|Taufkirchen|Ottobrunn|Neubiberg"
    r"|Aschheim|Feldkirchen|Haar|Kirchheim bei München|Dornach|Hallbergmoos|Freising|Erding|Dachau|Fürstenfeldbruck"
    r"|Puchheim|Höhenkirchen-Siegertsbrunn|Weßling|Oberpfaffenhofen)\b", re.I)


def _region(z):
    """München/Umland oder Remote: dieselbe Regel für Reihenfolge der Warteschlange und Bericht „wartend_region“."""
    return bool(z.get("remote") or _MUENCHEN.search(z.get("ort") or ""))


def _buendel(zeilen, groesse):
    """Eine Firma je Bündel: fremde Titel dürfen keine andere Firma beeinflussen."""
    firmen = {}
    for z in zeilen:
        firmen.setdefault(z.get('unternehmen') or '', []).append(z)
    for firma in firmen.values():
        teil, laenge = [], 0
        for z in firma:
            n = min(len(z.get("titel") or ""), 200) + min(len(z.get("unternehmen") or ""), 200) + 10
            if teil and (len(teil) == groesse or laenge + n > MAX_ZEICHEN):
                yield teil
                teil, laenge = [], 0
            teil.append(z)
            laenge += n
        if teil:
            yield teil


def titel_doppelt(eintraege):
    """Q685 („lieber zu viele reinnehmen“): TITEL_MODELL urteilt über alle, nur dessen „nein“ fragt GROSS noch einmal
    (gleiche Firma, kleineres Bündel); GROSS entscheidet. Fehler der Nachfrage wirken wie bei titel_vorpruefung."""
    werte = titel_buendel(eintraege, modell=TITEL_MODELL)
    nein = [i for i, w in enumerate(werte) if w == "nein"]
    if nein and TITEL_MODELL != GROSS:
        for i, w in zip(nein, titel_buendel([eintraege[i] for i in nein], modell=GROSS)):
            werte[i] = w
    return werte


def titel_vorpruefung(frage=None, groesse=50, max_buendel=30, stopp=lambda: False):
    """Plan 2026-12-03, Task 2: ungeprüfte Titel bündelweise einstufen. „nein“ setzt studium='nein' (nein_ausblenden
    blendet aus, Whitelist bleibt; 50 Titel je Bündel, P44: bei 100 vermutlich Antwort samt Denk-Tokens an der Grenze von
    1500 Ausgabe-Tokens abgeschnitten; finish_reason im Hinweis belegt es). Jede Anfrage enthält nur Titel derselben Firma;
    ein manipulierter Titel trifft so nur die eigene Firma (Q547: keine 80-%-Sperre, sonst blieben bei Massen-Arbeitgebern korrekte „nein“ aus); höchstens 30 Anfragen bleiben die Kostenobergrenze, bei kleinen Firmen werden weniger als 1500 Titel geprüft.
    Alle bekommen ki_modell='titel'. Ein ungültiges Bündel gilt als „unklar“, sonst
    hinge dasselbe Bündel jede Nacht fest. Tageslimit oder Groq-Ausfall beenden nur diesen Schritt."""
    frage = frage or titel_doppelt
    erg = {"titel_geprueft": 0, "titel_nein": 0}
    for nr, teil in enumerate(_buendel(db.titel_kandidaten(), groesse)):
        if nr >= max_buendel:
            break
        if stopp():  # Zeitfrist des Täglichen Laufs: Rest folgt beim nächsten Lauf
            print("Hinweis: Titel-Vorprüfung beendet (Zeitfrist), Rest folgt beim nächsten Lauf.")
            break
        try:
            werte = frage([((z.get("titel") or "")[:200], (z.get("unternehmen") or "")[:200]) for z in teil])
        except (Erschoepft, GroqWeg) as e:
            print(f"Hinweis: Titel-Vorprüfung beendet ({kurzfehler(e)}), Rest folgt beim nächsten Lauf.")
            AUSFAELLE.append(e)
            break
        except (Ungueltig, ValueError) as e:
            print(f"Hinweis: Titel-Bündel ungültig ({kurzfehler(e)}"
                  f"{'; ' + e.diagnose if getattr(e, 'diagnose', '') else ''}), als unklar vermerkt.")
            werte = ["unklar"] * len(teil)
        nein = [z["id"] for z, w in zip(teil, werte) if w == "nein"]
        db.speichere_titel(nein, nein=True)
        db.speichere_titel([z["id"] for z, w in zip(teil, werte) if w != "nein"], nein=False)
        erg["titel_geprueft"] += len(teil)
        erg["titel_nein"] += len(nein)
    return erg


def warteschlange(zeilen, heute, gemerkt=frozenset()):
    """[(id, gruppe)] aller Stellen, die ausgewertet werden sollen. Gruppe 1: neu (letzte 2 Tage) oder Text geaendert,
    Gruppe 2: uebriger Rueckstand, je Gruppe neueste zuerst, dann id. Gruppe 3: Auswertung aktuell, aber mit aelterer
    Anleitung (`ki_version` fehlt/None = 1; ohne den Schluessel gibt es keine Gruppe 3), gemerkte zuerst, hoechstens
    NACHHOL_MAX. Gruppe 3 steht immer hinter 1 und 2, auch fuer Muenchen/Remote."""
    grenze = (date.fromisoformat(heute) - timedelta(days=2)).isoformat()
    offen = [z for z in zeilen if z["ki_hash"] != z["text_hash"]]
    gruppe = {z["id"]: 1 if (z["erstmals_gesehen"] or "") >= grenze or z["ki_hash"] is not None else 2 for z in offen}
    # Gleicher Hash mit ki_modell "fehler" (ungültige Antwort): je Lauf FEHLER_MAX davon erneut als Gruppe 2, Fenster wandert
    # täglich, damit nicht jede Nacht dieselben Stellen scheitern (Review 14.12. Finding 6; kein Zeitstempel in der Tabelle).
    fehler = sorted((z for z in zeilen if z["ki_hash"] == z["text_hash"] and z.get("ki_modell") == "fehler"), key=lambda z: z["id"])
    if fehler:
        k = date.fromisoformat(heute).toordinal() * FEHLER_MAX % len(fehler)
        fehler = (fehler[k:] + fehler[:k])[:FEHLER_MAX]
    gruppe.update({z["id"]: 2 for z in fehler})
    offen += fehler
    alt = [z for z in zeilen if z["ki_hash"] == z["text_hash"] and z["id"] not in gruppe
           and "ki_version" in z and (z["ki_version"] or 1) < KI_VERSION]
    gruppe.update({z["id"]: 3 for z in alt})
    offen += alt
    offen.sort(key=lambda z: z["id"])
    offen.sort(key=lambda z: z["erstmals_gesehen"] or "", reverse=True)  # stabil: id-Reihenfolge bleibt
    offen.sort(key=lambda z: gruppe[z["id"]])
    # Gruppe 3 hinten; darin gemerkte vor München/Remote, sonst schneidet NACHHOL_MAX gemerkte ab (Q122)
    offen.sort(key=lambda z: (gruppe[z["id"]] == 3, gruppe[z["id"]] == 3 and z["id"] not in gemerkt,
                              not _region(z)))
    schlange = [(z["id"], gruppe[z["id"]]) for z in offen]
    return [e for e in schlange if e[1] < 3] + [e for e in schlange if e[1] == 3][:NACHHOL_MAX]


def auswerten(heute, frage=frage_groq, frist_s=5400, uhr=time.monotonic, gemerkt=frozenset()):
    """Wertet die Warteschlange mit dem grossen Modell aus, bis sie leer ist, das Tageskontingent erschoepft ist,
    Groq ausfaellt oder frist_s um ist. Eine einzelne Stelle kippt nie den Lauf."""
    start, zeilen = uhr(), db.ki_kandidaten()
    hashes, schlange = {z["id"]: z["text_hash"] for z in zeilen}, warteschlange(zeilen, heute, gemerkt)
    erg, fertig, nach_id = {"ausgewertet": 0, "fehler": 0}, set(), {z["id"]: z for z in zeilen}
    # P89/Q695: erst Groq, dann dasselbe Modell bei Cloudflare (nur mit beiden Secrets)
    modelle = [GROSS] + ([CLOUDFLARE] if os.environ.get("CLOUDFLARE_ACCOUNT_ID") and os.environ.get("CLOUDFLARE_API_TOKEN") else [])
    for job_id, _ in schlange:
        if uhr() - start > frist_s:
            print("Hinweis: KI-Frist abgelaufen, Rest folgt beim nächsten Lauf.")
            break
        while modelle:  # dieselbe Stelle beim nächsten Anbieter, wenn einer erschöpft oder weg ist
            try:
                text, abschnitte = db.lade_anzeige(job_id)
                if not text:
                    break
                try:
                    ergebnis = frage(kuerze_fuer_ki(abschnitte, text), modelle[0])
                except Ungueltig:
                    db.speichere_ki(job_id, None, "fehler", hashes[job_id], KI_VERSION)
                    erg["fehler"] += 1
                    fertig.add(job_id)
                    break
                db.speichere_ki(job_id, ergebnis, modelle[0], hashes[job_id], KI_VERSION)
                erg["ausgewertet"] += 1
                fertig.add(job_id)
                break
            except (Erschoepft, GroqWeg) as e:
                modelle.pop(0)
                status = getattr(e, "status", None)
                if not modelle or (status is not None and 400 <= status < 500 and status != 429):  # mit Ausweichanbieter zählt nur ein 4xx (Zugang, Modell weg) als Ausfall
                    AUSFAELLE.append(e)
                print(f"Hinweis: KI-Auswertung beendet ({kurzfehler(e)}), Rest folgt beim nächsten Lauf." if not modelle
                      else f"Hinweis: KI-Anbieter gewechselt ({kurzfehler(e)}), weiter mit {modelle[0]}.")
            except Exception as e:  # nur diese Stelle auslassen; sie bleibt in der Warteschlange
                print(f"Hinweis: KI-Auswertung fehlgeschlagen: {kurzfehler(e)}")
                break
        if not modelle:
            break
    erg["wartend"] = len(schlange) - erg["ausgewertet"] - erg["fehler"]
    # Region-Anteil nur der Gruppen 1+2 (Gruppe 3 ist Nachholen, keine neue Stelle)
    erg["wartend_region"] = sum(1 for i, g in schlange if g < 3 and i not in fertig and _region(nach_id[i]))
    return erg


def nachfuellen(frage_ft=firma_titel, frist_s=5400, uhr=time.monotonic):
    """Teil C: fehlende Firma/Titel nachfüllen, bis Frist/Kontingent erreicht; Anzahl Erfolge.
    Eine laufende Frage wird noch verarbeitet, danach startet keine weitere bei abgelaufener Frist.
    """
    start, n = uhr(), 0
    for a in db.bewerbungen_ohne_firma():
        if uhr() - start >= frist_s:
            print("Hinweis: Nachfüll-Frist abgelaufen, Rest folgt beim nächsten Lauf.")
            break
        try:
            firma, titel = frage_ft(a["snapshot_text"])
        except (Erschoepft, GroqWeg) as e:
            print(f"Hinweis: Nachfüllen beendet ({kurzfehler(e)}).")
            AUSFAELLE.append(e)
            break
        except Exception as e:  # Ungueltig o. Ae.: der naechste Lauf versucht es erneut
            print(f"Hinweis: Nachfüllen fehlgeschlagen: {kurzfehler(e)}")
            continue
        if firma or titel:
            db.setze_firma_titel(a["id"], firma, titel)
            n += 1
    return n
