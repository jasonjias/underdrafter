import { SignJWT } from "jose";

import { auth, authEnabled } from "../../../auth";

/**
 * Mints a short-lived HS256 bearer token for the API, signed with
 * API_JWT_SECRET (shared with the FastAPI deployment). The browser calls
 * this, caches the token, and sends it as Authorization: Bearer on every
 * API request. In open dev mode it returns a null token + dev identity.
 */
export async function GET() {
  if (!authEnabled) {
    return Response.json({
      token: null,
      user: { email: "dev@localhost", name: "Dev User" },
      expiresIn: 600,
    });
  }
  const session = await auth();
  if (!session?.user?.email) {
    return Response.json({ error: "not signed in" }, { status: 401 });
  }
  const secret = process.env.API_JWT_SECRET?.trim();
  if (!secret) {
    return Response.json({ error: "API_JWT_SECRET not configured" }, { status: 500 });
  }
  const token = await new SignJWT({
    email: session.user.email,
    name: session.user.name ?? null,
  })
    .setProtectedHeader({ alg: "HS256" })
    .setSubject(session.user.id ?? session.user.email)
    .setIssuedAt()
    .setExpirationTime("10m")
    .sign(new TextEncoder().encode(secret));
  return Response.json({
    token,
    user: { email: session.user.email, name: session.user.name ?? null },
    expiresIn: 600,
  });
}
