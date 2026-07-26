"use client";

import { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Activity,
  BarChart3,
  Bell,
  Bot,
  ChevronLeft,
  CreditCard,
  Crown,
  FileClock,
  HelpCircle,
  Home,
  LifeBuoy,
  LogOut,
  Package,
  PanelLeft,
  PlayCircle,
  Search,
  Settings,
  Shield,
  ShieldCheck,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { useApi, useSettings } from "@/lib/settings";
import { useFetch } from "@/lib/use-fetch";
import { ThemeToggle } from "@/components/theme-toggle";
import { CommandPalette, useCommandPalette } from "@/components/command-palette";
import { Button } from "@/components/ui/button";

// Day-to-day work, roughly in the order you would use it.
const NAV = [
  { href: "/dashboard", label: "Dashboard", icon: Home },
  { href: "/agents", label: "Agents", icon: Bot },
  { href: "/runs", label: "Runs", icon: Activity },
  { href: "/replay", label: "Replay", icon: PlayCircle },
  { href: "/policies", label: "Policies", icon: ShieldCheck },
  { href: "/analytics", label: "Analytics", icon: BarChart3 },
  { href: "/audit", label: "Audit Log", icon: FileClock },
  { href: "/admin", label: "Admin", icon: Shield },
];

// Account and support, separated so the list above stays about the product.
const ACCOUNT_NAV = [
  { href: "/sdk", label: "SDK", icon: Package },
  { href: "/billing", label: "Billing", icon: CreditCard },
  { href: "/settings", label: "Settings", icon: Settings },
  { href: "/help", label: "Help centre", icon: LifeBuoy },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const [collapsed, setCollapsed] = useState(false);
  const pathname = usePathname();
  const cmd = useCommandPalette();

  // No link to the platform console here on purpose: it is a separate product behind a
  // separate password login, and this session cannot open it.
  function navLink({ href, label, icon: Icon }: (typeof NAV)[number]) {
    const active = href === "/dashboard" ? pathname === "/dashboard" : pathname.startsWith(href);
    return (
      <Link
        key={href}
        href={href}
        title={label}
        className={cn(
          "flex items-center gap-3 rounded-md px-3 py-2 text-sm transition-colors",
          active
            ? "bg-primary/15 text-primary"
            : "text-muted-foreground hover:bg-secondary hover:text-foreground",
        )}
      >
        <Icon className="h-4 w-4 shrink-0" />
        {!collapsed && <span>{label}</span>}
      </Link>
    );
  }

  return (
    <div className="flex min-h-screen">
      <CommandPalette open={cmd.open} onClose={cmd.close} />
      <aside
        className={cn(
          "sticky top-0 hidden h-screen shrink-0 flex-col border-r border-border bg-card/40 md:flex",
          collapsed ? "w-16" : "w-60",
        )}
      >
        <div className="flex h-14 items-center gap-2 border-b border-border px-4">
          <Link href="/dashboard" className="flex items-center gap-2">
            <Shield className="h-5 w-5 shrink-0 text-primary" />
            {!collapsed && <span className="font-semibold tracking-tight">AgentGuard</span>}
          </Link>
        </div>
        <nav className="flex-1 space-y-1 p-2">
          {NAV.map(navLink)}
          <div className="!my-3 border-t border-border" />
          {ACCOUNT_NAV.map(navLink)}
        </nav>
        <div className="border-t border-border p-2">
          <Button
            variant="ghost"
            size="icon"
            aria-label="Collapse sidebar"
            onClick={() => setCollapsed((c) => !c)}
          >
            <ChevronLeft className={cn("h-4 w-4 transition-transform", collapsed && "rotate-180")} />
          </Button>
        </div>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <TopBar onOpenSearch={() => cmd.setOpen(true)} />
        <main className="flex-1 p-6">{children}</main>
      </div>
    </div>
  );
}

function TopBar({ onOpenSearch }: { onOpenSearch: () => void }) {
  const { apiUrl, user, signOut } = useSettings();
  const api = useApi();
  const { data: ws } = useFetch(() => api.workspace(), []);
  const { data: authConfig } = useFetch(() => api.authConfig().catch(() => null), []);

  return (
    <header className="sticky top-0 z-10 flex h-14 items-center gap-3 border-b border-border bg-background/80 px-4 backdrop-blur">
      <button className="md:hidden" aria-label="Menu">
        <PanelLeft className="h-5 w-5" />
      </button>

      <Link
        href="/billing"
        title="View plans and usage"
        className="flex items-center gap-2 rounded-md border border-border bg-secondary/40 px-2 py-1 text-sm text-muted-foreground transition-colors hover:border-primary/40"
      >
        <span className="hidden font-medium text-foreground sm:inline">
          {ws?.name ?? "Workspace"}
        </span>
        <span className="rounded bg-primary/15 px-1.5 py-0.5 text-xs text-primary">
          {ws?.plan ?? "free"}
        </span>
      </Link>

      <button
        type="button"
        onClick={onOpenSearch}
        className="relative hidden max-w-md flex-1 items-center lg:flex"
      >
        <Search className="pointer-events-none absolute left-2.5 h-4 w-4 text-muted-foreground" />
        <span className="h-9 w-full rounded-md border border-input bg-background pl-8 pr-3 text-left text-sm text-muted-foreground leading-9">
          Search agents, runs, policies…
        </span>
        <kbd className="pointer-events-none absolute right-2 top-1/2 hidden -translate-y-1/2 rounded border border-border px-1.5 text-[10px] text-muted-foreground sm:inline">
          ⌘K
        </kbd>
      </button>

      <div className="ml-auto flex items-center gap-1">
        {authConfig?.dev_mode && (
          <span
            className="mr-1 hidden rounded-md border border-amber-500/40 bg-amber-500/10 px-2 py-1 text-[11px] font-medium uppercase tracking-wide text-amber-400 sm:inline-block"
            title="Sign-in codes are being returned in API responses"
          >
            Dev mode
          </span>
        )}
        <Link href="/help">
          <Button variant="ghost" size="icon" aria-label="Help centre" title="Help centre">
            <HelpCircle className="h-4 w-4" />
          </Button>
        </Link>
        <Button variant="ghost" size="icon" aria-label="Notifications">
          <Bell className="h-4 w-4" />
        </Button>
        <ThemeToggle />
        <div
          className="ml-1 flex h-8 items-center gap-2 rounded-md border border-border px-2 text-xs text-muted-foreground"
          title={apiUrl}
        >
          <span className="inline-block h-2 w-2 rounded-full bg-success" />
          <span className="hidden sm:inline">{user?.email}</span>
          {user?.is_superuser && <Crown className="h-3 w-3 text-amber-400" />}
        </div>
        <Button variant="ghost" size="icon" aria-label="Sign out" onClick={() => signOut()}>
          <LogOut className="h-4 w-4" />
        </Button>
      </div>
    </header>
  );
}
