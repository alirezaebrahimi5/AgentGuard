"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import { Activity, Bot, DollarSign, ShieldAlert, TrendingDown } from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { AnimatedNumber } from "./motion";
import { createApi } from "@/lib/api";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

interface LiveData {
  total_runs: number;
  active_agents: number;
  violations_today: number;
  risk_score: number;
  total_cost_usd: number;
}

const EMPTY: LiveData = {
  total_runs: 0,
  active_agents: 0,
  violations_today: 0,
  risk_score: 0,
  total_cost_usd: 0,
};

export function LivePlatformStats() {
  const [data, setData] = useState<LiveData | null>(null);
  const [source, setSource] = useState<"loading" | "live" | "signed-out">("loading");

  // Numbers here are always real. A signed-out visitor has no session, so they get an
  // invitation to sign in rather than invented figures.
  useEffect(() => {
    const token = localStorage.getItem("ag_session_token");
    if (!token) {
      setData(EMPTY);
      setSource("signed-out");
      return;
    }
    createApi(API_URL, token)
      .analyticsSummary()
      .then((d) => {
        setData(d);
        setSource("live");
      })
      .catch(() => {
        setData(EMPTY);
        setSource("signed-out");
      });
  }, []);

  const stats: {
    label: string;
    value: number;
    icon: typeof Activity;
    color: string;
    suffix?: string;
    prefix?: string;
    decimals?: number;
  }[] = [
    { label: "Runs tracked", value: data?.total_runs ?? 0, icon: Activity, color: "text-teal-400" },
    { label: "Active agents", value: data?.active_agents ?? 0, icon: Bot, color: "text-violet-400" },
    { label: "Violations today", value: data?.violations_today ?? 0, icon: ShieldAlert, color: "text-rose-400" },
    {
      label: "Risk score",
      value: data?.risk_score ?? 0,
      suffix: "%",
      icon: TrendingDown,
      color: "text-amber-400",
      decimals: 1,
    },
    {
      label: "Cost monitored",
      value: data?.total_cost_usd ?? 0,
      prefix: "$",
      icon: DollarSign,
      color: "text-emerald-400",
      decimals: 2,
    },
  ];

  return (
    <section className="relative px-4 py-20 sm:px-6 lg:px-8">
      <div className="mx-auto max-w-6xl">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          className="mb-10 text-center"
        >
          <p className="text-sm font-medium uppercase tracking-widest text-teal-400">Live platform data</p>
          <h2 className="mt-2 text-2xl font-bold tracking-tight sm:text-3xl lg:text-4xl">
            Real metrics from your workspace
          </h2>
          <p className="mx-auto mt-3 max-w-xl text-sm text-white/50">
            {source === "loading" && "Connecting to AgentGuard API…"}
            {source === "live" && "Pulled from your running backend in real time."}
            {source === "signed-out" && (
              <>
                <Link href="/login" className="text-teal-400 hover:underline">
                  Sign in
                </Link>{" "}
                to see your workspace metrics here.
              </>
            )}
          </p>
        </motion.div>

        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
          {stats.map((s, i) => (
            <motion.div
              key={s.label}
              initial={{ opacity: 0, y: 24, scale: 0.96 }}
              whileInView={{ opacity: 1, y: 0, scale: 1 }}
              viewport={{ once: true }}
              transition={{ delay: i * 0.06, duration: 0.45 }}
              whileHover={{ y: -4, transition: { duration: 0.2 } }}
            >
              <Card className="border-white/10 bg-white/[0.04] backdrop-blur-md transition-colors hover:border-teal-500/30 hover:bg-white/[0.06]">
                <CardContent className="p-5">
                  <div className="flex items-center justify-between">
                    <s.icon className={`h-5 w-5 ${s.color}`} />
                    {source === "loading" && <Skeleton className="h-4 w-12" />}
                    {source === "signed-out" && (
                      <span className="text-[10px] uppercase tracking-wider text-white/25">
                        sign in
                      </span>
                    )}
                    {source === "live" && (
                      <span className="flex items-center gap-1 text-[10px] uppercase tracking-wider text-teal-400/80">
                        <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-teal-400" />
                        live
                      </span>
                    )}
                  </div>
                  <p className={`mt-4 text-2xl font-bold tabular-nums ${s.color}`}>
                    {s.prefix}
                    {source === "loading" ? (
                      <Skeleton className="inline-block h-7 w-16" />
                    ) : (
                      <AnimatedNumber value={s.value} suffix={s.suffix} decimals={s.decimals ?? 0} />
                    )}
                  </p>
                  <p className="mt-1 text-xs text-white/45">{s.label}</p>
                </CardContent>
              </Card>
            </motion.div>
          ))}
        </div>
      </div>
    </section>
  );
}
