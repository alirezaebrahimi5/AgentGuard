"use client";

import { useEffect, useState } from "react";
import { Loader2 } from "lucide-react";
import { ApiError } from "@/lib/api";
import { usePlatformApi } from "@/lib/platform-auth";
import type { PlatformAnalytics, Plan } from "@/lib/types";
import { formatMoney } from "@/lib/utils";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { TBody, TD, TH, THead, TR, Table } from "@/components/ui/table";

export default function PlatformPlansPage() {
  const api = usePlatformApi();
  const [analytics, setAnalytics] = useState<PlatformAnalytics | null>(null);
  const [plans, setPlans] = useState<Plan[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([api.platformAnalytics(30), api.platformOverview()])
      .then(([a, o]) => {
        setAnalytics(a);
        setPlans(o.plans);
      })
      .catch((e) =>
        setError(e instanceof ApiError ? e.message : "Could not load plan data."),
      );
  }, [api]);

  if (error) {
    return (
      <Card className="border-destructive/40">
        <CardHeader>
          <CardTitle>Plans unavailable</CardTitle>
          <CardDescription>{error}</CardDescription>
        </CardHeader>
      </Card>
    );
  }

  if (!analytics) {
    return (
      <div className="flex h-64 items-center justify-center">
        <Loader2 className="h-5 w-5 animate-spin text-muted-foreground" />
      </div>
    );
  }

  const mrr = analytics.plans.reduce((sum, p) => sum + (p.mrr_usd ?? 0), 0);
  const perContract = analytics.plans.filter(
    (p) => p.mrr_usd === null && p.workspaces > 0,
  );

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Plans &amp; revenue</h1>
        <p className="text-sm text-muted-foreground">
          What each plan offers, and how many workspaces are on it.
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        <Card>
          <CardContent className="p-5">
            <p className="text-xs text-muted-foreground">Monthly recurring revenue</p>
            <p className="mt-2 text-2xl font-bold tabular-nums">{formatMoney(mrr)}</p>
            <p className="mt-1 text-xs text-muted-foreground">
              From list-priced plans only
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-5">
            <p className="text-xs text-muted-foreground">Paying workspaces</p>
            <p className="mt-2 text-2xl font-bold tabular-nums">
              {analytics.plans
                .filter((p) => p.plan !== "free")
                .reduce((n, p) => n + p.workspaces, 0)}
            </p>
            <p className="mt-1 text-xs text-muted-foreground">
              of {analytics.overview.total_workspaces} total
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-5">
            <p className="text-xs text-muted-foreground">Per-contract accounts</p>
            <p className="mt-2 text-2xl font-bold tabular-nums">
              {perContract.reduce((n, p) => n + p.workspaces, 0)}
            </p>
            <p className="mt-1 text-xs text-muted-foreground">
              Priced outside the platform
            </p>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Distribution</CardTitle>
          <CardDescription>
            Enterprise is priced per contract, so it shows no figure rather than a
            made-up one.
          </CardDescription>
        </CardHeader>
        <CardContent className="p-0">
          <Table>
            <THead>
              <TR>
                <TH>Plan</TH>
                <TH className="text-right">List price</TH>
                <TH className="text-right">Workspaces</TH>
                <TH className="text-right">Share</TH>
                <TH className="text-right">MRR</TH>
              </TR>
            </THead>
            <TBody>
              {analytics.plans.map((p) => {
                const total = analytics.overview.total_workspaces || 1;
                return (
                  <TR key={p.plan}>
                    <TD className="font-medium">{p.name}</TD>
                    <TD className="text-right tabular-nums">
                      {p.price_usd === null ? (
                        <span className="text-muted-foreground">Contact sales</span>
                      ) : (
                        formatMoney(p.price_usd)
                      )}
                    </TD>
                    <TD className="text-right tabular-nums">{p.workspaces}</TD>
                    <TD className="text-right tabular-nums">
                      {Math.round((100 * p.workspaces) / total)}%
                    </TD>
                    <TD className="text-right tabular-nums">
                      {p.mrr_usd === null ? (
                        <span className="text-muted-foreground">—</span>
                      ) : (
                        formatMoney(p.mrr_usd)
                      )}
                    </TD>
                  </TR>
                );
              })}
            </TBody>
          </Table>
        </CardContent>
      </Card>

      <div className="grid gap-4 md:grid-cols-3">
        {plans.map((plan) => (
          <Card key={plan.id}>
            <CardHeader>
              <div className="flex items-center justify-between">
                <CardTitle className="text-base">{plan.name}</CardTitle>
                <Badge variant={plan.id === "free" ? "secondary" : "default"}>
                  {plan.price_usd === null ? "custom" : `$${plan.price_usd}/mo`}
                </Badge>
              </div>
              <CardDescription>
                {plan.monthly_runs === null
                  ? "Unlimited runs"
                  : `${plan.monthly_runs.toLocaleString()} runs / month`}
              </CardDescription>
            </CardHeader>
            <CardContent>
              <ul className="space-y-1 text-sm text-muted-foreground">
                {plan.features.map((f) => (
                  <li key={f}>· {f}</li>
                ))}
              </ul>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
