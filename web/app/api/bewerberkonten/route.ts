import {createClient} from '@/lib/supabase/server';
import {bewerbenAnfrage} from '@/lib/bewerben-api';
export async function POST(request:Request){return bewerbenAnfrage(request,createClient,'konto');}
export async function DELETE(request:Request){return bewerbenAnfrage(request,createClient,'konto');}
export async function GET(request:Request){return bewerbenAnfrage(request,createClient,'konto');}
