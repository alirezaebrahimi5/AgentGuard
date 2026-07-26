"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { AlertTriangle, KeyRound, Loader2 } from "lucide-react";
import { toast } from "sonner";
import { ApiError } from "@/lib/api";
import { usePlatformAuth } from "@/lib/platform-auth";
import type { AdminConfig } from "@/lib/types";
import { formatDate } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

export default function ChangePasswordPage() {
  const router = useRouter();
  const { api, admin, refresh } = usePlatformAuth();
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const [confirm, setConfirm] = useState("");
  const [busy, setBusy] = useState(false);
  const [config, setConfig] = useState<AdminConfig | null>(null);

  useEffect(() => {
    api
      .adminConfig()
      .then(setConfig)
      .catch(() => setConfig(null));
  }, [api]);

  const forced = admin?.must_change_password ?? false;
  const minLength = config?.password_min_length ?? 12;
  const mismatch = confirm.length > 0 && next !== confirm;
  const tooShort = next.length > 0 && next.length < minLength;

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (mismatch || tooShort) return;
    setBusy(true);
    try {
      await api.adminChangePassword(current, next);
      await refresh();
      toast.success("Password changed. Other console sessions were signed out.");
      setCurrent("");
      setNext("");
      setConfirm("");
      if (forced) router.replace("/platform");
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Could not change the password.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="mx-auto max-w-xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Console password</h1>
        <p className="text-sm text-muted-foreground">
          The credential that opens this console. It has nothing to do with customer
          sign-in.
        </p>
      </div>

      {forced && (
        <div className="flex gap-2 rounded-md border border-amber-500/40 bg-amber-500/10 p-3 text-sm text-amber-200">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>
            You are signed in with a password someone else set — the shipped default, or one
            issued to you. Choose your own before going any further.
          </span>
        </div>
      )}

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <KeyRound className="h-4 w-4" /> Change password
          </CardTitle>
          <CardDescription>
            At least {minLength} characters. Every other console session is signed out, on
            the assumption that a password change means you suspect one of them.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={submit} className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="current">Current password</Label>
              <Input
                id="current"
                type="password"
                autoComplete="current-password"
                required
                value={current}
                onChange={(e) => setCurrent(e.target.value)}
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="next">New password</Label>
              <Input
                id="next"
                type="password"
                autoComplete="new-password"
                required
                value={next}
                onChange={(e) => setNext(e.target.value)}
              />
              {tooShort && (
                <p className="text-xs text-destructive">
                  {minLength - next.length} more character
                  {minLength - next.length === 1 ? "" : "s"} needed.
                </p>
              )}
            </div>
            <div className="space-y-2">
              <Label htmlFor="confirm">Confirm new password</Label>
              <Input
                id="confirm"
                type="password"
                autoComplete="new-password"
                required
                value={confirm}
                onChange={(e) => setConfirm(e.target.value)}
              />
              {mismatch && (
                <p className="text-xs text-destructive">These do not match.</p>
              )}
            </div>
            <Button
              type="submit"
              disabled={busy || !current || !next || mismatch || tooShort}
            >
              {busy && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
              Change password
            </Button>
          </form>
        </CardContent>
      </Card>

      {admin && (
        <p className="text-xs text-muted-foreground">
          Signed in as <span className="font-mono">{admin.email}</span>
          {admin.password_changed_at &&
            ` · password last changed ${formatDate(admin.password_changed_at)}`}
        </p>
      )}
    </div>
  );
}
