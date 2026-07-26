"use client";

import { useCallback, useEffect, useState } from "react";
import { AlertTriangle, Loader2 } from "lucide-react";
import { toast } from "sonner";
import { ApiError } from "@/lib/api";
import { usePlatformApi } from "@/lib/platform-auth";
import type { PlatformOverview } from "@/lib/types";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";

export default function PlatformSettingsPage() {
  const api = usePlatformApi();
  const [overview, setOverview] = useState<PlatformOverview | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      setOverview(await api.platformOverview());
      setError(null);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not load settings.");
    }
  }, [api]);

  useEffect(() => {
    load();
  }, [load]);

  if (error) {
    return (
      <Card className="border-destructive/40">
        <CardHeader>
          <CardTitle>Settings unavailable</CardTitle>
          <CardDescription>{error}</CardDescription>
        </CardHeader>
      </Card>
    );
  }

  if (!overview) {
    return (
      <div className="flex h-64 items-center justify-center">
        <Loader2 className="h-5 w-5 animate-spin text-muted-foreground" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Settings</h1>
        <p className="text-sm text-muted-foreground">
          Runtime switches for the whole deployment. These take effect immediately, with no
          redeploy.
        </p>
      </div>
      <DevModeCard overview={overview} onChange={load} />
      <SignupCard overview={overview} onChange={load} />
    </div>
  );
}

function DevModeCard({
  overview,
  onChange,
}: {
  overview: PlatformOverview;
  onChange: () => void;
}) {
  const api = usePlatformApi();
  const [busy, setBusy] = useState(false);
  const s = overview.settings;

  async function toggle(next: boolean) {
    setBusy(true);
    try {
      await api.setDevMode(next);
      toast.success(next ? "Dev mode enabled" : "Dev mode disabled");
      onChange();
    } catch (e) {
      toast.error(e instanceof ApiError ? e.message : "Could not change dev mode.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card className={s.dev_mode ? "border-amber-500/40" : undefined}>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          Dev mode
          {s.dev_mode && (
            <Badge variant="danger" className="bg-amber-500/15 text-amber-300">
              on
            </Badge>
          )}
        </CardTitle>
        <CardDescription>
          Returns the sign-in code in the customer login API response so you can test the
          product without a mail server. Everything else — code expiry, attempt limits,
          sessions — behaves exactly as it does in production. It does not affect this
          console, which uses a password.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="flex items-center justify-between rounded-md border border-border p-4">
          <div className="space-y-0.5">
            <Label htmlFor="dev-mode">Return sign-in codes in API responses</Label>
            <p className="text-xs text-muted-foreground">
              Environment: <span className="font-mono">{s.environment}</span> · Email
              provider {s.email_configured ? "configured" : "not configured"} · Integrations{" "}
              {s.integrations_mode}
            </p>
          </div>
          <Switch
            id="dev-mode"
            checked={s.dev_mode}
            disabled={busy || !s.dev_mode_permitted}
            onCheckedChange={toggle}
          />
        </div>

        {!s.dev_mode_permitted && (
          <p className="flex gap-2 rounded-md border border-border bg-secondary/30 p-3 text-xs text-muted-foreground">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
            This deployment runs with{" "}
            <span className="font-mono">environment=production</span>, so dev mode is
            locked. Set{" "}
            <span className="font-mono">AGENTGUARD_ALLOW_DEV_MODE_IN_PRODUCTION=true</span>{" "}
            to unlock it.
          </p>
        )}

        {s.dev_mode && (
          <p className="flex gap-2 rounded-md border border-amber-500/40 bg-amber-500/10 p-3 text-xs text-amber-200">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
            Anyone who can reach the login endpoint can sign in as any customer account that
            exists. Keep this off unless you are actively testing.
          </p>
        )}

        {!s.email_configured && !s.dev_mode && (
          <p className="rounded-md border border-border bg-secondary/30 p-3 text-xs text-muted-foreground">
            No email provider is configured, so codes are only written to the server log.
            Turn dev mode on to test sign-in, or set{" "}
            <span className="font-mono">AGENTGUARD_RESEND_API_KEY</span> /{" "}
            <span className="font-mono">AGENTGUARD_SMTP_HOST</span>.
          </p>
        )}
      </CardContent>
    </Card>
  );
}

function SignupCard({
  overview,
  onChange,
}: {
  overview: PlatformOverview;
  onChange: () => void;
}) {
  const api = usePlatformApi();
  const [busy, setBusy] = useState(false);
  const s = overview.settings;

  async function toggle(next: boolean) {
    setBusy(true);
    try {
      await api.setSignupAllowed(next);
      toast.success(next ? "Open sign-up enabled" : "Platform is now invite-only");
      onChange();
    } catch (e) {
      toast.error(e instanceof ApiError ? e.message : "Could not change sign-up.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          Sign-up
          <Badge variant={s.allow_signup ? "default" : "secondary"}>
            {s.allow_signup ? "open" : "invite-only"}
          </Badge>
        </CardTitle>
        <CardDescription>
          With sign-up open, anyone who can receive mail at an address gets an account the
          first time they enter a code. Turn it off to make this a closed platform where you
          create every account from the Users page.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="flex items-center justify-between rounded-md border border-border p-4">
          <div className="space-y-0.5">
            <Label htmlFor="allow-signup">Let new addresses create their own account</Label>
            <p className="text-xs text-muted-foreground">
              New accounts start on the <span className="font-mono">free</span> plan with
              their own workspace.
            </p>
          </div>
          <Switch
            id="allow-signup"
            checked={s.allow_signup}
            disabled={busy}
            onCheckedChange={toggle}
          />
        </div>

        {s.allow_signup && !s.email_configured && (
          <p className="flex gap-2 rounded-md border border-amber-500/40 bg-amber-500/10 p-3 text-xs text-amber-200">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
            Sign-up is open but no email provider is configured, so nobody outside dev mode
            can receive the code they need to finish. Configure email or close sign-up.
          </p>
        )}

        {s.allow_signup && s.dev_mode && (
          <p className="flex gap-2 rounded-md border border-amber-500/40 bg-amber-500/10 p-3 text-xs text-amber-200">
            <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
            Open sign-up plus dev mode means anyone who can reach this deployment can create
            an account and sign straight into it. Fine while testing, not otherwise.
          </p>
        )}
      </CardContent>
    </Card>
  );
}
