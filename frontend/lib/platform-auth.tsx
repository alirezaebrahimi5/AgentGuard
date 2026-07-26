"use client";

/**
 * Auth for the platform console.
 *
 * Deliberately a separate context from `lib/settings`, with its own storage key and its
 * own token. The console is a different product from the customer dashboard: signing out
 * of one must not sign you out of the other, and a credential for one is refused by the
 * other on the server anyway. Sharing state here would only blur a boundary the backend
 * is careful to keep sharp.
 */

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { createApi, type Api } from "./api";
import type { AdminUser } from "./types";

const TOKEN_KEY = "ag_platform_token";
const DEFAULT_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type AdminStatus = "loading" | "authenticated" | "anonymous";

interface PlatformAuth {
  apiUrl: string;
  token: string | null;
  admin: AdminUser | null;
  status: AdminStatus;
  signIn: (token: string, admin: AdminUser) => void;
  signOut: () => Promise<void>;
  refresh: () => Promise<void>;
  api: Api;
}

const Ctx = createContext<PlatformAuth | null>(null);

export function PlatformAuthProvider({ children }: { children: React.ReactNode }) {
  const [token, setToken] = useState<string | null>(null);
  const [admin, setAdmin] = useState<AdminUser | null>(null);
  const [status, setStatus] = useState<AdminStatus>("loading");
  const [ready, setReady] = useState(false);

  const apiUrl = DEFAULT_URL;
  const api = useMemo(() => createApi(apiUrl, token), [apiUrl, token]);

  useEffect(() => {
    setToken(localStorage.getItem(TOKEN_KEY));
    setReady(true);
  }, []);

  // Never trust a stored token's mere presence: console sessions are short-lived and are
  // revoked outright when the admin is demoted or changes their password elsewhere.
  useEffect(() => {
    if (!ready) return;
    if (!token) {
      setAdmin(null);
      setStatus("anonymous");
      return;
    }
    let cancelled = false;
    createApi(apiUrl, token)
      .adminMe()
      .then((me) => {
        if (cancelled) return;
        setAdmin(me);
        setStatus("authenticated");
      })
      .catch(() => {
        if (cancelled) return;
        localStorage.removeItem(TOKEN_KEY);
        setToken(null);
        setAdmin(null);
        setStatus("anonymous");
      });
    return () => {
      cancelled = true;
    };
  }, [ready, token, apiUrl]);

  const signIn = useCallback((newToken: string, newAdmin: AdminUser) => {
    localStorage.setItem(TOKEN_KEY, newToken);
    setToken(newToken);
    setAdmin(newAdmin);
    setStatus("authenticated");
  }, []);

  const signOut = useCallback(async () => {
    try {
      await api.adminLogout();
    } catch {
      // An already-dead session still ends locally.
    }
    localStorage.removeItem(TOKEN_KEY);
    setToken(null);
    setAdmin(null);
    setStatus("anonymous");
  }, [api]);

  const refresh = useCallback(async () => {
    if (!token) return;
    try {
      setAdmin(await api.adminMe());
    } catch {
      /* the validation effect handles a dead token */
    }
  }, [api, token]);

  const value: PlatformAuth = {
    apiUrl,
    token,
    admin,
    status,
    signIn,
    signOut,
    refresh,
    api,
  };
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function usePlatformAuth(): PlatformAuth {
  const ctx = useContext(Ctx);
  if (!ctx) throw new Error("usePlatformAuth must be used within PlatformAuthProvider");
  return ctx;
}

export function usePlatformApi(): Api {
  return usePlatformAuth().api;
}
