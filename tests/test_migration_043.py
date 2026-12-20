"""Offline-Vertrag für Migration 043 (Sichtbarkeit je Abfrage statt je Zeile); PostgreSQL-Abnahme: tests/sql/sichtbarkeit_schnell.sql."""
from pathlib import Path
import re

ROOT = Path(__file__).parents[1]
SQL = (ROOT / 'supabase/migrations/043_sichtbarkeit_schnell.sql').read_text(encoding='utf-8')
CODE = re.sub(r'--[^\n]*', '', SQL).lower()


def test_policies_rufen_keine_funktion_je_zeile_und_behalten_die_regel():
    for policy in ('companies_select on public.companies', 'jobs_select on public.jobs'):
        text = CODE.split(f'create policy {policy}', 1)[1].split(';', 1)[0]
        assert 'firma_sichtbar(' not in text and 'in (select public.sichtbare_firmen())' in text
    jobs = CODE.split('create policy jobs_select on public.jobs', 1)[1].split(';', 1)[0]
    assert 'sichtbar = true or exists' in jobs and 'a.owner_id = (select auth.uid())' in jobs  # Bewerbungs-Ausnahme bleibt
    assert CODE.count('drop policy if exists') == 2 and 'for select to anon' not in CODE  # Gast-Policies unberührt


def test_funktion_ist_abgesichert_und_gleichbedeutend_mit_firma_sichtbar():
    fn = CODE.split('function public.sichtbare_firmen()', 1)[1].split('$$;', 1)[0]
    assert "security definer set search_path = ''" in fn and 'stable' in fn
    assert 'where c.fuer_alle' in fn and 'f.owner_id = auth.uid()' in fn and 'union' in fn
    assert 'revoke all on function public.sichtbare_firmen() from public, anon, authenticated' in CODE
    assert 'grant execute on function public.sichtbare_firmen() to authenticated, service_role' in CODE
    assert 'create index if not exists jobs_offen_neueste_idx' in CODE
    assert CODE.strip().startswith('begin;') and CODE.strip().endswith('commit;')
