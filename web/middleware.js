import { NextResponse } from "next/server";

import { auth, authEnabled } from "./auth";

/**
 * Gate /dashboard behind Google sign-in. UD is self-serve — signed in means
 * in (free tier); there is no waitlist or approval step. With auth env
 * absent (local dev), do nothing.
 */
export default auth((req) => {
  if (!authEnabled) return NextResponse.next();
  if (!req.auth?.user) {
    const login = req.nextUrl.clone();
    login.pathname = "/login";
    return NextResponse.redirect(login);
  }
  return NextResponse.next();
});

export const config = {
  matcher: ["/dashboard/:path*"],
};
