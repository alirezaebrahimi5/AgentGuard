"use client";

import { motion, useScroll, useTransform } from "framer-motion";
import { useRef } from "react";

export function AuroraBackground() {
  const ref = useRef<HTMLDivElement>(null);
  const { scrollYProgress } = useScroll({ target: ref, offset: ["start start", "end start"] });
  const y = useTransform(scrollYProgress, [0, 1], ["0%", "35%"]);
  const opacity = useTransform(scrollYProgress, [0, 0.5], [1, 0.4]);

  return (
    <div ref={ref} className="pointer-events-none fixed inset-0 -z-10 overflow-hidden">
      <motion.div style={{ y, opacity }} className="absolute inset-0">
        <div className="absolute -left-32 top-[-10%] h-[560px] w-[560px] rounded-full bg-teal-500/20 blur-[130px] animate-pulse-glow" />
        <div className="absolute right-[-8%] top-[15%] h-[480px] w-[480px] rounded-full bg-cyan-500/15 blur-[110px]" />
        <div className="absolute bottom-[5%] left-[20%] h-[420px] w-[420px] rounded-full bg-violet-600/18 blur-[100px]" />
        <div className="absolute bottom-[30%] right-[25%] h-[300px] w-[300px] rounded-full bg-rose-500/10 blur-[90px]" />
      </motion.div>

      <div
        className="absolute inset-0 opacity-[0.22]"
        style={{
          backgroundImage:
            "linear-gradient(rgba(45,212,191,0.07) 1px, transparent 1px), linear-gradient(90deg, rgba(45,212,191,0.07) 1px, transparent 1px)",
          backgroundSize: "56px 56px",
          maskImage: "radial-gradient(ellipse 80% 55% at 50% 0%, black 20%, transparent 75%)",
        }}
      />

      <div
        className="absolute inset-0 opacity-30"
        style={{
          background:
            "radial-gradient(ellipse 60% 40% at 50% -10%, rgba(45,212,191,0.15), transparent 60%)",
        }}
      />

      {/* Noise texture overlay */}
      <div
        className="absolute inset-0 opacity-[0.035] mix-blend-overlay"
        style={{
          backgroundImage: `url("data:image/svg+xml,%3Csvg viewBox='0 0 256 256' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E")`,
        }}
      />
    </div>
  );
}
