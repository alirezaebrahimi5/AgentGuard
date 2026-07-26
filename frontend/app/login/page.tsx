"use client";

import { Suspense, useEffect, useRef, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import Link from "next/link";
import { AlertTriangle, ArrowLeft, Loader2, Mail, Shield } from "lucide-react";
import { toast } from "sonner";
import { ApiError } from "@/lib/api";
import { useSettings } from "@/lib/settings";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

export default function LoginPage() {
  return (
    <Suspense fallback={null}>
      <LoginView />
    </Suspense>
  );
}

function LoginView() {
  const router = useRouter();
  const params = useSearchParams();
  const { api, status, signIn, apiUrl } = useSettings();

  const [step, setStep] = useState<"email" | "code">("email");
  const [email, setEmail] = useState("");
  const [code, setCode] = useState("");
  const [devMode, setDevMode] = useState(false);
  const [signupOpen, setSignupOpen] = useState(false);
  const [devCode, setDevCode] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [secondsLeft, setSecondsLeft] = useState(0);
  const codeInput = useRef<HTMLInputElement>(null);

  const next = params.get("next") || "/dashboard";

  useEffect(() => {
    if (status === "authenticated") router.replace(next);
  }, [status, next, router]);

  useEffect(() => {
    api
      .authConfig()
      .then((cfg) => {
        setDevMode(cfg.dev_mode);
        setSignupOpen(cfg.allow_signup);
      })
      .catch(() => {
        setDevMode(false);
        setSignupOpen(false);
      });
  }, [api]);

  useEffect(() => {
    if (secondsLeft <= 0) return;
    const t = setTimeout(() => setSecondsLeft((s) => s - 1), 1000);
    return () => clearTimeout(t);
  }, [secondsLeft]);

  async function sendCode(e?: React.FormEvent) {
    e?.preventDefault();
    if (!email.trim()) return;
    setBusy(true);
    try {
      const res = await api.requestLoginCode(email.trim());
      setDevMode(res.dev_mode);
      setSecondsLeft(res.expires_in_s);
      setStep("code");
      if (res.dev_code) {
        // Dev mode: skip the inbox entirely so the flow is testable end to end.
        setDevCode(res.dev_code);
        setCode(res.dev_code);
      } else {
        setDevCode(null);
        setCode("");
      }
      setTimeout(() => codeInput.current?.focus(), 50);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Could not send a code.");
    } finally {
      setBusy(false);
    }
  }

  async function verify(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    try {
      const res = await api.verifyLoginCode(email.trim(), code.trim());
      signIn(res.token, res.user);
      if (res.created) {
        // Brand-new account: every list they could land on is empty, so start them at
        // the page that tells them what to do about it.
        toast.success(`Welcome to AgentGuard, ${res.user.email}`);
        router.replace(params.get("next") ? next : "/onboarding");
      } else {
        toast.success(`Signed in as ${res.user.email}`);
        router.replace(next);
      }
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
              <Shield className="h-6 w-6 text-primary" />
              <span className="text-lg font-semibold tracking-tight">AgentGuard</span>
            </div>
            <CardTitle>
              {step === "code"
                ? "Enter your code"
                : signupOpen
                  ? "Sign in or sign up"
                  : "Sign in"}
            </CardTitle>
            <CardDescription>
              {step === "code"
                ? `Sent to ${email}. It expires in ${Math.max(0, Math.ceil(secondsLeft / 60))} min.`
                : signupOpen
                  ? "We email you a one-time code. No passwords, and no separate sign-up step — a new address gets an account."
                  : "We email you a one-time code. No passwords."}
            </CardDescription>
          </CardHeader>

          <CardContent className="space-y-4">
            {devMode && (
              <div className="flex gap-2 rounded-md border border-amber-500/40 bg-amber-500/10 p-3 text-xs text-amber-200">
                <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
                <span>
                  <strong>Dev mode is on.</strong> Sign-in codes are returned in the API
                  response instead of staying in your inbox. Turn it off in the owner console
                  before anyone else can reach this deployment.
                </span>
              </div>
            )}

            {step === "email" ? (
              <form onSubmit={sendCode} className="space-y-4">
                <div className="space-y-2">
                  <Label htmlFor="email">Work email</Label>
                  <Input
                    id="email"
                    type="email"
                    autoComplete="email"
                    autoFocus
                    required
                    placeholder="you@company.com"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                  />
                </div>
                <Button type="submit" className="w-full" disabled={busy}>
                  {busy ? (
                    <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  ) : (
                    <Mail className="mr-2 h-4 w-4" />
                  )}
                  Email me a code
                </Button>
              </form>
            ) : (
              <form onSubmit={verify} className="space-y-4">
                {devCode && (
                  <div className="rounded-md border border-border bg-secondary/40 p-3 text-center">
                    <p className="text-xs text-muted-foreground">Dev-mode code</p>
                    <p className="font-mono text-2xl font-bold tracking-[0.4em]">{devCode}</p>
                  </div>
                )}
                {!devCode && (
                  // Worded the same for every address on purpose: the server will not say
                  // whether an account exists, and neither should this screen.
                  <p className="rounded-md border border-border bg-secondary/30 p-3 text-xs text-muted-foreground">
                    {signupOpen
                      ? `A code is on its way to ${email}. Entering it signs you in, and creates your account if this is your first visit.`
                      : `If an account exists for ${email}, a code is on its way. Ask the platform owner for access if nothing arrives.`}
                  </p>
                )}
                <div className="space-y-2">
                  <Label htmlFor="code">6-digit code</Label>
                  <Input
                    id="code"
                    ref={codeInput}
                    inputMode="numeric"
                    autoComplete="one-time-code"
                    maxLength={8}
                    required
                    placeholder="123456"
                    className="text-center font-mono text-xl tracking-[0.3em]"
                    value={code}
                    onChange={(e) => setCode(e.target.value.replace(/\D/g, ""))}
                  />
                </div>
                <Button type="submit" className="w-full" disabled={busy || code.length < 4}>
                  {busy && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
                  Sign in
                </Button>
                <div className="flex items-center justify-between text-xs">
                  <button
                    type="button"
                    className="text-muted-foreground hover:text-foreground"
                    onClick={() => {
                      setStep("email");
                      setCode("");
                      setDevCode(null);
                    }}
                  >
                    Use a different email
                  </button>
                  <button
                    type="button"
                    className="text-primary hover:underline disabled:opacity-40"
                    disabled={busy}
                    onClick={() => sendCode()}
                  >
                    Resend code
                  </button>
                </div>
              </form>
            )}
          </CardContent>
        </Card>

        <p className="mt-4 text-center text-xs text-muted-foreground">
          Connected to <span className="font-mono">{apiUrl}</span>
        </p>
      </div>
    </main>
  );
}
