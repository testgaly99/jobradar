import { test } from 'node:test';
import assert from 'node:assert/strict';
import { markierung } from '../lib/linksammlung.ts';

const link = { id: 5, neue_ausgabe_seit: '2026-12-01', neue_ausgabe_jahr: 2026 };
test('neue Ausgabe bleibt markiert bis dieselbe Liste seit dem Fund gespeichert wurde', () => {
  assert.equal(markierung(link, [{ liste_id: 'hand-link-5', veroeffentlicht_am: '2026-11-20' }]), 'neu');
  for (const tag of ['2026-12-01', '2026-12-02']) {
    assert.equal(markierung(link, [{ liste_id: 'hand-link-5', veroeffentlicht_am: tag }]), null);
  }
  assert.equal(markierung(link, [{ liste_id: 'hand-link-7', veroeffentlicht_am: '2026-12-02' }]), 'neu');
  assert.equal(markierung({ ...link, neue_ausgabe_jahr: null }, []), 'unsicher');
  assert.equal(markierung({ ...link, neue_ausgabe_seit: null }, []), null);
});
