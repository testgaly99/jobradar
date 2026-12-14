"""Wiederherstellungsprobe (E6): synthetische Sicherungen, keine echten Daten."""
from scraper import restore_pruefen

ENDE = "--\n-- PostgreSQL database dump complete\n--\n"
SICHERUNG = (
    "COPY auth.users (id, email) FROM stdin;\n1\ta\n2\tb\n\\.\n" + ENDE
    + "COPY public.companies (id, name) FROM stdin;\n1\tx\n\\.\n"
    + "COPY public.jobs (id) FROM stdin;\n\\.\n" + ENDE
)
IST = "auth.users\t2\npublic.companies\t1\npublic.jobs\t0\n"


def _lauf(tmp_path, ist=None, teile=(SICHERUNG,), stand=None):
    for i, text in enumerate(teile):
        (tmp_path / f"jobradar.sql.{i:02d}").write_text(text, encoding="utf-8", newline="\n")
    argv, gesendet = ["--ordner", str(tmp_path), "--ist", str(tmp_path / "ist.txt")], []
    if ist is not None:
        (tmp_path / "ist.txt").write_text(ist, encoding="utf-8")
    if stand is not None:
        (tmp_path / "stand").write_text(stand + "\n", encoding="utf-8")
        argv += ["--stand", str(tmp_path / "stand")]
    return restore_pruefen.main(argv, senden=gesendet.append), gesendet


def test_abfrage_zaehlt_jede_tabelle_der_sicherung(tmp_path, capsys):
    (tmp_path / "jobradar.sql.00").write_text(SICHERUNG, encoding="utf-8", newline="\n")
    assert restore_pruefen.main(["--ordner", str(tmp_path), "--sql"]) == 0
    sql = capsys.readouterr().out
    assert "SELECT 'auth.users', count(*) FROM auth.users" in sql
    assert sql.count("UNION ALL") == 2 and sql.endswith(";\n")


def test_gleiche_zahlen_sind_vollstaendig(tmp_path, capsys):
    code, gesendet = _lauf(tmp_path, IST)
    out = capsys.readouterr().out
    assert code == 0 and not gesendet
    assert "Konten wiederherstellbar: ja" in out and "ERGEBNIS restore-probe vollstaendig 3" in out


def test_ueber_teildateien_geteilte_sicherung(tmp_path):
    mitte = SICHERUNG.index("2\tb")
    assert _lauf(tmp_path, IST, (SICHERUNG[:mitte], SICHERUNG[mitte:])) == (0, [])


# ausfall("postgres", "abweichung")
def test_abweichung_ist_handlungsbedarf(tmp_path, capsys):
    code, gesendet = _lauf(tmp_path, IST.replace("jobs\t0", "jobs\t5"))
    assert code == 1 and gesendet == ["restore-probe: Handlungsbedarf – public.jobs 0 -> 5"]
    assert "Konten wiederherstellbar: ja" in capsys.readouterr().out


def test_fehlende_konten_heissen_nicht_wiederherstellbar(tmp_path, capsys):
    code, gesendet = _lauf(tmp_path, IST.replace("users\t2", "users\t1"))
    assert code == 1 and "auth.users 2 -> 1" in gesendet[0]
    assert "Konten wiederherstellbar: nein" in capsys.readouterr().out


# ausfall("docker", "pull")  -- Pull scheitert: der Workflow erreicht das Zählen nie, es gibt keine Ist-Datei
# ausfall("postgres", "einspielen")
def test_ohne_ist_datei_ist_einspielen_gescheitert_mit_stand(tmp_path, capsys):
    code, gesendet = _lauf(tmp_path, stand="Migration 041_neu.sql")
    assert code == 1 and gesendet == ["restore-probe: Handlungsbedarf – Einspielen gescheitert bei: Migration 041_neu.sql"]
    out = capsys.readouterr().out
    assert "Konten wiederherstellbar: nein" in out
    assert "Einspielen gescheitert bei: Migration 041_neu.sql" in out  # Grund auch im Protokoll, nicht nur per Telegram


def test_leere_ist_datei_ohne_stand(tmp_path):
    assert _lauf(tmp_path, "")[1] == ["restore-probe: Handlungsbedarf – Einspielen gescheitert"]


def test_sicherung_ohne_pflichttabelle(tmp_path):
    ohne = SICHERUNG.replace("public.companies", "public.firmen")
    assert _lauf(tmp_path, IST, (ohne,))[1] == ["restore-probe: Handlungsbedarf – Sicherung ohne public.companies"]


def test_abgeschnittene_sicherung_ist_unvollstaendig(tmp_path):
    # nur die auth-Hälfte: psql und Zählung sähen dasselbe, die Zahlen stimmten trotzdem überein
    halb = SICHERUNG[:SICHERUNG.index("COPY public.jobs")]
    gesendet = _lauf(tmp_path, IST, (halb,))[1]
    assert gesendet == ["restore-probe: Handlungsbedarf – Sicherung unvollständig (Dump-Ende fehlt)"]


def test_luecke_in_teildateien(tmp_path):
    (tmp_path / "jobradar.sql.02").write_text("x\n", encoding="utf-8")
    assert _lauf(tmp_path, IST)[1] == ["restore-probe: Handlungsbedarf – Sicherung lückenhaft (Teildateien)"]
