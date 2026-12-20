import { test } from 'node:test';
import assert from 'node:assert/strict';
import { standText } from '../lib/firmen-stand.ts';

const offen = {status:'offen',status_grund:'Karriereseite nicht gefunden',aktiv:false};
test('Firmenstand unterscheidet aktiv, gefunden und fehlende Website',()=>{
  assert.equal(standText({...offen,aktiv:true},null),'aktiv');
  assert.equal(standText({...offen,status:'aktiv'},null),'aktiv');
  assert.equal(standText({...offen,status_grund:'',careers_url:'https://beispiel.example/jobs'},null),'Karriereseite gefunden, wird eingerichtet');
  assert.equal(standText({...offen,status_grund:'keine Website bekannt'},null),'keine Website bekannt');
  assert.equal(standText(offen,null),'Karriereseite nicht gefunden');
});

for(const code of ['nur_javascript','kein_karriere_link','mehrere_portale','andere_endung_ohne_stellen',
  'nicht_erreichbar','keine_website','claude_nicht_eindeutig','websuche_treffer', ...['phenom','radancy','workday','avature','eightfold','successfactors','greenhouse','personio','ashby','recruitee'].map(a=>'anbieter_'+a)]) {
  test('Diagnose verständlich: '+code,()=>{
    const text=standText(offen,code);
    assert.ok(text.startsWith('Karriereseite nicht gefunden – '));
    assert.ok(!text.includes(code));
  });
}
test('Eightfold: Einrichtung offen, Adapter vorhanden',()=>{
  assert.equal(standText(offen,'anbieter_eightfold'),'Karriereseite nicht gefunden – Bewerbersystem Eightfold erkannt, Einrichtung offen');
});
test('Unbekannter Diagnosecode zeigt weiterhin den bekannten Grund',()=>{
  assert.equal(standText(offen,'fremd'),offen.status_grund);
});
