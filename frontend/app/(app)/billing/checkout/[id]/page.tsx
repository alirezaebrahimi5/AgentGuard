"use client";

/**
 * The simulated payment page.
 *
 * It deliberately looks like a card form, because the point is to exercise the real
 * purchase journey — but it is labelled as a test gateway everywhere a reasonable person
 * might glance, and the fields are inert. Nobody should be able to come away from this
 * screen unsure whether they were charged.
 */

import { useCallback, useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import { ArrowLeft, CheckCircle2, FlaskConical, Loader2, Lock } from "lucide-react";
import { toast } from "sonner";
import { ApiError } from "@/lib/api";
import { useApi } from "@/lib/settings";
import type { CheckoutDetail } from "@/lib/types";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

export default function MockCheckoutPage() {
  const api = useApi();
  const router = useRouter();
  const { id } = useParams<{ id: string }>();

  const [checkout, setCheckout] = useState<CheckoutDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [paying, setPaying] = useState(false);

  const load = useCallback(async () => {
    try {
      setCheckout(await api.getCheckout(id));
      setError(null);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not load this checkout.");
    }
  }, [api, id]);

  useEffect(() => {
    load();
  }, [load]);

  async function pay() {
    setPaying(true);
    try {
      const res = await api.payCheckout(id);
      toast.success(res.message);
      router.replace("/billing");
    } catch (e) {
      toast.error(e instanceof ApiError ? e.message : "Payment failed.");
      load();
    } finally {
      setPaying(false);
    }
  }

  async function cancel() {
    try {
      await api.cancelCheckout(id);
    } catch {
      // Abandoning is best-effort; leaving the page is what matters.
    }
    toast.info("Checkout cancelled. Nothing was charged.");
    router.replace("/billing");
  }

  if (error) {
    return (
      <div className="mx-auto max-w-lg">
        <Card className="border-destructive/40">
          <CardHeader>
            <CardTitle>Checkout not found</CardTitle>
            <CardDescription>{error}</CardDescription>
          </CardHeader>
          <CardContent>
            <Link href="/billing">
              <Button variant="outline">Back to plans</Button>
            </Link>
          </CardContent>
        </Card>
      </div>
    );
  }

  if (!checkout) {
    return (
      <div className="flex h-64 items-center justify-center">
        <Loader2 className="h-5 w-5 animate-spin text-muted-foreground" />
      </div>
    );
  }

  if (checkout.status !== "pending") {
    return (
      <div className="mx-auto max-w-lg">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              {checkout.status === "paid" && <CheckCircle2 className="h-5 w-5 text-success" />}
              This checkout is {checkout.status}
            </CardTitle>
            <CardDescription>
              {checkout.status === "paid"
                ? "It has already been used. Each simulated payment works once."
                : "Start a new one from the plans page if you still want to upgrade."}
            </CardDescription>
          </CardHeader>
          <CardContent>
            <Link href="/billing">
              <Button>Back to plans</Button>
            </Link>
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-lg">
      <Link
        href="/billing"
        className="mb-4 inline-flex items-center gap-2 text-sm text-muted-foreground hover:text-foreground"
      >
        <ArrowLeft className="h-4 w-4" /> Back to plans
      </Link>

      <div className="mb-4 flex items-start gap-3 rounded-md border border-amber-500/40 bg-amber-500/10 p-3 text-sm text-amber-200">
        <FlaskConical className="mt-0.5 h-4 w-4 shrink-0" />
        <div>
          <p className="font-medium">Test gateway — no card is charged</p>
          <p className="text-amber-200/80">
            This deployment has dev mode on, so payments are simulated. The fields below are
            for show; pressing pay just moves you onto the plan.
          </p>
        </div>
      </div>

      <Card>
        <CardHeader>
          <div className="flex items-center justify-between">
            <CardTitle>Confirm your upgrade</CardTitle>
            <Badge variant="secondary">test mode</Badge>
          </div>
          <CardDescription>Review what you are switching to.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-5">
          <div className="rounded-md border border-border bg-secondary/30 p-4">
            <div className="flex items-center justify-between">
              <span className="text-sm text-muted-foreground">Plan</span>
              <span className="font-medium">{checkout.plan_name}</span>
            </div>
            <div className="mt-2 flex items-center justify-between">
              <span className="text-sm text-muted-foreground">Billed monthly</span>
              <span className="text-lg font-bold tabular-nums">
                ${checkout.amount_usd.toFixed(0)}
              </span>
            </div>
          </div>

          <fieldset className="space-y-4" disabled>
            <div className="space-y-2">
              <Label htmlFor="card">Card number</Label>
              <Input id="card" defaultValue="4242 4242 4242 4242" readOnly />
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label htmlFor="exp">Expiry</Label>
                <Input id="exp" defaultValue="12 / 34" readOnly />
              </div>
              <div className="space-y-2">
                <Label htmlFor="cvc">CVC</Label>
                <Input id="cvc" defaultValue="123" readOnly />
              </div>
            </div>
          </fieldset>

          <div className="flex gap-2">
            <Button className="flex-1" disabled={paying} onClick={pay}>
              {paying ? (
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
              ) : (
                <Lock className="mr-2 h-4 w-4" />
              )}
              Pay ${checkout.amount_usd.toFixed(0)} (simulated)
            </Button>
            <Button variant="outline" disabled={paying} onClick={cancel}>
              Cancel
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
