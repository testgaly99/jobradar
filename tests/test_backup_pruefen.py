"""Backup-Selbstprüfung (E1a): Zeilen je COPY-Tabelle, ohne Netz, mit synthetischen Dumps."""
import pytest

from scraper import backup_pruefen

GUT = {"auth.users": 3, "public.companies": 20, "public.jobs": 40}


def _sql(tabellen):
    return "".join(f"COPY {t} (id, name) FROM stdin;\n" + "".join(f"{i}\tGEHEIM\n" for i in range(n)) + "\\.\n\n"
                   for t, n in tabellen.items())


def _lauf(tmp_path, neu, alt=()):
    """neu: Tabellen-Dict, Text oder None (Datei fehlt); alt: Liste von Texten = Teildateien .00, .01, ..."""
    if neu is not None:
        (tmp_path / "jobradar.sql.neu").write_bytes((neu if isinstance(neu, str) else _sql(neu)).encode())  # Bytes: LF auch unter Windows
    for i, teil in enumerate(alt):
        (tmp_path / f"jobradar.sql.{i:02d}").write_bytes(teil.encode())
    gesendet = []
    code = backup_pruefen.main(["--ordner", str(tmp_path)], senden=lambda t: gesendet.append(t) or True)
    return code, gesendet


def test_vollstaendig_ergebnis_ist_zeilensumme(tmp_path, capsys):
    code, gesendet = _lauf(tmp_path, GUT, [_sql(GUT)])
    assert code == 0 and gesendet == []
    log = capsys.readouterr().out
    assert "ERGEBNIS backup vollstaendig 63" in log
    assert "public.jobs 40 -> 40" in log and "GEHEIM" not in log  # nur Tabellennamen und Zahlen


def test_ohne_bisherige_sicherung_nichts_zu_vergleichen(tmp_path):
    assert _lauf(tmp_path, GUT)[0] == 0


def test_genau_die_haelfte_ist_noch_in_ordnung_darunter_einbruch(tmp_path):
    assert _lauf(tmp_path, {**GUT, "public.jobs": 20}, [_sql(GUT)])[0] == 0
    code, gesendet = _lauf(tmp_path, {**GUT, "public.jobs": 19}, [_sql(GUT)])
    assert code == 1 and gesendet == ["backup: Handlungsbedarf – Einbruch public.jobs 40 → 19"]


def test_kleine_tabellen_zaehlen_nicht(tmp_path):
    assert _lauf(tmp_path, {**GUT, "public.klein": 0}, [_sql({**GUT, "public.klein": 9})])[0] == 0


def test_abgeschaffte_tabelle_ist_kein_einbruch(tmp_path):
    # Migrationen dürfen Tabellen entfernen; sonst stünde die Sicherung dauerhaft still
    assert _lauf(tmp_path, GUT, [_sql({**GUT, "public.weg": 10})])[0] == 0


@pytest.mark.parametrize("neu,grund", [(None, "dump"), ({**GUT, "public.jobs": 1}, "einbruch"), (GUT, None)])
def test_grund_im_github_output(tmp_path, monkeypatch, neu, grund):
    ausgabe = tmp_path / "out.txt"
    monkeypatch.setenv("GITHUB_OUTPUT", str(ausgabe))
    _lauf(tmp_path, neu, [_sql(GUT)])
    zeilen = ausgabe.read_text(encoding="utf-8").split()
    assert ("grund=" + grund in zeilen) if grund else not any(z.startswith("grund=") for z in zeilen)
    assert any(z.startswith("ausgang=") for z in zeilen)


def test_block_ueber_dateigrenze_wird_zusammengezaehlt(tmp_path):
    zeilen = _sql(GUT).splitlines(keepends=True)
    schnitt = next(i for i, z in enumerate(zeilen) if z.startswith("COPY public.jobs")) + 10  # mitten im Block
    alt = ["".join(zeilen[:schnitt]), "".join(zeilen[schnitt:])]
    assert _lauf(tmp_path, GUT, alt)[0] == 0
    assert _lauf(tmp_path, {**GUT, "public.jobs": 19}, alt)[0] == 1


# ausfall("supabase", "verbindung")
def test_fehlende_sicherung_ist_handlungsbedarf(tmp_path, capsys):
    code, gesendet = _lauf(tmp_path, None, [_sql(GUT)])
    assert code == 1 and gesendet == ["backup: Handlungsbedarf – Dump fehlgeschlagen"]
    assert "ERGEBNIS backup handlungsbedarf" in capsys.readouterr().out


# ausfall("docker", "pull")
def test_leere_sicherung_ist_handlungsbedarf(tmp_path):
    code, gesendet = _lauf(tmp_path, "", [_sql(GUT)])
    assert code == 1 and "Dump fehlgeschlagen" in gesendet[0]


@pytest.mark.parametrize("tabellen", [{**GUT, "auth.users": 0}, {"auth.users": 3, "public.jobs": 40}])
def test_pflichttabellen_ohne_zeilen_sind_dump_fehler(tmp_path, tabellen):
    code, gesendet = _lauf(tmp_path, tabellen)
    assert code == 1 and "Dump fehlgeschlagen" in gesendet[0]


# ausfall("github", "push")  -- der Push selbst läuft im privaten Workflow; hier gilt: jede Meldung der Prüfung ist Exit 1,
# damit die folgenden Schritte (Teilen, Committen) nicht laufen. Die Reihenfolge im Workflow prüft ein Handcheck gegen das private Repo.
@pytest.mark.parametrize("neu", [None, "", {**GUT, "public.jobs": 1}])
def test_jede_meldung_endet_mit_exit_1(tmp_path, neu):
    assert _lauf(tmp_path, neu, [_sql(GUT)])[0] == 1
