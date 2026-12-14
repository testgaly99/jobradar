import { wecken } from "../../../../lib/wecker.ts";

export const dynamic = "force-dynamic";

export async function GET(req: Request, { params }: { params: Promise<{ lauf: string }> }) {
  return new Response(null, { status: await wecken((await params).lauf, req.headers) });
}
