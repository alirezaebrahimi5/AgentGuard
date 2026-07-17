"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Activity, Bot, Loader2, Search, ShieldCheck, X } from "lucide-react";
import { useApi } from "@/lib/settings";
import type { Agent, Policy, Run } from "@/lib/types";

type Result =
  | { kind: "agent"; item: Agent }
  | { kind: "run"; item: Run }
  | { kind: "policy"; item: Policy };

const ROUTES: Record<Result["kind"], (id: string) => string> = {
  agent: () => "/agents",
  run: (id) => `/runs?run=${id}`,
  policy: () => "/policies",
};

export function CommandPalette({ open, onClose }: { open: boolean; onClose: () => void }) {
  const api = useApi();
  const router = useRouter();
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState<Result[]>([]);
  const [active, setActive] = useState(0);

  const search = useCallback(
    async (q: string) => {
      if (!q.trim()) {
        setResults([]);
        return;
      }
      setLoading(true);
      try {
        const [agents, runs, policies] = await Promise.all([
          api.listAgents({ search: q, limit: 5 }),
          api.listRuns({ limit: 5 }),
          api.listPolicies({ limit: 5 }),
        ]);
        const ql = q.toLowerCase();
        const runItems = runs.items.filter(
          (r) => r.id.toLowerCase().includes(ql) || r.status.toLowerCase().includes(ql),
        );
        const policyItems = policies.items.filter(
          (p) => p.name.toLowerCase().includes(ql) || p.type.toLowerCase().includes(ql),
        );
        const merged: Result[] = [
          ...agents.items.map((item) => ({ kind: "agent" as const, item })),
          ...runItems.map((item) => ({ kind: "run" as const, item })),
          ...policyItems.map((item) => ({ kind: "policy" as const, item })),
        ];
        setResults(merged.slice(0, 12));
        setActive(0);
      } catch {
        setResults([]);
      } finally {
        setLoading(false);
      }
    },
    [api],
  );

  useEffect(() => {
    if (!open) {
      setQuery("");
      setResults([]);
      setActive(0);
      return;
    }
    const t = setTimeout(() => search(query), 200);
    return () => clearTimeout(t);
  }, [query, open, search]);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
      if (e.key === "ArrowDown") {
        e.preventDefault();
        setActive((a) => Math.min(a + 1, results.length - 1));
      }
      if (e.key === "ArrowUp") {
        e.preventDefault();
        setActive((a) => Math.max(a - 1, 0));
      }
      if (e.key === "Enter" && results[active]) {
        e.preventDefault();
        const r = results[active];
        router.push(ROUTES[r.kind](r.item.id));
        onClose();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, results, active, router, onClose]);

  if (!open) return null;

  const icons = { agent: Bot, run: Activity, policy: ShieldCheck };

  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center bg-black/60 px-4 pt-[15vh] backdrop-blur-sm">
      <div
        className="w-full max-w-lg overflow-hidden rounded-xl border border-border bg-card shadow-2xl"
        role="dialog"
        aria-label="Command palette"
      >
        <div className="flex items-center gap-2 border-b border-border px-4">
          <Search className="h-4 w-4 shrink-0 text-muted-foreground" />
          <input
            autoFocus
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search agents, runs, policies…"
            className="h-12 flex-1 bg-transparent text-sm outline-none placeholder:text-muted-foreground"
          />
          {loading && <Loader2 className="h-4 w-4 animate-spin text-muted-foreground" />}
          <button type="button" onClick={onClose} aria-label="Close" className="text-muted-foreground hover:text-foreground">
            <X className="h-4 w-4" />
          </button>
        </div>
        <ul className="max-h-72 overflow-y-auto py-2">
          {results.length === 0 && query && !loading && (
            <li className="px-4 py-6 text-center text-sm text-muted-foreground">No results</li>
          )}
          {!query && (
            <li className="px-4 py-6 text-center text-sm text-muted-foreground">
              Type to search · ↑↓ navigate · Enter to open
            </li>
          )}
          {results.map((r, i) => {
            const Icon = icons[r.kind];
            const label =
              r.kind === "agent"
                ? r.item.name
                : r.kind === "run"
                  ? `${r.item.id.slice(0, 16)}… · ${r.item.status}`
                  : r.item.name;
            const sub =
              r.kind === "agent"
                ? r.item.framework ?? "agent"
                : r.kind === "run"
                  ? r.item.policy_passed ? "passed" : "violation"
                  : r.item.type;
            return (
              <li key={`${r.kind}-${r.item.id}`}>
                <button
                  type="button"
                  className={`flex w-full items-center gap-3 px-4 py-2.5 text-left text-sm transition ${
                    i === active ? "bg-primary/15 text-primary" : "hover:bg-secondary"
                  }`}
                  onMouseEnter={() => setActive(i)}
                  onClick={() => {
                    router.push(ROUTES[r.kind](r.item.id));
                    onClose();
                  }}
                >
                  <Icon className="h-4 w-4 shrink-0 opacity-70" />
                  <span className="flex-1 truncate font-medium">{label}</span>
                  <span className="text-xs capitalize text-muted-foreground">{sub}</span>
                </button>
              </li>
            );
          })}
        </ul>
        <div className="border-t border-border px-4 py-2 text-[10px] text-muted-foreground">
          <kbd className="rounded border border-border px-1">⌘K</kbd> to toggle
        </div>
      </div>
    </div>
  );
}

export function useCommandPalette() {
  const [open, setOpen] = useState(false);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key === "k") {
        e.preventDefault();
        setOpen((o) => !o);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  return { open, setOpen, close: () => setOpen(false) };
}
