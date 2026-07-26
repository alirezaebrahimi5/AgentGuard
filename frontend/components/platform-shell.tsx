"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect } from "react";
import {
  BarChart3,
  CreditCard,
  Crown,
  KeyRound,
  Loader2,
  LogOut,
  Settings2,
  Users,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { usePlatformAuth } from "@/lib/platform-auth";
import { Button } from "@/components/ui/button";

const NAV = [
  { href: "/platform", label: "Overview", icon: BarChart3 },
  { href: "/platform/users", label: "Users", icon: Users },
  { href: "/platform/plans", label: "Plans & revenue", icon: CreditCard },
  { href: "/platform/settings", label: "Settings", icon: Settings2 },
  { href: "/platform/password", label: "Password", icon: KeyRound },
];

/**
 * The console's own chrome. Visually distinct from the customer dashboard on purpose:
 * an operator should never be in doubt about which of the two they are looking at, least
 * of all while changing someone else's plan.
 */
export function PlatformShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const { admin, status, signOut, apiUrl } = usePlatformAuth();

  useEffect(() => {
    if (status === "anonymous") router.replace("/platform/login");
  }, [status, router]);

  // A shipped default password is not a password. Nothing else in the console opens
  // until it has been replaced.
  useEffect(() => {
    if (admin?.must_change_password && pathname !== "/platform/password") {
      router.replace("/platform/password");
    }
  }, [admin, pathname, router]);

  if (status !== "authenticated" || !admin) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
      </div>
    );
  }

  return (
    <div className="flex min-h-screen bg-background">
      <aside className="sticky top-0 hidden h-screen w-60 shrink-0 flex-col border-r border-amber-500/20 bg-amber-500/[0.03] md:flex">
        <div className="flex h-14 items-center gap-2 border-b border-amber-500/20 px-4">
          <Crown className="h-5 w-5 shrink-0 text-amber-400" />
          <div className="leading-tight">
            <div className="text-sm font-semibold tracking-tight">Platform</div>
            <div className="text-[10px] uppercase tracking-wider text-muted-foreground">
              Operator console
            </div>
          </div>
        </div>
        <nav className="flex-1 space-y-1 p-2">
          {NAV.map(({ href, label, icon: Icon }) => {
            const active =
              href === "/platform" ? pathname === "/platform" : pathname.startsWith(href);
            return (
              <Link
                key={href}
                href={href}
                className={cn(
                  "flex items-center gap-3 rounded-md px-3 py-2 text-sm transition-colors",
                  active
                    ? "bg-amber-500/15 text-amber-300"
                    : "text-muted-foreground hover:bg-secondary hover:text-foreground",
                )}
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span>{label}</span>
              </Link>
            );
          })}
        </nav>
        <div className="border-t border-amber-500/20 p-3 text-[11px] text-muted-foreground">
          <Link href="/dashboard" className="hover:text-foreground">
            Customer dashboard →
          </Link>
        </div>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-10 flex h-14 items-center gap-3 border-b border-border bg-background/80 px-4 backdrop-blur">
          <span className="rounded-md border border-amber-500/40 bg-amber-500/10 px-2 py-1 text-[11px] font-medium uppercase tracking-wide text-amber-400">
            Platform console
          </span>
          <div className="ml-auto flex items-center gap-2">
            <div
              className="flex h-8 items-center gap-2 rounded-md border border-border px-2 text-xs text-muted-foreground"
              title={apiUrl}
            >
              <Crown className="h-3 w-3 text-amber-400" />
              <span className="hidden sm:inline">{admin.email}</span>
            </div>
            <Button variant="ghost" size="icon" aria-label="Sign out" onClick={() => signOut()}>
              <LogOut className="h-4 w-4" />
            </Button>
          </div>
        </header>
        <main className="flex-1 p-6">{children}</main>
      </div>
    </div>
  );
}
