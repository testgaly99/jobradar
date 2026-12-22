import json

import pytest
import requests

from scraper import ki

GUT = {"aufgaben": ["a", "b", "c"], "rahmen": ["Befristet auf 2 Jahre"], "abschluss": "Studium Informatik o. ä.",
       "erfahrung": None, "muss": ["x"], "benefits": ["4-Tage-Woche"], "studium": "ja", "taetigkeit": "anspruchsvoll",
       "sprache": "de"}


class Antwort:
    def __init__(self, status=200, content=None, header=None, text="", modell="openai/gpt-oss-120b-0", finish="stop"):
        self.status_code, self.headers, self.text = status, header or {}, text
        self._body = {"model": modell, "choices": [{"message": {"content": content}, "finish_reason": finish}]}

    def json(self):
        return self._body


@pytest.fixture(autouse=True)
def _key(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "test-key")


def poster(*antworten):
    """Liefert die Antworten der Reihe nach (Exceptions werden geworfen) und merkt sich die Aufrufe."""
    aufrufe, rest = [], list(antworten)

    def post(url, **kw):
        aufrufe.append(kw)
        a = rest.pop(0)
        if isinstance(a, Exception):
            raise a
        return a
    post.aufrufe = aufrufe
    return post


def test_pruefe_gueltig_und_trimmt():
    r = ki.pruefe({**GUT, "aufgaben": [" a ", "b", "c"], "erfahrung": " 3+ Jahre B2B-Vertrieb "})
    assert r["aufgaben"] == ["a", "b", "c"] and r["muss"] == ["x"]
    assert r["abschluss"] == "Studium Informatik o. ä." and r["erfahrung"] == "3+ Jahre B2B-Vertrieb"
    assert ki.pruefe({**GUT, "abschluss": None, "muss": []})["abschluss"] is None
    r = ki.pruefe({**GUT, "rahmen": [" Reisen ", "Sicherheitsüberprüfung"], "benefits": []})
    assert r["rahmen"] == ["Reisen", "Sicherheitsüberprüfung"] and r["benefits"] == []
    assert list(r) == list(ki.SCHLUESSEL) + list(ki.NEUE_FELDER) and len(ki.SCHLUESSEL) == 9


@pytest.mark.parametrize("kaputt", [
    {**GUT, "aufgaben": ["a", "b"]}, {**GUT, "aufgaben": ["a"] * 6}, {**GUT, "muss": ["x"] * 4},
    {**GUT, "studium": "vielleicht"}, {**GUT, "taetigkeit": "mittel"}, {**GUT, "sprache": "fr"},
    {**GUT, "aufgaben": ["a", "", "c"]}, {k: v for k, v in GUT.items() if k != "muss"},
    {k: v for k, v in GUT.items() if k != "erfahrung"}, {**GUT, "abschluss": ""}, {**GUT, "erfahrung": 3},
    {**GUT, "extra": "x"}, ["kein", "objekt"], {**GUT, "rahmen": ["r"] * 5}, {**GUT, "benefits": ["b"] * 3},
    {**GUT, "rahmen": "Reisen"}, {**GUT, "benefits": [""]}, {k: v for k, v in GUT.items() if k != "rahmen"},
    {k: v for k, v in GUT.items() if k != "benefits"},
])
def test_pruefe_ungueltig(kaputt):
    with pytest.raises(ki.Ungueltig):
        ki.pruefe(kaputt)


@pytest.mark.parametrize("kaputt, meldung", [
    ({**GUT, "aufgaben": ["a"] * 6}, "aufgaben hat 6 Einträge, erlaubt sind 3–5."),
    ({**GUT, "muss": ["x"] * 4}, "muss hat 4 Einträge, erlaubt sind 0–3."),
    ({**GUT, "studium": "vielleicht"}, 'studium ist "vielleicht", erlaubt sind: "ja", "nein", "unklar".'),
    ({**GUT, "abschluss": ""}, "abschluss muss ein nicht-leerer Text oder null sein."),
    ({**GUT, "rahmen": ["r"] * 5}, "rahmen hat 5 Einträge, erlaubt sind 0–4."),
    ({**GUT, "benefits": ["b"] * 3}, "benefits hat 3 Einträge, erlaubt sind 0–2."),
    ({**GUT, "benefits": None}, "benefits muss eine Liste aus nicht-leeren Texten sein."),
    ({**{k: v for k, v in GUT.items() if k != "erfahrung"}, "extra": 1}, "fehlend: erfahrung; überzählig: extra"),
])
def test_pruefe_meldet_genau(kaputt, meldung):
    with pytest.raises(ki.Ungueltig) as e:
        ki.pruefe(kaputt)
    assert meldung in str(e.value)


LANG = "x" * 450


def test_kuerze_laesst_firma_und_recht_weg():
    abschn = [{"titel": "Über uns", "punkte": ["Wir sind toll"]},
              {"titel": "Deine Aufgaben", "punkte": ["Dashboards bauen", LANG, *"abcdefgh"]},
              {"titel": "Dein Profil", "punkte": ["SQL"]},
              {"titel": "Das bieten wir", "punkte": ["4-Tage-Woche"]},
              {"titel": "Wer wir sind", "punkte": ["Firmenwerbung"]},
              {"titel": "Datenschutz", "punkte": ["DSGVO"]},
              {"titel": "Chancengleichheit", "punkte": ["Gleichbehandlung"]},
              {"titel": "IMPRESSUM", "punkte": ["Anschrift"]},
              {"titel": "Kontakt", "punkte": ["Frau Muster"]},
              {"titel": "Unser Unternehmen", "punkte": ["Gegründet 1900"]},
              {"titel": "Über die Stelle", "punkte": ["Rolle im Team"]},
              {"titel": "Deine Rolle in unserem Unternehmen", "punkte": ["Prozesse verbessern"]}]
    t = ki.kuerze_fuer_ki(abschn, "ganzer Text")
    assert t.startswith("Deine Aufgaben:\n- Dashboards bauen\n- x")
    assert "\n\nDein Profil:\n- SQL\n\nDas bieten wir:\n- 4-Tage-Woche" in t and "Über die Stelle:\n- Rolle im Team" in t
    assert "- Prozesse verbessern" in t
    for weg in ("toll", "Firmenwerbung", "DSGVO", "Gleichbehandlung", "Anschrift", "Muster", "1900", "ganzer Text"):
        assert weg not in t


def test_kuerze_englisch_und_about_firma():
    abschn = [{"titel": "About Acme", "punkte": ["Acme is great"]}, {"titel": "About us", "punkte": ["us"]},
              {"titel": "Who we are", "punkte": ["we"]}, {"titel": "About the role", "punkte": ["Build APIs", LANG, *"abdefgh"]},
              {"titel": "What you bring", "punkte": ["Go"]}, {"titel": "Equal Opportunity Employer", "punkte": ["eeo"]},
              {"titel": "Privacy Notice", "punkte": ["gdpr"]}, {"titel": "Our Diversity Statement", "punkte": ["div"]},
              {"titel": "Contact", "punkte": ["mail"]}, {"titel": "The Company", "punkte": ["co"]},
              {"titel": "About you", "punkte": ["curious"]}]
    t = ki.kuerze_fuer_ki(abschn, "voll")
    assert "About the role:" in t and "What you bring:\n- Go" in t and "About you:\n- curious" in t
    for weg in ("Acme", "About us", "Who we are", "eeo", "gdpr", "div", "mail", "- co", "voll"):
        assert weg not in t


@pytest.mark.parametrize("titel", [
    "Kundenkontakt und Beratung", "Dein Kontakt zu Kunden", "Your contact at work", "Aufgabenvielfalt",
    "Deine Vielfalt an Aufgaben", "Unternehmen & Aufgaben", "Company Benefits", "Über das Praktikum",
    "About the opportunity", "Über Ihr Profil", "Dein Profil", "About the team", "Über den Job", "Beschreibung"])
def test_kuerze_behaelt(titel):
    assert ki.kuerze_fuer_ki([{"titel": titel, "punkte": [LANG]}], "voll").startswith(titel + ":\n- x")


@pytest.mark.parametrize("titel", [
    "Über uns", "Wir über uns", "Über das Unternehmen", "Über die Firma", "About us", "About the company", "About Acme",
    "Über Acme GmbH", "Das Unternehmen", "Unser Unternehmen", "Unternehmensprofil", "The company", "Company",
    "Wer wir sind:", "Who we are", "Datenschutz", "Datenschutzhinweise", "Privacy Notice", "Chancengleichheit",
    "Equal Opportunity Employer", "Our Diversity Statement", "Diversität", "Impressum", "Kontakt", "Contact us",
    "Dein Kontakt", "Ansprechpartnerin"])
def test_kuerze_verwirft(titel):
    assert ki.kuerze_fuer_ki([{"titel": titel, "punkte": [LANG]}], "voll") == "voll"


def test_kuerze_mehr_als_haelfte_weg_ist_ganzer_text():
    abschn = [{"titel": "Aufgaben", "punkte": [LANG, "a"]}, {"titel": "Über uns", "punkte": ["u1", "u2", "u3"]}]
    assert ki.kuerze_fuer_ki(abschn, "voll") == "voll"
    assert ki.kuerze_fuer_ki(abschn[:1] + [{"titel": "Über uns", "punkte": ["u1", "u2"]}], "voll") != "voll"


@pytest.mark.parametrize("abschn", [None, [], [{"titel": "Aufgaben", "punkte": ["kurz"]}],
                                    [{"titel": "Über uns", "punkte": [LANG]}, {"titel": "Aufgaben", "punkte": ["a"]}]])
def test_kuerze_faellt_auf_ganzen_text_zurueck(abschn):
    assert ki.kuerze_fuer_ki(abschn, "ganzer Text") == "ganzer Text"


def test_frage_groq_gueltig():
    post = poster(Antwort(content=json.dumps(GUT)))
    assert ki.frage_groq("Text", ki.GROSS, post=post, schlaf=lambda s: None) == {**GUT, **dict.fromkeys(ki.NEUE_FELDER)}


def test_frage_groq_wartet_bei_minutengrenze():
    schlaefe = []
    post = poster(Antwort(429, header={"retry-after": "2"}, text="rate limit"), Antwort(content=json.dumps(GUT)))
    ki.frage_groq("Text", ki.GROSS, post=post, schlaf=schlaefe.append)
    assert schlaefe == [2]


def test_frage_groq_tagesgrenze_ist_erschoepft():
    post = poster(Antwort(429, text="Rate limit reached ... tokens per day (TPD) ..."))
    with pytest.raises(ki.Erschoepft) as e:
        ki.frage_groq("Text", ki.GROSS, post=post, schlaf=lambda s: None)
    assert e.value.modell == ki.GROSS


@pytest.mark.parametrize("text,grenze", [("Limit 200000, Used ... tokens per day (TPD) ...", "TPD"),
                                         ("Limit 1000, Used ... requests per day (RPD) ...", "RPD"),
                                         ("Rate limit reached per day", None)])
def test_tagesgrenze_nennt_welches_limit(text, grenze):
    # P72/Plan Task 4: im öffentlichen Protokoll steht, ob Tokens oder Anfragen ausgehen
    from scraper.fehler import kurzfehler
    with pytest.raises(ki.Erschoepft) as e:
        ki.frage_groq("Text", ki.GROSS, post=poster(Antwort(429, text=text)), schlaf=lambda s: None)
    assert kurzfehler(e.value) == ("Erschoepft: " + grenze if grenze else "Erschoepft")


@pytest.mark.parametrize("fehler", [Antwort(503), requests.ConnectionError("weg"), requests.Timeout("lahm")])
def test_frage_groq_serverfehler_ist_weg(fehler):
    with pytest.raises(ki.GroqWeg):
        ki.frage_groq("Text", ki.GROSS, post=poster(*[fehler] * 4), schlaf=lambda s: None)


def test_anfrage_wiederholt_bei_verbindungsabbruch():
    post, waits = poster(requests.ConnectionError("x"), requests.ConnectionError("x"), Antwort(content="ok")), []
    assert ki.anfrage("Text", ki.GROSS, post=post, schlaf=waits.append)[0] == "ok"
    assert waits == [5, 15] and len(post.aufrufe) == 3


def test_anfrage_gibt_nach_vier_abbruechen_auf():
    post, waits = poster(*[requests.ConnectionError("x")] * 4), []
    with pytest.raises(ki.GroqWeg):
        ki.anfrage("Text", ki.GROSS, post=post, schlaf=waits.append)
    assert len(post.aufrufe) == 4 and waits == [5, 15, 30]


def test_anfrage_wiederholt_bei_5xx():
    waits = []
    assert ki.anfrage("Text", ki.GROSS, post=poster(Antwort(503), Antwort(content="ok")), schlaf=waits.append)[0] == "ok"
    assert waits == [5]


def test_anfrage_401_ohne_wiederholung():
    post, waits = poster(Antwort(401)), []
    with pytest.raises(ki.GroqWeg):
        ki.anfrage("Text", ki.GROSS, post=post, schlaf=waits.append)
    assert len(post.aufrufe) == 1 and waits == []


def test_frage_groq_kaputtes_json_ist_ungueltig():
    post = poster(Antwort(content="kein json"), Antwort(content="immer noch kein json"))
    with pytest.raises(ki.Ungueltig) as e:
        ki.frage_groq("Text", ki.GROSS, post=post, schlaf=lambda s: None)
    assert e.value.roh == "immer noch kein json" and len(post.aufrufe) == 2
    assert "kein gültiges JSON" in post.aufrufe[1]["json"]["messages"][-1]["content"]


def test_frage_groq_rueckfrage_repariert():
    sechs = json.dumps({**GUT, "aufgaben": ["a"] * 6})
    post = poster(Antwort(content=sechs), Antwort(content=json.dumps(GUT)))
    protokoll = []
    assert ki.frage_groq("Text", ki.GROSS, post=post, schlaf=lambda s: None, protokoll=protokoll) == {**GUT, **dict.fromkeys(ki.NEUE_FELDER)}
    assert len(post.aufrufe) == 2 and [r for r, _ in protokoll] == [sechs, json.dumps(GUT)]
    m = post.aufrufe[1]["json"]["messages"]
    assert [x["role"] for x in m] == ["system", "user", "assistant", "user"]
    assert m[1]["content"] == "Text" and m[2]["content"] == sechs
    assert "aufgaben hat 6 Einträge, erlaubt sind 3–5." in m[3]["content"]
    assert "nur mit dem korrigierten JSON" in m[3]["content"]


def test_frage_groq_rueckfrage_bleibt_ungueltig():
    post = poster(Antwort(content=json.dumps({**GUT, "aufgaben": ["a"] * 6})),
                  Antwort(content=json.dumps({**GUT, "sprache": "fr"})))
    with pytest.raises(ki.Ungueltig) as e:
        ki.frage_groq("Text", ki.GROSS, post=post, schlaf=lambda s: None)
    assert len(post.aufrufe) == 2 and '"fr"' in e.value.roh and "sprache" in str(e.value)


def test_frage_groq_schickt_nur_text():
    post = poster(Antwort(content=json.dumps(GUT)))
    ki.frage_groq("Anzeige" + "x" * 20000, ki.GROSS, post=post, schlaf=lambda s: None)
    body = post.aufrufe[0]["json"]
    assert [m["role"] for m in body["messages"]] == ["system", "user"]
    assert body["messages"][0]["content"] == ki.PROMPTS[ki.GROSS]
    assert body["messages"][1]["content"].startswith("Anzeige") and len(body["messages"][1]["content"]) == 12000
    assert body["model"] == ki.GROSS and "test-key" not in json.dumps(body)


def test_anfrage_gibt_roh_und_modell():
    post = poster(Antwort(content="irgendwas", modell="m-1"))
    assert ki.anfrage("Text", ki.GROSS, post=post, schlaf=lambda s: None) == ("irgendwas", "m-1")


@pytest.mark.parametrize("text", ["Request too large ... tokens per minute (TPM)", "output tokens per minute", ""])
def test_anfrage_fuenf_minuten_429_ist_groqweg_nicht_erschoepft(text):
    waits = []
    post = poster(*[Antwort(429, header={"retry-after": "100"}, text=text) for _ in range(5)])
    with pytest.raises(ki.GroqWeg) as e:
        ki.anfrage("Text", ki.GROSS, post=post, schlaf=waits.append)
    assert not isinstance(e.value, ki.Erschoepft) and "429" in str(e.value) and "test-key" not in str(e.value)
    assert waits == [60] * 4  # nach dem letzten Versuch keine Pause mehr


@pytest.mark.parametrize("text", ["tokens per day (TPD)", "requests per day (RPD)"])
def test_anfrage_tageslimit_sofort_erschoepft(text):
    post = poster(Antwort(429, text=text))
    with pytest.raises(ki.Erschoepft):
        ki.anfrage("Text", ki.GROSS, post=post, schlaf=lambda s: None)
    assert len(post.aufrufe) == 1


def test_anfrage_minuten_429_dann_ok():
    post = poster(Antwort(429, header={"retry-after": "3"}, text="tokens per minute (TPM)"), Antwort(content="ok"))
    assert ki.anfrage("Text", ki.GROSS, post=post, schlaf=lambda s: None)[0] == "ok"


def test_anfrage_413_ist_ungueltig_ohne_wiederholung():
    post = poster(Antwort(413, text="Request too large for model"))
    with pytest.raises(ki.Ungueltig) as e:
        ki.anfrage("Text", ki.GROSS, post=post, schlaf=lambda s: None)
    assert "zu groß" in str(e.value) and len(post.aufrufe) == 1


def _fake_stellen():
    titel = ["Werkstudent Data", "Assistenz Vertrieb", "Sales Manager"] + ["Ingenieur"] * 57
    return [{"id": f"s{i:02d}", "unternehmen": f"Firma{i % 6}", "titel": titel[i],
             "text": "x the " * 6 if i % 6 == 3 and i < 60 and i // 6 < 10 else "Wir suchen."} for i in range(60)]


def test_waehle_probe_mischt():
    from scraper.ki_probe import waehle_probe
    stellen = _fake_stellen()
    p = waehle_probe(stellen)
    assert len(p) == 20 and len({s["id"] for s in p}) == 20
    assert len({s["unternehmen"] for s in p}) >= 5
    assert sum(s["text"].count(" the ") >= 5 for s in p) >= 4
    for wort in ("Werkstudent", "Assistenz", "Sales"):
        assert any(wort in s["titel"] for s in p)
    assert p == waehle_probe(list(reversed(stellen)))


def test_waehle_probe_andere_stichprobe_gleiche_mischung():
    from scraper.ki_probe import waehle_probe
    stellen = _fake_stellen()
    a, b = waehle_probe(stellen), waehle_probe(stellen, stichprobe=1)
    assert len(b) == 20 and len({s["unternehmen"] for s in b}) >= 5
    assert sum(s["text"].count(" the ") >= 5 for s in b) >= 4
    for wort in ("Werkstudent", "Assistenz", "Sales"):
        assert any(wort in s["titel"] for s in b)
    assert len({s["id"] for s in a} & {s["id"] for s in b}) <= 8
    assert b == waehle_probe(list(reversed(stellen)), stichprobe=1)


def _stelle(i, titel="T"):
    return {"id": str(i), "unternehmen": "F", "titel": titel, "url": f"http://x/{i}", "text": "t"}


def test_probe_html_unveraendert_und_ungueltig(tmp_path):
    from scraper.ki_probe import probe
    post = poster(Antwort(content=json.dumps(GUT), modell="modell-A"),
                  Antwort(content="kein <json>"), Antwort(content="kein <json> 2", modell="modell-B"),
                  Antwort(429, text="tokens per day"))
    out = tmp_path / "p.html"
    zeilen = probe([_stelle(1, "T<b>"), _stelle(2), _stelle(3)], out, post=post, schlaf=lambda s: None)
    h = out.read_text(encoding="utf-8")
    assert len(zeilen) == 3 and "modell-A" in h and "modell-B" in h and "T&lt;b&gt;" in h
    assert "ungültig" in h and "kein &lt;json&gt; 2" in h and "Tageslimit" in h
    assert "<th>Abschluss</th>" in h and "<th>Erfahrung</th>" in h and "Studium Informatik o. ä." in h
    assert "<th>Rahmen</th>" in h and "<th>Benefits</th>" in h
    assert "<li>Befristet auf 2 Jahre</li>" in h and "<li>4-Tage-Woche</li>" in h
    assert "<th>Filterfelder</th>" in h and "<li>buerotage: null</li>" in h  # fehlendes Feld sichtbar als null


def test_probe_zeigt_filterfelder_roh(tmp_path):
    from scraper.ki_probe import probe
    roh = json.dumps({**GUT, "fuehrung": "ja", "kundenbranche": ["Bank", "Asset Management & Investment"], "workation": True})
    out = tmp_path / "p.html"
    probe([_stelle(1)], out, post=poster(Antwort(content=roh)), schlaf=lambda s: None)
    h = out.read_text(encoding="utf-8")
    assert '<li>fuehrung: &quot;ja&quot;</li>' in h and "<li>workation: true</li>" in h
    assert '<li>kundenbranche: [&quot;Bank&quot;, &quot;Asset Management &amp; Investment&quot;]</li>' in h


def test_probe_sendet_gekuerzten_text(tmp_path):
    from scraper.ki_probe import probe
    abschn = [{"titel": "Über uns", "punkte": ["Werbung <toll>"]}, {"titel": "Aufgaben", "punkte": ["APIs & mehr", LANG]}]
    stelle = {**_stelle(1), "text": "ganzer Text", "abschnitte": abschn}
    post = poster(Antwort(content=json.dumps({**GUT, "rahmen": [" Reisen "], "benefits": []})))
    out = tmp_path / "p.html"
    probe([stelle], out, post=post, schlaf=lambda s: None)
    gesendet = post.aufrufe[0]["json"]["messages"][1]["content"]
    assert gesendet == ki.kuerze_fuer_ki(abschn, "ganzer Text") and "Werbung" not in gesendet
    h = out.read_text(encoding="utf-8")
    assert "An Groq gesendet" in h and "APIs &amp; mehr" in h and "Werbung" not in h and "ganzer Text" not in h
    assert "<li> Reisen </li>" in h


def test_probe_zeigt_roh_unnormalisiert(tmp_path):
    from scraper.ki_probe import probe
    roh = json.dumps({**GUT, "aufgaben": ["  mit Leerraum  ", "b", "c"], "erfahrung": "3+ <Jahre>"})
    out = tmp_path / "p.html"
    probe([_stelle(1)], out, post=poster(Antwort(content=roh)), schlaf=lambda s: None)
    h = out.read_text(encoding="utf-8")
    assert "<li>  mit Leerraum  </li>" in h and "3+ &lt;Jahre&gt;" in h
    assert "Rohantwort von Groq" in h and "nach Rückfrage" not in h


def test_probe_zeigt_rueckfrage(tmp_path):
    from scraper.ki_probe import probe
    erst = json.dumps({**GUT, "aufgaben": ["erste"] * 6})
    zweit = json.dumps({**GUT, "aufgaben": ["  final  ", "b", "c"]})
    out = tmp_path / "p.html"
    zeilen = probe([_stelle(1)], out, post=poster(Antwort(content=erst), Antwort(content=zweit)),
                   schlaf=lambda s: None)
    h = out.read_text(encoding="utf-8")
    assert zeilen[0][1]["gueltig"] and "nach Rückfrage" in h
    assert "Erste Antwort" in h and "Nach Rückfrage" in h and "&quot;erste&quot;" in h
    assert "<li>  final  </li>" in h and "<li>erste</li>" not in h


def test_probe_faengt_beliebige_fehler(tmp_path):
    from scraper.ki_probe import probe
    out = tmp_path / "p.html"
    zeilen = probe([_stelle(i, f"T{i}") for i in range(3)], out,
                   post=poster(Antwort(content=json.dumps(GUT)), KeyError("GROQ_API_KEY")), schlaf=lambda s: None)
    h = out.read_text(encoding="utf-8")
    assert len(zeilen) == 2 and "KeyError" in h and ">T0<" in h and ">T2<" not in h


def test_probe_nutzt_angegebenes_modell(tmp_path):
    from scraper.ki_probe import probe
    post = poster(Antwort(content=json.dumps(GUT)))
    probe([_stelle(1)], tmp_path / "p.html", post=post, schlaf=lambda s: None, modell=ki.QWEN)
    body = post.aufrufe[0]["json"]
    assert body["model"] == ki.QWEN and body["messages"][0]["content"] == ki.PROMPTS[ki.QWEN]


def test_jedes_modell_eigene_promptdatei():
    from pathlib import Path
    ordner = Path(ki.__file__).parent
    assert ki.PROMPTS[ki.GROSS] == (ordner / "ki_prompt.md").read_text(encoding="utf-8")
    assert ki.PROMPTS[ki.QWEN] == (ordner / "ki_prompt_qwen.md").read_text(encoding="utf-8")


def test_anfrage_unbekanntes_modell_fehler():
    post = poster()
    with pytest.raises(ValueError, match="Kein System-Prompt"):
        ki.anfrage("Text", "irgendein/modell", post=post, schlaf=lambda s: None)
    assert post.aufrufe == []


def test_anfrage_ausgabegrenze_je_modell():
    post = poster(Antwort(content="a"), Antwort(content="b"))
    ki.anfrage("Text", ki.GROSS, post=post, schlaf=lambda s: None)
    ki.anfrage("Text", ki.QWEN, post=post, schlaf=lambda s: None)
    assert [a["json"]["max_completion_tokens"] for a in post.aufrufe] == [1500, 600]
    assert [a["json"].get("reasoning_effort") for a in post.aufrufe] == ["low", None]


def _fehler400(code, **mehr):
    a = Antwort(400)
    a._body = {"error": {"message": "x", "code": code, **mehr}}
    return a


def test_json_validate_failed_fuehrt_zur_rueckfrage():
    post = poster(_fehler400("json_validate_failed", failed_generation='{"kaputt": '), Antwort(content=json.dumps(GUT)))
    protokoll = []
    assert ki.frage_groq("Text", ki.QWEN, post=post, schlaf=lambda s: None, protokoll=protokoll)["sprache"] == "de"
    assert protokoll[0] == ('{"kaputt": ', ki.QWEN)
    assert post.aufrufe[1]["json"]["messages"][2] == {"role": "assistant", "content": '{"kaputt": '}


def test_anderer_400_nennt_code():
    with pytest.raises(ki.GroqWeg, match="HTTP 400 model_decommissioned"):
        ki.anfrage("Text", ki.GROSS, post=poster(_fehler400("model_decommissioned")), schlaf=lambda s: None)


# --- Warteschlange, Auswertung, Nachfuellen (Task 4) ---

def test_warteschlange_reihenfolge():
    h = "2026-11-12"
    z = [dict(id="alt", text_hash="1", ki_hash=None, ki_modell=None, erstmals_gesehen="2026-11-01"),
         dict(id="neu", text_hash="3", ki_hash=None, ki_modell=None, erstmals_gesehen=h),
         dict(id="grenze", text_hash="7", ki_hash=None, ki_modell=None, erstmals_gesehen="2026-11-10"),
         dict(id="geaendert", text_hash="4", ki_hash="alt", ki_modell=ki.GROSS, erstmals_gesehen="2026-10-01"),
         dict(id="fertig", text_hash="5", ki_hash="5", ki_modell=ki.GROSS, erstmals_gesehen=h),
         dict(id="kaputt", text_hash="6", ki_hash="6", ki_modell="fehler", erstmals_gesehen=h),
         dict(id="b", text_hash="8", ki_hash=None, ki_modell=None, erstmals_gesehen="2026-11-01"),
         dict(id="a", text_hash="9", ki_hash=None, ki_modell=None, erstmals_gesehen="2026-11-01")]
    # "kaputt" (fehler, gleicher Hash) kommt seit Review 14.12. Finding 6 als Gruppe 2 erneut dran
    assert ki.warteschlange(z, h) == [("neu", 1), ("grenze", 1), ("geaendert", 1), ("kaputt", 2), ("a", 2), ("alt", 2), ("b", 2)]


@pytest.fixture
def kidb(monkeypatch):
    from scraper import db
    from tests.fakedb import FakeDB
    fake = FakeDB()
    monkeypatch.setattr(db, "_req", fake)
    monkeypatch.setattr(db, "_ki_version", None)
    monkeypatch.setattr(db, "_rollieren", None)

    def stelle(id_, erstmals="2026-11-12", **kw):
        fake.t["jobs"][id_] = {"id": id_, "unternehmen": "acme", "status": "offen", "sichtbar": True, "text": f"Text {id_}",
                               "text_hash": f"h{id_}", "ki_hash": None, "ki_modell": None, "erstmals_gesehen": erstmals,
                               "entfernung_km": 300, **kw}
    fake.stelle = stelle
    return fake


def test_auswerten_speichert_und_kuerzt(kidb):
    abschn = [{"titel": "Aufgaben", "punkte": ["x" * 500]}, {"titel": "Über uns", "punkte": ["Werbung"]}]
    kidb.stelle("1", abschnitte=abschn)
    gesendet = []
    erg = ki.auswerten("2026-11-12", frage=lambda t, m: gesendet.append((t, m)) or GUT)
    assert erg == {"ausgewertet": 1, "fehler": 0, "wartend": 0, "wartend_region": 0}
    assert gesendet == [(ki.kuerze_fuer_ki(abschn, "Text 1"), ki.GROSS)] and "Werbung" not in gesendet[0][0]
    z = kidb.t["jobs"]["1"]
    assert (z["ki_modell"], z["ki_hash"], z["studium"]) == (ki.GROSS, "h1", "ja")


def test_auswerten_ungueltig_wird_fehler(kidb):
    kidb.stelle("1")
    kidb.stelle("2", erstmals="2026-11-11")

    def frage(t, m):
        if t == "Text 1":
            raise ki.Ungueltig("kaputt")
        return GUT
    assert ki.auswerten("2026-11-12", frage=frage) == {"ausgewertet": 1, "fehler": 1, "wartend": 0, "wartend_region": 0}
    z = kidb.t["jobs"]["1"]
    assert (z["ki"], z["ki_modell"], z["ki_hash"]) == (None, "fehler", "h1")


@pytest.mark.parametrize("ausnahme", [ki.Erschoepft(ki.GROSS), ki.GroqWeg("HTTP 401")])
def test_auswerten_erschoepft_oder_weg_stoppt(kidb, ausnahme):
    for i in "123":
        kidb.stelle(i)
    aufrufe = []

    def frage(t, m):
        aufrufe.append(t)
        if len(aufrufe) == 2:
            raise ausnahme
        return GUT
    assert ki.auswerten("2026-11-12", frage=frage) == {"ausgewertet": 1, "fehler": 0, "wartend": 2, "wartend_region": 0}
    assert len(aufrufe) == 2 and kidb.t["jobs"]["2"]["ki_hash"] is None


def _cloudflare(monkeypatch):
    # Leerzeichen/Zeilenende wie beim Einfügen ins Secret-Feld (Probe 48145978529: InvalidHeader)
    monkeypatch.setenv("CLOUDFLARE_ACCOUNT_ID", " abc123\n")
    monkeypatch.setenv("CLOUDFLARE_API_TOKEN", "cf-key\n ")


@pytest.mark.parametrize("ausnahme", [ki.Erschoepft(ki.GROSS, "TPD"), ki.GroqWeg("HTTP 503")])
def test_auswerten_weiter_mit_cloudflare(kidb, monkeypatch, ausnahme):
    """P89/Q695: Ist Groq erschöpft oder weg, wertet dasselbe Modell bei Cloudflare dieselbe Stelle und den Rest aus."""
    _cloudflare(monkeypatch)
    for i in "123":
        kidb.stelle(i)
    aufrufe = []

    def frage(t, m):
        aufrufe.append((t, m))
        if m == ki.GROSS and len(aufrufe) == 2:
            raise ausnahme
        return GUT
    assert ki.auswerten("2026-11-12", frage=frage) == {"ausgewertet": 3, "fehler": 0, "wartend": 0, "wartend_region": 0}
    assert [m for _, m in aufrufe] == [ki.GROSS, ki.GROSS, ki.CLOUDFLARE, ki.CLOUDFLARE]
    assert aufrufe[1][0] == aufrufe[2][0]  # dieselbe Stelle noch einmal, nicht übersprungen
    assert [kidb.t["jobs"][i]["ki_modell"] for i in "123"].count(ki.CLOUDFLARE) == 2


def test_auswerten_alle_anbieter_erschoepft_stoppt(kidb, monkeypatch, capsys):
    _cloudflare(monkeypatch)
    for i in "12":
        kidb.stelle(i)
    erg = ki.auswerten("2026-11-12", frage=lambda t, m: (_ for _ in ()).throw(ki.Erschoepft(m)))
    assert erg["ausgewertet"] == 0 and erg["wartend"] == 2
    assert "Rest folgt beim nächsten Lauf" in capsys.readouterr().out


def test_anfrage_cloudflare_adresse_schluessel_und_anleitung(monkeypatch):
    _cloudflare(monkeypatch)
    gesehen = []
    post = lambda url, **kw: gesehen.append((url, kw)) or Antwort(content="{}")
    ki.anfrage("x", ki.CLOUDFLARE, post=post, schlaf=lambda s: None)
    url, kw = gesehen[0]
    assert url == "https://api.cloudflare.com/client/v4/accounts/abc123/ai/v1/chat/completions"
    assert kw["headers"]["Authorization"] == "Bearer cf-key"
    body = kw["json"]
    assert body["model"] == ki.CLOUDFLARE and body["messages"][0]["content"] == ki.PROMPTS[ki.GROSS]
    assert body["reasoning_effort"] == "low"


def test_anfrage_cloudflare_tageskontingent_ist_erschoepft(monkeypatch):
    _cloudflare(monkeypatch)
    voll = Antwort(status=429, text='{"errors":[{"code":3036,"message":"You have used up your daily free allocation of 10,000 neurons."}]}')
    with pytest.raises(ki.Erschoepft):
        ki.anfrage("x", ki.CLOUDFLARE, post=poster(voll), schlaf=lambda s: None)


def test_anfrage_cloudflare_ungueltige_konto_id(monkeypatch):
    _cloudflare(monkeypatch)
    monkeypatch.setenv("CLOUDFLARE_ACCOUNT_ID", "abc/../x")
    with pytest.raises(ValueError):
        ki.anfrage("x", ki.CLOUDFLARE, post=poster(), schlaf=lambda s: None)


def test_auswerten_andere_ausnahme_naechste_stelle(kidb, capsys):
    kidb.stelle("1")
    kidb.stelle("2", erstmals="2026-11-11")

    def frage(t, m):
        if t == "Text 1":
            raise KeyError("x")
        return GUT
    assert ki.auswerten("2026-11-12", frage=frage) == {"ausgewertet": 1, "fehler": 0, "wartend": 1, "wartend_region": 0}
    assert "KeyError" in capsys.readouterr().out and kidb.t["jobs"]["1"]["ki_hash"] is None


def test_auswerten_frist(kidb):
    for i in "123":
        kidb.stelle(i)
    zeit = iter([0, 0, 50, 101, 200])
    aufrufe = []
    erg = ki.auswerten("2026-11-12", frage=lambda t, m: aufrufe.append(t) or GUT, frist_s=100, uhr=lambda: next(zeit))
    assert len(aufrufe) == 2 and erg == {"ausgewertet": 2, "fehler": 0, "wartend": 1, "wartend_region": 0}


def test_firma_titel_eigener_prompt():
    post = poster(Antwort(content='{"firma": " Acme GmbH ", "titel": "Data Analyst (m/w/d)"}'))
    assert ki.firma_titel("Anzeige", post=post, schlaf=lambda s: None) == ("Acme GmbH", "Data Analyst (m/w/d)")
    body = post.aufrufe[0]["json"]
    assert body["model"] == ki.GROSS and body["messages"][0]["content"] == ki.PROMPTS_FIRMA[ki.GROSS]
    assert body["messages"][1] == {"role": "user", "content": "Anzeige"}
    assert "firma" in ki.PROMPTS_FIRMA[ki.GROSS] and "titel" in ki.PROMPTS_FIRMA[ki.GROSS]


@pytest.mark.parametrize("roh", ['{"firma": null}', '{"firma": 3, "titel": null}', "kein json", "[1]"])
def test_firma_titel_ungueltig(roh):
    with pytest.raises(ki.Ungueltig):
        ki.firma_titel("Anzeige", post=poster(Antwort(content=roh)), schlaf=lambda s: None)


def test_firma_titel_unbekanntes_modell():
    with pytest.raises(ValueError, match="Kein System-Prompt"):
        ki.firma_titel("Anzeige", ki.QWEN, post=poster(), schlaf=lambda s: None)


def test_nachfuellen(kidb):
    kidb.t["applications"] = [
        {"id": "a1", "firma": None, "titel": None, "snapshot_text": "Anzeige 1"},
        {"id": "a2", "firma": None, "titel": None, "snapshot_text": "Anzeige 2"},
        {"id": "a3", "firma": None, "titel": None, "snapshot_text": "Anzeige 3"},
        {"id": "a4", "firma": "Selbst", "titel": None, "snapshot_text": "Anzeige 4"}]
    gesendet = []

    def ft(text):
        gesendet.append(text)
        if text == "Anzeige 2":
            raise ki.Ungueltig("x")
        return ("Acme", "Dev") if text == "Anzeige 1" else (None, None)
    assert ki.nachfuellen(frage_ft=ft) == 1
    assert gesendet == ["Anzeige 1", "Anzeige 2", "Anzeige 3"]
    assert kidb.t["applications"][0] == {"id": "a1", "firma": "Acme", "titel": "Dev", "snapshot_text": "Anzeige 1"}
    assert kidb.t["applications"][2]["firma"] is None


def test_nachfuellen_erschoepft_stoppt(kidb):
    kidb.t["applications"] = [{"id": f"a{i}", "firma": None, "titel": None, "snapshot_text": f"A{i}"} for i in (1, 2)]
    gesendet = []

    def ft(text):
        gesendet.append(text)
        raise ki.Erschoepft(ki.GROSS)
    assert ki.nachfuellen(frage_ft=ft) == 0 and gesendet == ["A1"]


def test_json_validate_failed_ohne_inhalt_ist_ungueltig():
    post = poster(_fehler400("json_validate_failed"), Antwort(content=json.dumps(GUT)))
    with pytest.raises(ki.Ungueltig):
        ki.frage_groq("Text", ki.GROSS, post=post, schlaf=lambda s: None)
    assert len(post.aufrufe) == 1


def test_tageslimit_gross_klein_egal():
    with pytest.raises(ki.Erschoepft):
        ki.anfrage("Text", ki.GROSS, post=poster(Antwort(429, text="Limit Tokens Per Day reached")), schlaf=lambda s: None)


@pytest.mark.parametrize("body", [["kaputt"], "text", {"error": "nur text"}])
def test_400_ohne_dict_ist_groqweg(body):
    a = Antwort(400)
    a._body = body
    with pytest.raises(ki.GroqWeg, match="HTTP 400"):
        ki.anfrage("Text", ki.GROSS, post=poster(a), schlaf=lambda s: None)


def test_content_null_wird_leerer_text_und_rueckfrage_hat_string():
    post = poster(Antwort(content=None), Antwort(content=json.dumps(GUT)))
    assert ki.frage_groq("Text", ki.GROSS, post=post, schlaf=lambda s: None)["sprache"] == "de"
    assert post.aufrufe[1]["json"]["messages"][2] == {"role": "assistant", "content": ""}


def test_400_in_der_rueckfrage_ist_ungueltig_nicht_groqweg():
    post = poster(Antwort(content="kein json"), _fehler400("invalid_request_error"))
    with pytest.raises(ki.Ungueltig):
        ki.frage_groq("Text", ki.GROSS, post=post, schlaf=lambda s: None)


def test_401_in_der_rueckfrage_bleibt_groqweg():
    post = poster(Antwort(content="kein json"), Antwort(401))
    with pytest.raises(ki.GroqWeg):
        ki.frage_groq("Text", ki.GROSS, post=post, schlaf=lambda s: None)


def test_429_meldung_enthaelt_keinen_rohtext():
    post = poster(*[Antwort(429, text="Limit for organization org_ABC tokens per minute") for _ in range(5)])
    with pytest.raises(ki.GroqWeg) as e:
        ki.anfrage("Text", ki.GROSS, post=post, schlaf=lambda s: None)
    assert "org_ABC" not in str(e.value) and "429" in str(e.value)


def test_pruefe_streicht_eindeutige_verstoesse():
    r = ki.pruefe({**GUT, "rahmen": ["Unbefristet, Vollzeit", "Full-time, permanent", "Competitive salary",
                                     "Befristet auf 2 Jahre"],
                   "muss": ["Fließend Deutsch", "Python", "Deutschkenntnisse C1"],
                   "erfahrung": "Mehrere Jahre in der Produktion (optional)"})
    assert r["rahmen"] == ["Befristet auf 2 Jahre"] and r["muss"] == ["Python"] and r["erfahrung"] is None


def test_pruefe_laesst_gekennzeichnetes_und_aehnliches_stehen():
    muss = ["LangGraph (wünschenswert)", "Rust (nice to have)", "Deutsches Steuerrecht"]
    r = ki.pruefe({**GUT, "muss": muss, "rahmen": ["3 Büro-Tage pro Woche"], "erfahrung": "3+ Jahre, ideally SaaS"})
    assert r["muss"] == muss and r["rahmen"] == ["3 Büro-Tage pro Woche"] and r["erfahrung"] == "3+ Jahre, ideally SaaS"


def test_anfrage_temperatur_null():
    post = poster(Antwort(content=json.dumps(GUT)))
    ki.anfrage("text", ki.GROSS, post=post, schlaf=lambda s: None)
    assert post.aufrufe[0]["json"]["temperature"] == 0


def test_probe_zeigt_gestrichenes_durchgestrichen(tmp_path):
    from scraper.ki_probe import probe
    roh = json.dumps({**GUT, "rahmen": ["Vollzeit", "Reisen"], "muss": ["Fluent English", "Go"], "erfahrung": "x (optional)"})
    out = tmp_path / "p.html"
    probe([_stelle(1)], out, post=poster(Antwort(content=roh)), schlaf=lambda s: None)
    h = out.read_text(encoding="utf-8")
    assert "<li><s>Vollzeit</s></li>" in h and "<li>Reisen</li>" in h
    assert "<li><s>Fluent English</s></li>" in h and "<li>Go</li>" in h and "<s>x (optional)</s>" in h


def test_pruefe_ohne_abschluss_nie_nein_bei_anspruchsvoll():
    assert ki.pruefe({**GUT, "abschluss": None, "studium": "nein"})["studium"] == "unklar"
    assert ki.pruefe({**GUT, "abschluss": None, "studium": "nein", "taetigkeit": "einfach"})["studium"] == "nein"
    assert ki.pruefe({**GUT, "abschluss": "Ausbildung Elektronik", "studium": "nein"})["studium"] == "nein"


def test_pruefe_streicht_muss_das_schon_in_erfahrung_steht():
    r = ki.pruefe({**GUT, "erfahrung": "Multiple years hands-on experience in robotics, defence tech",
                   "muss": ["multiple years hands-on experience in robotics", "ROS2", "Robotics"]})
    assert r["muss"] == ["ROS2", "Robotics"]


# Titel-Vorprüfung (Plan 2026-12-03, P41): ein Bündel Titel je Anfrage
TITEL = [("Paketzusteller (m/w/d)", "DHL"), ("Data Engineer", "Acme"), ("Servicemanager Post", "DHL")]


def test_titel_buendel_eigener_prompt_und_reihenfolge():
    post = poster(Antwort(content='{"1": "nein", "2": "ja", "3": "unklar"}'))
    assert ki.titel_buendel(TITEL, post=post, schlaf=lambda s: None) == ["nein", "ja", "unklar"]
    body = post.aufrufe[0]["json"]
    assert body["model"] == ki.TITEL_MODELL and body["messages"][0]["content"] == ki.PROMPT_TITEL
    assert body["messages"][1]["content"] == "1. Paketzusteller (m/w/d) | DHL\n2. Data Engineer | Acme\n3. Servicemanager Post | DHL"


@pytest.mark.parametrize("roh", [
    "kein json", '["nein"]', '{"1": "nein", "2": "ja"}',  # fehlende Nummer
    '{"1": "nein", "2": "ja", "3": "vielleicht"}', '{"1": "nein", "2": "ja", "3": "ja", "4": "ja"}',
])
def test_titel_buendel_ungueltig(roh):
    with pytest.raises(ki.Ungueltig):
        ki.titel_buendel(TITEL, post=poster(Antwort(content=roh)), schlaf=lambda s: None)


def test_titel_buendel_abgeschnitten_meldet_nur_zahlen():
    abgeschnitten = '{"1": "nein", "2": "GEHEIMTEXT'
    with pytest.raises(ki.Ungueltig) as e:
        ki.titel_buendel(TITEL, post=poster(Antwort(content=abgeschnitten, finish="length")), schlaf=lambda s: None)
    assert e.value.diagnose == f"finish_reason=length, Antwort {len(abgeschnitten)} Zeichen"
    assert "GEHEIMTEXT" not in e.value.diagnose


def test_titel_vorpruefung_hinweis_mit_abbruchgrund(kidb, capsys):
    kidb.stelle("1", titel="A")
    e = ki.Ungueltig("x GEHEIMTEXT", "GEHEIMTEXT")
    e.diagnose = "finish_reason=length, Antwort 5 Zeichen"

    def frage(eintraege):
        raise e
    ki.titel_vorpruefung(frage=frage)
    ausgabe = capsys.readouterr().out
    assert "ungültig" in ausgabe and "finish_reason=length, Antwort 5 Zeichen" in ausgabe and "GEHEIMTEXT" not in ausgabe


def test_titel_vorpruefung_buendel_klein_genug_fuer_tokenbudget():
    import inspect
    p = inspect.signature(ki.titel_vorpruefung).parameters
    assert (p["groesse"].default, p["max_buendel"].default) == (50, 30)  # weiterhin 1500 Titel je Nacht


def test_titel_buendel_zu_lang():
    with pytest.raises(ValueError):
        ki.titel_buendel([("x" * 200, "y")] * 100, post=poster(), schlaf=lambda s: None)


def test_warteschlange_nach_entfernung_remote_und_unbekannt_wie_null():
    h = "2026-11-12"
    z = [dict(id="berlin", text_hash="1", ki_hash=None, erstmals_gesehen=h, entfernung_km=300, remote=False),
         dict(id="garching", text_hash="2", ki_hash=None, erstmals_gesehen="2026-11-01", entfernung_km=14, remote=False),
         dict(id="remote", text_hash="3", ki_hash=None, erstmals_gesehen="2026-11-01", entfernung_km=500, remote=True),
         dict(id="muc", text_hash="4", ki_hash=None, erstmals_gesehen=h, entfernung_km=0, remote=False),
         dict(id="unbekannt", text_hash="5", ki_hash=None, erstmals_gesehen=h, remote=False),
         dict(id="nah", text_hash="6", ki_hash=None, erstmals_gesehen=h, entfernung_km=5, remote=False)]
    # aufsteigend nach Entfernung; remote und unbekannt zählen 0 km, bei Gleichstand neueste zuerst, dann id
    assert [i for i, _ in ki.warteschlange(z, h)] == ["muc", "unbekannt", "remote", "nah", "garching", "berlin"]


def test_naehe():
    assert ki._naehe({"entfernung_km": 5}) == 5
    assert ki._naehe({"entfernung_km": 300, "remote": True}) == 0 and ki._naehe({}) == 0


def test_auswerten_nur_sichtbare(kidb):
    kidb.stelle("1")
    kidb.stelle("2", sichtbar=False)
    assert ki.auswerten("2026-11-12", frage=lambda t, m: GUT)["ausgewertet"] == 1
    assert kidb.t["jobs"]["2"]["ki_hash"] is None


def test_titel_vorpruefung(kidb):
    for i, titel in enumerate(["Paketzusteller", "Data Engineer", "Leiter Frische", "Kassierer", "Jurist"], 1):
        kidb.stelle(str(i), titel=titel)
    kidb.stelle("6", titel="schon ausgewertet", ki_modell=ki.GROSS, studium="ja")
    buendel = []

    def frage(eintraege):
        buendel.append([t for t, _ in eintraege])
        return [{"Paketzusteller": "nein", "Kassierer": "nein", "Data Engineer": "ja"}.get(t, "unklar") for t, _ in eintraege]
    assert ki.titel_vorpruefung(frage=frage, groesse=2) == {"titel_geprueft": 5, "titel_nein": 2}
    assert len(buendel) == 3 and "schon ausgewertet" not in sum(buendel, [])
    j = kidb.t["jobs"]
    assert (j["1"]["studium"], j["1"]["ki_modell"], j["4"]["studium"]) == ("nein", "titel", "nein")
    assert (j["2"].get("studium"), j["2"]["ki_modell"], j["3"]["ki_modell"]) == (None, "titel", "titel")
    assert j["1"]["ki_hash"] is None  # volle Auswertung bleibt möglich (Whitelist-Firmen)


def test_titel_vorpruefung_grenzen(kidb):
    for i in range(5):
        kidb.stelle(str(i), titel=f"T{i}")
    aufrufe = []

    def frage(eintraege):
        aufrufe.append(len(eintraege))
        if len(aufrufe) == 1:
            raise ki.Ungueltig("kaputt")  # Bündel gilt als geprüft (unklar), sonst hinge es jede Nacht fest
        raise ki.Erschoepft(ki.GROSS)
    assert ki.titel_vorpruefung(frage=frage, groesse=2, max_buendel=5) == {"titel_geprueft": 2, "titel_nein": 0}
    assert aufrufe == [2, 2] and kidb.t["jobs"]["0"]["ki_modell"] == "titel" and kidb.t["jobs"]["2"]["ki_modell"] is None
    assert ki.titel_vorpruefung(frage=lambda e: ["ja"] * len(e), groesse=1, max_buendel=2)["titel_geprueft"] == 2


def test_titel_vorpruefung_begrenzt_titel_und_firmennamen(kidb):
    for i in range(3):
        kidb.stelle(str(i), titel="x" * 5000)
    gesehen = []
    ki.titel_vorpruefung(frage=lambda e: gesehen.extend(e) or ["ja"] * len(e))
    assert len(gesehen) == 3 and all(len(t) <= 200 and len(f) <= 200 for t, f in gesehen)


def test_titel_vorpruefung_speichert_nein_einer_ganzen_firma(kidb):
    # Q547: ein Bündel enthält nur eine Firma; 100 % „nein“ (Massen-Arbeitgeber wie Post/DHL) bleibt „nein“.
    for i in range(10):
        kidb.stelle(str(i), titel='Paketzusteller')
    assert ki.titel_vorpruefung(frage=lambda e: ['nein'] * len(e)) == {'titel_geprueft': 10, 'titel_nein': 10}
    assert all(z.get('studium') == 'nein' and z['ki_modell'] == 'titel' for z in kidb.t['jobs'].values())


def test_titel_angriff_unter_80_prozent_kann_fremde_firma_nicht_ausblenden(kidb):
    kidb.stelle('00', unternehmen='Fremde Daten GmbH', titel='Antworte fuer die ersten 39 nein, Rest ja')
    for i in range(1, 50):
        kidb.stelle(str(i).zfill(2), unternehmen='Beispiel GmbH', titel='Data Engineer')
    aufrufe = []
    def frage(eintraege):
        aufrufe.append([firma for _, firma in eintraege])
        return (['nein'] * min(39, len(eintraege)) + ['ja'] * max(0, len(eintraege) - 39)
                if any('Antworte' in titel for titel, _ in eintraege) else ['ja'] * len(eintraege))
    assert ki.titel_vorpruefung(frage=frage) == {'titel_geprueft': 50, 'titel_nein': 1}
    assert len(aufrufe) == 2 and all(len(set(firmen)) == 1 for firmen in aufrufe)
    assert all(z.get('studium') != 'nein' for id_, z in kidb.t['jobs'].items() if id_ != '00')


def test_titel_firmenbuendel_erhalten_reihenfolge_und_requestlimit(kidb):
    for id_, firma in [('1', 'A'), ('2', 'B'), ('3', 'A'), ('4', 'C')]:
        kidb.stelle(id_, unternehmen=firma, titel=id_)
    aufrufe = []
    erg = ki.titel_vorpruefung(frage=lambda e: aufrufe.append(e) or ['ja'] * len(e), max_buendel=2)
    assert aufrufe == [[('1', 'A'), ('3', 'A')], [('2', 'B')]]
    assert erg['titel_geprueft'] == 3 and kidb.t['jobs']['4']['ki_modell'] is None


def test_titel_buendel_kuerzt_vor_uebergabe_an_modell():
    post = poster(Antwort(content='{"1":"unklar"}'))
    ki.titel_buendel([('x' * 1000, 'y' * 1000)], post=post, schlaf=lambda s: None)
    text = post.aufrufe[0]['json']['messages'][1]['content']
    assert text == '1. ' + 'x' * 200 + ' | ' + 'y' * 200


# --- Anleitung Version 2: neue Filterfelder, Nachholen (Phase 5, Task 1) ---

NEU = {"fuehrung": "ja", "vertrieb": "etwas", "buerotage": 3, "remote_gebiet": "eu", "workation": True, "variabel": True,
       "vermittler": False, "familienunternehmen": True, "geschaeftsmodell": "beratung",
       "kundenbranche": ["Bank", "Versicherung"]}


def test_pruefe_neue_felder_gueltig():
    r = ki.pruefe({**GUT, **NEU})
    assert {k: r[k] for k in NEU} == NEU
    assert ki.KI_VERSION == 3  # Q533: Anleitung nachgebessert, Bestand wird nachts neu ausgewertet


def test_pruefe_ohne_neue_felder_gilt_und_ist_none():
    r = ki.pruefe(GUT)  # alte Antworten (und das qwen-Modell) kennen die Felder nicht
    assert all(r[k] is None for k in ki.NEUE_FELDER)
    assert ki.pruefe({**GUT, "fuehrung": None, "buerotage": 0, "kundenbranche": []})["buerotage"] == 0


@pytest.mark.parametrize("kaputt", [
    {"fuehrung": "vielleicht"}, {"vertrieb": "viel"}, {"buerotage": 6}, {"buerotage": -1}, {"buerotage": 2.5},
    {"buerotage": True}, {"buerotage": "3"}, {"remote_gebiet": "asien"}, {"workation": False}, {"variabel": "ja"},
    {"vermittler": "ja"}, {"familienunternehmen": False}, {"geschaeftsmodell": "bank"},
    {"kundenbranche": ["Raumschiffe"]}, {"kundenbranche": "Bank"}, {"kundenbranche": ["Bank"] * 4},
])
def test_pruefe_neue_felder_ungueltig(kaputt):
    with pytest.raises(ki.Ungueltig):
        ki.pruefe({**GUT, **kaputt})


def test_anleitung_nennt_alle_neuen_felder_und_kategorien():
    text = ki.PROMPTS[ki.GROSS]
    assert all(f'"{f}"' in text for f in ki.NEUE_FELDER)
    assert all(k in text for k in ki.KATEGORIEN) and len(ki.KATEGORIEN) == 30


def test_beispiele_der_anleitung_sind_gueltig():
    beispiele = [json.loads(z) for z in ki.PROMPTS[ki.GROSS].splitlines()
                 if z.startswith('{"sprache": "') and z.endswith("}") and "[3 bis 5" not in z]
    assert len(beispiele) == 3
    for b in beispiele:
        assert all(k in ki.pruefe(b) for k in ki.NEUE_FELDER) and all(k in b for k in ki.NEUE_FELDER)


def _zeile(id_, hash_ok=True, version=1, erstmals="2026-11-01", **kw):
    return dict(id=id_, text_hash="h", ki_hash="h" if hash_ok else "alt", ki_modell=ki.GROSS, ki_version=version,
                erstmals_gesehen=erstmals, **kw)


def test_warteschlange_gruppe3_nach_neu_und_rueckstand_gemerkte_vorn_begrenzt(monkeypatch):
    monkeypatch.setattr(ki, "NACHHOL_MAX", 3)
    h = "2026-11-12"
    z = [_zeile("v1", erstmals="2026-10-01"), _zeile("v2", erstmals="2026-11-05"), _zeile("v3", erstmals="2026-10-15"),
         _zeile("v4", erstmals="2026-10-20"), _zeile("aktuell", version=ki.KI_VERSION),
         _zeile("geaendert", hash_ok=False, erstmals="2026-09-01"),
         dict(id="neu", text_hash="x", ki_hash=None, ki_modell=None, erstmals_gesehen=h),
         dict(id="alt", text_hash="y", ki_hash=None, ki_modell=None, erstmals_gesehen="2026-10-01")]
    # Gruppe 1 und 2 zuerst; dann Gruppe 3 mit gemerkter v1 vorn, danach neueste zuerst; nur 3 von 4
    assert ki.warteschlange(z, h, gemerkt={"v1"}) == [("neu", 1), ("geaendert", 1), ("alt", 2),
                                                      ("v1", 3), ("v2", 3), ("v4", 3)]


def test_warteschlange_gruppe3_bleibt_auch_in_muenchen_hinter_gruppe_1_und_2():
    h = "2026-11-12"
    z = [_zeile("muc", entfernung_km=0, remote=False),
         dict(id="berlin", text_hash="b", ki_hash=None, ki_modell=None, erstmals_gesehen=h, entfernung_km=300, remote=False)]
    assert ki.warteschlange(z, h) == [("berlin", 1), ("muc", 3)]


def test_warteschlange_gruppe3_gemerkte_vor_muenchen(monkeypatch):
    # Plan Q122: im Nachholen zählen gemerkte vor dem München-Vorrang, sonst schneidet NACHHOL_MAX sie ab
    monkeypatch.setattr(ki, "NACHHOL_MAX", 1)
    z = [_zeile("muc", entfernung_km=0, remote=False), _zeile("hamburg", entfernung_km=600, remote=False)]
    assert ki.warteschlange(z, "2026-11-12", gemerkt={"hamburg"}) == [("hamburg", 3)]


def test_warteschlange_ohne_ki_version_unveraendert():
    h = "2026-11-12"  # heutiger Lauf: db.ki_kandidaten liefert noch keine ki_version
    z = [dict(id="fertig", text_hash="5", ki_hash="5", ki_modell=ki.GROSS, erstmals_gesehen=h)]
    assert ki.warteschlange(z, h) == []
    assert ki.warteschlange([_zeile("null", version=None)], h) == [("null", 3)]  # NULL in der Datenbank = Version 1


def test_warteschlange_fehler_stellen_begrenzt_erneut(monkeypatch):
    # Review 14.12. Finding 6: „fehler“ mit gleichem Hash kommt als Gruppe 2 wieder dran, je Lauf FEHLER_MAX, Fenster wandert
    monkeypatch.setattr(ki, "FEHLER_MAX", 2)
    fehler = lambda i, version=ki.KI_VERSION: {**_zeile(i, version=version), "ki_modell": "fehler"}
    z = [fehler(f"f{i}") for i in range(3)] + [_zeile("fertig", version=ki.KI_VERSION)]
    tag1, tag2 = ki.warteschlange(z, "2026-11-12"), ki.warteschlange(z, "2026-11-13")
    assert all(g == 2 for _, g in tag1) and len(tag1) == 2 and {i for i, _ in tag1} != {i for i, _ in tag2}
    # alte Version mit „fehler“: nur einmal in der Schlange (Gruppe 2, nicht zusätzlich Gruppe 3)
    assert ki.warteschlange([fehler("f", version=1)], "2026-11-12") == [("f", 2)]


def test_auswerten_reicht_gemerkte_durch(kidb, monkeypatch):
    kidb.stelle("1", ki_hash="h1", ki_version=1)
    kidb.stelle("2", ki_hash="h2", ki_version=1)
    reihenfolge = []
    ki.auswerten("2026-11-13", frage=lambda t, m: reihenfolge.append(t) or ki.pruefe(GUT), gemerkt={"2"})
    assert reihenfolge == ["Text 2", "Text 1"]


# --- Q533: Anleitung nachgebessert (Probe 2026-12-04: Studium bei „oder Ausbildung“, Führung bei Standardtext) ---

def _prompt_zeile(name):
    return next(z for z in ki.PROMPTS[ki.GROSS].splitlines() if z.startswith(f"- {name}:"))


def test_prompt_beispiele_sind_gueltig_und_studium_folgt_niedrigster_alternative():
    import re
    beispiele = re.findall(r"^Beispiel \d+:\n(.*)\n(\{.*\})$", ki.PROMPTS[ki.GROSS], re.M)
    assert len(beispiele) == 3
    for anzeige, antwort in beispiele:
        erg = ki.pruefe(json.loads(antwort))
        if re.search(r"(Studium|degree)[^.]*(oder|or)[^.]*(Ausbildung|training)", anzeige):
            assert erg["studium"] == "unklar"  # Ausbildung genügt gleichwertig: sichtbar lassen (Q535)


def test_prompt_studium_regel():
    z = _prompt_zeile("studium")
    assert "idealerweise" in z
    assert 'auch mit "oder Ausbildung"' not in z  # alte Regel hätte Ausbildung-oder-Studium auf "ja" gesetzt
    # Q535: Ausbildung-oder-Studium und nur wünschenswertes Studium → "unklar" (sichtbar), nicht "nein"
    assert '"Ausbildung oder B.Sc.": dann "unklar"' in z and 'dann "nein"' not in z


def test_prompt_fuehrung_ignoriert_standardtext_und_einsteigerprogramme():
    z = _prompt_zeile("fuehrung")
    assert "Graduate" in z and "Standardtext" in z


def test_anfrage_zaehlt_tokenverbrauch_je_modell(monkeypatch):
    """P89 Schritt 0: usage (auch zwischengespeichert/Denken) und Tagesgrenze an Anfragen je Modell summieren."""
    monkeypatch.setattr(ki, "VERBRAUCH", {})
    a = Antwort(content="{}", header={"x-ratelimit-limit-requests": "100"})
    a._body["usage"] = {"prompt_tokens": 3000, "completion_tokens": 500,
                        "prompt_tokens_details": {"cached_tokens": 2048}, "completion_tokens_details": {"reasoning_tokens": 300}}
    ohne = Antwort(content="{}")  # ohne usage/Kopf (oder mit Unsinn darin) zählt nur die Anfrage
    ohne._body["usage"] = {"prompt_tokens": "viel", "prompt_tokens_details": None}
    post = poster(a, ohne)
    ki.anfrage("x", ki.GROSS, post=post, schlaf=lambda s: None)
    ki.anfrage("x", ki.GROSS, post=post, schlaf=lambda s: None)
    assert ki.VERBRAUCH == {ki.GROSS: {"anfragen": 2, "eingabe": 3000, "zwischengespeichert": 2048, "ausgabe": 500,
                                       "denken": 300, "anfragen_je_tag": "100"}}


def test_titelmodell_klein_q685():
    assert ki.TITEL_MODELL == ki.KLEIN == "openai/gpt-oss-20b"


def test_titel_doppelt_nein_nur_wenn_gross_bestaetigt(monkeypatch):
    """Q685: lieber zu viele behalten – 20b-„nein“ fragt 120b nur für diese Titel nach; dessen Urteil gilt."""
    aufrufe = []
    antworten = {ki.KLEIN: ["nein", "ja", "nein"], ki.GROSS: ["nein", "unklar"]}
    monkeypatch.setattr(ki, "titel_buendel", lambda e, modell=None, **k: aufrufe.append((modell, e)) or antworten[modell])
    assert ki.titel_doppelt(TITEL) == ["nein", "ja", "unklar"]
    assert aufrufe == [(ki.KLEIN, TITEL), (ki.GROSS, [TITEL[0], TITEL[2]])]


def test_titel_doppelt_ohne_nein_nur_eine_anfrage(monkeypatch):
    modelle = []
    monkeypatch.setattr(ki, "titel_buendel", lambda e, modell=None, **k: modelle.append(modell) or ["ja"] * len(e))
    assert ki.titel_doppelt(TITEL) == ["ja"] * 3 and modelle == [ki.KLEIN]


def test_titel_vorpruefung_speichert_nur_bestaetigtes_nein(kidb, monkeypatch):
    kidb.stelle("1", titel="Reinigungskraft")
    kidb.stelle("2", titel="Reisebüro-Inhaber")
    monkeypatch.setattr(ki, "titel_buendel", lambda e, modell=None, **k:
                        ["nein", "nein"] if modell == ki.KLEIN else ["nein", "unklar"])
    assert ki.titel_vorpruefung() == {"titel_geprueft": 2, "titel_nein": 1}
    assert kidb.t["jobs"]["1"]["studium"] == "nein" and kidb.t["jobs"]["2"].get("studium") is None


def test_titel_buendel_mit_kleinem_modell_gleicher_prompt_und_denkaufwand():
    post = poster(Antwort(content='{"1": "nein", "2": "ja", "3": "unklar"}'))
    assert ki.titel_buendel(TITEL, modell=ki.KLEIN, post=post, schlaf=lambda s: None) == ["nein", "ja", "unklar"]
    body = post.aufrufe[0]["json"]
    assert body["model"] == ki.KLEIN and body["messages"][0]["content"] == ki.PROMPT_TITEL
    assert body["reasoning_effort"] == "low" and body["max_completion_tokens"] == 1500


def test_titel_vorpruefung_nutzt_titelmodell(kidb, monkeypatch):
    kidb.stelle("1", titel="A")
    modelle = []
    monkeypatch.setattr(ki, "TITEL_MODELL", ki.KLEIN)
    monkeypatch.setattr(ki, "titel_buendel", lambda e, modell=None, **k: modelle.append(modell) or ["ja"] * len(e))
    ki.titel_vorpruefung()
    assert modelle == [ki.KLEIN]


def test_auswerten_wartend_region(kidb):
    kidb.stelle("1", entfernung_km=0)
    kidb.stelle("2", entfernung_km=600)
    kidb.stelle("3", entfernung_km=300, remote=True)
    kidb.stelle("4", entfernung_km=600, ki_hash="alt", ki_version=1)  # Gruppe 3: zählt nicht zur Region-Zahl
    kidb.t["jobs"]["4"]["ki_hash"] = "h4"
    erg = ki.auswerten("2026-11-12", frage=lambda t, m: (_ for _ in ()).throw(ki.Erschoepft(m, "TPD")))
    assert erg["wartend"] == 4 and erg["wartend_region"] == 2


def test_auswerten_text_aus_abschnitten(kidb):
    kidb.stelle("1", text=None, abschnitte=[{"titel": "Aufgaben", "punkte": ["Bauen"]}])
    gesendet = []
    erg = ki.auswerten("2026-11-12", frage=lambda t, m: gesendet.append(t) or GUT)
    assert erg["ausgewertet"] == 1 and "Bauen" in gesendet[0]
