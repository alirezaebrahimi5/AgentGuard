"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { PageHeader } from "@/components/page-header";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Table, TBody, TD, TH, THead, TR } from "@/components/ui/table";
import { Badge } from "@/components/ui/badge";
import { EmptyState, LoadingRows } from "@/components/data-state";
import { useApi } from "@/lib/settings";
import { useFetch } from "@/lib/use-fetch";
import { formatCurrency } from "@/lib/utils";

const TOOLTIP = {
  background: "hsl(222 44% 11%)",
  border: "1px solid hsl(217 33% 20%)",
  borderRadius: 8,
  fontSize: 12,
};
const PIE_COLORS = ["#2dd4bf", "#f59e0b", "#f87171", "#60a5fa", "#a78bfa"];

export default function AnalyticsPage() {
  const api = useApi();
  const series = useFetch(() => api.timeseries(30), []);
  const byType = useFetch(() => api.violationsByType(), []);
  const risk = useFetch(() => api.agentRisk(), []);

  return (
    <div>
      <PageHeader
        title="Analytics"
        description="Usage, violations, and cost trends across your agents."
      />

      <div className="grid gap-4 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle>Runs & violations (30d)</CardTitle>
          </CardHeader>
          <CardContent>
            {series.loading ? (
              <LoadingRows rows={4} />
            ) : (
              <ResponsiveContainer width="100%" height={260}>
                <LineChart data={series.data ?? []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="hsl(217 33% 20%)" />
                  <XAxis dataKey="date" tick={{ fontSize: 11 }} tickFormatter={(d) => d.slice(5)} />
                  <YAxis tick={{ fontSize: 11 }} width={28} />
                  <Tooltip contentStyle={TOOLTIP} />
                  <Line type="monotone" dataKey="runs" stroke="#2dd4bf" dot={false} strokeWidth={2} />
                  <Line type="monotone" dataKey="violations" stroke="#f87171" dot={false} strokeWidth={2} />
                </LineChart>
              </ResponsiveContainer>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Violations by type</CardTitle>
          </CardHeader>
          <CardContent>
            {byType.loading ? (
              <LoadingRows rows={4} />
            ) : (byType.data?.length ?? 0) === 0 ? (
              <EmptyState title="No violations" description="Clean runs so far." />
            ) : (
              <ResponsiveContainer width="100%" height={260}>
                <PieChart>
                  <Pie
                    data={byType.data ?? []}
                    dataKey="count"
                    nameKey="type"
                    cx="50%"
                    cy="50%"
                    outerRadius={90}
                    label={(e) => e.type}
                  >
                    {(byType.data ?? []).map((_, i) => (
                      <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip contentStyle={TOOLTIP} />
                </PieChart>
              </ResponsiveContainer>
            )}
          </CardContent>
        </Card>
      </div>

      <div className="mt-4 grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Cost trend (30d)</CardTitle>
          </CardHeader>
          <CardContent>
            {series.loading ? (
              <LoadingRows rows={4} />
            ) : (
              <ResponsiveContainer width="100%" height={220}>
                <BarChart data={series.data ?? []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="hsl(217 33% 20%)" />
                  <XAxis dataKey="date" tick={{ fontSize: 11 }} tickFormatter={(d) => d.slice(5)} />
                  <YAxis tick={{ fontSize: 11 }} width={40} />
                  <Tooltip contentStyle={TOOLTIP} />
                  <Bar dataKey="cost_usd" fill="#2dd4bf" radius={[3, 3, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Agent comparison</CardTitle>
          </CardHeader>
          <CardContent className="p-0">
            {risk.loading ? (
              <div className="p-5">
                <LoadingRows />
              </div>
            ) : (risk.data?.length ?? 0) === 0 ? (
              <div className="p-5">
                <EmptyState title="No agents" />
              </div>
            ) : (
              <Table>
                <THead>
                  <TR>
                    <TH>Agent</TH>
                    <TH>Runs</TH>
                    <TH>Risk</TH>
                    <TH>Cost</TH>
                  </TR>
                </THead>
                <TBody>
                  {risk.data!.map((a) => (
                    <TR key={a.agent_id}>
                      <TD className="font-medium">{a.name}</TD>
                      <TD>{a.runs}</TD>
                      <TD>
                        <Badge variant={a.risk_score > 25 ? "danger" : "success"}>{a.risk_score}%</Badge>
                      </TD>
                      <TD className="text-xs">{formatCurrency(a.cost_usd)}</TD>
                    </TR>
                  ))}
                </TBody>
              </Table>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
