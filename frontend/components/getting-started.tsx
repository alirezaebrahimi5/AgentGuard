"use client";

/**
 * A checklist that reads real state rather than remembering what you clicked.
 *
 * Every step is derived from the account itself — do you have an agent, has a run
 * arrived, is a policy in place — so it cannot claim you have done something you have
 * not, and it stays correct if you do the work from the SDK instead of the UI. Once
 * everything is done it collapses to a single line and stays out of the way.
 */

import { useState } from "react";
import Link from "next/link";
import { Check, ChevronDown, ChevronUp, Circle, PartyPopper } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";

export interface Step {
  id: string;
  title: string;
  description: string;
  done: boolean;
  href: string;
  cta: string;
}

export function GettingStarted({ steps, loading }: { steps: Step[]; loading?: boolean }) {
  const [collapsed, setCollapsed] = useState(false);
  if (loading) return null;

  const done = steps.filter((s) => s.done).length;
  const complete = done === steps.length;
  const next = steps.find((s) => !s.done);

  if (complete) {
    return (
      <Card className="border-success/30 bg-success/5">
        <CardContent className="flex items-center gap-3 p-4 text-sm">
          <PartyPopper className="h-4 w-4 shrink-0 text-success" />
          <span>
            You are all set up. Everything below is live data from your own agents.
          </span>
          <Link href="/help" className="ml-auto text-xs text-primary hover:underline">
            Help centre
          </Link>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card className="border-primary/30 bg-primary/[0.04]">
      <CardContent className="p-5">
        <div className="flex flex-wrap items-center gap-3">
          <div className="flex-1">
            <p className="font-medium">Get set up</p>
            <p className="text-sm text-muted-foreground">
              {next
                ? `Next: ${next.title.toLowerCase()}.`
                : "A few steps to a working setup."}{" "}
              New here?{" "}
              <Link href="/help" className="text-primary hover:underline">
                Start with the help centre
              </Link>
              .
            </p>
          </div>
          <div className="flex items-center gap-3">
            <span className="text-sm tabular-nums text-muted-foreground">
              {done} of {steps.length}
            </span>
            <div className="h-1.5 w-24 overflow-hidden rounded-full bg-secondary">
              <div
                className="h-full rounded-full bg-primary transition-all"
                style={{ width: `${(done / steps.length) * 100}%` }}
              />
            </div>
            <Button
              variant="ghost"
              size="icon"
              aria-label={collapsed ? "Show steps" : "Hide steps"}
              onClick={() => setCollapsed((c) => !c)}
            >
              {collapsed ? (
                <ChevronDown className="h-4 w-4" />
              ) : (
                <ChevronUp className="h-4 w-4" />
              )}
            </Button>
          </div>
        </div>

        {!collapsed && (
          <ol className="mt-4 space-y-1">
            {steps.map((step) => (
              <li
                key={step.id}
                className="flex items-center gap-3 rounded-md px-2 py-2 hover:bg-secondary/40"
              >
                {step.done ? (
                  <Check className="h-4 w-4 shrink-0 text-success" />
                ) : (
                  <Circle className="h-4 w-4 shrink-0 text-muted-foreground" />
                )}
                <div className="min-w-0 flex-1">
                  <p className={`text-sm ${step.done ? "text-muted-foreground line-through" : ""}`}>
                    {step.title}
                  </p>
                  {!step.done && (
                    <p className="text-xs text-muted-foreground">{step.description}</p>
                  )}
                </div>
                {!step.done && (
                  <Link href={step.href}>
                    <Button size="sm" variant="outline">
                      {step.cta}
                    </Button>
                  </Link>
                )}
              </li>
            ))}
          </ol>
        )}
      </CardContent>
    </Card>
  );
}
