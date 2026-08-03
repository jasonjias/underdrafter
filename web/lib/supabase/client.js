"use client";

import { createBrowserClient } from "@supabase/ssr";

const url = process.env.NEXT_PUBLIC_SUPABASE_URL;
const anon = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;

export const authEnabled = Boolean(url && anon);

let client = null;

/** Browser Supabase client, or null when auth isn't configured (local dev). */
export function getSupabase() {
  if (!authEnabled) return null;
  if (!client) client = createBrowserClient(url, anon);
  return client;
}
