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

  if (summary.error)
    return (
      <ErrorState
        message={`${summary.error} — check the API connection in Settings.`}
        onRetry={summary.reload}
      />
    );

  const s = summary.data;

  return (
    <div>
      <PageHeader
        title="Dashboard"
        description="Ship safer agents faster. Live overview of runs, violations, and risk."
        actions={
          <>
            <Link href="/policies">
              <Button variant="outline">New policy</Button>
            </Link>
            <Link href="/onboarding">
              <Button>Quickstart</Button>
            </Link>
          </>
        }
      />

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
              description="Use the SDK to record your first agent run."
              action={
                <Link href="/onboarding">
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
