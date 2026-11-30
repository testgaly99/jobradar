import {createClient} from '@/lib/supabase/server';
import {bewerbenExportMit} from '@/lib/bewerben-export';
export async function GET(){
  const sb=await createClient(),{data,error}=await sb.auth.getClaims();
  return error||typeof data?.claims?.sub!=='string'?new Response('Nicht angemeldet',{status:401}):bewerbenExportMit(sb,data.claims.sub);
}
