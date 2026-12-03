import test from 'node:test';
import assert from 'node:assert/strict';
import {createClient} from '@supabase/supabase-js';
import {bewerbenExportMit} from '../lib/bewerben-export.ts';
test('Bewerben-Export enthält nur eigene Profilwerte und alle Konto-Merker auch über 1000 Zeilen',async()=>{
  const owner='11111111-1111-4111-8111-111111111111',seiten:number[]=[];
  const sb=createClient('https://synthetisch.example.invalid','synthetisch',{auth:{persistSession:false,autoRefreshToken:false,detectSessionInUrl:false},global:{fetch:async(input)=>{
    const u=new URL(typeof input==='string'?input:input instanceof URL?input.href:input.url);
    assert.equal(u.searchParams.get('owner_id'),'eq.'+owner);
    if(u.pathname.endsWith('briefkopf'))return Response.json([{owner_id:owner,gehalt_wunsch:85000}]);
    assert.ok(u.pathname.endsWith('bewerberkonten'));assert.equal(u.searchParams.get('order'),'host.asc');
    const von=Number(u.searchParams.get('offset')??0);seiten.push(von);
    return Response.json(Array.from({length:Math.min(1000,1001-von)},(_,i)=>({host:`firma-${von+i}.example.invalid`,email:'test@example.invalid'})));
  }}});
  const r=await bewerbenExportMit(sb,owner);assert.equal(r.status,200);assert.equal(r.headers.get('cache-control'),'no-store');
  const d=await r.json();assert.equal(d.bewerberkonten.length,1001);assert.equal(d.briefkopf[0].gehalt_wunsch,85000);assert.deepEqual(seiten,[0,1000]);
});
