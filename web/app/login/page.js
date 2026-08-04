"use client";

import { signIn } from "next-auth/react";

export default function Login() {
  return (
    <main className="landing">
      <div className="hero">
        <h1>UnderDrafter</h1>
        <p className="tagline">
          Sign in to open your dashboard. New accounts start on the Free
          tier — no card, no waitlist.
        </p>
        <button
          className="cta"
          onClick={() => signIn("google", { callbackUrl: "/dashboard" })}
        >
          Continue with Google
        </button>
      </div>
      <footer className="landingfoot">
        Signing in creates your account on the Free tier: 1 template,
        ~25 fills a month.
      </footer>
    </main>
  );
}
