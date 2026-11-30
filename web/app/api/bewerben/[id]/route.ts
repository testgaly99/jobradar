import {createClient} from '@/lib/supabase/server';
import {bewerbenAnfrage} from '@/lib/bewerben-api';
export async function GET(request:Request,{params}:{params:Promise<{id:string}>}) {
  return bewerbenAnfrage(request,createClient,'paket',(await params).id);
}
