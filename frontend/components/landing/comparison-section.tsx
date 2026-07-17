"use client";

import { Check, X } from "lucide-react";
import { motion } from "framer-motion";
import { Card, CardContent } from "@/components/ui/card";

const ROWS: { feature: string; kind: "capability" | "pain" }[] = [
  { feature: "Policy enforcement at runtime", kind: "capability" },
  { feature: "Deterministic replay on failures", kind: "capability" },
  { feature: "Audit trail & CSV export", kind: "capability" },
  { feature: "Cost & token guardrails", kind: "capability" },
  { feature: "Slack / webhook alerts", kind: "capability" },
  { feature: "Manual log grep after incidents", kind: "pain" },
  { feature: "Hope the agent behaves", kind: "pain" },
];

function WithoutCell({ kind }: { kind: "capability" | "pain" }) {
  if (kind === "capability") {
    return <X className="mx-auto h-5 w-5 text-rose-400/90" aria-label="Not available" />;
  }
  return <X className="mx-auto h-5 w-5 text-amber-400/90" aria-label="Still a problem" />;
}

function WithCell({ kind }: { kind: "capability" | "pain" }) {
  return <Check className="mx-auto h-5 w-5 text-teal-400" aria-label={kind === "pain" ? "Eliminated" : "Included"} />;
}

export function ComparisonSection() {
  return (
    <section id="compare" className="px-4 py-24 sm:px-6 lg:px-8">
      <div className="mx-auto max-w-4xl">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          className="text-center"
        >
          <p className="text-sm font-medium uppercase tracking-widest text-teal-400">Why AgentGuard</p>
          <h2 className="mt-3 text-3xl font-bold sm:text-4xl">Stop flying blind in production</h2>
          <p className="mx-auto mt-4 max-w-xl text-white/50">
            Raw LLM logs tell you what happened. AgentGuard tells you what should never have happened — and stops it.
          </p>
        </motion.div>

        <motion.div
          initial={{ opacity: 0, y: 24 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ delay: 0.1 }}
          className="mt-12"
        >
          <Card className="overflow-hidden border-white/10 bg-white/[0.03]">
            <CardContent className="p-0">
              <div className="grid grid-cols-[1fr_88px_88px] border-b border-white/10 bg-white/[0.02] text-sm sm:grid-cols-[1fr_120px_120px]">
                <div className="p-4 font-medium text-white/60">Capability</div>
                <div className="border-l border-white/10 p-4 text-center text-white/40">Without</div>
                <div className="border-l border-white/10 p-4 text-center font-medium text-teal-400">With AgentGuard</div>
              </div>
              {ROWS.map((row, i) => (
                <motion.div
                  key={row.feature}
                  initial={{ opacity: 0, x: -8 }}
                  whileInView={{ opacity: 1, x: 0 }}
                  viewport={{ once: true }}
                  transition={{ delay: i * 0.04 }}
                  className="grid grid-cols-[1fr_88px_88px] border-b border-white/5 last:border-0 sm:grid-cols-[1fr_120px_120px]"
                >
                  <div className="p-4 text-sm text-white/75">{row.feature}</div>
                  <div className="flex items-center justify-center border-l border-white/5 bg-rose-500/[0.03]">
                    <WithoutCell kind={row.kind} />
                  </div>
                  <div className="flex items-center justify-center border-l border-white/5 bg-teal-500/[0.04]">
                    <WithCell kind={row.kind} />
                  </div>
                </motion.div>
              ))}
            </CardContent>
          </Card>
        </motion.div>
      </div>
    </section>
  );
}
