import { aktuellerNutzer } from '@/lib/nutzer';
import { createClient } from '@/lib/supabase/server';
import { googleExportMit } from '@/lib/google-export';
export async function GET() {
  const n=await aktuellerNutzer();
  if(!n?.admin)return new Response('Nicht gefunden',{status:404,headers:{'Cache-Control':'no-store'}});
  return googleExportMit(await createClient(),n.id);
}
