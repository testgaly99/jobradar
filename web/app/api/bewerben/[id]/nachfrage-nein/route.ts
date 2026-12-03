import {createClient} from '@/lib/supabase/server';
import {bewerbenAnfrage} from '@/lib/bewerben-api';
export async function POST(request:Request,{params}:{params:Promise<{id:string}>}) {
  return bewerbenAnfrage(request,createClient,'nachfrage-nein',(await params).id);
}
