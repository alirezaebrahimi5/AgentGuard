"use client";

import { motion } from "framer-motion";
import { Quote } from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";

const QUOTES = [
  {
    quote:
      "We caught a PII leak in staging before it hit prod. The replay diff alone saved us a week of debugging.",
    name: "Sarah Chen",
    role: "Staff ML Engineer",
    company: "Series B fintech",
  },
  {
    quote:
      "Policy templates got us from zero to enforced guardrails in an afternoon. No custom middleware spaghetti.",
    name: "Marcus Webb",
    role: "Platform Lead",
    company: "AI-native SaaS",
  },
  {
    quote:
      "Audit export closed our SOC2 gap for agent workflows. Compliance finally has a paper trail they trust.",
    name: "Elena Rodriguez",
    role: "Head of Security",
    company: "Enterprise healthcare",
  },
];

export function Testimonials() {
  return (
    <section className="px-4 py-24 sm:px-6 lg:px-8">
      <div className="mx-auto max-w-6xl">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          className="mb-12 text-center"
        >
          <p className="text-sm font-medium uppercase tracking-widest text-teal-400">Teams like yours</p>
          <h2 className="mt-3 text-3xl font-bold sm:text-4xl">Built for engineers who ship agents</h2>
        </motion.div>

        <div className="grid gap-6 md:grid-cols-3">
          {QUOTES.map((t, i) => (
            <motion.div
              key={t.name}
              initial={{ opacity: 0, y: 24 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ delay: i * 0.08 }}
              whileHover={{ y: -6 }}
            >
              <Card className="h-full border-white/10 bg-white/[0.03] transition-shadow hover:border-teal-500/20 hover:shadow-lg hover:shadow-teal-500/5">
                <CardContent className="flex h-full flex-col p-6">
                  <Quote className="h-8 w-8 text-teal-500/40" />
                  <p className="mt-4 flex-1 text-sm leading-relaxed text-white/65">&ldquo;{t.quote}&rdquo;</p>
                  <div className="mt-6 border-t border-white/10 pt-4">
                    <p className="font-semibold">{t.name}</p>
                    <p className="text-xs text-white/40">
                      {t.role} · {t.company}
                    </p>
                  </div>
                </CardContent>
              </Card>
            </motion.div>
          ))}
        </div>
      </div>
    </section>
  );
}
