"""Offline-Vertrag für Migration 039 (erlaubte Adressen); die echte PostgreSQL-Abnahme ist tests/sql/erlaubte_adressen.sql."""
from pathlib import Path
import re

ROOT = Path(__file__).parents[1]
SQL = (ROOT / 'supabase/migrations/039_erlaubte_adressen.sql').read_text(encoding='utf-8')
CODE = re.sub(r'--[^\n]*', '', SQL).lower()


def test_rls_und_rechte():
    for t in ('erlaubte_adressen', 'registrierung'):
        assert f'alter table public.{t} enable row level security' in CODE
        assert re.search(rf'create policy \w+ on public\.{t} for select to supabase_auth_admin using \(true\)', CODE)
    assert 'revoke all on public.erlaubte_adressen, public.registrierung from public, anon, authenticated' in CODE
    assert 'grant select on public.erlaubte_adressen, public.registrierung to supabase_auth_admin' in CODE
    assert 'grant usage on schema public to supabase_auth_admin' in CODE
    assert 'revoke execute on function public.hook_vor_neuem_konto(jsonb) from authenticated, anon, public' in CODE
    assert 'grant execute on function public.hook_vor_neuem_konto(jsonb) to supabase_auth_admin' in CODE


def test_hook_prueft_google_und_liste_ohne_security_definer():
    hook = CODE.split('function public.hook_vor_neuem_konto', 1)[1].split('$$;', 1)[0]
    assert 'security definer' not in hook and 'exception' not in hook  # H3; fängt keine Fehler ab
    assert "->>'provider' = 'google'" in hook and "lower(btrim(event->'user'->>'email'))" in hook
    assert "'http_code', 403" in hook
    assert "'Diese Adresse ist nicht freigeschaltet.'" in SQL


def test_registrierung_startet_geschlossen_und_ist_abfragbar():
    assert 'offen boolean not null default false' in CODE
    kopf = CODE.split('function public.registrierung_offen()', 1)[1][:300]
    assert 'security definer' in kopf and "set search_path = ''" in kopf
    assert 'grant execute on function public.registrierung_offen() to anon, authenticated' in CODE
    assert "check (email = lower(btrim(email)) and email like '%_@_%')" in CODE
