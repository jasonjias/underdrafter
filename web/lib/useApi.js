"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { getSupabase, authEnabled } from "./supabase/client";

export const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

/** Shared auth-aware API access: token handling, sign-out, readiness gate. */
export function useApi() {
  const [userEmail, setUserEmail] = useState(null);
  const [authReady, setAuthReady] = useState(!authEnabled);
  const tokenRef = useRef(null);

  useEffect(() => {
    const supabase = getSupabase();
    if (!supabase) return;
    supabase.auth.getSession().then(({ data }) => {
      tokenRef.current = data.session?.access_token ?? null;
      setUserEmail(data.session?.user?.email ?? null);
      setAuthReady(true);
    });
    const { data: sub } = supabase.auth.onAuthStateChange((_event, session) => {
      tokenRef.current = session?.access_token ?? null;
      setUserEmail(session?.user?.email ?? null);
    });
    return () => sub.subscription.unsubscribe();
  }, []);

  const api = useCallback((path, init = {}) => {
    const headers = { ...(init.headers || {}) };
    if (tokenRef.current) headers.Authorization = `Bearer ${tokenRef.current}`;
    return fetch(`${API}${path}`, { ...init, headers });
  }, []);

  // json helper that treats non-OK as errors
  const apiJson = useCallback(
    async (path, init) => {
      const r = await api(path, init);
      if (!r.ok) throw new Error(`server said ${r.status}`);
      return r.json();
    },
    [api]
  );

  const signOut = useCallback(async () => {
    const supabase = getSupabase();
    if (supabase) await supabase.auth.signOut();
    window.location.href = "/";
  }, []);

  return { api, apiJson, authReady, userEmail, signOut };
}
