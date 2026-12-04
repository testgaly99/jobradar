import { createClient } from '@/lib/supabase/server';
import { haltestellenAntwort } from '@/lib/pendel-daten';

export async function GET(request: Request) {
  return haltestellenAntwort(request, createClient);
}
