import { NextResponse } from "next/server";
import { createServerClient } from "@supabase/ssr";

const url = process.env.NEXT_PUBLIC_SUPABASE_URL;
const anon = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;

/**
 * Gate /dashboard behind sign-in + approval; /waitlist behind sign-in.
 * When Supabase env vars are absent (local dev, pre-launch), do nothing —
 * the app behaves exactly as before auth existed.
 */
export async function middleware(request) {
  if (!url || !anon) return NextResponse.next();

  let response = NextResponse.next({ request });
  const supabase = createServerClient(url, anon, {
    cookies: {
      getAll: () => request.cookies.getAll(),
      setAll: (list) => {
        list.forEach(({ name, value }) => request.cookies.set(name, value));
        response = NextResponse.next({ request });
        list.forEach(({ name, value, options }) =>
          response.cookies.set(name, value, options)
        );
      },
    },
  });

  const {
    data: { user },
  } = await supabase.auth.getUser();

  const path = request.nextUrl.pathname;

  if (!user) {
    const login = request.nextUrl.clone();
    login.pathname = "/login";
    return NextResponse.redirect(login);
  }

  const { data: profile } = await supabase
    .from("profiles")
    .select("approved")
    .eq("id", user.id)
    .single();

  const approved = profile?.approved === true;

  if (path.startsWith("/dashboard") && !approved) {
    const wl = request.nextUrl.clone();
    wl.pathname = "/waitlist";
    return NextResponse.redirect(wl);
  }
  if (path.startsWith("/waitlist") && approved) {
    const dash = request.nextUrl.clone();
    dash.pathname = "/dashboard";
    return NextResponse.redirect(dash);
  }

  return response;
}

export const config = {
  matcher: ["/dashboard/:path*", "/waitlist"],
};
