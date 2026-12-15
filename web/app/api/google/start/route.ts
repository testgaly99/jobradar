import { aktuellerNutzer } from '@/lib/nutzer';
import { googleStartAntwort } from '@/lib/google-http';
export async function GET(request:Request) {
  return googleStartAntwort(request,await aktuellerNutzer(),{clientId:process.env.GOOGLE_CLIENT_ID??'',stateSecret:process.env.GOOGLE_STATE_SECRET??''});
}
