import NextAuth from "next-auth";
import Google from "next-auth/providers/google";

/**
 * Auth.js (Google-only). Env-gated like everything else: with no
 * AUTH_SECRET + AUTH_GOOGLE_ID set, authEnabled is false, no provider is
 * registered, and the app runs in open dev mode (middleware doesn't gate,
 * /api/token hands out a dev identity, the API runs open too).
 */
export const authEnabled = Boolean(
  process.env.AUTH_SECRET && process.env.AUTH_GOOGLE_ID
);

export const { handlers, auth, signIn, signOut } = NextAuth({
  trustHost: true,
  secret: process.env.AUTH_SECRET ?? "dev-secret-not-for-production",
  session: { strategy: "jwt" },
  providers: authEnabled ? [Google] : [],
  callbacks: {
    jwt({ token, profile }) {
      if (profile?.sub) token.sub = profile.sub; // stable Google user id
      return token;
    },
    session({ session, token }) {
      if (session.user) session.user.id = token.sub;
      return session;
    },
  },
});
