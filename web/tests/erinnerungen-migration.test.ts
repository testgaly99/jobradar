import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
test('032 legt Einstellungen mit eigener Zeile und die zwei Bewerbungsspalten wiederholbar an',()=>{
  const sql=readFileSync(new URL('../../supabase/migrations/032_erinnerungen.sql',import.meta.url),'utf8');
  assert.match(sql,/create table if not exists public\.erinnerung_einstellungen/);
  assert.match(sql,/owner_id uuid primary key default auth\.uid\(\) references auth\.users on delete cascade/);
  assert.match(sql,/nachfass_an boolean not null default true/);
  assert.match(sql,/nachfass_tage integer not null default 30 check \(nachfass_tage between 7 and 90\)/);
  assert.match(sql,/enable row level security/);
  assert.match(sql,/revoke all on public\.erinnerung_einstellungen from public, anon/);
  assert.match(sql,/using \(owner_id = \(select auth\.uid\(\)\)\)/);
  assert.match(sql,/with check \(owner_id = \(select auth\.uid\(\)\)\)/);
  assert.match(sql,/add column if not exists nachfass_erledigt_am date/);
  assert.match(sql,/add column if not exists angebot_antwort_bis date/);
  assert.match(sql,/drop policy if exists/);
  assert.doesNotMatch(sql,/drop table/i);
});
