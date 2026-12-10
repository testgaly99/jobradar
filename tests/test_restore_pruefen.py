"""Wiederherstellungsprobe (E6): synthetische Sicherungen, keine echten Daten."""
from scraper import restore_pruefen

SICHERUNG = (
    "COPY auth.users (id, email) FROM stdin;\n1\ta\n2\tb\n\\.\n"
    "COPY public.companies (id, name) FROM stdin;\n1\tx\n\\.\n"
    "COPY public.jobs (id) FROM stdin;\n\\.\n"
)


def _ordner(tmp_path, text=SICHERUNG):
    (tmp_path / "jobradar.sql.00").write_text(text, encoding="utf-8", newline="\n")
    return tmp_path


def _lauf(tmp_path, ist=None, text=SICHERUNG):
    ordner, gesendet = _ordner(tmp_path, text), []
    argv = ["--ordner", str(ordner)]
    if ist is not None:
        (tmp_path / "ist.txt").write_text(ist, encoding="utf-8")
    argv += ["--ist", str(tmp_path / "ist.txt")]
    return restore_pruefen.main(argv, senden=gesendet.append), gesendet


def test_abfrage_zaehlt_jede_tabelle_der_sicherung(tmp_path, capsys):
    assert restore_pruefen.main(["--ordner", str(_ordner(tmp_path)), "--sql"]) == 0
    sql = capsys.readouterr().out
    assert "SELECT 'auth.users', count(*) FROM auth.users" in sql
    assert sql.count("UNION ALL") == 2 and sql.endswith(";\n")


def test_gleiche_zahlen_sind_vollstaendig(tmp_path, capsys):
    code, gesendet = _lauf(tmp_path, "auth.users\t2\npublic.companies\t1\npublic.jobs\t0\n")
    out = capsys.readouterr().out
    assert code == 0 and not gesendet
    assert "Konten wiederherstellbar: ja" in out and "ERGEBNIS restore-probe vollstaendig 3" in out


# ausfall("postgres", "abweichung")
def test_abweichung_ist_handlungsbedarf(tmp_path, capsys):
    code, gesendet = _lauf(tmp_path, "auth.users\t2\npublic.companies\t1\npublic.jobs\t5\n")
    assert code == 1 and gesendet == ["restore-probe: Handlungsbedarf – public.jobs 0 -> 5"]
    assert "Konten wiederherstellbar: ja" in capsys.readouterr().out


def test_fehlende_konten_heissen_nicht_wiederherstellbar(tmp_path, capsys):
    code, gesendet = _lauf(tmp_path, "auth.users\t1\npublic.companies\t1\npublic.jobs\t0\n")
    assert code == 1 and "auth.users 2 -> 1" in gesendet[0]
    assert "Konten wiederherstellbar: nein" in capsys.readouterr().out


# ausfall("docker", "pull")  -- Pull scheitert: der Workflow erreicht das Zählen nie, es gibt keine Ist-Datei
# ausfall("postgres", "einspielen")
def test_ohne_ist_datei_ist_einspielen_gescheitert(tmp_path, capsys):
    code, gesendet = _lauf(tmp_path)
    assert code == 1 and gesendet == ["restore-probe: Handlungsbedarf – Einspielen gescheitert"]
    assert "Konten wiederherstellbar: nein" in capsys.readouterr().out


def test_leere_ist_datei_ist_einspielen_gescheitert(tmp_path):
    assert _lauf(tmp_path, "")[1] == ["restore-probe: Handlungsbedarf – Einspielen gescheitert"]


def test_sicherung_ohne_konten_ist_handlungsbedarf(tmp_path):
    text = "COPY public.companies (id) FROM stdin;\n1\n\\.\n"
    assert _lauf(tmp_path, "public.companies\t1\n", text)[1] == ["restore-probe: Handlungsbedarf – Sicherung ohne Konten"]
