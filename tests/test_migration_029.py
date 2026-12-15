"""Offline-Vertrag; die echte PostgreSQL-Abnahme bleibt gesondert auszuführen."""
from pathlib import Path
import re

ROOT = Path(__file__).parents[1]


def test_link_kategorien_passen_zur_website_ohne_rechteaenderung():
    sql = (ROOT / 'supabase/migrations/029_link_kategorie.sql').read_text(encoding='utf-8')
    kategorien = re.findall(r"'([^']+)'", (ROOT / 'web/lib/listen-kategorien.ts').read_text(encoding='utf-8'))
    check = sql.split('check (kategorie in (', 1)[1].split('));', 1)[0]
    liste_029 = re.findall(r"'([^']+)'", check)
    assert kategorien[:len(liste_029)] == liste_029  # 041 (Bayern) haengt an, aendert die Reihenfolge von 029 nicht
    code = re.sub(r'--[^\n]*', '', sql).lower()
    assert not re.search(r'\b(grant|revoke|policy|insert|update|delete|function)\b', code)
    assert 'add column if not exists kategorie text' in code
    assert 'add column if not exists herausgeber text' in code
    for name in ('stoebern_links_kategorie_check', 'stoebern_links_herausgeber_check'):
        assert f'drop constraint if exists {name}' in code
    assert 'length(btrim(herausgeber)) between 1 and 200' in code
    assert code.strip().startswith('begin;') and code.strip().endswith('commit;')


def test_sql_abnahme_ist_auf_kuenstliche_daten_begrenzt():
    sql = (ROOT / 'tests/sql/link_kategorie.sql').read_text(encoding='utf-8')
    assert "current_database() <> 'jobradar_ranking_test'" in sql
    assert "current_setting('jobradar.testdatenbank', true)" in sql
    assert 'when check_violation' in sql
    assert sql.rstrip().endswith('rollback;')
