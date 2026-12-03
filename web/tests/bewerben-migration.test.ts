import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
test('030 ergänzt Profil/Abschickquelle und schützt Konto-Merker ohne bestehende Migration zu ersetzen',()=>{
  const sql=readFileSync(new URL('../../supabase/migrations/030_bewerben_helfer.sql',import.meta.url),'utf8');
  for(const feld of ['gehalt_wunsch integer','kuendigung_menge integer','kuendigung_einheit text','kuendigung_termin text','helfer_geoeffnet_am timestamptz','abgeschickt_quelle text'])
    assert.ok(sql.includes('add column if not exists '+feld));
  assert.match(sql,/gehalt_wunsch between 1 and 10000000/);
  assert.match(sql,/kuendigung_menge between 0 and 24/);
  assert.match(sql,/enable row level security/);
  assert.match(sql,/using \(owner_id = \(select auth.uid\(\)\)\)/);
  assert.match(sql,/with check \(owner_id = \(select auth.uid\(\)\)\)/);
  assert.match(sql,/primary key \(owner_id, host\)/);
  assert.match(sql,/revoke all on public.bewerberkonten from public, anon, authenticated/);
  assert.match(sql,/grant select, insert, update, delete on public.bewerberkonten to authenticated/);
  assert.doesNotMatch(sql,/drop table|passw/i);
  assert.match(readFileSync(new URL('../../supabase/migrations/024_cv_einwilligung_fassung.sql',import.meta.url),'utf8'),/cv_einwilligung/);
});
