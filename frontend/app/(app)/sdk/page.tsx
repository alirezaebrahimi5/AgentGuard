"use client";

/**
 * Everything needed to go from an empty dashboard to a recorded run, on one page.
 *
 * The SDK is not on PyPI yet, so the download button hands over a real source
 * distribution built by the API. Every snippet is filled in with this workspace's actual
 * API URL — and with a real API key once one has been generated — so the whole page is
 * copy-paste rather than fill-in-the-blanks.
 */

import { useState } from "react";
import Link from "next/link";
import { toast } from "sonner";
import {
  ArrowRight,
  CheckCircle2,
  Copy,
  Download,
  KeyRound,
  LifeBuoy,
  Loader2,
  Package,
  RefreshCw,
  Terminal,
} from "lucide-react";
import { PageHeader } from "@/components/page-header";
import { CodeBlock } from "@/components/code-block";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { LoadingRows } from "@/components/data-state";
import { useApi, useSettings } from "@/lib/settings";
import { useFetch } from "@/lib/use-fetch";
import { setRevealedKey, useRevealedKey } from "@/lib/sdk-key";
import { cn } from "@/lib/utils";

const KEY_PLACEHOLDER = "agk_your_api_key";

export default function SdkPage() {
  const { apiUrl } = useSettings();
  const revealed = useRevealedKey();
  const apiKey = revealed ?? KEY_PLACEHOLDER;

  return (
    <div className="max-w-4xl">
      <PageHeader
        title="Python SDK"
        description="Download the SDK, point it at this workspace, and record your first run."
      />

      <div className="space-y-6">
        <DownloadCard apiUrl={apiUrl} />
        <ConnectCard apiUrl={apiUrl} apiKey={apiKey} revealed={Boolean(revealed)} />
        <QuickstartCard apiUrl={apiUrl} apiKey={apiKey} />
        <VerifyCard />
        <ReferenceCard />
      </div>
    </div>
  );
}

function Step({ n, title }: { n: number; title: string }) {
  return (
    <span className="flex items-center gap-2">
      <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-primary/15 text-xs font-semibold text-primary">
        {n}
      </span>
      {title}
    </span>
  );
}

function formatBytes(bytes: number): string {
  return bytes < 1024 * 1024
    ? `${Math.round(bytes / 1024)} KB`
    : `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}

function DownloadCard({ apiUrl }: { apiUrl: string }) {
  const api = useApi();
  const info = useFetch(() => api.sdkInfo(), []);
  const [downloading, setDownloading] = useState(false);
  const sdk = info.data;

  async function download() {
    setDownloading(true);
    try {
      const { blob, filename } = await api.downloadSdk();
      // Object URL rather than a direct link, so the request carries the auth header.
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      a.click();
      URL.revokeObjectURL(url);
      toast.success(`${filename} downloaded`);
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Download failed");
    } finally {
      setDownloading(false);
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>
          <Step n={1} title="Install the SDK" />
        </CardTitle>
        <CardDescription>
          A standard Python source distribution, built from the version this server is
          running. Not on PyPI yet, so install it from the file.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        {info.loading ? (
          <LoadingRows rows={2} />
        ) : info.error ? (
          <p className="text-sm text-muted-foreground">
            The SDK package is not available from this server. You can still install it from
            the repository with <code className="font-mono text-xs">pip install -e ./sdk</code>.
          </p>
        ) : (
          <>
            <div className="flex flex-wrap items-center gap-3 rounded-md border border-border bg-muted/40 p-3">
              <Package className="h-8 w-8 shrink-0 text-primary" />
              <div className="min-w-0 flex-1">
                <p className="flex items-center gap-2 font-medium">
                  {sdk?.filename}
                  <Badge variant="secondary">v{sdk?.version}</Badge>
                </p>
                <p className="truncate text-xs text-muted-foreground">
                  {sdk && formatBytes(sdk.size_bytes)} · Python {sdk?.python_requires} ·
                  sha256 {sdk?.sha256.slice(0, 12)}…
                </p>
              </div>
              <Button onClick={download} disabled={downloading}>
                {downloading ? (
                  <Loader2 className="mr-1.5 h-4 w-4 animate-spin" />
                ) : (
                  <Download className="mr-1.5 h-4 w-4" />
                )}
                {downloading ? "Preparing…" : "Download"}
              </Button>
            </div>

            <Tabs defaultValue="file">
              <TabsList>
                <TabsTrigger value="file">Downloaded file</TabsTrigger>
                <TabsTrigger value="curl">On a server</TabsTrigger>
                <TabsTrigger value="repo">From the repo</TabsTrigger>
              </TabsList>

              <TabsContent value="file" className="space-y-2">
                <CodeBlock code={`pip install ~/Downloads/${sdk?.filename ?? "agentguard.tar.gz"}`} />
                <p className="text-xs text-muted-foreground">
                  Adjust the path if your browser saves elsewhere.
                </p>
              </TabsContent>

              <TabsContent value="curl" className="space-y-2">
                <CodeBlock
                  code={`curl -H "X-API-Key: $AGENTGUARD_API_KEY" \\
  -o ${sdk?.filename ?? "agentguard.tar.gz"} \\
  ${apiUrl}/sdk/download

pip install ${sdk?.filename ?? "agentguard.tar.gz"}`}
                />
                <p className="text-xs text-muted-foreground">
                  Useful in a Dockerfile or CI job. The download needs the same API key your
                  agents use.
                </p>
              </TabsContent>

              <TabsContent value="repo" className="space-y-2">
                <CodeBlock code={`pip install -e ./sdk`} />
                <p className="text-xs text-muted-foreground">
                  Editable install from a checkout — changes to the SDK apply without
                  reinstalling.
                </p>
              </TabsContent>
            </Tabs>

            {sdk && (
              <details className="text-xs text-muted-foreground">
                <summary className="cursor-pointer hover:text-foreground">
                  Verify the download
                </summary>
                <div className="mt-2">
                  <CodeBlock code={`shasum -a 256 ${sdk.filename}\n# ${sdk.sha256}`} />
                </div>
              </details>
            )}
          </>
        )}
      </CardContent>
    </Card>
  );
}

function ConnectCard({
  apiUrl,
  apiKey,
  revealed,
}: {
  apiUrl: string;
  apiKey: string;
  revealed: boolean;
}) {
  const api = useApi();
  const [rotating, setRotating] = useState(false);

  async function rotate() {
    if (
      !window.confirm(
        "Generate a new API key? The current one stops working immediately, so any agent already using it will fail until you update it.",
      )
    ) {
      return;
    }
    setRotating(true);
    try {
      const res = await api.rotateApiKey();
      setRevealedKey(res.api_key);
      toast.success("New API key generated — copy it now");
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Could not generate a key");
    } finally {
      setRotating(false);
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>
          <Step n={2} title="Connect it to this workspace" />
        </CardTitle>
        <CardDescription>
          The SDK authenticates with an API key — a long-lived credential separate from your
          dashboard sign-in.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        {revealed ? (
          <div className="space-y-2 rounded-md border border-primary/30 bg-primary/5 p-3">
            <p className="flex items-center gap-1.5 text-sm font-medium text-primary">
              <KeyRound className="h-4 w-4" />
              Your new key — copy it now, it is not shown again
            </p>
            <div className="flex gap-2">
              <Input readOnly value={apiKey} className="font-mono text-xs" />
              <Button
                type="button"
                variant="outline"
                size="icon"
                aria-label="Copy API key"
                onClick={() => {
                  void navigator.clipboard.writeText(apiKey);
                  toast.success("API key copied");
                }}
              >
                <Copy className="h-4 w-4" />
              </Button>
            </div>
            <p className="text-xs text-muted-foreground">
              The examples below now use this key. It stays in this browser tab only — a
              refresh clears it.
            </p>
          </div>
        ) : (
          <div className="rounded-md border border-border bg-muted/40 p-3 text-sm">
            <p>
              Only a hash of your key is stored, so it cannot be shown again after it is
              created. If you do not have yours to hand, generate a new one.
            </p>
            <Button variant="outline" className="mt-3" onClick={rotate} disabled={rotating}>
              <RefreshCw className={cn("mr-1.5 h-4 w-4", rotating && "animate-spin")} />
              {rotating ? "Generating…" : "Generate a new API key"}
            </Button>
          </div>
        )}

        <Tabs defaultValue="env">
          <TabsList>
            <TabsTrigger value="env">Environment</TabsTrigger>
            <TabsTrigger value="code">In code</TabsTrigger>
          </TabsList>
          <TabsContent value="env">
            <CodeBlock
              code={`export AGENTGUARD_API_KEY=${apiKey}
export AGENTGUARD_API_URL=${apiUrl}`}
            />
          </TabsContent>
          <TabsContent value="code">
            <CodeBlock
              code={`import agentguard

agentguard.configure(
    api_key="${apiKey}",
    api_url="${apiUrl}",
)`}
            />
          </TabsContent>
        </Tabs>
      </CardContent>
    </Card>
  );
}

function QuickstartCard({ apiUrl, apiKey }: { apiUrl: string; apiKey: string }) {
  const syncCode = `import agentguard
from agentguard import secure_agent, Policy, track_tool

agentguard.configure(api_key="${apiKey}", api_url="${apiUrl}")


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
        result = f"looked up: {task}"

    # Report real token usage so cost tracking is exact, not estimated.
    agentguard.record_usage(prompt_tokens=120, completion_tokens=45)
    return result


print(my_agent("what is our refund policy?"))`;

  const asyncCode = `import asyncio

import agentguard
from agentguard import secure_agent, Policy, track_tool

agentguard.configure(api_key="${apiKey}", api_url="${apiUrl}")


@secure_agent(policies=[Policy.no_pii()], model="gpt-4o-mini")
async def my_agent(task: str) -> str:
    with track_tool("web_search", query=task):
        await asyncio.sleep(0)  # your real async LLM call goes here
    return f"looked up: {task}"


asyncio.run(my_agent("what is our refund policy?"))`;

  const manualCode = `import agentguard

client = agentguard.configure(api_key="${apiKey}", api_url="${apiUrl}")

# No decorator: send a run you assembled yourself.
client.record_run({
    "agent_name": "my-first-agent",
    "status": "completed",
    "input": {"task": "say hello"},
    "output": {"result": "hello"},
    "model": "gpt-4o-mini",
})`;

  return (
    <Card>
      <CardHeader>
        <CardTitle>
          <Step n={3} title="Record your first run" />
        </CardTitle>
        <CardDescription>
          Wrap the function that runs your agent. Each call is recorded here and checked
          against the policies you list.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-3">
        <Tabs defaultValue="sync">
          <TabsList>
            <TabsTrigger value="sync">Sync agent</TabsTrigger>
            <TabsTrigger value="async">Async agent</TabsTrigger>
            <TabsTrigger value="manual">No decorator</TabsTrigger>
          </TabsList>
          <TabsContent value="sync">
            <CodeBlock code={syncCode} />
          </TabsContent>
          <TabsContent value="async">
            <CodeBlock code={asyncCode} />
            <p className="mt-2 text-xs text-muted-foreground">
              The same decorator handles <code className="font-mono">async def</code> — it
              awaits your agent, so the recorded output, timing, and tool calls are the real
              ones.
            </p>
          </TabsContent>
          <TabsContent value="manual">
            <CodeBlock code={manualCode} />
            <p className="mt-2 text-xs text-muted-foreground">
              Useful for a language other than Python, or an agent you cannot wrap — the same
              shape as a plain <code className="font-mono">POST /runs/record</code>.
            </p>
          </TabsContent>
        </Tabs>
        <p className="text-xs text-muted-foreground">
          Recording never breaks your agent: if this server is unreachable the run is queued
          on disk and sent with the next successful call.
        </p>
      </CardContent>
    </Card>
  );
}

function VerifyCard() {
  const api = useApi();
  const runs = useFetch(() => api.listRuns({ limit: 1 }), []);
  const total = runs.data?.total ?? 0;
  const arrived = total > 0;

  return (
    <Card className={cn(arrived && "border-success/30 bg-success/[0.04]")}>
      <CardHeader>
        <CardTitle>
          <Step n={4} title="Check it arrived" />
        </CardTitle>
      </CardHeader>
      <CardContent className="flex flex-wrap items-center gap-3">
        {runs.loading ? (
          <LoadingRows rows={1} />
        ) : arrived ? (
          <>
            <CheckCircle2 className="h-5 w-5 shrink-0 text-success" />
            <p className="flex-1 text-sm">
              {total.toLocaleString()} run{total === 1 ? "" : "s"} recorded. The SDK is
              connected.
            </p>
            <Link href="/runs">
              <Button variant="outline" size="sm">
                View runs
                <ArrowRight className="ml-1.5 h-3.5 w-3.5" />
              </Button>
            </Link>
          </>
        ) : (
          <>
            <Terminal className="h-5 w-5 shrink-0 text-muted-foreground" />
            <p className="flex-1 text-sm text-muted-foreground">
              No runs yet. Run the script above, then check again.
            </p>
            <Button variant="outline" size="sm" onClick={() => runs.reload()}>
              <RefreshCw className="mr-1.5 h-3.5 w-3.5" />
              Check again
            </Button>
          </>
        )}
      </CardContent>
    </Card>
  );
}

const POLICY_REFERENCE: [string, string][] = [
  ["Policy.no_pii()", "Emails, phone numbers, card numbers, or your own keywords in the output"],
  ["Policy.max_tool_calls(10)", "The agent used more tools than you allow"],
  ["Policy.cost_guard(max_usd=0.50)", "A single run cost more than your budget"],
  ["Policy.deny_list([...])", "A forbidden term appears in the input or output"],
  ["Policy.allow_list(tools=[...])", "A tool outside your list was used"],
  ["Policy.llm_judge('...')", "A rule in plain English, judged by the model on this server"],
];

function ReferenceCard() {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Policies you can attach</CardTitle>
        <CardDescription>
          Listed policies are checked in your process as soon as the agent returns. A failure
          raises <code className="font-mono text-xs">PolicyViolation</code>; pass{" "}
          <code className="font-mono text-xs">block=False</code> to record the violation
          without stopping the run.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="overflow-x-auto rounded-md border border-border">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-border bg-secondary/40 text-left">
                <th className="px-3 py-2 font-medium">Policy</th>
                <th className="px-3 py-2 font-medium">Blocks when</th>
              </tr>
            </thead>
            <tbody>
              {POLICY_REFERENCE.map(([policy, blocks]) => (
                <tr key={policy} className="border-b border-border/60 last:border-0">
                  <td className="px-3 py-2 align-top font-mono text-xs">{policy}</td>
                  <td className="px-3 py-2 align-top text-muted-foreground">{blocks}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div>
          <p className="mb-2 text-sm font-medium">Apply policies to every run, not just this code</p>
          <CodeBlock
            code={`client = agentguard.get_client()
client.sync_policies([Policy.no_pii(), Policy.cost_guard(max_usd=1.0)])`}
          />
          <p className="mt-2 text-xs text-muted-foreground">
            Registers them on the server, so they also cover runs recorded by other services.
            Matches on name, so it is safe to run on every deploy. Required for{" "}
            <code className="font-mono">llm_judge</code>, which needs the model on this server.
          </p>
        </div>

        <div className="flex flex-wrap gap-3 border-t border-border pt-4">
          <Link href="/help/quickstart">
            <Button variant="outline" size="sm">
              <LifeBuoy className="mr-1.5 h-3.5 w-3.5" />
              Full quickstart guide
            </Button>
          </Link>
          <Link href="/policies">
            <Button variant="outline" size="sm">
              Manage policies
            </Button>
          </Link>
          <Link href="/help/troubleshooting">
            <Button variant="ghost" size="sm">
              Something is not working
            </Button>
          </Link>
        </div>
      </CardContent>
    </Card>
  );
}
