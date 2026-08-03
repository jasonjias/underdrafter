import { NextResponse } from "next/server";
import { getSupabaseServer, authEnabled } from "../../../lib/supabase/server";

// OAuth landing point: Google -> Supabase -> here with ?code=...; we exchange
// the code for a session cookie, then land on the dashboard (middleware will
// route unapproved users to /waitlist).
export async function GET(request) {
  const { searchParams, origin } = new URL(request.url);
  const code = searchParams.get("code");

  if (authEnabled && code) {
    const supabase = await getSupabaseServer();
    await supabase.auth.exchangeCodeForSession(code);
  }
  return NextResponse.redirect(`${origin}/dashboard`);
}
