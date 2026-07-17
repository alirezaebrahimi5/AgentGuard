"use client";

import { useState } from "react";
import { toast } from "sonner";
import { FlaskConical, History, Pencil, Plus, Trash2, X } from "lucide-react";
import { PageHeader } from "@/components/page-header";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input, Label, Textarea } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Switch } from "@/components/ui/switch";
import { JsonView } from "@/components/json-view";
import { EmptyState, ErrorState, LoadingRows } from "@/components/data-state";
import { PaginationBar, pageMetaFrom, pageOffset } from "@/components/pagination";
import {
  PolicyRuleBuilder,
  buildPolicyConfig,
  formFromPolicy,
  usePolicyForm,
} from "@/components/policy-rule-builder";
import { useApi } from "@/lib/settings";
import { useFetch } from "@/lib/use-fetch";
import { severityColor } from "@/lib/utils";
import type { Policy, PolicyVersion } from "@/lib/types";

export default function PoliciesPage() {
  const api = useApi();
  const [page, setPage] = useState(1);
  const [limit, setLimit] = useState(25);
  const policies = useFetch(
    () => api.listPolicies({ limit, offset: pageOffset(page, limit) }),
    [page, limit],
  );
  const templates = useFetch(() => api.listTemplates(), []);

  async function useTemplate(id: string) {
    try {
      await api.createFromTemplate({ template_id: id });
      toast.success("Policy created from template");
      policies.reload();
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Failed");
    }
  }

  return (
    <div>
      <PageHeader title="Policies" description="Define, version, and test the guardrails your agents run under." />

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="space-y-6 lg:col-span-2">
          <CreatePolicy onCreated={policies.reload} />

          <Card>
            <CardHeader>
              <CardTitle>Active policies</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              {policies.loading ? (
                <LoadingRows />
              ) : policies.error ? (
                <ErrorState message={policies.error} onRetry={policies.reload} />
              ) : (policies.data?.items.length ?? 0) === 0 ? (
                <EmptyState title="No policies yet" description="Create one, or start from a template →" />
              ) : (
                <>
                  {policies.data!.items.map((p) => (
                    <PolicyRow key={p.id} policy={p} onChange={policies.reload} />
                  ))}
                  <PaginationBar
                    page={pageMetaFrom(policies.data!)}
                    onPageChange={setPage}
                    onLimitChange={(next) => {
                      setLimit(next);
                      setPage(1);
                    }}
                  />
                </>
              )}
            </CardContent>
          </Card>

          <TestPanel />
        </div>

        <Card className="h-fit">
          <CardHeader>
            <CardTitle>Template gallery</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            {templates.loading ? (
              <LoadingRows rows={4} />
            ) : (
              (templates.data ?? []).map((t) => (
                <div key={t.id} className="rounded-md border border-border p-3">
                  <div className="flex items-center justify-between">
                    <Badge variant="secondary">{t.category}</Badge>
                    <span className={`text-xs ${severityColor(t.severity)}`}>{t.severity}</span>
                  </div>
                  <p className="mt-2 text-sm font-medium">{t.name}</p>
                  <p className="mt-1 text-xs text-muted-foreground">{t.description}</p>
                  <Button size="sm" variant="outline" className="mt-2" onClick={() => useTemplate(t.id)}>
                    <Plus className="h-3.5 w-3.5" /> Use template
                  </Button>
                </div>
              ))
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

function CreatePolicy({ onCreated }: { onCreated: () => void }) {
  const api = useApi();
  const { form, setForm, reset } = usePolicyForm();
  const [saving, setSaving] = useState(false);

  async function create() {
    if (!form.name.trim()) return;
    setSaving(true);
    try {
      const config = buildPolicyConfig(form);
      await api.createPolicy({ name: form.name, type: form.type, severity: form.severity, config });
      toast.success(`Policy “${form.name}” created`);
      reset();
      onCreated();
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Failed to create policy");
    } finally {
      setSaving(false);
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Create policy</CardTitle>
      </CardHeader>
      <CardContent>
        <PolicyRuleBuilder
          form={form}
          onChange={setForm}
          onSubmit={create}
          submitLabel="Create policy"
          saving={saving}
        />
      </CardContent>
    </Card>
  );
}

function PolicyRow({ policy, onChange }: { policy: Policy; onChange: () => void }) {
  const api = useApi();
  const [versions, setVersions] = useState<PolicyVersion[] | null>(null);
  const [editing, setEditing] = useState(false);
  const { form, setForm } = usePolicyForm(formFromPolicy(policy));
  const [saving, setSaving] = useState(false);

  async function toggle(enabled: boolean) {
    try {
      await api.updatePolicy(policy.id, { enabled });
      onChange();
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Failed");
    }
  }

  async function remove() {
    if (!confirm(`Delete policy “${policy.name}”?`)) return;
    try {
      await api.deletePolicy(policy.id);
      toast.success("Policy deleted");
      onChange();
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Failed");
    }
  }

  async function loadVersions() {
    if (versions) return setVersions(null);
    try {
      setVersions(await api.policyVersions(policy.id));
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Failed");
    }
  }

  async function saveEdit() {
    setSaving(true);
    try {
      const config = buildPolicyConfig(form);
      await api.updatePolicy(policy.id, {
        name: form.name,
        type: form.type,
        severity: form.severity,
        config,
      });
      toast.success("Policy updated");
      setEditing(false);
      onChange();
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Failed to update");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="rounded-md border border-border p-3">
      <div className="flex items-center justify-between gap-3">
        <div className="min-w-0">
          <p className="truncate font-medium">
            {policy.name}{" "}
            <span className={`text-xs ${severityColor(policy.severity)}`}>· {policy.severity}</span>
          </p>
          <p className="font-mono text-xs text-muted-foreground">{policy.type}</p>
        </div>
        <div className="flex items-center gap-2">
          <Switch checked={policy.enabled} onCheckedChange={toggle} aria-label="Toggle policy" />
          <Button
            variant="ghost"
            size="icon"
            aria-label="Edit policy"
            onClick={() => {
              setForm(formFromPolicy(policy));
              setEditing((e) => !e);
            }}
          >
            {editing ? <X className="h-4 w-4" /> : <Pencil className="h-4 w-4" />}
          </Button>
          <Button variant="ghost" size="icon" aria-label="Version history" onClick={loadVersions}>
            <History className="h-4 w-4" />
          </Button>
          <Button variant="ghost" size="icon" aria-label="Delete policy" onClick={remove}>
            <Trash2 className="h-4 w-4 text-danger" />
          </Button>
        </div>
      </div>

      {editing ? (
        <div className="mt-4 border-t border-border pt-4">
          <PolicyRuleBuilder
            form={form}
            onChange={setForm}
            onSubmit={saveEdit}
            submitLabel="Save changes"
            saving={saving}
          />
        </div>
      ) : (
        <div className="mt-2">
          <JsonView data={policy.config} className="max-h-24" />
        </div>
      )}

      {versions && (
        <div className="mt-2 space-y-1 border-t border-border pt-2 text-xs text-muted-foreground">
          {versions.map((v) => (
            <div key={v.id} className="flex justify-between">
              <span>
                v{v.version} · {v.severity} · {v.enabled ? "on" : "off"}
              </span>
              <span>{v.changed_by || "system"}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

function TestPanel() {
  const api = useApi();
  const [output, setOutput] = useState("Email me at test@example.com");
  const [tools, setTools] = useState("search,shell");
  const [result, setResult] = useState<{
    passed: boolean;
    verdicts: { policy_type: string; passed: boolean; message: string }[];
  } | null>(null);
  const [loading, setLoading] = useState(false);

  async function test() {
    setLoading(true);
    try {
      const res = await api.testPolicies({
        output: { text: output },
        tools_used: tools.split(",").map((t) => t.trim()).filter(Boolean),
      });
      setResult(res);
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <FlaskConical className="h-4 w-4" /> Test against a sample run
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-3">
        <div className="space-y-1.5">
          <Label>Sample output</Label>
          <Textarea value={output} onChange={(e) => setOutput(e.target.value)} className="min-h-[60px]" />
        </div>
        <div className="space-y-1.5">
          <Label>Tools used (comma-separated)</Label>
          <Input value={tools} onChange={(e) => setTools(e.target.value)} />
        </div>
        <Button onClick={test} disabled={loading} variant="outline">
          {loading ? "Testing…" : "Run test"}
        </Button>
        {result && (
          <div className="space-y-1.5">
            <Badge variant={result.passed ? "success" : "danger"}>
              {result.passed ? "All passed" : "Violations found"}
            </Badge>
            {result.verdicts.map((v, i) => (
              <p key={i} className="text-sm">
                {v.passed ? "✅" : "🚫"} <span className="font-mono text-xs">{v.policy_type}</span> — {v.message}
              </p>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
