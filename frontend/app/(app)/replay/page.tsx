"use client";

import { useEffect, useState } from "react";
import { toast } from "sonner";
import { ArrowLeftRight, PlayCircle } from "lucide-react";
import { PageHeader } from "@/components/page-header";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input, Label, Textarea } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { JsonView } from "@/components/json-view";
import { Spinner } from "@/components/data-state";
import { useApi } from "@/lib/settings";
import type { ReplayResult, Run } from "@/lib/types";
import { formatCurrency } from "@/lib/utils";

export default function ReplayPage() {
  const api = useApi();
  const [runId, setRunId] = useState("");
  const [newModel, setNewModel] = useState("");
  const [mods, setMods] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<ReplayResult | null>(null);

  useEffect(() => {
    const run = new URLSearchParams(window.location.search).get("run");
    if (run) setRunId(run);
  }, []);

  async function run() {
    if (!runId.trim()) return;
    setLoading(true);
    setResult(null);
    try {
      const modifications: Record<string, string> = {};
      mods
        .split("\n")
        .map((l) => l.trim())
        .filter(Boolean)
        .forEach((line) => {
          const idx = line.indexOf("=");
          if (idx > 0) modifications[line.slice(0, idx).trim()] = line.slice(idx + 1).trim();
        });
      const res = await api.replay({ run_id: runId, new_model: newModel || null, modifications });
      setResult(res);
      toast.success("Replay complete");
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Replay failed");
    } finally {
      setLoading(false);
    }
  }

  const changed = new Set(result?.diffs.map((d) => d.field) ?? []);

  return (
    <div>
      <PageHeader
        title="Replay"
        description="Deterministically re-run a recorded execution against a new model or modified input."
      />

      <Card className="mb-6">
        <CardContent className="grid gap-4 p-5 md:grid-cols-3">
          <div className="space-y-1.5">
            <Label>Run ID</Label>
            <Input value={runId} onChange={(e) => setRunId(e.target.value)} placeholder="run_…" />
          </div>
          <div className="space-y-1.5">
            <Label>New model (optional)</Label>
            <Input value={newModel} onChange={(e) => setNewModel(e.target.value)} placeholder="gpt-4o" />
          </div>
          <div className="space-y-1.5">
            <Label>Input overrides (key=value per line)</Label>
            <Textarea value={mods} onChange={(e) => setMods(e.target.value)} placeholder={"task=summarize\nlang=en"} className="min-h-[38px]" />
          </div>
          <div className="md:col-span-3">
            <Button onClick={run} disabled={loading || !runId.trim()}>
              <PlayCircle className="h-4 w-4" /> {loading ? "Replaying…" : "Run replay"}
            </Button>
          </div>
        </CardContent>
      </Card>

      {loading && <Spinner label="Replaying run…" />}

      {result && (
        <>
          <div className="mb-3 flex items-center gap-2 text-sm text-muted-foreground">
            <ArrowLeftRight className="h-4 w-4" />
            Changed fields:
            {changed.size === 0 ? (
              <span>none</span>
            ) : (
              [...changed].map((f) => (
                <Badge key={f} variant="warning">
                  {f}
                </Badge>
              ))
            )}
          </div>
          <div className="grid gap-4 lg:grid-cols-2">
            <ReplaySide title="Original" run={result.original} changed={changed} />
            <ReplaySide title="Replayed" run={result.replayed} changed={changed} highlight />
          </div>
        </>
      )}
    </div>
  );
}

function ReplaySide({
  title,
  run,
  changed,
  highlight,
}: {
  title: string;
  run: Run;
  changed: Set<string>;
  highlight?: boolean;
}) {
  return (
    <Card className={highlight ? "border-primary/40" : undefined}>
      <CardHeader>
        <CardTitle className="flex items-center justify-between">
          {title}
          <Badge variant={run.policy_passed ? "success" : "danger"}>{run.status}</Badge>
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-3">
        <div className="flex flex-wrap gap-2 text-xs text-muted-foreground">
          <span className={changed.has("model") ? "text-warning" : ""}>model: {run.model ?? "—"}</span>
          <span className={changed.has("estimated_cost_usd") ? "text-warning" : ""}>
            cost: {formatCurrency(run.estimated_cost_usd)}
          </span>
        </div>
        <div>
          <p className="mb-1 text-xs uppercase tracking-wide text-muted-foreground">Input</p>
          <JsonView data={run.input} className="max-h-48" />
        </div>
        <div>
          <p className="mb-1 text-xs uppercase tracking-wide text-muted-foreground">Output</p>
          <JsonView data={run.output} className="max-h-48" />
        </div>
      </CardContent>
    </Card>
  );
}
