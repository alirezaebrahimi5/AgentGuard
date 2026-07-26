"use client";

import { useCallback, useEffect, useState } from "react";
import { Check, Copy, Crown, KeyRound, Loader2, Lock, Plus, Search, UserX } from "lucide-react";
import { toast } from "sonner";
import { ApiError } from "@/lib/api";
import { usePlatformApi, usePlatformAuth } from "@/lib/platform-auth";
import type { PlatformUser } from "@/lib/types";
import { formatDate } from "@/lib/utils";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Select } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { TBody, TD, TH, THead, TR, Table } from "@/components/ui/table";

const ROLES = ["admin", "developer", "auditor", "viewer"];

export default function PlatformUsersPage() {
  const api = usePlatformApi();
  const { admin } = usePlatformAuth();
  const [users, setUsers] = useState<PlatformUser[]>([]);
  const [plans, setPlans] = useState<string[]>(["free", "pro", "enterprise"]);
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const [rows, overview] = await Promise.all([
        api.platformUsers(query),
        api.platformOverview(),
      ]);
      setUsers(rows);
      setPlans(overview.plans.map((p) => p.id));
      setError(null);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not load users.");
    } finally {
      setLoading(false);
    }
  }, [api, query]);

  useEffect(() => {
    load();
  }, [load]);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Users</h1>
        <p className="text-sm text-muted-foreground">
          Every account on the platform, and the plan each one is on.
        </p>
      </div>

      <CreateUserCard plans={plans} onCreated={load} />

      <Card>
        <CardHeader className="flex-row items-center justify-between gap-4 space-y-0">
          <div>
            <CardTitle>All accounts</CardTitle>
            <CardDescription>
              {loading ? "Loading…" : `${users.length} accounts on this platform.`}
            </CardDescription>
          </div>
          <div className="relative w-56">
            <Search className="pointer-events-none absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
            <Input
              className="pl-8"
              placeholder="Filter by email…"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />
          </div>
        </CardHeader>
        <CardContent className="p-0">
          {error ? (
            <p className="p-6 text-sm text-destructive">{error}</p>
          ) : (
            <Table>
              <THead>
                <TR>
                  <TH>User</TH>
                  <TH>Plan</TH>
                  <TH>Role</TH>
                  <TH className="text-right">Runs</TH>
                  <TH>Last login</TH>
                  <TH className="text-right">Actions</TH>
                </TR>
              </THead>
              <TBody>
                {users.map((u) => (
                  <UserRow
                    key={u.id}
                    user={u}
                    plans={plans}
                    isSelf={u.id === admin?.id}
                    onChanged={load}
                  />
                ))}
              </TBody>
            </Table>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

function CreateUserCard({ plans, onCreated }: { plans: string[]; onCreated: () => void }) {
  const api = usePlatformApi();
  const [open, setOpen] = useState(false);
  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [plan, setPlan] = useState("free");
  const [role, setRole] = useState("admin");
  const [busy, setBusy] = useState(false);
  const [issuedKey, setIssuedKey] = useState<{ email: string; key: string } | null>(null);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    try {
      const res = await api.createPlatformUser({
        email: email.trim(),
        full_name: fullName.trim(),
        plan,
        role,
      });
      setIssuedKey({ email: res.user.email, key: res.api_key });
      setEmail("");
      setFullName("");
      toast.success(`Created ${res.user.email} on the ${res.user.plan} plan`);
      onCreated();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Could not create the user.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card>
      <CardHeader className="flex-row items-center justify-between gap-4 space-y-0">
        <div>
          <CardTitle>Create a user</CardTitle>
          <CardDescription>
            Provisions an account, a workspace on the plan you pick, and an API key for the
            SDK. They sign in to the customer dashboard with an email code.
          </CardDescription>
        </div>
        <Button variant={open ? "secondary" : "default"} onClick={() => setOpen((o) => !o)}>
          <Plus className="mr-2 h-4 w-4" />
          {open ? "Close" : "New user"}
        </Button>
      </CardHeader>
      {open && (
        <CardContent className="space-y-4">
          <form onSubmit={submit} className="grid gap-4 sm:grid-cols-2">
            <div className="space-y-2">
              <Label htmlFor="new-email">Email</Label>
              <Input
                id="new-email"
                type="email"
                required
                placeholder="customer@company.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="new-name">Name (optional)</Label>
              <Input
                id="new-name"
                placeholder="Ada Lovelace"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="new-plan">Plan</Label>
              <Select id="new-plan" value={plan} onChange={(e) => setPlan(e.target.value)}>
                {plans.map((p) => (
                  <option key={p} value={p}>
                    {p}
                  </option>
                ))}
              </Select>
            </div>
            <div className="space-y-2">
              <Label htmlFor="new-role">Workspace role</Label>
              <Select id="new-role" value={role} onChange={(e) => setRole(e.target.value)}>
                {ROLES.map((r) => (
                  <option key={r} value={r}>
                    {r}
                  </option>
                ))}
              </Select>
            </div>
            <div className="sm:col-span-2">
              <Button type="submit" disabled={busy}>
                {busy && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
                Create user
              </Button>
            </div>
          </form>

          {issuedKey && <IssuedSecret label={`API key for ${issuedKey.email}`} value={issuedKey.key} />}
        </CardContent>
      )}
    </Card>
  );
}

function IssuedSecret({ label, value }: { label: string; value: string }) {
  const [copied, setCopied] = useState(false);
  return (
    <div className="rounded-md border border-primary/40 bg-primary/5 p-4">
      <p className="text-sm font-medium">{label}</p>
      <p className="mt-1 text-xs text-muted-foreground">
        Shown once. Hand it over securely — the platform only keeps a hash.
      </p>
      <div className="mt-3 flex items-center gap-2">
        <code className="flex-1 overflow-x-auto rounded bg-background px-3 py-2 font-mono text-xs">
          {value}
        </code>
        <Button
          size="icon"
          variant="secondary"
          aria-label="Copy"
          onClick={() => {
            navigator.clipboard.writeText(value);
            setCopied(true);
            setTimeout(() => setCopied(false), 1500);
          }}
        >
          {copied ? <Check className="h-4 w-4" /> : <Copy className="h-4 w-4" />}
        </Button>
      </div>
    </div>
  );
}

function UserRow({
  user,
  plans,
  isSelf,
  onChanged,
}: {
  user: PlatformUser;
  plans: string[];
  isSelf: boolean;
  onChanged: () => void;
}) {
  const api = usePlatformApi();
  const [busy, setBusy] = useState(false);
  const [rotated, setRotated] = useState<string | null>(null);

  async function patch(body: Parameters<typeof api.updatePlatformUser>[1], message: string) {
    setBusy(true);
    try {
      await api.updatePlatformUser(user.id, body);
      toast.success(message);
      onChanged();
    } catch (e) {
      toast.error(e instanceof ApiError ? e.message : "Update failed.");
    } finally {
      setBusy(false);
    }
  }

  async function setConsolePassword() {
    const password = window.prompt(
      `New console password for ${user.email}.\n\nThey will be asked to change it at their next sign-in.`,
    );
    if (!password) return;
    setBusy(true);
    try {
      const res = await api.setAdminPassword(user.id, password);
      toast.success(res.message);
    } catch (e) {
      toast.error(e instanceof ApiError ? e.message : "Could not set the password.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <TR className={user.is_active ? undefined : "opacity-50"}>
        <TD>
          <div className="flex items-center gap-2">
            <span className="font-medium">{user.email}</span>
            {user.is_superuser && <Crown className="h-3.5 w-3.5 text-amber-400" />}
            {!user.is_active && <Badge variant="secondary">disabled</Badge>}
          </div>
          <p className="text-xs text-muted-foreground">
            {user.full_name || user.workspace_name}
          </p>
        </TD>
        <TD>
          <Select
            className="h-8 w-32"
            value={user.plan}
            disabled={busy}
            aria-label={`Plan for ${user.email}`}
            onChange={(e) =>
              patch({ plan: e.target.value }, `${user.email} moved to ${e.target.value}`)
            }
          >
            {plans.map((p) => (
              <option key={p} value={p}>
                {p}
              </option>
            ))}
          </Select>
        </TD>
        <TD>
          <Select
            className="h-8 w-32"
            value={user.role ?? "admin"}
            disabled={busy}
            aria-label={`Role for ${user.email}`}
            onChange={(e) =>
              patch({ role: e.target.value }, `${user.email} is now ${e.target.value}`)
            }
          >
            {ROLES.map((r) => (
              <option key={r} value={r}>
                {r}
              </option>
            ))}
          </Select>
        </TD>
        <TD className="text-right tabular-nums">{user.run_count}</TD>
        <TD className="text-xs text-muted-foreground">
          {user.last_login_at ? formatDate(user.last_login_at) : "never"}
        </TD>
        <TD className="text-right">
          <div className="flex justify-end gap-1">
            <Button
              size="icon"
              variant="ghost"
              disabled={busy}
              aria-label="Make platform admin"
              title={
                user.is_superuser
                  ? "Revoke platform admin"
                  : "Grant platform admin (console access)"
              }
              onClick={() =>
                patch(
                  { is_superuser: !user.is_superuser },
                  user.is_superuser
                    ? `${user.email} is no longer a platform admin`
                    : `${user.email} is now a platform admin`,
                )
              }
            >
              <Crown
                className={user.is_superuser ? "h-4 w-4 text-amber-400" : "h-4 w-4"}
              />
            </Button>
            {user.is_superuser && (
              <Button
                size="icon"
                variant="ghost"
                disabled={busy}
                aria-label="Set console password"
                title="Set their console password"
                onClick={setConsolePassword}
              >
                <Lock className="h-4 w-4" />
              </Button>
            )}
            <Button
              size="icon"
              variant="ghost"
              disabled={busy}
              aria-label="Rotate API key"
              title="Issue a new API key"
              onClick={async () => {
                setBusy(true);
                try {
                  const res = await api.rotatePlatformUserKey(user.id);
                  setRotated(res.api_key);
                } catch (e) {
                  toast.error(e instanceof ApiError ? e.message : "Rotation failed.");
                } finally {
                  setBusy(false);
                }
              }}
            >
              <KeyRound className="h-4 w-4" />
            </Button>
            <Button
              size="icon"
              variant="ghost"
              disabled={busy || isSelf}
              aria-label={user.is_active ? "Disable user" : "Enable user"}
              title={isSelf ? "You cannot disable your own account" : "Toggle access"}
              onClick={() =>
                patch(
                  { is_active: !user.is_active },
                  user.is_active ? `${user.email} disabled` : `${user.email} re-enabled`,
                )
              }
            >
              <UserX className={user.is_active ? "h-4 w-4" : "h-4 w-4 text-success"} />
            </Button>
          </div>
        </TD>
      </TR>
      {rotated && (
        <TR>
          <TD colSpan={6}>
            <IssuedSecret label={`API key for ${user.email}`} value={rotated} />
          </TD>
        </TR>
      )}
    </>
  );
}
