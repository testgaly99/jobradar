"""Offline-Vertrag für Migration 033 (Phase 5); die echte PostgreSQL-Abnahme ist tests/sql/filter.sql."""
from pathlib import Path
import re

from scraper import filterwerte, ki

ROOT = Path(__file__).parents[1]
SQL = (ROOT / 'supabase/migrations/033_filter.sql').read_text(encoding='utf-8')
CODE = re.sub(r'--[^\n]*', '', SQL).lower()
WEB = (ROOT / 'web/lib/stellen.ts').read_text(encoding='utf-8')
FILTER = (ROOT / 'web/lib/filter.ts').read_text(encoding='utf-8')
TABELLEN = ('sperrliste', 'synonymgruppen', 'suchen', 'such_einstellung')


def _jobs_spalten():
    teil = CODE.split('alter table public.jobs\n', 1)[1].split(';', 1)[0]
    return re.findall(r'add column if not exists (\w+)', teil)


def _rueckgabe():
    teil = CODE.split('create function public.ranking_stellen', 1)[1].split('returns table(', 1)[1].split(')\nlanguage', 1)[0]
    return re.findall(r'(\w+) [\w\[\]]+(?:,|$)', teil.replace('\n', ' ').strip())


def _web_liste(name):
    return re.findall(r'"([^"]+)"', FILTER.split(f'const {name} = [', 1)[1].split(']', 1)[0])


def test_spalten_passen_zu_website_und_nachtlauf():
    web = re.search(r'const NEUE_SPALTEN = "([^"]+)"', WEB).group(1).split(',')
    assert set(web) <= set(_jobs_spalten())
    rueckgabe = _rueckgabe()
    assert set(web) | {'mitarbeitende_ca', 'eigentuemer', 'geschaeftsmodell'} <= set(rueckgabe)
    # alles, was scraper/filterwerte.py je Stelle liefert, hat eine Spalte
    werte = filterwerte.filterwerte({}, '2026-12-03', [])
    assert set(werte) <= set(_jobs_spalten())
    assert {'f_schaetz_min', 'f_schaetz_max', 'f_schaetz_quelle', 'f_schaetz_anzahl', 'ki_version'} <= set(_jobs_spalten())


def test_erlaubte_werte_wie_website_und_groq_pruefung():
    for spalte, web, py in (('f_vertrieb', 'VERTRIEB', 'vertrieb'), ('f_remote_gebiet', 'REMOTE_GEBIET', 'remote_gebiet'),
                            ('geschaeftsmodell', 'GESCHAEFT', 'geschaeftsmodell')):
        werte = re.findall(r"'([^']+)'", CODE.split(f'{spalte} in (', 1)[1].split(')', 1)[0])
        assert werte == _web_liste(web) == list(ki._NEU_ERLAUBT[py])
    eig = re.findall(r"'([^']+)'", CODE.split('eigentuemer <@ array[', 1)[1].split(']', 1)[0])
    assert eig == _web_liste('EIGENTUEMER')
    assert 'f_urlaubstage between 15 and 40' in CODE  # wie filterwerte.urlaubstage


def test_gaeste_bekommen_nichts_neues():
    assert not re.search(r'grant[^;]*\bto\b[^;]*\banon\b', CODE.replace('grant execute on function public.facetten() to anon, authenticated', ''))
    gast = CODE.split("if auth.uid() is null or current_user = 'anon' then", 1)[1].split('end if;', 1)[0]
    for neu in ('f_', 'dublette', 'gruppe_', 'eigentuemer', 'geschaeftsmodell', 'sperrliste'):
        assert neu not in gast
    assert 'language plpgsql' in CODE.split('function public.facetten()', 1)[1][:80]  # nur der ausgeführte Zweig wird geplant
    assert 'revoke all on function public.ranking_stellen(text[],text[]) from public, anon, authenticated' in CODE


def test_nutzertabellen_nur_eigene_zeilen_mit_grenzen():
    assert re.search(r'revoke all on ' + ', '.join(f'public.{t}' for t in TABELLEN) + r' from public, anon', CODE)
    for t in TABELLEN:
        assert f'create table if not exists public.{t}' in CODE
        assert f'alter table public.{t} enable row level security' in CODE
        assert f'drop policy if exists {t}_eigene on public.{t}' in CODE
        assert re.search(rf'create policy {t}_eigene on public.{t} for all to authenticated\s+using \(owner_id = \(select auth.uid\(\)\)\)', CODE)
        assert 'references auth.users on delete cascade' in CODE.split(f'public.{t} (', 1)[1].split(');', 1)[0]
    for t, n in (('sperrliste', 200), ('synonymgruppen', 50), ('suchen', 30)):
        assert f'drop trigger if exists {t}_limit on public.{t}' in CODE
        assert re.search(rf'create trigger {t}_limit before insert on public.{t}\s+for each row execute function public.nutzerdaten_limit\(\'{n}\'\)', CODE)


def test_mehrfach_ausfuehrbar():
    assert CODE.strip().startswith('begin;') and CODE.strip().endswith('commit;')
    assert not re.search(r'add column (?!if not exists)', CODE)
    assert not re.search(r'create table (?!if not exists)', CODE)
    for art, name in re.findall(r'create (policy|trigger) (\w+)', CODE):
        assert f'drop {art} if exists {name}' in CODE
    for name in re.findall(r'add constraint (\w+)', CODE):
        assert f'drop constraint if exists {name}' in CODE
    assert 'drop view if exists public.stellen_passung' in CODE and 'drop function if exists public.ranking_stellen' in CODE


def test_sql_abnahme_ist_auf_kuenstliche_daten_begrenzt():
    sql = (ROOT / 'tests/sql/filter.sql').read_text(encoding='utf-8')
    assert "current_database()<>'jobradar_ranking_test'" in sql
    assert "current_setting('jobradar.testdatenbank',true)" in sql
    assert sql.rstrip().endswith('rollback;')
