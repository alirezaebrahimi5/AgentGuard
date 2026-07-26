"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { AlertTriangle, ArrowLeft, Crown, Loader2, LogIn } from "lucide-react";
import { toast } from "sonner";
import { ApiError } from "@/lib/api";
import { usePlatformAuth } from "@/lib/platform-auth";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import type { AdminConfig } from "@/lib/types";

export default function PlatformLoginPage() {
  const router = useRouter();
  const { api, status, signIn } = usePlatformAuth();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [config, setConfig] = useState<AdminConfig | null>(null);

  useEffect(() => {
    if (status === "authenticated") router.replace("/platform");
  }, [status, router]);

  useEffect(() => {
    api
      .adminConfig()
      .then(setConfig)
      .catch(() => setConfig(null));
  }, [api]);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    try {
      const res = await api.adminLogin(email.trim(), password);
      signIn(res.token, res.admin);
      toast.success(`Signed in as ${res.admin.email}`);
      router.replace(res.admin.must_change_password ? "/platform/password" : "/platform");
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Sign-in failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="flex min-h-screen items-center justify-center bg-background px-4 py-12">
      <div className="w-full max-w-md">
        <Link
          href="/"
          className="mb-6 inline-flex items-center gap-2 text-sm text-muted-foreground hover:text-foreground"
        >
          <ArrowLeft className="h-4 w-4" /> Back to site
        </Link>

        <Card>
          <CardHeader>
            <div className="mb-2 flex items-center gap-2">
              <Crown className="h-6 w-6 text-primary" />
              <span className="text-lg font-semibold tracking-tight">Platform console</span>
            </div>
            <CardTitle>Operator sign-in</CardTitle>
            <CardDescription>
              This is the console for running AgentGuard itself. Customers sign in at{" "}
              <Link href="/login" className="text-primary hover:underline">
                /login
              </Link>{" "}
              with an email code — this door takes a password.
            </CardDescription>
          </CardHeader>

          <CardContent className="space-y-4">
            {config?.default_password_active && (
              <div className="flex gap-2 rounded-md border border-amber-500/40 bg-amber-500/10 p-3 text-xs text-amber-200">
                <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
                <span>
                  <strong>Default password still active.</strong> Sign in with the value of{" "}
                  <span className="font-mono">AGENTGUARD_ADMIN_PASSWORD</span> and you will be
                  asked to change it immediately.
                </span>
              </div>
            )}

            <form onSubmit={submit} className="space-y-4">
              <div className="space-y-2">
                <Label htmlFor="email">Admin email</Label>
                <Input
                  id="email"
                  type="email"
                  autoComplete="username"
                  autoFocus
                  required
                  placeholder="owner@agentguard.dev"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="password">Password</Label>
                <Input
                  id="password"
                  type="password"
                  autoComplete="current-password"
                  required
                  placeholder="••••••••••••"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                />
              </div>
              <Button type="submit" className="w-full" disabled={busy || !email || !password}>
                {busy ? (
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                ) : (
                  <LogIn className="mr-2 h-4 w-4" />
                )}
                Sign in
              </Button>
            </form>

            <p className="text-center text-xs text-muted-foreground">
              Repeated failures lock the account for a few minutes.
            </p>
          </CardContent>
        </Card>
      </div>
    </main>
  );
}
