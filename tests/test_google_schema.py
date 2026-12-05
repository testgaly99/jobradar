"""Offline-Verträge für die nur vorbereitete Google-Migration; keine Zugangsdaten/Verbindungen."""
from pathlib import Path
import re


DATEI = Path(__file__).parents[1] / 'supabase/migrations/038_google.sql'


def sql():
    return DATEI.read_text(encoding='utf-8')


def test_google_schema_hat_alle_tabellen_und_geschlossene_browser_schreibrechte():
    text = sql()
    for tabelle in ['google_verbindung', 'bewerbung_mails', 'automatik_aenderungen',
                    'briefings', 'briefing_gesendet', 'hand_quelle_gemeldet']:
        assert f'create table if not exists public.{tabelle}' in text
        assert f'alter table public.{tabelle} enable row level security' in text
    assert 'from public, anon, authenticated;' in text
    assert re.search(r'grant select on public\.bewerbung_mails, public\.automatik_aenderungen, public\.briefings, public\.briefing_gesendet\s+to authenticated', text)
    assert not re.search(r'grant (?:[^;]*\b(?:insert|update|delete)\b)[^;]*to authenticated', text)


def test_google_status_gibt_nur_eigenen_admin_status_ohne_token_aus():
    text = sql()
    fn = text[text.index('create or replace function public.google_status()'):]
    assert re.search(r'returns table\(google_email text, status text, letzter_lauf timestamptz\)', fn)
    assert "security definer set search_path = ''" in fn
    assert 'g.owner_id = auth.uid() and public.ist_admin()' in fn
    assert 'token_verschluesselt' not in fn.split('$$;')[0]
    assert 'revoke all on function public.google_status() from public, anon, authenticated' in fn


def test_google_besitzer_fremdschluessel_und_kandidaten_werden_auch_als_service_geprueft():
    text = sql()
    assert 'foreign key (owner_id, application_id)' in text
    assert 'references public.applications(owner_id, id) on delete cascade' in text
    assert 'foreign key (owner_id, interview_id)' in text
    assert 'references public.interviews(owner_id, id) on delete cascade' in text
    assert 'references public.bewerbung_mails(owner_id, application_id, id) on delete set null (mail_id)' in text
    assert 'google_mail_kandidaten_pruefen' in text
    assert 'a.owner_id = new.owner_id' in text
    assert 'cardinality(new.kandidaten)' in text
    assert 'google_mail_kandidaten_aufraeumen' in text


def test_google_nutzerdaten_sind_begrenzt_und_schema_wiederholbar():
    text = sql()
    assert 'octet_length(text) <= 200000' in text
    assert 'octet_length(nachher::text) <= 65536' in text
    assert 'length(token_verschluesselt) <= 32768' in text
    assert 'cardinality(daten) <= 50' in text
    assert 'cardinality(kandidaten) between 1 and 500' in text
    assert text.rstrip().endswith('commit;')
    assert not re.search(r'drop\s+table|disable\s+row\s+level\s+security', text, re.I)


def test_google_kandidaten_bleiben_bei_identitaetswechsel_und_mehrzeilenloeschung_konsistent():
    text = sql()
    assert 'before update of id, owner_id on public.applications' in text
    assert 'old.id is distinct from new.id or old.owner_id is distinct from new.owner_id' in text
    assert "message='Bewerbungs-ID und Besitzer bleiben unverändert.'" in text
    assert 'join public.applications a on a.id = k.id and a.owner_id = m.owner_id' in text
    assert 'not exists(select 1 from auth.users u where u.id = old.owner_id)' in text
