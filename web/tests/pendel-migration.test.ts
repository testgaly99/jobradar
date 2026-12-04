import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const sql = readFileSync(new URL('../../supabase/migrations/036_pendelzeit.sql', import.meta.url), 'utf8');

test('036 legt die Pendelzeit-Tabellen wiederholbar mit RLS und geschlossenen Gastrechten an', () => {
  assert.match(sql, /^\s*(--[^\n]*\n\s*)*begin;/i);
  assert.match(sql, /commit;\s*$/i);
  assert.doesNotMatch(sql, /drop\s+table/i);
  for (const t of ['firmen_standorte', 'firmen_standort_suche', 'pendel_haltestellen', 'pendel_start', 'pendelzeiten']) {
    assert.match(sql, new RegExp(`create table if not exists public\\.${t} \\(`, 'i'));
    assert.match(sql, new RegExp(`alter table public\\.${t} enable row level security`, 'i'));
    assert.match(sql, new RegExp(`revoke all on public\\.${t} from public, anon, authenticated`, 'i'));
    assert.match(sql, new RegExp(`grant select, insert, update, delete on public\\.${t} to service_role`, 'i'));
  }
});

test('036 hält private Firmen und persönliche Start-/Fahrzeiten getrennt', () => {
  assert.match(sql, /firmen_standorte_lesen[\s\S]*?using \(public\.firma_sichtbar\(firma\)\)/i);
  assert.match(sql, /firmen_standort_suche_lesen[\s\S]*?using \(public\.firma_sichtbar\(firma\)\)/i);
  for (const t of ['firmen_standorte', 'firmen_standort_suche']) {
    assert.match(sql, new RegExp(`${t}_admin[\\s\\S]*?using \\(public\\.ist_admin\\(\\) and public\\.firma_sichtbar\\(firma\\)\\)[\\s\\S]*?with check \\(public\\.ist_admin\\(\\) and public\\.firma_sichtbar\\(firma\\)\\)`, 'i'));
  }
  assert.match(sql, /pendel_start_eigene[\s\S]*?using \(owner_id = auth\.uid\(\)\) with check \(owner_id = auth\.uid\(\)\)/i);
  assert.match(sql, /pendelzeiten_eigene_lesen[\s\S]*?using \(owner_id = auth\.uid\(\)\)/i);
  assert.match(sql, /grant select on public\.pendelzeiten to authenticated/i);
  assert.doesNotMatch(sql, /grant (?:[^;]*\b(?:insert|update|delete)\b)[^;]*on public\.pendelzeiten to authenticated/i);
});

test('036 prüft Wertebereiche und räumt persönliche Daten über Fremdschlüssel auf', () => {
  assert.match(sql, /fussweg_min integer not null default 0 check \(fussweg_min between 0 and 60\)/i);
  assert.match(sql, /minuten integer check \(minuten between 0 and 180\)/i);
  assert.match(sql, /umstiege integer check \(umstiege >= 0\)/i);
  assert.equal(sql.match(/lat double precision not null check \(lat between -90 and 90\)/gi)?.length, 3);
  assert.equal(sql.match(/lon double precision not null check \(lon between -180 and 180\)/gi)?.length, 3);
  assert.equal(sql.match(/references auth\.users on delete cascade/gi)?.length, 2);
  assert.match(sql, /job_id text not null references public\.jobs\(id\) on update cascade on delete cascade/i);
  assert.match(sql, /quelle in \('anzeige','osm','impressum','wikidata','hand'\)/i);
  assert.match(sql, /ergebnis in \('gefunden','nicht_gefunden'\)/i);
});
