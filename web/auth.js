import NextAuth from "next-auth";
import Google from "next-auth/providers/google";

/**
 * Auth.js (Google-only). Env-gated like everything else: with no
 * AUTH_SECRET + AUTH_GOOGLE_ID set, authEnabled is false, no provider is
 * registered, and the app runs in open dev mode (middleware doesn't gate,
 * /api/token hands out a dev identity, the API runs open too).
 */
// trim() everywhere: env values pasted into dashboards routinely pick up
// trailing newlines, and Google rejects "id\n" as an unknown client.
const env = (k) => process.env[k]?.trim() || undefined;

export const authEnabled = Boolean(env("AUTH_SECRET") && env("AUTH_GOOGLE_ID"));

export const { handlers, auth, signIn, signOut } = NextAuth({
  trustHost: true,
  secret: env("AUTH_SECRET") ?? "dev-secret-not-for-production",
  session: { strategy: "jwt" },
  providers: authEnabled
    ? [Google({ clientId: env("AUTH_GOOGLE_ID"), clientSecret: env("AUTH_GOOGLE_SECRET") })]
    : [],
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
