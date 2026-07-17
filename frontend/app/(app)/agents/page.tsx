"use client";

import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Plus, Search } from "lucide-react";
import { PageHeader } from "@/components/page-header";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input, Label, Select } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Table, TBody, TD, TH, THead, TR } from "@/components/ui/table";
import { EmptyState, ErrorState, LoadingRows } from "@/components/data-state";
import { PaginationBar, pageMetaFrom, pageOffset } from "@/components/pagination";
import { useApi } from "@/lib/settings";
import { useFetch } from "@/lib/use-fetch";
import { formatDate } from "@/lib/utils";

const FRAMEWORKS = ["", "langchain", "llamaindex", "crewai", "autogen", "haystack", "custom"];

export default function AgentsPage() {
  const api = useApi();
  const [q, setQ] = useState("");
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const [limit, setLimit] = useState(25);
  const [open, setOpen] = useState(false);
  const [name, setName] = useState("");
  const [framework, setFramework] = useState("");
  const [description, setDescription] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    const timer = setTimeout(() => {
      setSearch(q.trim());
      setPage(1);
    }, 300);
    return () => clearTimeout(timer);
  }, [q]);

  const agents = useFetch(
    () => api.listAgents({ search: search || undefined, limit, offset: pageOffset(page, limit) }),
    [search, page, limit],
  );

  async function create() {
    if (!name.trim()) return;
    setSaving(true);
    try {
      await api.createAgent({ name, framework: framework || null, description: description || null });
      toast.success(`Agent “${name}” registered`);
      setName("");
      setFramework("");
      setDescription("");
      setOpen(false);
      agents.reload();
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Failed to create agent");
    } finally {
      setSaving(false);
    }
  }

  const items = agents.data?.items ?? [];

  return (
    <div>
      <PageHeader
        title="Agents"
        description="Every instrumented agent, its framework, and recent risk."
        actions={
          <Button onClick={() => setOpen((o) => !o)}>
            <Plus className="h-4 w-4" /> New agent
          </Button>
        }
      />

      {open && (
        <Card className="mb-6">
          <CardContent className="grid gap-4 p-5 sm:grid-cols-2">
            <div className="space-y-1.5">
              <Label>Name</Label>
              <Input value={name} onChange={(e) => setName(e.target.value)} placeholder="support-bot" />
            </div>
            <div className="space-y-1.5">
              <Label>Framework</Label>
              <Select value={framework} onChange={(e) => setFramework(e.target.value)}>
                {FRAMEWORKS.map((f) => (
                  <option key={f} value={f}>
                    {f || "— none —"}
                  </option>
                ))}
              </Select>
            </div>
            <div className="space-y-1.5 sm:col-span-2">
              <Label>Description</Label>
              <Input
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="What does this agent do?"
              />
            </div>
            <div className="flex gap-2 sm:col-span-2">
              <Button onClick={create} disabled={saving || !name.trim()}>
                {saving ? "Saving…" : "Create agent"}
              </Button>
              <Button variant="ghost" onClick={() => setOpen(false)}>
                Cancel
              </Button>
            </div>
          </CardContent>
        </Card>
      )}

      <div className="relative mb-4 max-w-sm">
        <Search className="pointer-events-none absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
        <Input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search agents…" className="pl-8" />
      </div>

      <Card>
        <CardContent className="p-0">
          {agents.loading ? (
            <div className="p-5">
              <LoadingRows />
            </div>
          ) : agents.error ? (
            <div className="p-5">
              <ErrorState message={agents.error} onRetry={agents.reload} />
            </div>
          ) : items.length === 0 ? (
            <div className="p-5">
              <EmptyState
                title="No agents"
                description="Register an agent or record a run via the SDK to auto-create one."
              />
            </div>
          ) : (
            <>
              <Table>
                <THead>
                  <TR>
                    <TH>Name</TH>
                    <TH>Framework</TH>
                    <TH>Description</TH>
                    <TH>Created</TH>
                  </TR>
                </THead>
                <TBody>
                  {items.map((a) => (
                    <TR key={a.id}>
                      <TD className="font-medium">{a.name}</TD>
                      <TD>
                        {a.framework ? <Badge variant="secondary">{a.framework}</Badge> : "—"}
                      </TD>
                      <TD className="max-w-xs truncate text-muted-foreground">{a.description ?? "—"}</TD>
                      <TD className="text-xs text-muted-foreground">{formatDate(a.created_at)}</TD>
                    </TR>
                  ))}
                </TBody>
              </Table>
              {agents.data && (
                <PaginationBar
                  page={pageMetaFrom(agents.data)}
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
    </div>
  );
}
