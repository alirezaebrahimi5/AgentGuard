"use client";

import { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { toast } from "sonner";
import {
  Check,
  Copy,
  KeyRound,
  Mail,
  Plug,
  RefreshCw,
  Shield,
  Trash2,
  Zap,
} from "lucide-react";
import { PageHeader } from "@/components/page-header";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input, Label, Select } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Switch } from "@/components/ui/switch";
import { EmptyState, LoadingRows } from "@/components/data-state";
import { cn } from "@/lib/utils";
import { useApi, useSettings } from "@/lib/settings";
import { useFetch } from "@/lib/use-fetch";

const TABS = ["Connection", "Billing", "Team", "Notifications", "Compliance", "Integrations"] as const;
type Tab = (typeof TABS)[number];

export default function SettingsPage() {
  return (
    <Suspense fallback={<div className="p-8 text-sm text-muted-foreground">Loading settings…</div>}>
      <SettingsPageContent />
    </Suspense>
  );
}

function SettingsPageContent() {
  const searchParams = useSearchParams();
  const [tab, setTab] = useState<Tab>("Connection");
  const api = useApi();

  useEffect(() => {
    const invite = searchParams.get("invite");
    if (!invite) return;
    setTab("Team");
    (async () => {
      try {
        const res = await api.acceptInvite(invite);
        toast.success(`Joined workspace as ${res.role}`);
        window.history.replaceState({}, "", "/settings");
      } catch (e) {
        toast.error(e instanceof Error ? e.message : "Could not accept invite");
      }
    })();
  }, [searchParams, api]);

  return (
    <div>
      <PageHeader title="Settings" description="Connection, billing, team, alerts, and integrations." />
      <div className="mb-6 flex flex-wrap gap-1 border-b border-border">
        {TABS.map((t) => (
          <button
            key={t}
            onClick={() => setTab(t)}
            className={cn(
              "border-b-2 px-4 py-2 text-sm transition-colors",
              tab === t
                ? "border-primary text-foreground"
                : "border-transparent text-muted-foreground hover:text-foreground",
            )}
          >
            {t}
          </button>
        ))}
      </div>
      {tab === "Connection" && <ConnectionTab />}
      {tab === "Billing" && <BillingTab />}
      {tab === "Team" && <TeamTab />}
      {tab === "Notifications" && <NotificationsTab />}
      {tab === "Compliance" && <ComplianceTab />}
      {tab === "Integrations" && <IntegrationsTab />}
    </div>
  );
}

function ConnectionTab() {
  const { apiUrl, apiKey, setApiUrl, setApiKey, api } = useSettings();
  const me = useFetch(() => api.me(), []);
  const [url, setUrl] = useState(apiUrl);
  const [key, setKey] = useState(apiKey);
  const [rotating, setRotating] = useState(false);
  const [newKey, setNewKey] = useState<string | null>(null);

  async function save() {
    setApiUrl(url);
    setApiKey(key);
    try {
      const profile = await api.me();
      toast.success(`Connected as ${profile.email}`);
      me.reload();
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Connection failed");
    }
  }

  async function rotateKey() {
    if (!window.confirm("Rotate your API key? The current key stops working immediately.")) return;
    setRotating(true);
    try {
      const res = await api.rotateApiKey();
      setNewKey(res.api_key);
      setKey(res.api_key);
      setApiKey(res.api_key);
      toast.success("New API key generated — copy it now");
      me.reload();
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Rotation failed");
    } finally {
      setRotating(false);
    }
  }

  function copyKey() {
    const toCopy = newKey ?? key;
    void navigator.clipboard.writeText(toCopy);
    toast.success("API key copied");
  }

  return (
    <div className="grid max-w-2xl gap-6">
      <Card>
        <CardHeader>
          <CardTitle>API connection</CardTitle>
          <CardDescription>Backend URL and key used by this browser session.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="space-y-1.5">
            <Label>API URL</Label>
            <Input value={url} onChange={(e) => setUrl(e.target.value)} />
          </div>
          <div className="space-y-1.5">
            <Label>API key</Label>
            <Input value={key} onChange={(e) => setKey(e.target.value)} type="password" />
            <p className="text-xs text-muted-foreground">
              Sent as <code className="font-mono">X-API-Key</code>. Local default:{" "}
              <code className="font-mono">agk_demo_local_key</code>
            </p>
          </div>
          {me.data && (
            <div className="rounded-md border border-border bg-muted/40 px-3 py-2 text-sm">
              <p>
                Signed in as <strong>{me.data.email}</strong>
              </p>
              <p className="text-xs text-muted-foreground">
                Key storage: {me.data.api_key_hashed ? "hashed on server" : "legacy plain text"}
              </p>
            </div>
          )}
          <div className="flex flex-wrap gap-2">
            <Button onClick={save}>Save & test connection</Button>
            <Button variant="outline" onClick={rotateKey} disabled={rotating}>
              <RefreshCw className={cn("mr-1.5 h-4 w-4", rotating && "animate-spin")} />
              {rotating ? "Rotating…" : "Rotate API key"}
            </Button>
          </div>
          {newKey && (
            <div className="space-y-2 rounded-md border border-primary/30 bg-primary/5 p-3">
              <p className="text-sm font-medium text-primary">New key — copy now</p>
              <div className="flex gap-2">
                <Input readOnly value={newKey} className="font-mono text-xs" />
                <Button type="button" variant="outline" size="icon" onClick={copyKey} aria-label="Copy key">
                  <Copy className="h-4 w-4" />
                </Button>
              </div>
            </div>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <KeyRound className="h-4 w-4" />
            Quick links
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-2 text-sm text-muted-foreground">
          <p>
            App: <strong className="text-foreground">http://localhost:3000/dashboard</strong>
          </p>
          <p>
            Admin console: <strong className="text-foreground">http://localhost:3000/admin</strong>
          </p>
        </CardContent>
      </Card>
    </div>
  );
}

function BillingTab() {
  const api = useApi();
  const usage = useFetch(() => api.usage(), []);
  const plans = useFetch(() => api.plans(), []);
  const integrations = useFetch(() => api.integrations(), []);
  const [checkingOut, setCheckingOut] = useState(false);
  const u = usage.data;
  const pct = u && u.runs_quota ? Math.min(100, Math.round((u.runs_used / u.runs_quota) * 100)) : 0;

  async function upgrade() {
    setCheckingOut(true);
    try {
      const res = await api.checkout("pro");
      if (res.checkout_url) {
        window.location.href = res.checkout_url;
        return;
      }
      toast.info(res.message ?? "Stripe not configured — set AGENTGUARD_INTEGRATIONS_MODE=live and Stripe keys.");
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Checkout failed");
    } finally {
      setCheckingOut(false);
    }
  }

  return (
    <div className="space-y-6">
      <Card className="max-w-xl">
        <CardHeader>
          <CardTitle>Usage</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          {usage.loading ? (
            <LoadingRows rows={2} />
          ) : (
            <>
              <div className="flex justify-between text-sm">
                <span className="text-muted-foreground">Plan</span>
                <Badge>{u?.plan}</Badge>
              </div>
              <div>
                <div className="mb-1 flex justify-between text-sm">
                  <span className="text-muted-foreground">Runs this period</span>
                  <span>
                    {u?.runs_used} / {u?.runs_quota ?? "∞"}
                  </span>
                </div>
                <div className="h-2 w-full rounded-full bg-muted">
                  <div className="h-2 rounded-full bg-primary" style={{ width: `${pct}%` }} />
                </div>
              </div>
              <div className="flex flex-wrap gap-2 text-xs text-muted-foreground">
                <Badge variant="outline">
                  integrations: {u?.integrations_mode ?? integrations.data?.integrations_mode ?? "mock"}
                </Badge>
                <span>
                  Stripe {u?.stripe_enabled ? "live" : "mock / not configured"}
                </span>
              </div>
              {u?.plan === "free" && (
                <Button onClick={upgrade} disabled={checkingOut} className="mt-2">
                  {checkingOut ? "Redirecting…" : "Upgrade to Pro — $49/mo"}
                </Button>
              )}
            </>
          )}
        </CardContent>
      </Card>

      <div className="grid gap-4 sm:grid-cols-3">
        {(plans.data ?? []).map((p) => (
          <Card key={p.id}>
            <CardHeader>
              <CardTitle>{p.name}</CardTitle>
            </CardHeader>
            <CardContent className="space-y-2">
              <p className="text-2xl font-semibold">
                {p.price_usd === null ? "Custom" : p.price_usd === 0 ? "Free" : `$${p.price_usd}/mo`}
              </p>
              <ul className="space-y-1 text-sm text-muted-foreground">
                {p.features.map((f) => (
                  <li key={f} className="flex items-center gap-2">
                    <Check className="h-3.5 w-3.5 text-primary" /> {f}
                  </li>
                ))}
              </ul>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}

function TeamTab() {
  const api = useApi();
  const members = useFetch(() => api.members(), []);
  const roles = useFetch(() => api.roles(), []);
  const invites = useFetch(() => api.listInvites(), []);
  const [email, setEmail] = useState("");
  const [role, setRole] = useState("developer");
  const [sending, setSending] = useState(false);

  async function sendInvite() {
    if (!email.trim()) return;
    setSending(true);
    try {
      const inv = await api.createInvite({ email: email.trim(), role });
      toast.success(`Invite sent to ${email}`);
      if (inv.token) {
        const link = `${window.location.origin}/settings?invite=${inv.token}`;
        await navigator.clipboard.writeText(link);
        toast.info("Invite link copied to clipboard");
      }
      setEmail("");
      invites.reload();
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Failed to invite");
    } finally {
      setSending(false);
    }
  }

  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <Card>
        <CardHeader>
          <CardTitle>Invite teammate</CardTitle>
          <CardDescription>Email invite with accept link (mock email in dev).</CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          <div className="space-y-1.5">
            <Label>Email</Label>
            <Input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="colleague@company.com"
            />
          </div>
          <div className="space-y-1.5">
            <Label>Role</Label>
            <Select value={role} onChange={(e) => setRole(e.target.value)}>
              {(roles.data ?? []).map((r) => (
                <option key={r.role} value={r.role}>
                  {r.role}
                </option>
              ))}
            </Select>
          </div>
          <Button onClick={sendInvite} disabled={sending || !email.trim()}>
            <Mail className="mr-1.5 h-4 w-4" />
            {sending ? "Sending…" : "Send invite"}
          </Button>
          <p className="text-xs text-muted-foreground">
            Invites expire in 7 days. Teammates open the link while signed in with the invited email.
          </p>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Members</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2">
          {members.loading ? (
            <LoadingRows rows={2} />
          ) : (
            (members.data ?? []).map((m) => (
              <div key={m.id} className="flex items-center justify-between rounded-md border border-border p-2 text-sm">
                <span className="font-mono text-xs">{m.user_id}</span>
                <Badge variant="secondary">{m.role}</Badge>
              </div>
            ))
          )}
        </CardContent>
      </Card>

      <Card className="lg:col-span-2">
        <CardHeader>
          <CardTitle>Pending invites</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2">
          {invites.loading ? (
            <LoadingRows rows={2} />
          ) : (invites.data?.length ?? 0) === 0 ? (
            <p className="text-sm text-muted-foreground">No pending invites.</p>
          ) : (
            invites.data!.map((inv) => (
              <div
                key={inv.id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-md border border-border p-2 text-sm"
              >
                <span>{inv.email}</span>
                <div className="flex items-center gap-2">
                  <Badge variant="secondary">{inv.role}</Badge>
                  <span className="text-xs text-muted-foreground">{inv.status}</span>
                  {inv.token && (
                    <Button
                      size="sm"
                      variant="ghost"
                      onClick={() => {
                        const link = `${window.location.origin}/settings?invite=${inv.token}`;
                        void navigator.clipboard.writeText(link);
                        toast.success("Invite link copied");
                      }}
                    >
                      <Copy className="h-3.5 w-3.5" />
                    </Button>
                  )}
                </div>
              </div>
            ))
          )}
        </CardContent>
      </Card>

      <Card className="lg:col-span-2">
        <CardHeader>
          <CardTitle>Roles</CardTitle>
        </CardHeader>
        <CardContent className="grid gap-2 sm:grid-cols-2">
          {(roles.data ?? []).map((r) => (
            <div key={r.role} className="rounded-md border border-border p-2">
              <p className="text-sm font-medium capitalize">{r.role}</p>
              <p className="text-xs text-muted-foreground">{r.description}</p>
            </div>
          ))}
        </CardContent>
      </Card>
    </div>
  );
}

const CHANNEL_TYPES = ["slack", "discord", "webhook", "email"];
const SEVERITIES = ["low", "medium", "high", "critical"];
const RETENTION_OPTIONS = [7, 30, 90, 180, 365, 730];

function ComplianceTab() {
  const api = useApi();
  const ws = useFetch(() => api.workspace(), []);
  const [days, setDays] = useState(90);
  const [monitorMode, setMonitorMode] = useState(false);
  const [saving, setSaving] = useState(false);
  const [purging, setPurging] = useState(false);

  useEffect(() => {
    if (ws.data?.audit_retention_days != null) {
      setDays(ws.data.audit_retention_days);
    }
    if (ws.data?.policy_mode) {
      setMonitorMode(ws.data.policy_mode === "monitor");
    }
  }, [ws.data?.audit_retention_days, ws.data?.policy_mode]);

  async function saveRetention() {
    setSaving(true);
    try {
      await api.updateWorkspace({ audit_retention_days: days });
      toast.success("Retention policy updated");
      ws.reload();
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Failed to save");
    } finally {
      setSaving(false);
    }
  }

  async function savePolicyMode(checked: boolean) {
    setMonitorMode(checked);
    try {
      await api.updateWorkspace({ policy_mode: checked ? "monitor" : "enforce" });
      toast.success(checked ? "Monitor mode — violations logged, runs allowed" : "Enforce mode — violations block runs");
      ws.reload();
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Failed to update policy mode");
      setMonitorMode(!checked);
    }
  }

  async function purgeAudit() {
    if (!window.confirm(`Delete audit logs older than ${days} days? This cannot be undone.`)) return;
    setPurging(true);
    try {
      const res = await api.purgeAudit();
      toast.success(`Purged ${res.audit_logs_deleted} audit entries`);
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Purge failed");
    } finally {
      setPurging(false);
    }
  }

  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Shield className="h-4 w-4" />
            Policy enforcement mode
          </CardTitle>
          <CardDescription>
            Enforce blocks violating runs; Monitor records violations but lets runs complete (shadow mode).
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          {ws.loading ? (
            <LoadingRows rows={2} />
          ) : (
            <div className="flex items-center justify-between rounded-md border border-border p-4">
              <div>
                <p className="text-sm font-medium">Monitor mode (shadow)</p>
                <p className="text-xs text-muted-foreground">
                  Current: <Badge variant="secondary">{ws.data?.policy_mode ?? "enforce"}</Badge>
                </p>
              </div>
              <Switch checked={monitorMode} onCheckedChange={savePolicyMode} aria-label="Toggle monitor mode" />
            </div>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Audit log retention</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <p className="text-sm text-muted-foreground">
            How long to keep audit entries. Use purge to delete entries older than this window now.
          </p>
          {ws.loading ? (
            <LoadingRows rows={2} />
          ) : (
            <>
              <div className="space-y-1.5">
                <Label>Retention period</Label>
                <Select value={String(days)} onChange={(e) => setDays(Number(e.target.value))}>
                  {RETENTION_OPTIONS.map((d) => (
                    <option key={d} value={d}>
                      {d} days{d === 90 ? " (default)" : ""}
                    </option>
                  ))}
                </Select>
              </div>
              <div className="flex flex-wrap gap-2">
                <Button onClick={saveRetention} disabled={saving || days === ws.data?.audit_retention_days}>
                  {saving ? "Saving…" : "Save retention"}
                </Button>
                <Button variant="outline" onClick={purgeAudit} disabled={purging}>
                  <Trash2 className="mr-1.5 h-4 w-4" />
                  {purging ? "Purging…" : "Purge old logs"}
                </Button>
              </div>
            </>
          )}
        </CardContent>
      </Card>

      <Card className="lg:col-span-2">
        <CardHeader>
          <CardTitle>Compliance exports</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3 text-sm text-muted-foreground">
          <p>Append-only audit log captures policy changes, invites, retention, and key rotation.</p>
          <p>
            Plan: <Badge variant="secondary">{ws.data?.plan ?? "free"}</Badge>
          </p>
        </CardContent>
      </Card>
    </div>
  );
}

function NotificationsTab() {
  const api = useApi();
  const channels = useFetch(() => api.listChannels({ limit: 100 }), []);
  const [name, setName] = useState("");
  const [type, setType] = useState("slack");
  const [target, setTarget] = useState("");
  const [minSeverity, setMinSeverity] = useState("high");

  async function create() {
    if (!name.trim()) return;
    try {
      await api.createChannel({ name, type, target, min_severity: minSeverity, enabled: true });
      toast.success("Channel added");
      setName("");
      setTarget("");
      channels.reload();
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Failed");
    }
  }
  async function test(id: string) {
    try {
      const res = await api.testChannel(id);
      toast.success(res.detail);
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Failed");
    }
  }
  async function remove(id: string) {
    await api.deleteChannel(id);
    channels.reload();
  }

  return (
    <div className="grid gap-6 lg:grid-cols-2">
      <Card>
        <CardHeader>
          <CardTitle>Add channel</CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          <div className="space-y-1.5">
            <Label>Name</Label>
            <Input value={name} onChange={(e) => setName(e.target.value)} placeholder="Eng alerts" />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-1.5">
              <Label>Type</Label>
              <Select value={type} onChange={(e) => setType(e.target.value)}>
                {CHANNEL_TYPES.map((t) => (
                  <option key={t} value={t}>
                    {t}
                  </option>
                ))}
              </Select>
            </div>
            <div className="space-y-1.5">
              <Label>Min severity</Label>
              <Select value={minSeverity} onChange={(e) => setMinSeverity(e.target.value)}>
                {SEVERITIES.map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </Select>
            </div>
          </div>
          <div className="space-y-1.5">
            <Label>{type === "email" ? "Email address" : "Webhook URL"}</Label>
            <Input
              value={target}
              onChange={(e) => setTarget(e.target.value)}
              placeholder={type === "email" ? "you@co.com" : "https://hooks.slack.com/…"}
            />
          </div>
          <Button onClick={create} disabled={!name.trim()}>
            Add channel
          </Button>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Channels</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2">
          {channels.loading ? (
            <LoadingRows rows={2} />
          ) : (channels.data?.items.length ?? 0) === 0 ? (
            <EmptyState title="No channels" description="Add one to get alerted on violations." />
          ) : (
            channels.data!.items.map((c) => (
              <div key={c.id} className="flex items-center justify-between rounded-md border border-border p-2">
                <div>
                  <p className="text-sm font-medium">{c.name}</p>
                  <p className="text-xs text-muted-foreground">
                    {c.type} · ≥ {c.min_severity}
                  </p>
                </div>
                <div className="flex items-center gap-1">
                  <Button size="sm" variant="outline" onClick={() => test(c.id)}>
                    Test
                  </Button>
                  <Button size="icon" variant="ghost" aria-label="Delete" onClick={() => remove(c.id)}>
                    <Trash2 className="h-4 w-4 text-danger" />
                  </Button>
                </div>
              </div>
            ))
          )}
        </CardContent>
      </Card>
    </div>
  );
}

const SDK_INTEGRATIONS = [
  { name: "LangChain", status: "sdk" as const },
  { name: "LlamaIndex", status: "sdk" as const },
  { name: "CrewAI", status: "sdk" as const },
  { name: "OpenAI", status: "sdk" as const },
  { name: "Anthropic", status: "sdk" as const },
  { name: "GitHub Actions", status: "soon" as const },
  { name: "Sentry", status: "soon" as const },
  { name: "Datadog", status: "soon" as const },
];

function IntegrationsTab() {
  const api = useApi();
  const status = useFetch(() => api.integrations(), []);

  return (
    <div className="space-y-6">
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Zap className="h-4 w-4" />
            Backend third-party mode
          </CardTitle>
          <CardDescription>
            Controlled by <code className="font-mono text-xs">AGENTGUARD_INTEGRATIONS_MODE</code> on the API server.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {status.loading ? (
            <LoadingRows rows={2} />
          ) : status.data ? (
            <div className="grid gap-3 sm:grid-cols-2">
              <div className="rounded-md border border-border p-3">
                <p className="text-xs text-muted-foreground">Mode</p>
                <p className="text-lg font-semibold capitalize">{status.data.integrations_mode}</p>
                <Badge variant={status.data.mock ? "secondary" : "success"} className="mt-1">
                  {status.data.mock ? "mock — no external calls" : "live — using .env keys"}
                </Badge>
              </div>
              <div className="rounded-md border border-border p-3">
                <p className="text-xs text-muted-foreground">Stripe</p>
                <p className="text-sm font-medium">{status.data.stripe_configured ? "Configured" : "Not configured"}</p>
              </div>
              <div className="rounded-md border border-border p-3">
                <p className="text-xs text-muted-foreground">Email (SMTP / Resend)</p>
                <p className="text-sm font-medium">{status.data.email_configured ? "Configured" : "Mock / not configured"}</p>
              </div>
            </div>
          ) : (
            <p className="text-sm text-muted-foreground">Could not load integration status.</p>
          )}
        </CardContent>
      </Card>

      <div>
        <h3 className="mb-3 text-sm font-medium text-muted-foreground">Agent frameworks (SDK)</h3>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {SDK_INTEGRATIONS.map((i) => (
            <Card key={i.name}>
              <CardContent className="flex items-center justify-between p-4">
                <div className="flex items-center gap-2">
                  <Plug className="h-4 w-4 text-primary" />
                  <span className="font-medium">{i.name}</span>
                </div>
                <Badge variant={i.status === "sdk" ? "success" : "secondary"}>
                  {i.status === "sdk" ? "via SDK" : "soon"}
                </Badge>
              </CardContent>
            </Card>
          ))}
        </div>
      </div>
    </div>
  );
}
