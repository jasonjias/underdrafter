"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { signOut as authSignOut } from "next-auth/react";

export const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

/**
 * Shared auth-aware API access. Fetches a short-lived bearer token from
 * /api/token (minted by the web deployment, verified by the API), caches it
 * until near expiry, and attaches it to every API call. In open dev mode
 * /api/token returns a null token and the API accepts bare requests.
 */
export function useApi() {
  const [userEmail, setUserEmail] = useState(null);
  const [authReady, setAuthReady] = useState(false);
  const tokenRef = useRef({ token: null, expiresAt: 0 });

  const getToken = useCallback(async () => {
    const cached = tokenRef.current;
    if (Date.now() < cached.expiresAt - 30_000) return cached.token;
    const r = await fetch("/api/token");
    if (!r.ok) {
      if (r.status === 401) window.location.href = "/login";
      return null;
    }
    const body = await r.json();
    tokenRef.current = {
      token: body.token,
      expiresAt: Date.now() + (body.expiresIn ?? 600) * 1000,
    };
    setUserEmail(body.user?.email ?? null);
    return body.token;
  }, []);

  useEffect(() => {
    getToken().finally(() => setAuthReady(true));
  }, [getToken]);

  const api = useCallback(
    async (path, init = {}) => {
      const headers = { ...(init.headers || {}) };
      const token = await getToken();
      if (token) headers.Authorization = `Bearer ${token}`;
      return fetch(`${API}${path}`, { ...init, headers });
    },
    [getToken]
  );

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
    await authSignOut({ callbackUrl: "/" });
  }, []);

  return { api, apiJson, authReady, userEmail, signOut };
}
