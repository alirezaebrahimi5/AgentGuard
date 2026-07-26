"use client";

import { useCallback, useEffect, useState } from "react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { AlertTriangle, Loader2, TrendingUp, Users } from "lucide-react";
import { ApiError } from "@/lib/api";
import { usePlatformApi } from "@/lib/platform-auth";
import type { PlatformAnalytics } from "@/lib/types";
import { formatCurrency, formatMoney } from "@/lib/utils";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Select } from "@/components/ui/input";
import { TBody, TD, TH, THead, TR, Table } from "@/components/ui/table";

const TOOLTIP = {
  background: "hsl(222 44% 11%)",
  border: "1px solid hsl(217 33% 20%)",
  borderRadius: 8,
  fontSize: 12,
};

const SLICE_COLOURS = ["#f59e0b", "#ef4444", "#8b5cf6", "#06b6d4", "#22c55e", "#ec4899"];

export default function PlatformOverviewPage() {
  const api = usePlatformApi();
  const [days, setDays] = useState(30);
  const [data, setData] = useState<PlatformAnalytics | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      setData(await api.platformAnalytics(days));
      setError(null);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not load analytics.");
    }
  }, [api, days]);

  useEffect(() => {
    load();
  }, [load]);

  if (error) {
    return (
      <Card className="border-destructive/40">
        <CardHeader>
          <CardTitle>Analytics unavailable</CardTitle>
          <CardDescription>{error}</CardDescription>
        </CardHeader>
      </Card>
    );
  }

  if (!data) {
    return (
      <div className="flex h-64 items-center justify-center">
        <Loader2 className="h-5 w-5 animate-spin text-muted-foreground" />
      </div>
    );
  }

  const o = data.overview;
  const mrr = data.plans.reduce((sum, p) => sum + (p.mrr_usd ?? 0), 0);
  const empty = o.total_runs === 0 && o.total_users === 0;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Overview</h1>
          <p className="text-sm text-muted-foreground">
            Everything across every workspace on this deployment.
          </p>
        </div>
        <Select
          className="h-9 w-40"
          aria-label="Time range"
          value={String(days)}
          onChange={(e) => setDays(Number(e.target.value))}
        >
          <option value="7">Last 7 days</option>
          <option value="30">Last 30 days</option>
          <option value="90">Last 90 days</option>
        </Select>
      </div>

      {empty && (
        <Card className="border-border">
          <CardContent className="flex items-center gap-3 p-5 text-sm text-muted-foreground">
            <AlertTriangle className="h-4 w-4 shrink-0 text-amber-400" />
            Nothing recorded yet. These numbers fill in as people sign up and their agents
            start posting runs.
          </CardContent>
        </Card>
      )}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Stat
          label="Users"
          value={o.total_users}
          hint={`${o.active_users} active · ${o.new_users_7d} new this week`}
          icon={Users}
        />
        <Stat
          label="Runs recorded"
          value={o.total_runs}
          hint={`${o.runs_24h} in the last 24h`}
          icon={TrendingUp}
        />
        <Stat
          label="Violations"
          value={o.violations}
          hint={`${o.violation_rate}% of all runs`}
          tone={o.violation_rate > 10 ? "danger" : undefined}
        />
        <Stat
          label="Monthly recurring"
          value={formatMoney(mrr)}
          hint="Excludes per-contract plans"
        />
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle>Traffic and signups</CardTitle>
            <CardDescription>
              Runs recorded per day, with new accounts overlaid.
            </CardDescription>
          </CardHeader>
          <CardContent className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={data.growth}>
                <defs>
                  <linearGradient id="runsFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#22d3ee" stopOpacity={0.5} />
                    <stop offset="100%" stopColor="#22d3ee" stopOpacity={0} />
                  </linearGradient>
                  <linearGradient id="signupFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#f59e0b" stopOpacity={0.5} />
                    <stop offset="100%" stopColor="#f59e0b" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="hsl(217 33% 18%)" />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} tickFormatter={shortDate} />
                <YAxis tick={{ fontSize: 11 }} allowDecimals={false} />
                <Tooltip contentStyle={TOOLTIP} />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Area
                  type="monotone"
                  dataKey="runs"
                  name="Runs"
                  stroke="#22d3ee"
                  fill="url(#runsFill)"
                />
                <Area
                  type="monotone"
                  dataKey="signups"
                  name="Signups"
                  stroke="#f59e0b"
                  fill="url(#signupFill)"
                />
              </AreaChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Workspaces by plan</CardTitle>
            <CardDescription>Where the customer base sits.</CardDescription>
          </CardHeader>
          <CardContent className="h-72">
            {data.plans.every((p) => p.workspaces === 0) ? (
              <p className="pt-16 text-center text-sm text-muted-foreground">
                No workspaces yet.
              </p>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={data.plans.filter((p) => p.workspaces > 0)}
                    dataKey="workspaces"
                    nameKey="name"
                    innerRadius={55}
                    outerRadius={90}
                    paddingAngle={3}
                  >
                    {data.plans
                      .filter((p) => p.workspaces > 0)
                      .map((p, i) => (
                        <Cell key={p.plan} fill={SLICE_COLOURS[i % SLICE_COLOURS.length]} />
                      ))}
                  </Pie>
                  <Tooltip contentStyle={TOOLTIP} />
                  <Legend wrapperStyle={{ fontSize: 12 }} />
                </PieChart>
              </ResponsiveContainer>
            )}
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Busiest workspaces</CardTitle>
            <CardDescription>
              Who is generating the load, and who is generating the violations.
            </CardDescription>
          </CardHeader>
          <CardContent className="p-0">
            {data.top_workspaces.length === 0 ? (
              <p className="p-6 text-sm text-muted-foreground">No activity yet.</p>
            ) : (
              <Table>
                <THead>
                  <TR>
                    <TH>Workspace</TH>
                    <TH>Plan</TH>
                    <TH className="text-right">Runs</TH>
                    <TH className="text-right">Violations</TH>
                    <TH className="text-right">Cost</TH>
                  </TR>
                </THead>
                <TBody>
                  {data.top_workspaces.map((w) => (
                    <TR key={w.workspace_id}>
                      <TD className="font-medium">{w.name}</TD>
                      <TD>
                        <Badge variant={w.plan === "free" ? "secondary" : "default"}>
                          {w.plan}
                        </Badge>
                      </TD>
                      <TD className="text-right tabular-nums">
                        {w.runs}
                        {w.quota ? (
                          <span className="ml-1 text-xs text-muted-foreground">
                            /{w.quota}
                          </span>
                        ) : null}
                      </TD>
                      <TD className="text-right tabular-nums">
                        {w.violations}
                        {w.violation_rate > 0 && (
                          <span className="ml-1 text-xs text-muted-foreground">
                            ({w.violation_rate}%)
                          </span>
                        )}
                      </TD>
                      <TD className="text-right tabular-nums">{formatCurrency(w.cost_usd)}</TD>
                    </TR>
                  ))}
                </TBody>
              </Table>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Violations by policy</CardTitle>
            <CardDescription>What is actually catching across the platform.</CardDescription>
          </CardHeader>
          <CardContent className="h-72">
            {data.violations_by_type.length === 0 ? (
              <p className="pt-16 text-center text-sm text-muted-foreground">
                No violations recorded.
              </p>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.violations_by_type} layout="vertical">
                  <CartesianGrid strokeDasharray="3 3" stroke="hsl(217 33% 18%)" />
                  <XAxis type="number" tick={{ fontSize: 11 }} allowDecimals={false} />
                  <YAxis type="category" dataKey="type" width={120} tick={{ fontSize: 11 }} />
                  <Tooltip contentStyle={TOOLTIP} />
                  <Bar dataKey="count" name="Violations" fill="#ef4444" radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

function shortDate(value: string) {
  return value.slice(5);
}

function Stat({
  label,
  value,
  hint,
  icon: Icon,
  tone,
}: {
  label: string;
  value: number | string;
  hint?: string;
  icon?: React.ComponentType<{ className?: string }>;
  tone?: "danger";
}) {
  return (
    <Card>
      <CardContent className="p-5">
        <div className="flex items-center justify-between">
          <p className="text-xs text-muted-foreground">{label}</p>
          {Icon && <Icon className="h-4 w-4 text-muted-foreground" />}
        </div>
        <p
          className={`mt-2 text-2xl font-bold tabular-nums ${
            tone === "danger" ? "text-danger" : ""
          }`}
        >
          {value}
        </p>
        {hint && <p className="mt-1 text-xs text-muted-foreground">{hint}</p>}
      </CardContent>
    </Card>
  );
}
