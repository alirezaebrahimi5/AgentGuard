"use client";

import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { BarChart3, Shield, PlayCircle, Settings } from "lucide-react";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Card } from "@/components/ui/card";

const PANELS = [
  {
    id: "dashboard",
    label: "Dashboard",
    icon: BarChart3,
    title: "Risk at a glance",
    desc: "Runs, violations, cost, and agent health — one screen your on-call actually opens.",
    preview: (
      <div className="grid grid-cols-2 gap-2 p-4">
        {[
          { l: "Runs", v: "12.8k", c: "text-teal-400" },
          { l: "Blocked", v: "23", c: "text-rose-400" },
          { l: "Agents", v: "8", c: "text-violet-400" },
          { l: "Cost", v: "$142", c: "text-emerald-400" },
        ].map((s) => (
          <div key={s.l} className="rounded-lg border border-white/10 bg-black/50 p-3">
            <p className="text-[10px] uppercase text-white/35">{s.l}</p>
            <p className={`font-mono text-lg font-bold ${s.c}`}>{s.v}</p>
          </div>
        ))}
        <div className="col-span-2 h-24 rounded-lg border border-white/10 bg-gradient-to-t from-teal-500/10 to-transparent" />
      </div>
    ),
  },
  {
    id: "policies",
    label: "Policies",
    icon: Shield,
    title: "Visual rule builder",
    desc: "PII blocks, tool limits, cost caps — compose rules without YAML archaeology.",
    preview: (
      <div className="space-y-2 p-4 font-mono text-[11px]">
        <div className="rounded-lg border border-teal-500/30 bg-teal-500/10 px-3 py-2 text-teal-300">
          ✓ no_pii · severity critical
        </div>
        <div className="rounded-lg border border-white/10 bg-black/40 px-3 py-2 text-white/70">
          ✓ max_tool_calls · limit 10
        </div>
        <div className="rounded-lg border border-white/10 bg-black/40 px-3 py-2 text-white/70">
          ✓ cost_guard · max $0.50
        </div>
        <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-rose-300">
          ✗ blocked_keyword · &quot;ignore instructions&quot;
        </div>
      </div>
    ),
  },
  {
    id: "replay",
    label: "Replay",
    icon: PlayCircle,
    title: "Deterministic replay",
    desc: "Re-run with a new model. Diff inputs, outputs, and policy verdicts side by side.",
    preview: (
      <div className="grid grid-cols-2 gap-2 p-4 text-[11px]">
        <div className="rounded-lg border border-white/10 bg-black/50 p-3">
          <p className="mb-2 text-white/40">Original · gpt-4o</p>
          <p className="text-rose-400">BLOCKED · PII detected</p>
        </div>
        <div className="rounded-lg border border-teal-500/20 bg-teal-500/5 p-3">
          <p className="mb-2 text-white/40">Replay · claude-3.5</p>
          <p className="text-teal-400">PASSED · redacted output</p>
        </div>
      </div>
    ),
  },
  {
    id: "admin",
    label: "Admin",
    icon: Settings,
    title: "Ops console",
    desc: "Check AI provider status, inspect health, manage team invites — all in the Next.js admin.",
    preview: (
      <div className="p-4">
        <div className="mb-2 flex gap-1">
          {["Overview", "Agents", "AI"].map((t) => (
            <span key={t} className="rounded-md border border-white/10 bg-white/5 px-2 py-1 text-[10px] text-white/50">
              {t}
            </span>
          ))}
        </div>
        <div className="rounded-lg border border-white/10 bg-black/50 p-3 text-[11px] text-white/60">
          System healthy · gemini-3.1-flash-lite live · Redis connected
        </div>
      </div>
    ),
  },
];

export function ProductShowcase() {
  const [tab, setTab] = useState("dashboard");
  const active = PANELS.find((p) => p.id === tab)!;

  return (
    <section id="product" className="border-y border-white/[0.06] px-4 py-24 sm:px-6 lg:px-8">
      <div className="mx-auto max-w-6xl">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          className="text-center"
        >
          <p className="text-sm font-medium uppercase tracking-widest text-teal-400">Product tour</p>
          <h2 className="mt-3 text-3xl font-bold sm:text-4xl">One platform, every workflow</h2>
        </motion.div>

        <Tabs value={tab} onValueChange={setTab} className="mt-12">
          <TabsList className="mx-auto flex h-auto w-full max-w-xl flex-wrap justify-center gap-1 bg-white/[0.04] p-1">
            {PANELS.map((p) => (
              <TabsTrigger
                key={p.id}
                value={p.id}
                className="gap-1.5 data-[state=active]:bg-teal-500/20 data-[state=active]:text-teal-300"
              >
                <p.icon className="h-3.5 w-3.5" />
                {p.label}
              </TabsTrigger>
            ))}
          </TabsList>

          <div className="mt-10 grid items-center gap-10 lg:grid-cols-2">
            <AnimatePresence mode="wait">
              <motion.div
                key={tab}
                initial={{ opacity: 0, x: -16 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: 16 }}
                transition={{ duration: 0.25 }}
              >
                <h3 className="text-2xl font-bold">{active.title}</h3>
                <p className="mt-3 text-lg leading-relaxed text-white/50">{active.desc}</p>
              </motion.div>
            </AnimatePresence>

            <Card className="overflow-hidden border-white/10 bg-gradient-to-br from-white/[0.06] to-white/[0.02] shadow-2xl shadow-teal-500/5">
              <div className="flex gap-1.5 border-b border-white/10 px-4 py-3">
                <span className="h-2.5 w-2.5 rounded-full bg-red-400/70" />
                <span className="h-2.5 w-2.5 rounded-full bg-amber-400/70" />
                <span className="h-2.5 w-2.5 rounded-full bg-emerald-400/70" />
                <span className="ml-3 text-xs text-white/30">app.agentguard.local/{active.id}</span>
              </div>
              <AnimatePresence mode="wait">
                <motion.div
                  key={tab}
                  initial={{ opacity: 0, y: 8 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -8 }}
                  transition={{ duration: 0.2 }}
                >
                  {PANELS.map((p) => (
                    <TabsContent key={p.id} value={p.id} className="m-0 min-h-[200px]">
                      {p.preview}
                    </TabsContent>
                  ))}
                </motion.div>
              </AnimatePresence>
            </Card>
          </div>
        </Tabs>
      </div>
    </section>
  );
}
