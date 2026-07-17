"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { toast } from "sonner";
import { MessageSquarePlus, PlayCircle } from "lucide-react";
import { PageHeader } from "@/components/page-header";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input, Select } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Table, TBody, TD, TH, THead, TR } from "@/components/ui/table";
import { JsonView } from "@/components/json-view";
import { EmptyState, ErrorState, LoadingRows, Spinner } from "@/components/data-state";
import { PaginationBar, pageMetaFrom, pageOffset } from "@/components/pagination";
import { useApi } from "@/lib/settings";
import { useFetch } from "@/lib/use-fetch";
import { formatCurrency, formatDate, severityColor } from "@/lib/utils";
import type { Comment, Page, Run, Verdict } from "@/lib/types";

export default function RunsPage() {
  const api = useApi();
  const router = useRouter();
  const [agentId, setAgentId] = useState("");
  const [status, setStatus] = useState("");
  const [onlyViolations, setOnlyViolations] = useState(false);
  const [selected, setSelected] = useState<string | null>(null);
  const [page, setPage] = useState(1);
  const [limit, setLimit] = useState(25);

  const agents = useFetch(() => api.listAgents({ limit: 200 }), []);
  const runs = useFetch(
    () =>
      api.listRuns({
        agent_id: agentId || undefined,
        status: status || undefined,
        only_violations: onlyViolations || undefined,
        limit,
        offset: pageOffset(page, limit),
      }),
    [agentId, status, onlyViolations, page, limit],
  );

  useEffect(() => {
    setPage(1);
  }, [agentId, status, onlyViolations]);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const run = params.get("run");
    if (run) setSelected(run);
  }, []);

  return (
    <div>
      <PageHeader title="Runs" description="Search, inspect, and replay recorded agent executions." />

      <div className="mb-4 flex flex-wrap gap-3">
        <Select value={agentId} onChange={(e) => setAgentId(e.target.value)} className="max-w-[200px]">
          <option value="">All agents</option>
          {(agents.data?.items ?? []).map((a) => (
            <option key={a.id} value={a.id}>
              {a.name}
            </option>
          ))}
        </Select>
        <Select value={status} onChange={(e) => setStatus(e.target.value)} className="max-w-[160px]">
          <option value="">Any status</option>
          <option value="completed">Completed</option>
          <option value="blocked">Blocked</option>
          <option value="error">Error</option>
        </Select>
        <label className="flex items-center gap-2 text-sm text-muted-foreground">
          <input
            type="checkbox"
            checked={onlyViolations}
            onChange={(e) => setOnlyViolations(e.target.checked)}
            className="accent-[hsl(var(--primary))]"
          />
          Only violations
        </label>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardContent className="p-0">
            {runs.loading ? (
              <div className="p-5">
                <LoadingRows />
              </div>
            ) : runs.error ? (
              <div className="p-5">
                <ErrorState message={runs.error} onRetry={runs.reload} />
              </div>
            ) : (runs.data?.items.length ?? 0) === 0 ? (
              <div className="p-5">
                <EmptyState title="No runs match" description="Adjust filters or record a run." />
              </div>
            ) : (
              <>
                <Table>
                  <THead>
                    <TR>
                      <TH>Run</TH>
                      <TH>Status</TH>
                      <TH>Cost</TH>
                      <TH>When</TH>
                    </TR>
                  </THead>
                  <TBody>
                    {runs.data!.items.map((r) => (
                      <TR
                        key={r.id}
                        onClick={() => setSelected(r.id)}
                        className={selected === r.id ? "cursor-pointer bg-secondary/60" : "cursor-pointer"}
                      >
                        <TD className="font-mono text-xs">{r.id.slice(0, 14)}…</TD>
                        <TD>
                          <Badge variant={r.policy_passed ? "success" : "danger"}>{r.status}</Badge>
                        </TD>
                        <TD className="text-xs">{formatCurrency(r.estimated_cost_usd)}</TD>
                        <TD className="text-xs text-muted-foreground">{formatDate(r.created_at)}</TD>
                      </TR>
                    ))}
                  </TBody>
                </Table>
                {runs.data && (
                  <PaginationBar
                    page={pageMetaFrom(runs.data)}
                    onPageChange={setPage}
                    onLimitChange={(next) => {
                      setLimit(next);
                      setPage(1);
                    }}
                  />
                )}
              </>
            )}
          </CardContent>
        </Card>

        <div>
          {selected ? (
            <RunDetail runId={selected} onReplay={(id) => router.push(`/replay?run=${id}`)} />
          ) : (
            <Card>
              <CardContent className="p-10">
                <EmptyState title="Select a run" description="Click a row to inspect input, output, and policy verdicts." />
              </CardContent>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}

function RunDetail({ runId, onReplay }: { runId: string; onReplay: (id: string) => void }) {
  const api = useApi();
  const run = useFetch<Run>(() => api.getRun(runId), [runId]);
  const evals = useFetch<Verdict[]>(() => api.runEvaluations(runId), [runId]);
  const comments = useFetch<Page<Comment>>(() => api.listComments(runId, { limit: 50 }), [runId]);
  const [comment, setComment] = useState("");

  async function submitComment() {
    if (!comment.trim()) return;
    try {
      await api.addComment(runId, comment);
      setComment("");
      comments.reload();
      toast.success("Comment added");
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Failed to comment");
    }
  }

  if (run.loading) return <Card><CardContent className="p-6"><Spinner /></CardContent></Card>;
  if (run.error || !run.data)
    return <Card><CardContent className="p-6"><ErrorState message={run.error ?? "Not found"} /></CardContent></Card>;

  const r = run.data;
  return (
    <Card>
      <CardContent className="space-y-4 p-5">
        <div className="flex items-center justify-between">
          <div>
            <p className="font-mono text-xs text-muted-foreground">{r.id}</p>
            <div className="mt-1 flex items-center gap-2">
              <Badge variant={r.policy_passed ? "success" : "danger"}>{r.status}</Badge>
              <span className="text-xs text-muted-foreground">
                {r.model ?? "no model"} · {r.latency_ms ?? 0}ms · {formatCurrency(r.estimated_cost_usd)}
              </span>
            </div>
          </div>
          <Button size="sm" onClick={() => onReplay(r.id)}>
            <PlayCircle className="h-4 w-4" /> Replay
          </Button>
        </div>

        <div className="grid gap-3">
          <div>
            <p className="mb-1 text-xs font-medium uppercase tracking-wide text-muted-foreground">Input</p>
            <JsonView data={r.input} className="max-h-40" />
          </div>
          <div>
            <p className="mb-1 text-xs font-medium uppercase tracking-wide text-muted-foreground">Output</p>
            <JsonView data={r.output} className="max-h-40" />
          </div>
          {(r.tools_used?.length ?? 0) > 0 && (
            <div>
              <p className="mb-1 text-xs font-medium uppercase tracking-wide text-muted-foreground">Tools</p>
              <JsonView data={r.tools_used} className="max-h-24" />
            </div>
          )}
        </div>

        <div>
          <p className="mb-2 text-xs font-medium uppercase tracking-wide text-muted-foreground">
            Policy evaluations
          </p>
          {(evals.data?.length ?? 0) === 0 ? (
            <p className="text-sm text-muted-foreground">No policies applied.</p>
          ) : (
            <ul className="space-y-1.5">
              {evals.data!.map((v, i) => (
                <li key={i} className="flex items-start gap-2 text-sm">
                  <span>{v.passed ? "✅" : "🚫"}</span>
                  <span>
                    <span className={`font-medium ${severityColor(v.severity)}`}>{v.policy_type}</span>
                    <span className="text-muted-foreground"> — {v.message}</span>
                  </span>
                </li>
              ))}
            </ul>
          )}
        </div>

        <div>
          <p className="mb-2 text-xs font-medium uppercase tracking-wide text-muted-foreground">Comments</p>
          <ul className="mb-2 space-y-2">
            {(comments.data?.items ?? []).map((c) => (
              <li key={c.id} className="rounded-md border border-border p-2 text-sm">
                <span className="text-xs text-primary">{c.author_email}</span>
                <p>{c.body}</p>
              </li>
            ))}
          </ul>
          <div className="flex gap-2">
            <Input
              value={comment}
              onChange={(e) => setComment(e.target.value)}
              placeholder="Add a comment…"
              onKeyDown={(e) => e.key === "Enter" && submitComment()}
            />
            <Button variant="outline" size="icon" aria-label="Add comment" onClick={submitComment}>
              <MessageSquarePlus className="h-4 w-4" />
            </Button>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
