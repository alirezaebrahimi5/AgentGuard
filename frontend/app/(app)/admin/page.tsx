"use client";

import { useState } from "react";
import { toast } from "sonner";
import {
  Activity,
  Bot,
  Database,
  FileClock,
  RefreshCw,
  Server,
  Shield,
  Trash2,
  Users,
} from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { PageHeader } from "@/components/page-header";
import { StatCard } from "@/components/stat-card";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input, Select } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Separator } from "@/components/ui/separator";
import { Table, TBody, TD, TH, THead, TR } from "@/components/ui/table";
import { PaginationBar, pageMetaFrom, pageOffset } from "@/components/pagination";
import { EmptyState, ErrorState, LoadingRows, Spinner } from "@/components/data-state";
import { useApi } from "@/lib/settings";
import { useFetch } from "@/lib/use-fetch";
import { formatCurrency, formatDate } from "@/lib/utils";

export default function AdminPage() {
  return (
    <div>
      <div className="relative mb-8 overflow-hidden rounded-2xl border border-border bg-gradient-to-br from-primary/10 via-card to-card p-6 sm:p-8">
        <div className="pointer-events-none absolute -right-8 -top-8 h-40 w-40 rounded-full bg-primary/15 blur-3xl" />
        <PageHeader
          title="Admin Console"
          description="Internal ops — seed data, inspect system health, manage workspace resources."
          actions={
            <Badge variant="outline" className="border-primary/30 text-primary">
              localhost:3000/admin
            </Badge>
          }
        />
      </div>
      <Tabs defaultValue="overview" className="space-y-6">
        <TabsList className="flex h-auto flex-wrap gap-1 bg-muted/60 p-1">
          <TabsTrigger value="overview">Overview</TabsTrigger>
          <TabsTrigger value="agents">Agents & runs</TabsTrigger>
          <TabsTrigger value="policies">Policies</TabsTrigger>
          <TabsTrigger value="notifications">Notifications</TabsTrigger>
          <TabsTrigger value="audit">Audit</TabsTrigger>
          <TabsTrigger value="team">Team & billing</TabsTrigger>
          <TabsTrigger value="mock">Mock data</TabsTrigger>
          <TabsTrigger value="system">System</TabsTrigger>
        </TabsList>

        <TabsContent value="overview">
          <OverviewTab />
        </TabsContent>
        <TabsContent value="agents">
          <AgentsRunsTab />
        </TabsContent>
        <TabsContent value="policies">
          <PoliciesTab />
        </TabsContent>
        <TabsContent value="notifications">
          <NotificationsTab />
        </TabsContent>
        <TabsContent value="audit">
          <AuditTab />
        </TabsContent>
        <TabsContent value="team">
          <TeamBillingTab />
        </TabsContent>
        <TabsContent value="mock">
          <MockDataTab />
        </TabsContent>
        <TabsContent value="system">
          <SystemTab />
        </TabsContent>
      </Tabs>
    </div>
  );
}

function OverviewTab() {
  const api = useApi();
  const stats = useFetch(() => api.adminStats(), []);
  const series = useFetch(() => api.timeseries(30), []);
  const violations = useFetch(() => api.violationsByType(), []);
  const risk = useFetch(() => api.agentRisk(), []);

  if (stats.error) return <ErrorState message={stats.error} onRetry={stats.reload} />;
  const s = stats.data;

  return (
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard label="Total runs" value={s?.runs ?? "—"} icon={Activity} />
        <StatCard label="Agents" value={s?.agents ?? "—"} icon={Bot} />
        <StatCard label="Violations" value={s?.violations ?? "—"} icon={Shield} tone="danger" />
        <StatCard
          label="Risk score"
          value={s ? `${s.risk_score}%` : "—"}
          icon={Activity}
          tone={(s?.risk_score ?? 0) > 20 ? "warning" : "success"}
        />
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Runs & violations (30d)</CardTitle>
          </CardHeader>
          <CardContent className="h-64">
            {series.loading ? (
              <Spinner />
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={series.data ?? []}>
                  <XAxis dataKey="date" tick={{ fontSize: 10 }} tickFormatter={(d) => d.slice(5)} />
                  <YAxis width={32} tick={{ fontSize: 10 }} />
                  <Tooltip contentStyle={{ fontSize: 12, borderRadius: 8 }} />
                  <Area type="monotone" dataKey="runs" stroke="hsl(var(--primary))" fill="hsl(var(--primary)/0.2)" />
                  <Area type="monotone" dataKey="violations" stroke="hsl(var(--danger))" fill="transparent" />
                </AreaChart>
              </ResponsiveContainer>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Violations by policy type</CardTitle>
          </CardHeader>
          <CardContent className="h-64">
            {violations.loading ? (
              <Spinner />
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={violations.data ?? []}>
                  <XAxis dataKey="type" tick={{ fontSize: 9 }} angle={-20} textAnchor="end" height={50} />
                  <YAxis width={28} tick={{ fontSize: 10 }} />
                  <Tooltip contentStyle={{ fontSize: 12 }} />
                  <Bar dataKey="count" fill="hsl(var(--primary))" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            )}
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Agent risk</CardTitle>
          <CardDescription>Higher score = more violations relative to runs</CardDescription>
        </CardHeader>
        <CardContent>
          {risk.loading ? (
            <LoadingRows />
          ) : (risk.data?.length ?? 0) === 0 ? (
            <EmptyState title="No agents" description="Seed mock data to populate." />
          ) : (
            <Table>
              <THead>
                <TR>
                  <TH>Agent</TH>
                  <TH>Runs</TH>
                  <TH>Violations</TH>
                  <TH>Risk</TH>
                  <TH>Cost</TH>
                </TR>
              </THead>
              <TBody>
                {risk.data!.map((a) => (
                  <TR key={a.agent_id}>
                    <TD className="font-medium">{a.name}</TD>
                    <TD>{a.runs}</TD>
                    <TD>{a.violations}</TD>
                    <TD>
                      <Badge variant={a.risk_score > 25 ? "danger" : "success"}>{a.risk_score}%</Badge>
                    </TD>
                    <TD>{formatCurrency(a.cost_usd)}</TD>
                  </TR>
                ))}
              </TBody>
            </Table>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

function AgentsRunsTab() {
  const api = useApi();
  const [page, setPage] = useState(1);
  const [limit, setLimit] = useState(15);
  const agents = useFetch(() => api.listAgents({ limit: 200 }), []);
  const runs = useFetch(
    () => api.listRuns({ limit, offset: pageOffset(page, limit), only_violations: false }),
    [page, limit],
  );

  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <Card>
        <CardHeader>
          <CardTitle>Agents</CardTitle>
        </CardHeader>
        <CardContent className="p-0">
          {agents.loading ? (
            <div className="p-4">
              <LoadingRows />
            </div>
          ) : (
            <Table>
              <THead>
                <TR>
                  <TH>Name</TH>
                  <TH>Framework</TH>
                </TR>
              </THead>
              <TBody>
                {(agents.data?.items ?? []).map((a) => (
                  <TR key={a.id}>
                    <TD>{a.name}</TD>
                    <TD>
                      <Badge variant="secondary">{a.framework ?? "—"}</Badge>
                    </TD>
                  </TR>
                ))}
              </TBody>
            </Table>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Recent runs</CardTitle>
        </CardHeader>
        <CardContent className="p-0">
          {runs.loading ? (
            <div className="p-4">
              <LoadingRows />
            </div>
          ) : (
            <>
              <Table>
                <THead>
                  <TR>
                    <TH>ID</TH>
                    <TH>Status</TH>
                    <TH>Violations</TH>
                  </TR>
                </THead>
                <TBody>
                  {(runs.data?.items ?? []).map((r) => (
                    <TR key={r.id}>
                      <TD className="font-mono text-xs">{r.id.slice(0, 12)}…</TD>
                      <TD>
                        <Badge variant={r.policy_passed ? "success" : "danger"}>{r.status}</Badge>
                      </TD>
                      <TD>{r.violation_count}</TD>
                    </TR>
                  ))}
                </TBody>
              </Table>
              {runs.data && (
                <PaginationBar
                  page={pageMetaFrom(runs.data)}
                  onPageChange={setPage}
                  onLimitChange={(n) => {
                    setLimit(n);
                    setPage(1);
                  }}
                />
              )}
            </>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

function PoliciesTab() {
  const api = useApi();
  const policies = useFetch(() => api.listPolicies({ limit: 50 }), []);

  return (
    <Card>
      <CardHeader>
        <CardTitle>Active policies</CardTitle>
      </CardHeader>
      <CardContent className="space-y-3">
        {policies.loading ? (
          <LoadingRows />
        ) : (policies.data?.items.length ?? 0) === 0 ? (
          <EmptyState title="No policies" />
        ) : (
          policies.data!.items.map((p) => (
            <div key={p.id} className="flex items-center justify-between rounded-lg border border-border p-3">
              <div>
                <p className="font-medium">{p.name}</p>
                <p className="font-mono text-xs text-muted-foreground">{p.type}</p>
              </div>
              <Badge variant={p.enabled ? "success" : "secondary"}>{p.enabled ? "on" : "off"}</Badge>
            </div>
          ))
        )}
      </CardContent>
    </Card>
  );
}

function NotificationsTab() {
  const api = useApi();
  const channels = useFetch(() => api.listChannels({ limit: 100 }), []);

  return (
    <Card>
      <CardHeader>
        <CardTitle>Notification channels</CardTitle>
      </CardHeader>
      <CardContent className="space-y-3">
        {channels.loading ? (
          <LoadingRows />
        ) : (channels.data?.items.length ?? 0) === 0 ? (
          <EmptyState title="No channels" description="Add channels in Settings." />
        ) : (
          channels.data!.items.map((c) => (
            <div key={c.id} className="rounded-lg border border-border p-3">
              <div className="flex items-center justify-between">
                <p className="font-medium">{c.name}</p>
                <Badge variant="secondary">{c.type}</Badge>
              </div>
              <p className="mt-1 truncate text-xs text-muted-foreground">{c.target || "no target"}</p>
            </div>
          ))
        )}
      </CardContent>
    </Card>
  );
}

function AuditTab() {
  const api = useApi();
  const [page, setPage] = useState(1);
  const [limit, setLimit] = useState(20);
  const logs = useFetch(() => api.listAudit({ limit, offset: pageOffset(page, limit) }), [page, limit]);

  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between">
        <CardTitle>Audit log</CardTitle>
        <Button variant="outline" size="sm" asChild>
          <a href={api.auditExportUrl()} download>
            Export CSV
          </a>
        </Button>
      </CardHeader>
      <CardContent className="p-0">
        {logs.loading ? (
          <div className="p-4">
            <LoadingRows />
          </div>
        ) : (
          <>
            <Table>
              <THead>
                <TR>
                  <TH>Action</TH>
                  <TH>Actor</TH>
                  <TH>When</TH>
                </TR>
              </THead>
              <TBody>
                {(logs.data?.items ?? []).map((l) => (
                  <TR key={l.id}>
                    <TD>
                      <Badge variant="secondary">{l.action}</Badge>
                    </TD>
                    <TD className="text-xs">{l.actor_email}</TD>
                    <TD className="text-xs text-muted-foreground">{formatDate(l.created_at)}</TD>
                  </TR>
                ))}
              </TBody>
            </Table>
            {logs.data && (
              <PaginationBar page={pageMetaFrom(logs.data)} onPageChange={setPage} onLimitChange={setLimit} />
            )}
          </>
        )}
      </CardContent>
    </Card>
  );
}

function TeamBillingTab() {
  const api = useApi();
  const ws = useFetch(() => api.workspace(), []);
  const members = useFetch(() => api.members(), []);
  const usage = useFetch(() => api.usage(), []);
  const invites = useFetch(() => api.listInvites(), []);

  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <Card>
        <CardHeader>
          <CardTitle>Workspace</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2 text-sm">
          <div className="flex justify-between">
            <span className="text-muted-foreground">Name</span>
            <span>{ws.data?.name ?? "—"}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-muted-foreground">Plan</span>
            <Badge>{ws.data?.plan ?? usage.data?.plan}</Badge>
          </div>
          <div className="flex justify-between">
            <span className="text-muted-foreground">Runs used</span>
            <span>
              {usage.data?.runs_used} / {usage.data?.runs_quota}
            </span>
          </div>
        </CardContent>
      </Card>
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Users className="h-4 w-4" /> Members
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-2">
          {(members.data ?? []).map((m) => (
            <div key={m.id} className="flex justify-between rounded-md border border-border p-2 text-sm">
              <span className="font-mono text-xs">{m.user_id.slice(0, 16)}…</span>
              <Badge variant="secondary">{m.role}</Badge>
            </div>
          ))}
        </CardContent>
      </Card>
      <Card className="lg:col-span-2">
        <CardHeader>
          <CardTitle>Pending invites</CardTitle>
        </CardHeader>
        <CardContent>
          {(invites.data?.length ?? 0) === 0 ? (
            <p className="text-sm text-muted-foreground">No pending invites.</p>
          ) : (
            invites.data!.map((i) => (
              <div key={i.id} className="flex justify-between border-b border-border py-2 text-sm last:border-0">
                <span>{i.email}</span>
                <Badge variant="secondary">{i.role}</Badge>
              </div>
            ))
          )}
        </CardContent>
      </Card>
    </div>
  );
}

function MockDataTab() {
  const api = useApi();
  const stats = useFetch(() => api.adminStats(), []);
  const [runs, setRuns] = useState(200);
  const [busy, setBusy] = useState(false);

  async function seed(force = false) {
    setBusy(true);
    try {
      const res = await api.seedMock(runs, force);
      toast.success(force ? "Re-seeded mock data" : `Created ${res.runs_created ?? runs} runs`);
      stats.reload();
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Seed failed");
    } finally {
      setBusy(false);
    }
  }

  async function clear() {
    setBusy(true);
    try {
      await api.clearMock();
      toast.success("Mock runs cleared");
      stats.reload();
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Clear failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card className="max-w-xl">
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <Database className="h-5 w-5" /> Mock data
        </CardTitle>
        <CardDescription>
          Seed ~{runs} runs, agents, policies, violations, audit entries, and channels for demos.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="grid grid-cols-2 gap-3 text-sm">
          <div className="rounded-lg border border-border p-3">
            <p className="text-muted-foreground">Runs in DB</p>
            <p className="text-2xl font-bold">{stats.data?.runs ?? "—"}</p>
          </div>
          <div className="rounded-lg border border-border p-3">
            <p className="text-muted-foreground">Violations</p>
            <p className="text-2xl font-bold">{stats.data?.violations ?? "—"}</p>
          </div>
        </div>
        <div className="space-y-1.5">
          <Label htmlFor="runs-n">Runs to generate</Label>
          <Input
            id="runs-n"
            type="number"
            min={50}
            max={500}
            step={50}
            value={runs}
            onChange={(e) => setRuns(Number(e.target.value))}
          />
        </div>
        <div className="flex flex-wrap gap-2">
          <Button onClick={() => seed(false)} disabled={busy}>
            <RefreshCw className="h-4 w-4" /> Seed data
          </Button>
          <Button variant="outline" onClick={() => seed(true)} disabled={busy}>
            Force re-seed
          </Button>
          <Button variant="danger" onClick={clear} disabled={busy}>
            <Trash2 className="h-4 w-4" /> Clear mock runs
          </Button>
        </div>
      </CardContent>
    </Card>
  );
}

function SystemTab() {
  const api = useApi();
  const health = useFetch(() => api.health(), []);
  const ready = useFetch(() => api.ready(), []);
  const stats = useFetch(() => api.adminStats(), []);

  return (
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-base">
            <Server className="h-4 w-4" /> API health
          </CardTitle>
        </CardHeader>
        <CardContent>
          {health.loading ? (
            <Spinner />
          ) : (
            <Badge variant={health.data?.status === "ok" ? "success" : "danger"}>
              {health.data?.status ?? "unknown"}
            </Badge>
          )}
          <p className="mt-2 text-xs text-muted-foreground">v{health.data?.version ?? stats.data?.version}</p>
        </CardContent>
      </Card>
      <Card>
        <CardHeader>
          <CardTitle className="text-base">Readiness</CardTitle>
        </CardHeader>
        <CardContent>
          {ready.loading ? (
            <Spinner />
          ) : (
            <Badge variant="secondary">{ready.data?.status ?? "—"}</Badge>
          )}
        </CardContent>
      </Card>
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-base">
            <FileClock className="h-4 w-4" /> Audit entries
          </CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-2xl font-bold">{stats.data?.audit_entries ?? "—"}</p>
        </CardContent>
      </Card>
    </div>
  );
}
