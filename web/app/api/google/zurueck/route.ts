import { aktuellerNutzer } from '@/lib/nutzer';
import { createAdminClient } from '@/lib/supabase/admin';
import { googleZurueckAntwort } from '@/lib/google-http';
import { googleSpeichernMit } from '@/lib/google-speicher';
export async function GET(request:Request) {
  return googleZurueckAntwort(request,await aktuellerNutzer(),{clientId:process.env.GOOGLE_CLIENT_ID??'',clientSecret:process.env.GOOGLE_CLIENT_SECRET,publicKey:process.env.GOOGLE_TOKEN_PUBLIC_KEY,stateSecret:process.env.GOOGLE_STATE_SECRET??''},{
    lade:async(owner)=>{
      const r=await createAdminClient().from('google_verbindung').select('google_email,google_sub,kalender_id,token_verschluesselt,status').eq('owner_id',owner).maybeSingle();
      if(r.error)throw new Error('Verbindung konnte nicht geladen werden.');return r.data;
    },
    speichere:async(owner,daten,vorher)=>googleSpeichernMit(createAdminClient(),owner,daten,vorher),
  });
}
