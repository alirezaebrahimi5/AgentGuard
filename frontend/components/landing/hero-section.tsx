"use client";

import Link from "next/link";
import { useRef } from "react";
import { ArrowRight, Check, Sparkles, Zap } from "lucide-react";
import { motion, useMotionValue, useSpring, useTransform } from "framer-motion";
import { Button } from "@/components/ui/button";
import { AnimatedNumber, fadeUp, staggerContainer } from "./motion";

function HeroVisual() {
  const ref = useRef<HTMLDivElement>(null);
  const mx = useMotionValue(0);
  const my = useMotionValue(0);
  const rotateX = useSpring(useTransform(my, [-0.5, 0.5], [8, -8]), { stiffness: 200, damping: 20 });
  const rotateY = useSpring(useTransform(mx, [-0.5, 0.5], [-10, 10]), { stiffness: 200, damping: 20 });

  function onMove(e: React.MouseEvent) {
    const el = ref.current;
    if (!el) return;
    const r = el.getBoundingClientRect();
    mx.set((e.clientX - r.left) / r.width - 0.5);
    my.set((e.clientY - r.top) / r.height - 0.5);
  }

  function onLeave() {
    mx.set(0);
    my.set(0);
  }

  return (
    <motion.div
      ref={ref}
      onMouseMove={onMove}
      onMouseLeave={onLeave}
      initial={{ opacity: 0, scale: 0.94 }}
      animate={{ opacity: 1, scale: 1 }}
      transition={{ duration: 0.7, delay: 0.15 }}
      style={{ rotateX, rotateY, transformPerspective: 1200 }}
      className="relative mx-auto w-full max-w-lg perspective-[1200px] lg:mx-0"
    >
      <div className="pointer-events-none absolute -inset-10 rounded-full bg-teal-500/25 blur-3xl animate-pulse-glow" />
      <motion.div
        animate={{ y: [0, -12, 0] }}
        transition={{ duration: 6, repeat: Infinity, ease: "easeInOut" }}
        className="relative overflow-hidden rounded-2xl border border-white/10 bg-gradient-to-br from-white/[0.1] to-white/[0.02] p-1 shadow-2xl shadow-teal-500/15 backdrop-blur-xl"
      >
        <div className="absolute inset-0 bg-gradient-to-br from-teal-500/10 via-transparent to-violet-500/10" />
        <div className="relative rounded-xl bg-[#070d14]/95 p-4">
          <div className="mb-3 flex items-center justify-between">
            <div className="flex gap-1.5">
              <span className="h-2.5 w-2.5 rounded-full bg-red-400/80" />
              <span className="h-2.5 w-2.5 rounded-full bg-amber-400/80" />
              <span className="h-2.5 w-2.5 rounded-full bg-emerald-400/80" />
            </div>
            <span className="text-[10px] text-white/30">agentguard · live</span>
          </div>
          <div className="grid grid-cols-3 gap-2">
            {[
              { l: "Runs", v: 12847, c: "text-teal-400" },
              { l: "Blocked", v: 23, c: "text-red-400" },
              { l: "Risk", v: 4.2, c: "text-amber-400", sfx: "%" },
            ].map((s) => (
              <div key={s.l} className="rounded-lg border border-white/10 bg-black/50 p-2.5">
                <p className="text-[10px] uppercase tracking-wider text-white/35">{s.l}</p>
                <p className={`font-mono text-lg font-semibold ${s.c}`}>
                  <AnimatedNumber value={s.v} suffix={s.sfx} decimals={s.sfx ? 1 : 0} />
                </p>
              </div>
            ))}
          </div>
          <div className="relative mt-3 overflow-hidden rounded-lg border border-teal-500/25 bg-black/60 p-3 font-mono text-[11px]">
            <motion.div
              className="absolute inset-x-0 h-10 bg-gradient-to-b from-teal-400/25 to-transparent"
              animate={{ top: ["-30%", "130%"] }}
              transition={{ duration: 2.8, repeat: Infinity, ease: "linear" }}
            />
            <p className="text-teal-400">✓ cost_guard — $0.02 under limit</p>
            <p className="text-red-400">✗ no_pii — email detected in output</p>
            <p className="text-teal-400/70">↻ replay ready · run_8f3a2c</p>
          </div>
        </div>
      </motion.div>
    </motion.div>
  );
}

export function HeroSection() {
  return (
    <section className="relative px-4 pb-16 pt-28 sm:px-6 sm:pt-36 lg:px-8 lg:pb-24">
      <div className="mx-auto grid max-w-7xl items-center gap-14 lg:grid-cols-2 lg:gap-20">
        <motion.div variants={staggerContainer} initial="hidden" animate="visible">
          <motion.div
            variants={fadeUp}
            custom={0}
            className="mb-6 inline-flex items-center gap-2 rounded-full border border-teal-500/35 bg-teal-500/10 px-4 py-1.5 text-sm text-teal-300 backdrop-blur-sm"
          >
            <Sparkles className="h-4 w-4" />
            AI agent security for production teams
          </motion.div>
          <motion.h1
            variants={fadeUp}
            custom={1}
            className="text-[2.75rem] font-bold leading-[1.05] tracking-tight sm:text-5xl lg:text-6xl xl:text-[4.25rem]"
          >
            Guard every agent run.{" "}
            <span className="bg-gradient-to-r from-teal-300 via-cyan-200 to-violet-400 bg-300% bg-clip-text text-transparent animate-gradient-shift">
              Before it ships.
            </span>
          </motion.h1>
          <motion.p
            variants={fadeUp}
            custom={2}
            className="mt-6 max-w-xl text-lg leading-relaxed text-white/55 sm:text-xl"
          >
            Record executions, enforce policies in real time, replay failures, and prove compliance — one Python
            decorator and a dashboard your team will actually open.
          </motion.p>
          <motion.div variants={fadeUp} custom={3} className="mt-9 flex flex-wrap gap-3">
            <Link href="/dashboard">
              <Button size="lg" className="group h-12 bg-teal-500 px-6 text-base text-[#050810] hover:bg-teal-400">
                Open dashboard
                <ArrowRight className="h-4 w-4 transition group-hover:translate-x-0.5" />
              </Button>
            </Link>
            <Link href="/onboarding">
              <Button
                size="lg"
                variant="outline"
                className="h-12 border-white/20 bg-white/5 px-6 text-base hover:bg-white/10"
              >
                <Zap className="h-4 w-4 text-amber-400" />
                5-min quickstart
              </Button>
            </Link>
          </motion.div>
          <motion.ul
            variants={fadeUp}
            custom={4}
            className="mt-8 flex flex-wrap gap-x-6 gap-y-2 text-sm text-white/45"
          >
            {["No framework lock-in", "Self-host or cloud", "Open Python SDK"].map((t) => (
              <li key={t} className="flex items-center gap-1.5">
                <Check className="h-4 w-4 text-teal-400" />
                {t}
              </li>
            ))}
          </motion.ul>
        </motion.div>
        <HeroVisual />
      </div>
    </section>
  );
}
