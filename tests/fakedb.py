"""In-Memory-Ersatz fuer db._req (PostgREST), nur so viel wie der Scraper braucht."""
import re

from scraper.fehler import DatenbankFehler


MIT_INHALT = "(abschnitte.neq.[],text.neq.)"


def _mit_inhalt(z):  # SQL: abschnitte <> '[]' or text <> ''; NULL fällt von selbst heraus
    return bool(z.get("abschnitte")) or bool(z.get("text"))


def _in(p):
    """Dekodiert genau das Format von db._in: in.("a","b\"c")."""
    assert p.startswith("in.(") and p.endswith(")")
    s, werte, i = p[4:-1], [], 0
    while i < len(s):
        assert s[i] == '"'
        i, w = i + 1, ""
        while s[i] != '"':
            if s[i] == "\\":
                i += 1
            w, i = w + s[i], i + 1
        werte.append(w)
        i += 1
        if i < len(s):
            assert s[i] == ","
            i += 1
    return werte


class FakeDB:
    def __init__(self):
        self.ohne_spalten = False
        self.ohne_funktion = False
        self.ohne_logo_spalte = False
        self.ohne_ki_spalten = False
        self.ohne_nachruesten = False
        self.ohne_original = True
        self.ohne_whitelist = False
        self.ohne_deutsch = False
        self.ohne_ki_version = False
        self.pruefungen_ki_version = 0
        self.ohne_verworfene = False
        self.ohne_nein_loeschen = False
        self.fehler_nein_loeschen = False
        self.rpc_loeschen = 0
        self.rpc_nein = 0
        self.nachgeruestet = 0
        self.pruefungen = 0
        self.platzwart = []  # Antworten von rpc/platzwart nacheinander; leer = nichts zu kürzen
        self.platzwart_aufrufe = []
        self.fehler_platzwart = False
        self.t = {"companies": {}, "jobs": {}, "laeufe": [], "applications": [], "verworfene_seiten": {}}

    def __call__(self, method, pfad, params=None, json=None, headers=None):
        params = params or {}
        if method == "GET" and str(params.get("id", "")).startswith("gt."):  # Folgeseite von db._alle_zeilen
            alle = self(method, pfad, {**{k: v for k, v in params.items() if k != "id"}, "offset": 0, "limit": 10**9}, json, headers)
            return [z for z in alle if z["id"] > params["id"][3:]][:params["limit"]]
        if pfad == "verworfene_seiten":
            return self._verworfene(method, params, json)
        if method == 'GET' and pfad == 'jobs' and params.get('select') == 'anforderungs_hash':
            raise RuntimeError('Supabase GET jobs: 400 column anforderungs_hash does not exist')
        if method=='GET' and pfad=='companies' and params.get('select') in ('herkunft', 'fuer_alle'):
            raise RuntimeError('Supabase GET companies: 400 column herkunft does not exist')
        if method == 'POST' and pfad in ('rpc/bereinige_ranking_ausgaben', 'rpc/speichere_firmen_gesundheit'):
            return None
        elif method == "POST" and pfad == "rpc/snapshot_nachruesten":
            self.nachgeruestet += 1
            if self.ohne_funktion:
                raise RuntimeError("Supabase POST rpc/snapshot_nachruesten: 404 {\"code\":\"PGRST202\"}")
            return 3
        elif method == "POST" and pfad == "rpc/nein_ausblenden":
            self.rpc_nein += 1
            if self.ohne_whitelist:
                raise RuntimeError("Supabase POST Abfrage: 404 PGRST202")
            treffer = [z for z in self.t["jobs"].values() if z.get("studium") == "nein" and z["status"] == "offen" and z["sichtbar"]]
            for z in treffer:
                z["sichtbar"] = False
            return len(treffer)
        elif method == "POST" and pfad == "rpc/nein_loeschen":
            self.rpc_loeschen += 1
            if self.fehler_nein_loeschen:
                raise RuntimeError("Supabase POST rpc/nein_loeschen: 500 57014 statement timeout")
            if self.ohne_nein_loeschen:
                raise RuntimeError("Supabase POST rpc/nein_loeschen: 404 PGRST202")
            weg = [i for i, z in self.t["jobs"].items() if z.get("studium") == "nein" and z["status"] == "offen"]
            for i in weg:
                del self.t["jobs"][i]
            return len(weg)
        elif method == "POST" and pfad == "rpc/platzwart":
            self.platzwart_aufrufe.append(json)
            if self.fehler_platzwart:
                raise DatenbankFehler("POST", "rpc/platzwart", status=500)
            return self.platzwart.pop(0) if self.platzwart else {"physisch": 0, "belegt": 0, "gekuerzt": 0, "gekuerzt_bytes": 0,
                                                                  "grenze_km": None, "weiter": False, "nichts_mehr": False}
        elif method == "POST" and pfad == "laeufe":
            self.t["laeufe"].append(json)
            return [{"id": len(self.t["laeufe"])}]  # return=representation wie PostgREST
        elif method == "PATCH" and pfad == "laeufe":
            self.t["laeufe"][int(params["id"][3:]) - 1].update(json)
        elif method == "GET" and pfad == "laeufe":
            rows = sorted(self.t["laeufe"], key=lambda l: l["datum"], reverse=True)
            return [{"datum": l["datum"], "bericht": l["bericht"]} for l in rows[:params["limit"]]]
        elif method == "GET" and pfad == "firmen_gesundheit":
            return list(self.t.get("firmen_gesundheit", []))
        elif method == "POST":
            assert "merge-duplicates" in headers["Prefer"]
            key = params["on_conflict"]
            for z in json:
                if self.ohne_spalten:
                    assert not {"abschnitte", "land", "steckbrief"} & set(z)
                if self.ohne_deutsch:
                    assert "deutsch_stufe" not in z
                self.t[pfad].setdefault(z[key], {}).update(z)  # merge wie PostgREST
        elif method == "GET" and pfad == "jobs" and params.get("select") == "arbeitsorte":
            return []  # Migration 036 vorhanden
        elif method == "GET" and pfad == "jobs" and params.get("select") == "gekuerzt_am":
            return []  # Migration 056 vorhanden
        elif method == "GET" and pfad == "ortsverzeichnis":
            return []
        elif method == "GET" and pfad == "jobs" and params.get("select") == "id,ort,staedte,arbeitsorte":
            return []  # nichts ohne Entfernung
        elif method == "GET" and pfad == "jobs" and params.get("select") == "deutsch_stufe":
            if self.ohne_deutsch:
                raise RuntimeError("Supabase GET jobs: 400 column jobs.deutsch_stufe does not exist")
            return []
        elif method == "GET" and pfad == "jobs" and params.get("select") == "id,text,abschnitte,steckbrief":
            assert params["status"] == "eq.offen" and params["or"] == MIT_INHALT and "text" not in params and params["steckbrief->deutsch"] == "is.null"
            rows = sorted((z for z in self.t["jobs"].values() if z["status"] == "offen" and _mit_inhalt(z)
                           and not (z.get("steckbrief") or {}).get("deutsch")), key=lambda z: z["id"])
            rows = rows[params.get("offset", 0):][:params["limit"]]
            return [{k: z.get(k) for k in ("id", "text", "abschnitte", "steckbrief")} for z in rows]
        elif method == "GET" and pfad == "jobs" and params.get("select") == "ki_version":
            self.pruefungen_ki_version += 1
            if self.ohne_ki_version:
                raise RuntimeError("Supabase GET jobs: 400 column jobs.ki_version does not exist")
            return []
        elif method == "GET" and pfad == "jobs" and params.get("select", "").startswith("id,unternehmen,titel,status,"):
            assert (params["status"], params["sichtbar"]) == ("eq.offen", "eq.true")
            rows = sorted((z for z in self.t["jobs"].values() if z["status"] == "offen" and z["sichtbar"]), key=lambda z: z["id"])
            return [{k: z.get(k) for k in params["select"].split(",")} for z in rows[params["offset"]:params["offset"] + params["limit"]]]
        elif method == "GET" and pfad == "jobs" and params.get("select") == "id,unternehmen,titel,geschlossen_am:zuletzt_gesehen":
            ab = params["zuletzt_gesehen"][4:]
            rows = sorted((z for z in self.t["jobs"].values() if z["status"] == "geschlossen" and (z.get("zuletzt_gesehen") or "") >= ab), key=lambda z: z["id"])
            return [{"id": z["id"], "unternehmen": z["unternehmen"], "titel": z.get("titel"), "geschlossen_am": z["zuletzt_gesehen"]}
                    for z in rows[params["offset"]:params["offset"] + params["limit"]]]
        elif method == "GET" and pfad == "applications" and params.get("select") == "job_id" and "status" in params:
            assert (params["status"], params["job_id"]) == ("eq.gemerkt", "not.is.null")
            rows = [a for a in self.t["applications"] if a.get("status") == "gemerkt" and a.get("job_id")]
            return [{"job_id": a["job_id"]} for a in rows[params["offset"]:params["offset"] + params["limit"]]]
        elif method == "GET" and pfad == "jobs" and params.get("select") == "ki":
            if self.ohne_ki_spalten:
                raise RuntimeError("Supabase GET jobs: 400 column jobs.ki does not exist")
            return []
        elif method == "GET" and pfad == "jobs" and params.get("select", "").startswith("id,text_hash"):
            assert params["status"] == "eq.offen" and params["or"] == MIT_INHALT and "text" not in params
            rows = [z for z in self.t["jobs"].values() if z["status"] == "offen" and _mit_inhalt(z)
                    and (params.get("sichtbar") != "eq.true" or z["sichtbar"])
                    and (params.get("dublette_von") != "is.null" or z.get("dublette_von") is None)]
            rows.sort(key=lambda z: z["id"])
            rows = rows[params["offset"]:params["offset"] + params["limit"]]
            return [{k: z.get(k) for k in params["select"].split(",")} for z in rows]
        elif method == "GET" and pfad == "jobs" and params.get("select") == "text,abschnitte":
            return [{"text": z.get("text"), "abschnitte": z.get("abschnitte")} for z in self.t["jobs"].values() if z["id"] == params["id"][3:]]
        elif method == "PATCH" and pfad == "jobs" and "studium" in params:
            assert {k: v for k, v in params.items() if k != "select"} == {"studium": "eq.nein", "status": "eq.offen",
                                                                          "sichtbar": "eq.true"}
            self.letzte_params = params
            treffer = [z for z in self.t["jobs"].values()
                       if z.get("studium") == "nein" and z["status"] == "offen" and z["sichtbar"]]
            for z in treffer:
                z.update(json)
            return [{"id": z["id"]} for z in treffer]
        elif method == "PATCH" and pfad == "jobs" and params["id"].startswith("eq."):
            assert not (self.ohne_ki_version and "ki_version" in json)
            self.t["jobs"][params["id"][3:]].update(json)
        elif method == "GET" and pfad == "applications" and params.get("select") == "id,snapshot_text":
            assert params["firma"] == params["titel"] == "is.null"
            return [{"id": a["id"], "snapshot_text": a["snapshot_text"]} for a in self.t["applications"]
                    if a["firma"] is None and a["titel"] is None]
        elif method == "GET" and pfad == "admins":
            return []  # keine Admin-Konten: db._gerecht fragt dann nur die übrigen ab
        elif method == "GET" and pfad == "applications" and params.get("select") == "id,owner_id,link,firma":
            if self.ohne_nachruesten:
                raise RuntimeError("Supabase GET applications: 400 42703")
            assert params["nachruesten"] == "eq.true"
            return [{"id": a["id"], "owner_id": a.get("owner_id"), "link": a["link"], "firma": a.get("firma")}
                    for a in self.t["applications"] if a.get("nachruesten")][:params["limit"]]
        elif method == "GET" and pfad == "applications" and params.get("select", "").startswith("id,owner_id,geaendert_am,"):
            if self.ohne_original:
                raise RuntimeError("Supabase GET applications: 400 42703")
            rows = [dict(a) for a in self.t["applications"] if isinstance(a, dict)]
            for k in ('id','owner_id','original_suche'):
                if k in params:
                    rows = [a for a in rows if a.get(k) == params[k][3:]]
            return rows[:params.get('limit',20)]
        elif method == "PATCH" and pfad == "applications":
            # wie PostgREST: alle Filter "is.null" müssen passen
            leer = [k for k, v in params.items() if v == "is.null"]
            for a in self.t["applications"]:
                if a["id"] == params["id"][3:] and all(a.get(k) is None for k in leer):
                    a.update(json)
        elif method == "GET" and pfad == "jobs" and params.get("select") == "abschnitte,land,steckbrief":
            self.pruefungen += 1
            if self.ohne_spalten:
                raise RuntimeError("Supabase GET jobs: 400 column jobs.abschnitte does not exist")
            return []
        elif method == "GET" and pfad == "jobs" and params.get("select") == "id,titel,unternehmen":
            assert (params["status"], params["sichtbar"], params["studium"], params["ki_modell"]) == (
                "eq.offen", "eq.true", "is.null", "is.null")
            assert "text" not in params and "or" not in params  # Titelprüfung braucht keinen Anzeigentext
            rows = sorted((z for z in self.t["jobs"].values() if z["status"] == "offen" and z["sichtbar"]
                           and z.get("studium") is None and z.get("ki_modell") is None), key=lambda z: z["id"])
            return [{k: z.get(k) for k in ("id", "titel", "unternehmen")}
                    for z in rows[params["offset"]:params["offset"] + params["limit"]]]
        elif method == "GET" and pfad == "jobs" and params.get("select") == "id,titel":
            assert params["status"] == "eq.offen" and params["sichtbar"] == "eq.true"
            rows = sorted((z for z in self.t["jobs"].values() if z["status"] == "offen" and z["sichtbar"]), key=lambda z: z["id"])
            return [{"id": z["id"], "titel": z.get("titel")} for z in rows[params["offset"]:params["offset"] + params["limit"]]]
        elif method == "GET" and pfad == "jobs" and params.get("or", "").startswith("(land.eq."):  # db.ohne_land
            assert params["status"] == "eq.offen"
            muster = "|".join(re.escape(m) for m in re.findall(r'ort\.ilike\."?\*([^*]+)\*', params["or"]))
            rows = sorted((z for z in self.t["jobs"].values() if z["status"] == "offen"
                           and (not z.get("land") or re.search(muster, z.get("ort") or "", re.I))), key=lambda z: z["id"])
            return [{k: z.get(k) for k in params["select"].split(",")} for z in rows[params["offset"]:][:params["limit"]]]
        elif method == "GET" and pfad == "jobs" and "zuletzt_gesehen" in params:  # verstummte Firmen
            assert params["status"] == "eq.offen"
            art, tag = params["zuletzt_gesehen"].split(".", 1)
            rows = sorted((z for z in self.t["jobs"].values() if z["status"] == "offen"
                           and (z["zuletzt_gesehen"] <= tag if art == "lte" else z["zuletzt_gesehen"] > tag)
                           and ("unternehmen" not in params or z["unternehmen"] == params["unternehmen"][3:])), key=lambda z: z["id"])
            return [{k: z.get(k) for k in params["select"].split(",")} for z in rows[params.get("offset", 0):][:params["limit"]]]
        elif method == "GET" and pfad == "jobs":
            rows = [z for z in self.t["jobs"].values() if z["unternehmen"] == params["unternehmen"][3:]]
            rows.sort(key=lambda z: z["id"])
            return [{k: z.get(k) for k in params["select"].split(",")} for z in rows[params["offset"]:params["offset"] + params["limit"]]]
        elif method == "GET" and pfad == "companies" and params.get("select") == "name,logo_url":
            if self.ohne_logo_spalte:
                raise RuntimeError("Supabase GET companies: 400 column companies.logo_url does not exist")
            return [{"name": z["name"], "logo_url": z.get("logo_url")} for z in self.t["companies"].values()]
        elif method == "GET" and pfad == "companies":
            return list(self.t["companies"].values())
        elif method == "GET" and pfad == "applications":
            ids = _in(params["job_id"])
            rows = [{"job_id": a} for a in self.t["applications"] if a in ids]
            rows.sort(key=lambda a: a["job_id"])
            offset = params.get("offset", 0)
            return rows[offset:offset + params.get("limit", len(rows))]
        elif method == "PATCH" and pfad == "companies":
            self.t["companies"][params["name"][3:]].update(json)
        elif method == "PATCH":
            for i in _in(params["id"]):
                self.t["jobs"][i].update(json)
        else:
            raise AssertionError((method, pfad))

    def _verworfene(self, method, params, json):
        if self.ohne_verworfene:
            raise RuntimeError(f"Supabase {method} verworfene_seiten: 404 PGRST205")
        t = self.t["verworfene_seiten"]
        if method == "POST":
            assert params["on_conflict"] == "firma,schluessel"
            schluessel = [(z["firma"], z["schluessel"]) for z in json]
            if len(set(schluessel)) < len(schluessel):  # wie PostgREST: ON CONFLICT trifft eine Zeile zweimal
                raise RuntimeError("Supabase POST verworfene_seiten: 500 21000")
            for k, z in zip(schluessel, json):
                t[k] = dict(z)
        elif method == "DELETE":
            grenze = params["verworfen_am"].removeprefix("lt.")
            for k in [k for k, z in t.items() if z["verworfen_am"] < grenze
                      and params.get("firma", "eq." + z["firma"]) == "eq." + z["firma"]]:
                del t[k]
        else:
            rows = [z for z in t.values() if z["firma"] == params.get("firma", "eq." + z["firma"])[3:]
                    and z["verworfen_am"] >= params.get("verworfen_am", "gte.").removeprefix("gte.")]
            rows.sort(key=lambda z: z["schluessel"])
            o = params.get("offset", 0)
            return [{k: z[k] for k in params["select"].split(",")} for z in rows[o:o + params.get("limit", len(rows))]]
