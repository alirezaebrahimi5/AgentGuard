"use client";

import Link from "next/link";
import { Activity, Bot, ShieldAlert, TrendingUp } from "lucide-react";
import {
  Area,
  AreaChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { PageHeader } from "@/components/page-header";
import { StatCard } from "@/components/stat-card";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { EmptyState, ErrorState, LoadingRows } from "@/components/data-state";
import { GettingStarted, type Step } from "@/components/getting-started";
import { PlanCard } from "@/components/plan-card";
import { RiskHeatmap } from "@/components/risk-heatmap";
import { useApi } from "@/lib/settings";
import { useFetch } from "@/lib/use-fetch";
import { formatCurrency, formatDate } from "@/lib/utils";

export default function DashboardPage() {
  const api = useApi();
  const summary = useFetch(() => api.analyticsSummary(), []);
  const series = useFetch(() => api.timeseries(14), []);
  const risk = useFetch(() => api.agentRisk(), []);
  const runs = useFetch(() => api.listRuns({ limit: 8 }), []);
  const usage = useFetch(() => api.usage(), []);
  const policies = useFetch(() => api.listPolicies(), []);

  if (summary.error)
    return (
      <ErrorState
        message={`${summary.error} — check the API connection in Settings.`}
        onRetry={summary.reload}
      />
    );

  const s = summary.data;

  // Read from what the account actually contains, so the list cannot get out of step
  // with reality — including work done from the SDK rather than these screens.
  const steps: Step[] = [
    {
      id: "agent",
      title: "Register an agent",
      description: "An agent is the thing whose runs you want to watch.",
      done: (s?.active_agents ?? 0) > 0,
      href: "/agents",
      cta: "Add one",
    },
    {
      id: "run",
      title: "Record your first run",
      description: "Download the SDK, wrap a function with it, and call it once.",
      done: (s?.total_runs ?? 0) > 0,
      href: "/sdk",
      cta: "Get the SDK",
    },
    {
      id: "policy",
      title: "Add a policy",
      description: "Rules that decide when a run counts as a violation.",
      done: (policies.data?.items.length ?? 0) > 0,
      href: "/policies",
      cta: "Create one",
    },
    {
      id: "plan",
      title: "Pick a plan",
      description: "Free covers 1,000 runs a month. Upgrade when you outgrow it.",
      done: (usage.data?.plan ?? "free") !== "free",
      href: "/billing",
      cta: "See plans",
    },
  ];

  return (
    <div>
      <PageHeader
        title="Dashboard"
        description="Ship safer agents faster. Live overview of runs, violations, and risk."
        actions={
          <>
            <Link href="/help">
              <Button variant="outline">Help</Button>
            </Link>
            <Link href="/help/quickstart">
              <Button>Quickstart</Button>
            </Link>
          </>
        }
      />

      <div className="mb-6 space-y-4">
        <GettingStarted steps={steps} loading={summary.loading || usage.loading} />
        <PlanCard usage={usage.data ?? null} loading={usage.loading} />
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard label="Total runs" value={s?.total_runs ?? "—"} icon={Activity} />
        <StatCard label="Active agents" value={s?.active_agents ?? "—"} icon={Bot} />
        <StatCard
          label="Violations today"
          value={s?.violations_today ?? "—"}
          icon={ShieldAlert}
          tone={(s?.violations_today ?? 0) > 0 ? "danger" : "success"}
        />
        <StatCard
          label="Risk score"
          value={s ? `${s.risk_score}%` : "—"}
          icon={TrendingUp}
          tone={(s?.risk_score ?? 0) > 25 ? "warning" : "success"}
          hint="Share of runs with a violation"
        />
      </div>

      <div className="mt-6 grid gap-4 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle>Runs & violations (14d)</CardTitle>
          </CardHeader>
          <CardContent>
            {series.loading ? (
              <LoadingRows rows={4} />
            ) : (
              <ResponsiveContainer width="100%" height={220}>
                <AreaChart data={series.data ?? []}>
                  <defs>
                    <linearGradient id="runs" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stopColor="hsl(172 66% 50%)" stopOpacity={0.4} />
                      <stop offset="100%" stopColor="hsl(172 66% 50%)" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <XAxis dataKey="date" tick={{ fontSize: 11 }} tickFormatter={(d) => d.slice(5)} />
                  <YAxis tick={{ fontSize: 11 }} width={28} />
                  <Tooltip
                    contentStyle={{
                      background: "hsl(222 44% 11%)",
                      border: "1px solid hsl(217 33% 20%)",
                      borderRadius: 8,
                      fontSize: 12,
                    }}
                  />
                  <Area type="monotone" dataKey="runs" stroke="hsl(172 66% 50%)" fill="url(#runs)" />
                  <Area
                    type="monotone"
                    dataKey="violations"
                    stroke="hsl(0 72% 58%)"
                    fill="transparent"
                  />
                </AreaChart>
              </ResponsiveContainer>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Risk heatmap</CardTitle>
          </CardHeader>
          <CardContent>
            {risk.loading ? (
              <LoadingRows rows={4} />
            ) : (risk.data ?? []).length === 0 ? (
              <EmptyState title="No agents yet" description="Instrument an agent to see risk." />
            ) : (
              <RiskHeatmap data={risk.data ?? []} />
            )}
          </CardContent>
        </Card>
      </div>

      <Card className="mt-6">
        <CardHeader>
          <CardTitle>Recent activity</CardTitle>
        </CardHeader>
        <CardContent>
          {runs.loading ? (
            <LoadingRows />
          ) : (runs.data?.items.length ?? 0) === 0 ? (
            <EmptyState
              title="No runs recorded yet"
              description="Wrap one function with the SDK and call it — the run shows up here."
              action={
                <Link href="/help/quickstart">
                  <Button size="sm">Open quickstart</Button>
                </Link>
              }
            />
          ) : (
            <ul className="divide-y divide-border">
              {runs.data!.items.map((r) => (
                <li key={r.id} className="flex items-center justify-between py-2.5 text-sm">
                  <div className="flex items-center gap-3">
                    <Badge variant={r.policy_passed ? "success" : "danger"}>
                      {r.policy_passed ? "passed" : "violation"}
                    </Badge>
                    <Link href={`/runs?run=${r.id}`} className="font-mono text-xs hover:underline">
                      {r.id}
                    </Link>
                    <span className="text-muted-foreground">{r.model ?? "—"}</span>
                  </div>
                  <div className="flex items-center gap-4 text-xs text-muted-foreground">
                    <span>{formatCurrency(r.estimated_cost_usd)}</span>
                    <span>{formatDate(r.created_at)}</span>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
