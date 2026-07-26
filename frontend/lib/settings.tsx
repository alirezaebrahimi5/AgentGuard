"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { createApi, type Api } from "./api";
import type { SessionUser } from "./types";

const TOKEN_KEY = "ag_session_token";
const URL_KEY = "ag_api_url";

const DEFAULT_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type AuthStatus = "loading" | "authenticated" | "anonymous";

interface Settings {
  apiUrl: string;
  setApiUrl: (v: string) => void;
  /** Session token from the email-code login, or null when signed out. */
  token: string | null;
  user: SessionUser | null;
  status: AuthStatus;
  ready: boolean;
  signIn: (token: string, user: SessionUser) => void;
  signOut: () => Promise<void>;
  refreshUser: () => Promise<void>;
  api: Api;
}

const SettingsContext = createContext<Settings | null>(null);

export function SettingsProvider({ children }: { children: React.ReactNode }) {
  const [apiUrl, setApiUrlState] = useState(DEFAULT_URL);
  const [token, setToken] = useState<string | null>(null);
  const [user, setUser] = useState<SessionUser | null>(null);
  const [status, setStatus] = useState<AuthStatus>("loading");
  const [ready, setReady] = useState(false);

  const api = useMemo(() => createApi(apiUrl, token), [apiUrl, token]);

  useEffect(() => {
    const url = localStorage.getItem(URL_KEY);
    if (url) setApiUrlState(url);
    setToken(localStorage.getItem(TOKEN_KEY));
    setReady(true);
  }, []);

  // Validate the stored token against the server rather than trusting its presence —
  // it may have expired or been revoked while the tab was closed.
  useEffect(() => {
    if (!ready) return;
    if (!token) {
      setUser(null);
      setStatus("anonymous");
      return;
    }
    let cancelled = false;
    createApi(apiUrl, token)
      .me()
      .then((me) => {
        if (cancelled) return;
        setUser(me);
        setStatus("authenticated");
      })
      .catch(() => {
        if (cancelled) return;
        localStorage.removeItem(TOKEN_KEY);
        setToken(null);
        setUser(null);
        setStatus("anonymous");
      });
    return () => {
      cancelled = true;
    };
  }, [ready, token, apiUrl]);

  const setApiUrl = useCallback((v: string) => {
    setApiUrlState(v);
    localStorage.setItem(URL_KEY, v);
  }, []);

  const signIn = useCallback((newToken: string, newUser: SessionUser) => {
    localStorage.setItem(TOKEN_KEY, newToken);
    setToken(newToken);
    setUser(newUser);
    setStatus("authenticated");
  }, []);

  const signOut = useCallback(async () => {
    try {
      await api.logout();
    } catch {
      // A dead or already-revoked session still ends locally.
    }
    localStorage.removeItem(TOKEN_KEY);
    setToken(null);
    setUser(null);
    setStatus("anonymous");
  }, [api]);

  const refreshUser = useCallback(async () => {
    if (!token) return;
    try {
      setUser(await api.me());
    } catch {
      /* handled by the validation effect on the next token change */
    }
  }, [api, token]);

  const value: Settings = {
    apiUrl,
    setApiUrl,
    token,
    user,
    status,
    ready,
    signIn,
    signOut,
    refreshUser,
    api,
  };
  return <SettingsContext.Provider value={value}>{children}</SettingsContext.Provider>;
}

export function useSettings(): Settings {
  const ctx = useContext(SettingsContext);
  if (!ctx) throw new Error("useSettings must be used within SettingsProvider");
  return ctx;
}

export function useApi(): Api {
  return useSettings().api;
}

export function useAuth() {
  const { user, status, token, signIn, signOut, refreshUser } = useSettings();
  return { user, status, token, signIn, signOut, refreshUser };
}
