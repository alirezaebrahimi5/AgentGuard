"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Menu, Shield } from "lucide-react";
import { motion } from "framer-motion";
import { Button } from "@/components/ui/button";
import { Sheet, SheetContent, SheetHeader, SheetTitle, SheetTrigger } from "@/components/ui/sheet";

const LINKS = [
  { href: "#product", label: "Product" },
  { href: "#features", label: "Features" },
  { href: "#live", label: "Live data" },
  { href: "#compare", label: "Compare" },
  { href: "#pricing", label: "Pricing" },
];

export function LandingNav() {
  const [scrolled, setScrolled] = useState(false);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 20);
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  return (
    <motion.header
      initial={{ y: -20, opacity: 0 }}
      animate={{ y: 0, opacity: 1 }}
      transition={{ duration: 0.5 }}
      className={`fixed inset-x-0 top-0 z-50 transition-all duration-300 ${
        scrolled
          ? "border-b border-white/10 bg-[#050810]/85 backdrop-blur-xl shadow-lg shadow-black/20"
          : "bg-transparent"
      }`}
    >
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
        <Link href="/" className="flex items-center gap-2 font-semibold tracking-tight">
          <motion.div whileHover={{ rotate: 12, scale: 1.05 }} transition={{ type: "spring", stiffness: 300 }}>
            <Shield className="h-6 w-6 text-teal-400" />
          </motion.div>
          <span className="hidden sm:inline">AgentGuard</span>
        </Link>

        <nav className="hidden items-center gap-8 md:flex">
          {LINKS.map((l) => (
            <a
              key={l.href}
              href={l.href}
              className="text-sm text-white/60 transition hover:text-white"
            >
              {l.label}
            </a>
          ))}
          <Link href="/admin" className="text-sm text-white/60 transition hover:text-teal-400">
            Admin
          </Link>
        </nav>

        <div className="flex items-center gap-2">
          <Link href="/dashboard" className="hidden sm:block">
            <Button variant="ghost" className="text-white/70 hover:bg-white/10 hover:text-white">
              Sign in
            </Button>
          </Link>
          <Link href="/dashboard">
            <Button className="bg-teal-500 text-[#050810] hover:bg-teal-400">Open app</Button>
          </Link>

          <Sheet>
            <SheetTrigger asChild className="md:hidden">
              <Button variant="ghost" size="icon" aria-label="Open menu" className="text-white">
                <Menu className="h-5 w-5" />
              </Button>
            </SheetTrigger>
            <SheetContent side="right" className="border-white/10 bg-[#0a0f18]">
              <SheetHeader>
                <SheetTitle>Menu</SheetTitle>
              </SheetHeader>
              <nav className="mt-6 flex flex-col gap-4">
                {LINKS.map((l) => (
                  <a key={l.href} href={l.href} className="text-lg text-white/80 hover:text-teal-400">
                    {l.label}
                  </a>
                ))}
                <Link href="/admin" className="text-lg text-white/80 hover:text-teal-400">
                  Admin console
                </Link>
                <Link href="/dashboard">
                  <Button className="mt-4 w-full">Open dashboard</Button>
                </Link>
              </nav>
            </SheetContent>
          </Sheet>
        </div>
      </div>
    </motion.header>
  );
}
