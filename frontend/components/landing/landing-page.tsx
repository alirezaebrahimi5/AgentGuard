"use client";

import Link from "next/link";
import {
  Activity,
  Bell,
  Check,
  FileClock,
  Lock,
  PlayCircle,
  ShieldCheck,
} from "lucide-react";
import { motion } from "framer-motion";
import { LandingNav } from "./landing-nav";
import { AuroraBackground } from "./aurora-background";
import { HeroSection } from "./hero-section";
import { LogoMarquee } from "./logo-marquee";
import { LivePlatformStats } from "./live-stats";
import { ProductShowcase } from "./product-showcase";
import { ComparisonSection } from "./comparison-section";
import { ActivityFeed } from "./activity-feed";
import { Testimonials } from "./testimonials";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from "@/components/ui/accordion";

const FEATURES = [
  {
    icon: ShieldCheck,
    title: "Policy engine",
    desc: "Block PII, cap tools, enforce budgets, deny dangerous keywords — evaluated on every run.",
    span: "lg:col-span-2",
    gradient: "from-teal-500/25 via-cyan-500/10 to-transparent",
  },
  {
    icon: PlayCircle,
    title: "Deterministic replay",
    desc: "Re-run with a new model. Diff inputs, outputs, and verdicts instantly.",
    span: "",
    gradient: "from-violet-500/20 to-transparent",
  },
  {
    icon: Activity,
    title: "Full observability",
    desc: "Inputs, outputs, tools, tokens, latency, cost — auto-recorded.",
    span: "",
    gradient: "from-blue-500/20 to-transparent",
  },
  {
    icon: Bell,
    title: "Real-time alerts",
    desc: "Slack, Discord, webhooks — severity-gated notifications.",
    span: "",
    gradient: "from-amber-500/20 to-transparent",
  },
  {
    icon: FileClock,
    title: "Audit trail",
    desc: "Append-only log with CSV export for compliance reviews.",
    span: "lg:col-span-2",
    gradient: "from-rose-500/20 to-transparent",
  },
  {
    icon: Lock,
    title: "Workspace RBAC",
    desc: "Team invites, API keys, retention policies — enterprise-ready from day one.",
    span: "",
    gradient: "from-indigo-500/20 to-transparent",
  },
];

const FAQ = [
  {
    q: "Does AgentGuard replace my LLM framework?",
    a: "No. Wrap your agent with @secure_agent or attach our LangChain callback. No rewrites.",
  },
  {
    q: "What happens on a policy violation?",
    a: "The run is blocked, violations are stored, alerts fire, and the audit log updates.",
  },
  {
    q: "Can I self-host?",
    a: "Yes. Docker Compose includes API, worker, Redis, and the Next.js UI. SQLite or Postgres.",
  },
  {
    q: "How fast is policy evaluation?",
    a: "Sub-50ms for typical rule sets — pure Python regex and counters, no LLM in the loop.",
  },
  {
    q: "Where is the admin console?",
    a: "At /admin in the Next.js app (localhost:3000/admin). Port 8501 now redirects there automatically.",
  },
];

export function LandingPage() {
  return (
    <div className="dark relative min-h-screen overflow-x-hidden bg-[#050810] font-sans text-white">
      <AuroraBackground />
      <LandingNav />
      <HeroSection />
      <LogoMarquee />

      <div id="live">
        <LivePlatformStats />
      </div>

      <ProductShowcase />

      <section id="features" className="px-4 py-24 sm:px-6 lg:px-8">
        <div className="mx-auto max-w-7xl">
          <motion.div
            initial={{ opacity: 0, y: 24 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            className="mb-14 text-center"
          >
            <p className="text-sm font-medium uppercase tracking-widest text-teal-400">Platform</p>
            <h2 className="mt-3 text-3xl font-bold sm:text-4xl lg:text-5xl">Built for production AI teams</h2>
            <p className="mx-auto mt-4 max-w-2xl text-white/50">
              Everything you need to ship agents safely — from first decorator to SOC2-ready audit exports.
            </p>
          </motion.div>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {FEATURES.map((f, i) => (
              <motion.div
                key={f.title}
                initial={{ opacity: 0, y: 28 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ delay: i * 0.05 }}
                whileHover={{ scale: 1.02, y: -4 }}
                className={f.span}
              >
                <Card
                  className={`h-full border-white/10 bg-gradient-to-br ${f.gradient} backdrop-blur-sm transition-shadow hover:border-teal-500/25 hover:shadow-xl hover:shadow-teal-500/5`}
                >
                  <CardContent className="p-6">
                    <f.icon className="h-8 w-8 text-teal-400" />
                    <h3 className="mt-4 text-lg font-semibold">{f.title}</h3>
                    <p className="mt-2 text-sm leading-relaxed text-white/50">{f.desc}</p>
                  </CardContent>
                </Card>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      <ComparisonSection />
      <ActivityFeed />

      <section id="how" className="border-y border-white/[0.06] px-4 py-24 sm:px-6 lg:px-8">
        <div className="mx-auto max-w-7xl">
          <div className="grid gap-14 lg:grid-cols-2 lg:items-center">
            <motion.div initial={{ opacity: 0, x: -24 }} whileInView={{ opacity: 1, x: 0 }} viewport={{ once: true }}>
              <p className="text-sm font-medium uppercase tracking-widest text-teal-400">How it works</p>
              <h2 className="mt-3 text-3xl font-bold sm:text-4xl">Three steps to safer agents</h2>
              <ol className="mt-10 space-y-7">
                {[
                  { n: "1", t: "Instrument", d: "Add @secure_agent or LangChain callback to your agent." },
                  { n: "2", t: "Define policies", d: "Use templates or the visual rule builder — no YAML hell." },
                  { n: "3", t: "Ship", d: "Violations block, alerts fire, audit log captures everything." },
                ].map((s, i) => (
                  <motion.li
                    key={s.n}
                    initial={{ opacity: 0, x: -16 }}
                    whileInView={{ opacity: 1, x: 0 }}
                    viewport={{ once: true }}
                    transition={{ delay: i * 0.1 }}
                    className="flex gap-4"
                  >
                    <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border border-teal-500/40 bg-teal-500/10 font-mono text-sm font-bold text-teal-400">
                      {s.n}
                    </span>
                    <div>
                      <p className="text-lg font-semibold">{s.t}</p>
                      <p className="mt-1 text-sm text-white/50">{s.d}</p>
                    </div>
                  </motion.li>
                ))}
              </ol>
            </motion.div>
            <motion.pre
              initial={{ opacity: 0, x: 24 }}
              whileInView={{ opacity: 1, x: 0 }}
              viewport={{ once: true }}
              className="overflow-x-auto rounded-2xl border border-white/10 bg-black/60 p-6 font-mono text-xs leading-relaxed text-white/80 shadow-2xl shadow-teal-500/5 sm:text-sm"
            >
              <code>{`from agentguard import secure_agent, Policy

@secure_agent(policies=[
    Policy.no_pii(severity="critical"),
    Policy.max_tool_calls(10),
    Policy.cost_guard(max_usd=0.50),
])
def support_bot(msg: str) -> str:
    return run_agent(msg)`}</code>
            </motion.pre>
          </div>
        </div>
      </section>

      <Testimonials />

      <section id="pricing" className="px-4 py-24 sm:px-6 lg:px-8">
        <div className="mx-auto max-w-5xl">
          <motion.h2
            initial={{ opacity: 0 }}
            whileInView={{ opacity: 1 }}
            viewport={{ once: true }}
            className="text-center text-3xl font-bold sm:text-4xl"
          >
            Simple pricing
          </motion.h2>
          <p className="mx-auto mt-4 max-w-lg text-center text-white/45">
            Start free with the open-source stack. Upgrade when you need alerts, audit, and scale.
          </p>
          <div className="mt-14 grid gap-6 md:grid-cols-3">
            {[
              { name: "Starter", price: "Free", features: ["500 runs/mo", "5 policies", "Community"] },
              {
                name: "Pro",
                price: "$49",
                features: ["50k runs/mo", "Alerts", "Audit export"],
                highlight: true,
              },
              { name: "Enterprise", price: "Custom", features: ["SSO", "SLA", "Air-gapped"] },
            ].map((p, i) => (
              <motion.div
                key={p.name}
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ delay: i * 0.08 }}
                whileHover={{ y: -6 }}
              >
                <Card
                  className={`h-full border-white/10 ${
                    p.highlight
                      ? "border-teal-500/50 bg-teal-500/10 shadow-lg shadow-teal-500/10 ring-1 ring-teal-500/20"
                      : "bg-white/[0.03]"
                  }`}
                >
                  <CardContent className="p-6">
                    {p.highlight && (
                      <span className="mb-3 inline-block rounded-full bg-teal-500/20 px-2.5 py-0.5 text-xs font-medium text-teal-300">
                        Most popular
                      </span>
                    )}
                    <h3 className="font-semibold">{p.name}</h3>
                    <p className="mt-4 text-3xl font-bold">{p.price}</p>
                    <ul className="mt-6 space-y-2">
                      {p.features.map((f) => (
                        <li key={f} className="flex items-center gap-2 text-sm text-white/60">
                          <Check className="h-4 w-4 shrink-0 text-teal-400" />
                          {f}
                        </li>
                      ))}
                    </ul>
                    <Link href="/dashboard" className="mt-6 block">
                      <Button variant={p.highlight ? "default" : "outline"} className="w-full">
                        {p.name === "Enterprise" ? "Contact" : "Start"}
                      </Button>
                    </Link>
                  </CardContent>
                </Card>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      <section className="px-4 py-20 sm:px-6 lg:px-8">
        <div className="mx-auto max-w-2xl">
          <h2 className="text-center text-2xl font-bold sm:text-3xl">FAQ</h2>
          <Accordion type="single" collapsible className="mt-10">
            {FAQ.map((item, i) => (
              <AccordionItem key={i} value={`item-${i}`} className="border-white/10">
                <AccordionTrigger className="text-left hover:no-underline">{item.q}</AccordionTrigger>
                <AccordionContent className="text-white/55">{item.a}</AccordionContent>
              </AccordionItem>
            ))}
          </Accordion>
        </div>
      </section>

      <section className="px-4 pb-28 sm:px-6 lg:px-8">
        <motion.div
          initial={{ opacity: 0, scale: 0.98 }}
          whileInView={{ opacity: 1, scale: 1 }}
          viewport={{ once: true }}
          className="relative mx-auto max-w-4xl overflow-hidden rounded-3xl border border-teal-500/30 bg-gradient-to-br from-teal-500/20 via-cyan-500/10 to-violet-500/10 px-8 py-16 text-center"
        >
          <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(circle_at_50%_0%,rgba(45,212,191,0.15),transparent_60%)]" />
          <h2 className="relative text-3xl font-bold sm:text-4xl">Ready to guard your agents?</h2>
          <p className="relative mx-auto mt-4 max-w-lg text-white/55">
            Open the dashboard, seed demo data from Admin, and explore runs in under a minute.
          </p>
          <div className="relative mt-8 flex flex-wrap justify-center gap-3">
            <Link href="/dashboard">
              <Button size="lg" className="bg-teal-500 text-[#050810] hover:bg-teal-400">
                Open dashboard
              </Button>
            </Link>
            <Link href="/admin">
              <Button size="lg" variant="outline" className="border-white/25 bg-white/5">
                Admin console
              </Button>
            </Link>
          </div>
        </motion.div>
      </section>

      <footer className="border-t border-white/10 px-4 py-12 sm:px-6">
        <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-6 sm:flex-row">
          <p className="text-sm text-white/40">© 2026 AgentGuard</p>
          <div className="flex flex-wrap justify-center gap-8 text-sm text-white/40">
            <Link href="/dashboard" className="transition hover:text-white">
              Dashboard
            </Link>
            <Link href="/admin" className="transition hover:text-white">
              Admin
            </Link>
            <Link href="/onboarding" className="transition hover:text-white">
              Docs
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
