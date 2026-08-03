"use client";

import { useEffect, useState } from "react";
import { getSupabase } from "../../lib/supabase/client";

export default function Waitlist() {
  const [email, setEmail] = useState(null);

  useEffect(() => {
    const supabase = getSupabase();
    if (!supabase) return;
    supabase.auth.getUser().then(({ data }) => setEmail(data.user?.email ?? null));
  }, []);

  const signOut = async () => {
    const supabase = getSupabase();
    if (supabase) await supabase.auth.signOut();
    window.location.href = "/";
  };

  return (
    <main className="landing">
      <div className="hero">
        <h1>You&apos;re on the list</h1>
        <p className="tagline">
          {email ? <>Signed in as <strong>{email}</strong>. </> : null}
          UnderDrafter is currently invitation-only while the pilot runs.
          We review every request — you&apos;ll hear from us soon, or reach out
          directly to speed things up.
        </p>
        <a className="cta" href="mailto:jason@zinley.com">Email us</a>
        <button className="linkish" onClick={signOut} style={{ marginTop: 12 }}>
          Sign out
        </button>
      </div>
    </main>
  );
}
