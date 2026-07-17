"use client";

import { useEffect, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { AlertTriangle, CheckCircle2, Clock, RefreshCw } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { createApi } from "@/lib/api";
import type { Run } from "@/lib/types";
import { formatDate } from "@/lib/utils";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
const API_KEY = process.env.NEXT_PUBLIC_API_KEY ?? "agk_demo_local_key";

const DEMO_EVENTS: Run[] = [
  {
    id: "demo-1",
    user_id: "u1",
    agent_id: "a1",
    status: "completed",
    input: {},
    output: {},
    tools_used: [],
    metadata: { agent_name: "support-bot" },
    policy_passed: true,
    violation_count: 0,
    model: "gpt-4o",
    latency_ms: 420,
    prompt_tokens: 100,
    completion_tokens: 50,
    estimated_cost_usd: 0.02,
    replayed_from: null,
    created_at: new Date().toISOString(),
  },
  {
    id: "demo-2",
    user_id: "u1",
    agent_id: "a2",
    status: "blocked",
    input: {},
    output: {},
    tools_used: [],
    metadata: { agent_name: "research-agent" },
    policy_passed: false,
    violation_count: 1,
    model: "gpt-4o",
    latency_ms: 180,
    prompt_tokens: 80,
    completion_tokens: 0,
    estimated_cost_usd: 0.01,
    replayed_from: null,
    created_at: new Date(Date.now() - 120000).toISOString(),
  },
  {
    id: "demo-3",
    user_id: "u1",
    agent_id: "a3",
    status: "completed",
    input: {},
    output: {},
    tools_used: [],
    metadata: { agent_name: "sales-copilot" },
    policy_passed: true,
    violation_count: 0,
    model: "claude-3-5",
    latency_ms: 310,
    prompt_tokens: 120,
    completion_tokens: 60,
    estimated_cost_usd: 0.03,
    replayed_from: null,
    created_at: new Date(Date.now() - 240000).toISOString(),
  },
];

function agentLabel(run: Run): string {
  const meta = run.metadata?.agent_name;
  return typeof meta === "string" ? meta : run.agent_id.slice(0, 8);
}

function isBlocked(run: Run): boolean {
  return run.status === "blocked" || !run.policy_passed;
}

export function ActivityFeed() {
  const [events, setEvents] = useState<Run[]>([]);
  const [live, setLive] = useState(false);

  useEffect(() => {
    const api = createApi(API_URL, API_KEY);
    api
      .listRuns({ limit: 8, offset: 0 })
      .then((page) => {
        if (page.items.length > 0) {
          setEvents(page.items);
          setLive(true);
        } else {
          setEvents(DEMO_EVENTS);
        }
      })
      .catch(() => setEvents(DEMO_EVENTS));
  }, []);

  return (
    <section className="px-4 py-20 sm:px-6 lg:px-8">
      <div className="mx-auto max-w-5xl">
        <div className="mb-10 flex flex-col items-start justify-between gap-4 sm:flex-row sm:items-end">
          <div>
            <p className="text-sm font-medium uppercase tracking-widest text-teal-400">Live activity</p>
            <h2 className="mt-2 text-3xl font-bold">Runs as they happen</h2>
            <p className="mt-2 text-sm text-white/45">
              {live ? "Streaming from your workspace API." : "Demo feed — start the API to see real runs."}
            </p>
          </div>
          <Badge variant="outline" className="border-teal-500/30 text-teal-300">
            <span className="mr-1.5 inline-block h-1.5 w-1.5 animate-pulse rounded-full bg-teal-400" />
            {live ? "Connected" : "Preview mode"}
          </Badge>
        </div>

        <Card className="border-white/10 bg-black/40 backdrop-blur-sm">
          <CardContent className="divide-y divide-white/5 p-0">
            <AnimatePresence mode="popLayout">
              {events.map((ev, i) => {
                const blocked = isBlocked(ev);
                return (
                  <motion.div
                    key={ev.id}
                    initial={{ opacity: 0, x: -12 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ delay: i * 0.05 }}
                    className="flex items-center gap-4 px-5 py-4 transition hover:bg-white/[0.02]"
                  >
                    {blocked ? (
                      <AlertTriangle className="h-5 w-5 shrink-0 text-rose-400" />
                    ) : (
                      <CheckCircle2 className="h-5 w-5 shrink-0 text-teal-400" />
                    )}
                    <div className="min-w-0 flex-1">
                      <p className="truncate font-medium">{agentLabel(ev)}</p>
                      <p className="text-xs text-white/40">
                        {blocked ? "Policy violation — run blocked" : "Passed all policies"}
                      </p>
                    </div>
                    <div className="hidden items-center gap-2 text-xs text-white/35 sm:flex">
                      <Clock className="h-3.5 w-3.5" />
                      {formatDate(ev.created_at)}
                    </div>
                    <Badge
                      variant={blocked ? "danger" : "secondary"}
                      className={blocked ? "" : "bg-teal-500/15 text-teal-300 hover:bg-teal-500/20"}
                    >
                      {blocked ? "blocked" : "ok"}
                    </Badge>
                    {blocked && (
                      <RefreshCw className="hidden h-4 w-4 text-white/30 lg:block" aria-label="Replay available" />
                    )}
                  </motion.div>
                );
              })}
            </AnimatePresence>
          </CardContent>
        </Card>
      </div>
    </section>
  );
}
