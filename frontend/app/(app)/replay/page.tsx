"use client";

import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { ArrowLeftRight, PlayCircle, Sparkles } from "lucide-react";
import { PageHeader } from "@/components/page-header";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input, Label, Textarea } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Switch } from "@/components/ui/switch";
import { JsonView } from "@/components/json-view";
import { Spinner } from "@/components/data-state";
import { useApi } from "@/lib/settings";
import type { AiStatus, ReplayResult, Run } from "@/lib/types";
import { formatCurrency } from "@/lib/utils";

export default function ReplayPage() {
  const api = useApi();
  const [runId, setRunId] = useState("");
  const [newModel, setNewModel] = useState("");
  const [mods, setMods] = useState("");
  const [regenerate, setRegenerate] = useState(false);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<ReplayResult | null>(null);
  const [ai, setAi] = useState<AiStatus | null>(null);

  useEffect(() => {
    const run = new URLSearchParams(window.location.search).get("run");
    if (run) setRunId(run);
  }, []);

  const loadAi = useCallback(async () => {
    try {
      setAi(await api.aiStatus());
    } catch {
      setAi(null);
    }
  }, [api]);

  useEffect(() => {
    void loadAi();
  }, [loadAi]);

  const canRegenerate = ai?.features.replay_regenerate ?? false;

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
      const res = await api.replay({
        run_id: runId,
        new_model: newModel || null,
        modifications,
        regenerate: regenerate && canRegenerate,
      });
      setResult(res);
      toast.success(res.regenerated ? "Replay complete — output regenerated" : "Replay complete");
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
        description="Re-evaluate a recorded execution against current policies, or re-run it live on a model."
      />

      <Card className="mb-6">
        <CardContent className="grid gap-4 p-5 md:grid-cols-3">
          <div className="space-y-1.5">
            <Label>Run ID</Label>
            <Input value={runId} onChange={(e) => setRunId(e.target.value)} placeholder="run_…" />
          </div>
          <div className="space-y-1.5">
            <Label>New model (optional)</Label>
            <Input
              value={newModel}
              onChange={(e) => setNewModel(e.target.value)}
              placeholder={ai?.model || "gemini-3.1-flash-lite"}
            />
          </div>
          <div className="space-y-1.5">
            <Label>Input overrides (key=value per line)</Label>
            <Textarea value={mods} onChange={(e) => setMods(e.target.value)} placeholder={"task=summarize\nlang=en"} className="min-h-[38px]" />
          </div>

          <div className="md:col-span-3 flex flex-wrap items-center justify-between gap-3 rounded-md border border-border px-3 py-2">
            <div className="flex items-start gap-2">
              <Sparkles className="mt-0.5 h-4 w-4 shrink-0 text-primary" />
              <div>
                <p className="text-sm font-medium">Regenerate output with the model</p>
                <p className="text-xs text-muted-foreground">
                  {canRegenerate
                    ? `Actually re-runs the task on ${newModel || ai?.model} and records the real tokens and cost. Off = reuse the recorded output (free, deterministic).`
                    : "Unavailable — no AI provider configured on the backend. Set GOOGLE_API_KEY to enable."}
                </p>
              </div>
            </div>
            <Switch
              checked={regenerate && canRegenerate}
              onCheckedChange={setRegenerate}
              disabled={!canRegenerate}
              aria-label="Regenerate output"
            />
          </div>

          <div className="md:col-span-3">
            <Button onClick={run} disabled={loading || !runId.trim()}>
              <PlayCircle className="h-4 w-4" /> {loading ? "Replaying…" : "Run replay"}
            </Button>
          </div>
        </CardContent>
      </Card>

      {loading && <Spinner label={regenerate && canRegenerate ? "Re-running on the model…" : "Replaying run…"} />}

      {result && (
        <>
          <div className="mb-3 flex flex-wrap items-center gap-2 text-sm text-muted-foreground">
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
            {result.regenerated && (
              <Badge variant="success">
                regenerated on {result.llm.replay_model} · {result.llm.latency_ms}ms ·{" "}
                {formatCurrency(result.llm.cost_usd ?? 0)}
              </Badge>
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
