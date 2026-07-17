"use client";

import { useState } from "react";
import Link from "next/link";
import { toast } from "sonner";
import { Check, Copy, Rocket } from "lucide-react";
import { PageHeader } from "@/components/page-header";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { useSettings } from "@/lib/settings";

function CodeBlock({ code }: { code: string }) {
  const [copied, setCopied] = useState(false);
  return (
    <div className="relative">
      <pre className="overflow-auto rounded-md border border-border bg-background/60 p-3 pr-10 text-xs font-mono leading-relaxed">
        {code}
      </pre>
      <button
        aria-label="Copy"
        className="absolute right-2 top-2 text-muted-foreground hover:text-foreground"
        onClick={() => {
          navigator.clipboard.writeText(code);
          setCopied(true);
          toast.success("Copied");
          setTimeout(() => setCopied(false), 1500);
        }}
      >
        {copied ? <Check className="h-4 w-4 text-success" /> : <Copy className="h-4 w-4" />}
      </button>
    </div>
  );
}

export default function OnboardingPage() {
  const { apiKey, apiUrl } = useSettings();

  const install = "pip install agentguard";
  const configure = `import agentguard
agentguard.configure(
    api_key="${apiKey}",
    api_url="${apiUrl}",
)`;
  const instrument = `from agentguard import secure_agent, Policy, track_tool

@secure_agent(
    policies=[
        Policy.no_pii(),
        Policy.max_tool_calls(10),
        Policy.cost_guard(max_usd=0.50),
    ],
    model="gpt-4o-mini",
)
def my_agent(task: str) -> str:
    with track_tool("web_search", query=task):
        ...
    return "the answer"`;

  const steps = [
    { title: "1. Install the SDK", body: <CodeBlock code={install} /> },
    { title: "2. Configure your key", body: <CodeBlock code={configure} /> },
    { title: "3. Instrument an agent", body: <CodeBlock code={instrument} /> },
  ];

  return (
    <div className="mx-auto max-w-3xl">
      <PageHeader
        title="Quickstart"
        description="Instrument your first agent in under 2 minutes. No LLM keys required to try it."
      />

      <Card className="mb-6 border-primary/30 bg-primary/5">
        <CardContent className="flex items-center gap-4 p-5">
          <Rocket className="h-6 w-6 text-primary" />
          <div>
            <p className="font-medium">Welcome to AgentGuard</p>
            <p className="text-sm text-muted-foreground">
              Record runs, enforce policies, and replay — three steps below.
            </p>
          </div>
        </CardContent>
      </Card>

      <div className="space-y-4">
        {steps.map((s) => (
          <Card key={s.title}>
            <CardHeader>
              <CardTitle>{s.title}</CardTitle>
            </CardHeader>
            <CardContent>{s.body}</CardContent>
          </Card>
        ))}
      </div>

      <Card className="mt-6">
        <CardContent className="flex flex-wrap items-center justify-between gap-4 p-5">
          <div>
            <p className="font-medium">Next steps</p>
            <p className="text-sm text-muted-foreground">
              Create your first policy or explore recorded runs.
            </p>
          </div>
          <div className="flex gap-2">
            <Link href="/policies">
              <Button variant="outline">Create a policy</Button>
            </Link>
            <Link href="/runs">
              <Button>View runs</Button>
            </Link>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
