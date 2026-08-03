"use client";

import { getSupabase, authEnabled } from "../../lib/supabase/client";

export default function Login() {
  const signIn = async () => {
    const supabase = getSupabase();
    if (!supabase) return;
    await supabase.auth.signInWithOAuth({
      provider: "google",
      options: { redirectTo: `${window.location.origin}/auth/callback` },
    });
  };

  return (
    <main className="landing">
      <div className="hero">
        <h1>UnderDrafter</h1>
        <p className="tagline">Sign in to open your dashboard.</p>
        {authEnabled ? (
          <button className="cta" onClick={signIn}>
            Continue with Google
          </button>
        ) : (
          <p className="tagline">
            Sign-in isn&apos;t configured in this environment yet.
          </p>
        )}
      </div>
      <footer className="landingfoot">
        New here? Signing in creates your account and adds you to the waitlist.
      </footer>
    </main>
  );
}
