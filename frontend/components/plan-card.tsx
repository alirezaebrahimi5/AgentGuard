"use client";

/**
 * The "what plan am I on, and am I running out" card.
 *
 * Lives on the dashboard because that is the first screen people land on and the question
 * it answers should never require hunting through settings.
 */

import Link from "next/link";
import { ArrowUpRight, CreditCard, FlaskConical, Sparkles } from "lucide-react";
import type { Usage } from "@/lib/types";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";

export function PlanCard({ usage, loading }: { usage: Usage | null; loading?: boolean }) {
  if (loading || !usage) {
    return (
      <Card>
        <CardContent className="p-5">
          <div className="h-16 animate-pulse rounded bg-secondary/40" />
        </CardContent>
      </Card>
    );
  }

  const quota = usage.runs_quota;
  const pct = quota ? Math.min(100, Math.round((usage.runs_used / quota) * 100)) : 0;
  const nearLimit = quota !== null && pct >= 80;
  const overLimit = quota !== null && usage.runs_used >= quota;
  const isFree = usage.plan === "free";

  return (
    <Card className={overLimit ? "border-destructive/50" : nearLimit ? "border-amber-500/40" : undefined}>
      <CardContent className="flex flex-wrap items-center gap-x-8 gap-y-4 p-5">
        <div className="min-w-[10rem]">
          <p className="text-xs text-muted-foreground">Your plan</p>
          <div className="mt-1 flex items-center gap-2">
            <span className="text-xl font-bold tracking-tight">{usage.plan_name}</span>
            <Badge variant={isFree ? "secondary" : "default"}>
              {usage.plan_price_usd ? `$${usage.plan_price_usd}/mo` : "free"}
            </Badge>
          </div>
        </div>

        <div className="min-w-[14rem] flex-1">
          <div className="mb-1.5 flex items-baseline justify-between text-xs">
            <span className="text-muted-foreground">Runs recorded</span>
            <span className="tabular-nums">
              {usage.runs_used.toLocaleString()}
              <span className="text-muted-foreground">
                {" / "}
                {quota === null ? "unlimited" : quota.toLocaleString()}
              </span>
            </span>
          </div>
          <div className="h-2 overflow-hidden rounded-full bg-secondary">
            <div
              className={`h-full rounded-full transition-all ${
                overLimit ? "bg-destructive" : nearLimit ? "bg-amber-500" : "bg-primary"
              }`}
              style={{ width: `${quota === null ? 4 : Math.max(pct, 2)}%` }}
            />
          </div>
          {quota !== null && (
            <p className="mt-1.5 text-xs text-muted-foreground">
              {overLimit
                ? "You have reached the limit for this plan."
                : nearLimit
                  ? `${(quota - usage.runs_used).toLocaleString()} runs left this month.`
                  : `${pct}% of your monthly allowance used.`}
            </p>
          )}
        </div>

        <div className="flex items-center gap-2">
          {usage.pending_checkout_id ? (
            <Link href={`/billing/checkout/${usage.pending_checkout_id}`}>
              <Button variant="outline">
                <CreditCard className="mr-2 h-4 w-4" />
                Finish checkout
              </Button>
            </Link>
          ) : null}
          <Link href="/billing">
            <Button variant={isFree ? "default" : "outline"}>
              {isFree ? (
                <>
                  <Sparkles className="mr-2 h-4 w-4" />
                  Upgrade
                </>
              ) : (
                <>
                  Manage plan
                  <ArrowUpRight className="ml-2 h-4 w-4" />
                </>
              )}
            </Button>
          </Link>
        </div>

        {usage.checkout_method === "mock" && (
          <p className="flex w-full items-center gap-1.5 text-xs text-amber-400/90">
            <FlaskConical className="h-3.5 w-3.5 shrink-0" />
            Dev mode is on, so plan changes use a simulated gateway. No card is charged.
          </p>
        )}
      </CardContent>
    </Card>
  );
}
