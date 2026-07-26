"use client";

import { Suspense, useCallback, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import Link from "next/link";
import {
  ArrowRight,
  Check,
  CreditCard,
  FlaskConical,
  Loader2,
  Lock,
  Mail,
} from "lucide-react";
import { toast } from "sonner";
import { PageHeader } from "@/components/page-header";
import { ApiError } from "@/lib/api";
import { useApi } from "@/lib/settings";
import type { Plan, Usage } from "@/lib/types";
import { formatCurrency } from "@/lib/utils";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

export default function BillingPage() {
  return (
    <Suspense fallback={<div className="p-8 text-sm text-muted-foreground">Loading…</div>}>
      <BillingPageContent />
    </Suspense>
  );
}

function BillingPageContent() {
  const api = useApi();
  const router = useRouter();
  const params = useSearchParams();
  const [usage, setUsage] = useState<Usage | null>(null);
  const [plans, setPlans] = useState<Plan[]>([]);
  const [busyPlan, setBusyPlan] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const [u, p] = await Promise.all([api.usage(), api.plans()]);
      setUsage(u);
      setPlans(p);
      setError(null);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not load billing.");
    }
  }, [api]);

  useEffect(() => {
    load();
  }, [load]);

  // Stripe sends people back here with a query flag rather than a body.
  useEffect(() => {
    const outcome = params.get("checkout");
    if (outcome === "success") toast.success("Payment received. Your plan is updated.");
    if (outcome === "cancel") toast.info("Checkout cancelled. Nothing was charged.");
    if (outcome) router.replace("/billing");
  }, [params, router]);

  async function buy(planId: string) {
    setBusyPlan(planId);
    try {
      const res = await api.checkout(planId);
      if (res.checkout_url) {
        // Stripe is off-site; the simulated gateway is a page in this app. Either way the
        // caller just follows the URL it was handed.
        window.location.href = res.checkout_url;
        return;
      }
      toast.error(res.message ?? "No payment gateway is available.");
    } catch (e) {
      toast.error(e instanceof ApiError ? e.message : "Could not start checkout.");
    } finally {
      setBusyPlan(null);
    }
  }

  async function downgrade() {
    if (!window.confirm("Move back to the Free plan? Your quota drops to 1,000 runs a month."))
      return;
    setBusyPlan("free");
    try {
      await api.downgradeToFree();
      toast.success("You are back on the Free plan.");
      load();
    } catch (e) {
      toast.error(e instanceof ApiError ? e.message : "Could not change the plan.");
    } finally {
      setBusyPlan(null);
    }
  }

  if (error) {
    return (
      <Card className="border-destructive/40">
        <CardHeader>
          <CardTitle>Billing unavailable</CardTitle>
          <CardDescription>{error}</CardDescription>
        </CardHeader>
      </Card>
    );
  }

  if (!usage) {
    return (
      <div className="flex h-64 items-center justify-center">
        <Loader2 className="h-5 w-5 animate-spin text-muted-foreground" />
      </div>
    );
  }

  const quota = usage.runs_quota;
  const pct = quota ? Math.min(100, Math.round((usage.runs_used / quota) * 100)) : 0;

  return (
    <div>
      <PageHeader
        title="Plans & billing"
        description="See what you are on, what it covers, and change it in a couple of clicks."
      />

      {usage.checkout_method === "mock" && (
        <Card className="mb-6 border-amber-500/40 bg-amber-500/[0.06]">
          <CardContent className="flex items-start gap-3 p-4 text-sm">
            <FlaskConical className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />
            <div>
              <p className="font-medium text-amber-200">Test payments are on</p>
              <p className="text-muted-foreground">
                Dev mode is enabled, so buying a plan runs through a simulated gateway. Your
                plan really does change, but no card is charged and no money moves. Turn dev
                mode off in the platform console to require real payment.
              </p>
            </div>
          </CardContent>
        </Card>
      )}

      {usage.checkout_method === "none" && (
        <Card className="mb-6">
          <CardContent className="flex items-start gap-3 p-4 text-sm">
            <Lock className="mt-0.5 h-4 w-4 shrink-0 text-muted-foreground" />
            <div>
              <p className="font-medium">Self-serve upgrades are turned off</p>
              <p className="text-muted-foreground">
                No payment gateway is configured on this deployment. Ask the platform owner
                to change your plan, or to turn on dev mode if you are just trying things
                out.
              </p>
            </div>
          </CardContent>
        </Card>
      )}

      {usage.pending_checkout_id && (
        <Card className="mb-6 border-primary/40">
          <CardContent className="flex flex-wrap items-center gap-3 p-4 text-sm">
            <CreditCard className="h-4 w-4 shrink-0 text-primary" />
            <span>You have a checkout you did not finish.</span>
            <Link href={`/billing/checkout/${usage.pending_checkout_id}`} className="ml-auto">
              <Button size="sm">
                Finish it <ArrowRight className="ml-2 h-4 w-4" />
              </Button>
            </Link>
          </CardContent>
        </Card>
      )}

      <Card className="mb-6">
        <CardHeader>
          <CardTitle>Current usage</CardTitle>
          <CardDescription>
            You are on the <strong>{usage.plan_name}</strong> plan.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div>
            <div className="mb-1.5 flex justify-between text-sm">
              <span className="text-muted-foreground">Runs recorded</span>
              <span className="tabular-nums">
                {usage.runs_used.toLocaleString()} / {quota?.toLocaleString() ?? "unlimited"}
              </span>
            </div>
            <div className="h-2 overflow-hidden rounded-full bg-secondary">
              <div
                className={`h-full rounded-full ${pct >= 80 ? "bg-amber-500" : "bg-primary"}`}
                style={{ width: `${quota === null ? 4 : Math.max(pct, 2)}%` }}
              />
            </div>
          </div>
          <div className="flex justify-between text-sm">
            <span className="text-muted-foreground">LLM spend tracked</span>
            <span className="tabular-nums">{formatCurrency(usage.cost_tracked_usd)}</span>
          </div>
        </CardContent>
      </Card>

      <div className="grid gap-4 md:grid-cols-3">
        {plans.map((plan) => (
          <PlanTile
            key={plan.id}
            plan={plan}
            current={plan.id === usage.plan}
            canUpgrade={usage.can_upgrade}
            busy={busyPlan === plan.id}
            onBuy={() => buy(plan.id)}
            onDowngrade={downgrade}
          />
        ))}
      </div>

      <p className="mt-6 text-xs text-muted-foreground">
        Questions about limits or invoicing? See{" "}
        <Link href="/help/billing" className="text-primary hover:underline">
          Plans &amp; billing
        </Link>{" "}
        in the help centre.
      </p>
    </div>
  );
}

function PlanTile({
  plan,
  current,
  canUpgrade,
  busy,
  onBuy,
  onDowngrade,
}: {
  plan: Plan;
  current: boolean;
  canUpgrade: boolean;
  busy: boolean;
  onBuy: () => void;
  onDowngrade: () => void;
}) {
  const isFree = plan.id === "free";
  const isEnterprise = plan.price_usd === null;

  return (
    <Card className={current ? "border-primary/60 ring-1 ring-primary/30" : undefined}>
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle className="text-base">{plan.name}</CardTitle>
          {current && <Badge>current</Badge>}
        </div>
        <div className="pt-1">
          <span className="text-2xl font-bold tabular-nums">
            {isEnterprise ? "Custom" : `$${plan.price_usd}`}
          </span>
          {!isEnterprise && <span className="text-sm text-muted-foreground">/month</span>}
        </div>
        <CardDescription>
          {plan.monthly_runs === null
            ? "Unlimited runs"
            : `${plan.monthly_runs.toLocaleString()} runs per month`}
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <ul className="space-y-1.5 text-sm">
          {plan.features.map((f) => (
            <li key={f} className="flex items-start gap-2">
              <Check className="mt-0.5 h-3.5 w-3.5 shrink-0 text-success" />
              <span className="text-muted-foreground">{f}</span>
            </li>
          ))}
        </ul>

        {current ? (
          <Button variant="outline" className="w-full" disabled>
            Your current plan
          </Button>
        ) : isEnterprise ? (
          <a href="mailto:sales@agentguard.dev?subject=Enterprise%20plan">
            <Button variant="outline" className="w-full">
              <Mail className="mr-2 h-4 w-4" />
              Contact sales
            </Button>
          </a>
        ) : isFree ? (
          <Button variant="outline" className="w-full" disabled={busy} onClick={onDowngrade}>
            {busy && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
            Switch to Free
          </Button>
        ) : (
          <Button className="w-full" disabled={busy || !canUpgrade} onClick={onBuy}>
            {busy ? (
              <Loader2 className="mr-2 h-4 w-4 animate-spin" />
            ) : (
              <CreditCard className="mr-2 h-4 w-4" />
            )}
            {canUpgrade ? `Upgrade to ${plan.name}` : "Unavailable"}
          </Button>
        )}
      </CardContent>
    </Card>
  );
}
