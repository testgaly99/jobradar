import test from 'node:test';
import assert from 'node:assert/strict';
import { createClient } from '@supabase/supabase-js';
import { googleExportMit } from '../lib/google-export.ts';
test('Google-Export enthält vollständige eigene Mails inklusive unzugeordneter Nachrichten, ohne Tokens',async()=>{
  const seiten:number[]=[];
  const sb=createClient('https://synthetisch.example.invalid','synthetisch',{auth:{persistSession:false,autoRefreshToken:false,detectSessionInUrl:false},global:{fetch:async(input)=>{
    const u=new URL(String(input));assert.equal(u.searchParams.get('owner_id'),'eq.eigen');assert.notEqual(u.searchParams.get('select'),'*');
    assert.ok(!u.pathname.includes('google_verbindung'));assert.ok(!u.search.includes('token'));
    const offset=Number(u.searchParams.get('offset')??0);assert.ok(u.searchParams.get('order'));
    if(u.pathname.endsWith('bewerbung_mails')){seiten.push(offset);return Response.json(Array.from({length:Math.min(1000,1001-offset)},(_,i)=>({id:offset+i,application_id:null,gmail_id:'test-'+(offset+i),von:'hr@firma.example',betreff:'=Test',text:'Vollständiger künstlicher Text'})));}
    return Response.json([]);
  }}});
  const r=await googleExportMit(sb,'eigen');assert.equal(r.status,200);assert.equal(r.headers.get('cache-control'),'no-store');
  const daten=await r.json();assert.equal(daten.bewerbung_mails.length,1001);assert.equal(daten.bewerbung_mails[0].application_id,null);assert.equal(daten.bewerbung_mails[0].text,'Vollständiger künstlicher Text');assert.deepEqual(seiten,[0,1000]);
  assert.equal((await googleExportMit(sb,'')).status,401);
});
test('Google-Export liefert bei Datenbankfehlern keine unvollständige Datei',async()=>{
  const sb=createClient('https://synthetisch.example.invalid','synthetisch',{auth:{persistSession:false,autoRefreshToken:false},global:{fetch:async()=>Response.json({code:'XX000',message:'sensible Details'},{status:500})}});
  const r=await googleExportMit(sb,'eigen');assert.equal(r.status,500);assert.equal(await r.text(),'Export fehlgeschlagen');
});
