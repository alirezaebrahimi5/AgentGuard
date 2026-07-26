"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { motion, AnimatePresence } from "framer-motion";
import { AlertTriangle, CheckCircle2, Clock, RefreshCw } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { createApi } from "@/lib/api";
import type { Run } from "@/lib/types";
import { formatDate } from "@/lib/utils";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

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

  // Only ever shows real runs. Without a session there is nothing to show, so the card
  // points at the login screen instead of inventing traffic.
  useEffect(() => {
    const token = localStorage.getItem("ag_session_token");
    if (!token) return;
    createApi(API_URL, token)
      .listRuns({ limit: 8, offset: 0 })
      .then((page) => {
        setEvents(page.items);
        setLive(page.items.length > 0);
      })
      .catch(() => setEvents([]));
  }, []);

  return (
    <section className="px-4 py-20 sm:px-6 lg:px-8">
      <div className="mx-auto max-w-5xl">
        <div className="mb-10 flex flex-col items-start justify-between gap-4 sm:flex-row sm:items-end">
          <div>
            <p className="text-sm font-medium uppercase tracking-widest text-teal-400">Live activity</p>
            <h2 className="mt-2 text-3xl font-bold">Runs as they happen</h2>
            <p className="mt-2 text-sm text-white/45">
              {live
                ? "Streaming from your workspace API."
                : "No runs yet — sign in and record one from the SDK."}
            </p>
          </div>
          <Badge variant="outline" className="border-teal-500/30 text-teal-300">
            <span className="mr-1.5 inline-block h-1.5 w-1.5 animate-pulse rounded-full bg-teal-400" />
            {live ? "Connected" : "Waiting for runs"}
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
            {events.length === 0 && (
              <div className="px-5 py-10 text-center text-sm text-white/40">
                <Link href="/login" className="text-teal-400 hover:underline">
                  Sign in
                </Link>{" "}
                to stream your agent runs here.
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </section>
  );
}
