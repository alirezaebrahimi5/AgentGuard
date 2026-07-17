"use client";

import { createContext, useContext, useEffect, useMemo, useState } from "react";
import { createApi, type Api } from "./api";

interface Settings {
  apiUrl: string;
  apiKey: string;
  ready: boolean;
  setApiUrl: (v: string) => void;
  setApiKey: (v: string) => void;
  api: Api;
}

const DEFAULT_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
const DEFAULT_KEY = process.env.NEXT_PUBLIC_API_KEY ?? "agk_demo_local_key";

const SettingsContext = createContext<Settings | null>(null);

export function SettingsProvider({ children }: { children: React.ReactNode }) {
  const [apiUrl, setApiUrlState] = useState(DEFAULT_URL);
  const [apiKey, setApiKeyState] = useState(DEFAULT_KEY);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    const url = localStorage.getItem("ag_api_url");
    const key = localStorage.getItem("ag_api_key");
    if (url) setApiUrlState(url);
    if (key) setApiKeyState(key);
    setReady(true);
  }, []);

  const setApiUrl = (v: string) => {
    setApiUrlState(v);
    localStorage.setItem("ag_api_url", v);
  };
  const setApiKey = (v: string) => {
    setApiKeyState(v);
    localStorage.setItem("ag_api_key", v);
  };

  const api = useMemo(() => createApi(apiUrl, apiKey), [apiUrl, apiKey]);

  const value: Settings = { apiUrl, apiKey, ready, setApiUrl, setApiKey, api };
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
