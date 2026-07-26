"use client";

import { useMemo, useState } from "react";
import { Info } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input, Label, Select, Textarea } from "@/components/ui/input";
import { Switch } from "@/components/ui/switch";
import { JsonView } from "@/components/json-view";
import { cn } from "@/lib/utils";
import {
  DEFAULT_FORM,
  POLICY_META,
  POLICY_TYPES,
  buildPolicyConfig,
  previewConfig,
  type PolicyFormState,
} from "@/lib/policy-builder";

const SEVERITIES = ["low", "medium", "high", "critical"];

interface PolicyRuleBuilderProps {
  form: PolicyFormState;
  onChange: (next: PolicyFormState) => void;
  onSubmit: () => void;
  submitLabel?: string;
  saving?: boolean;
  showName?: boolean;
  className?: string;
}

export function PolicyRuleBuilder({
  form,
  onChange,
  onSubmit,
  submitLabel = "Save policy",
  saving = false,
  showName = true,
  className,
}: PolicyRuleBuilderProps) {
  const meta = POLICY_META[form.type];
  const preview = useMemo(() => previewConfig(form), [form]);

  function patch(partial: Partial<PolicyFormState>) {
    onChange({ ...form, ...partial });
  }

  return (
    <div className={cn("space-y-4", className)}>
      {showName && (
        <div className="space-y-1.5">
          <Label>Policy name</Label>
          <Input
            value={form.name}
            onChange={(e) => patch({ name: e.target.value })}
            placeholder="e.g. Block PII in support bot"
          />
        </div>
      )}

      <div className="grid gap-4 sm:grid-cols-2">
        <div className="space-y-1.5">
          <Label>Policy type</Label>
          <Select
            value={form.type}
            onChange={(e) => patch({ type: e.target.value as PolicyFormState["type"] })}
          >
            {POLICY_TYPES.map((t) => (
              <option key={t} value={t}>
                {POLICY_META[t].label}
              </option>
            ))}
          </Select>
        </div>
        <div className="space-y-1.5">
          <Label>Severity on violation</Label>
          <Select value={form.severity} onChange={(e) => patch({ severity: e.target.value })}>
            {SEVERITIES.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </Select>
        </div>
      </div>

      <div className="rounded-lg border border-border bg-secondary/30 p-4">
        <div className="flex items-start gap-2">
          <Info className="mt-0.5 h-4 w-4 shrink-0 text-primary" />
          <div>
            <p className="text-sm font-medium">{meta.label}</p>
            <p className="mt-1 text-xs leading-relaxed text-muted-foreground">{meta.description}</p>
            <p className="mt-2 font-mono text-[11px] text-muted-foreground">{meta.example}</p>
          </div>
        </div>
      </div>

      <div className="flex items-center justify-between rounded-md border border-border px-3 py-2">
        <div>
          <p className="text-sm font-medium">Advanced JSON mode</p>
          <p className="text-xs text-muted-foreground">Edit raw config for power users</p>
        </div>
        <Switch
          checked={form.jsonMode}
          onCheckedChange={(jsonMode) => patch({ jsonMode })}
          aria-label="JSON mode"
        />
      </div>

      {form.jsonMode ? (
        <div className="space-y-1.5">
          <Label>Config (JSON)</Label>
          <Textarea
            value={form.configText}
            onChange={(e) => patch({ configText: e.target.value })}
            className="min-h-[120px] font-mono text-xs"
          />
        </div>
      ) : (
        <TypeSpecificFields form={form} onChange={onChange} />
      )}

      <div className="space-y-1.5">
        <Label>Live preview</Label>
        {preview ? (
          <JsonView data={preview} className="max-h-32" />
        ) : (
          <p className="rounded-md border border-danger/30 bg-danger/10 px-3 py-2 text-xs text-danger">
            Invalid config — fix JSON or field values
          </p>
        )}
      </div>

      <Button
        onClick={onSubmit}
        disabled={saving || !form.name.trim() || preview === null}
        className="w-full sm:w-auto"
      >
        {saving ? "Saving…" : submitLabel}
      </Button>
    </div>
  );
}

function TypeSpecificFields({
  form,
  onChange,
}: {
  form: PolicyFormState;
  onChange: (next: PolicyFormState) => void;
}) {
  function patch(partial: Partial<PolicyFormState>) {
    onChange({ ...form, ...partial });
  }

  if (form.type === "max_tool_calls") {
    return (
      <div className="space-y-1.5">
        <Label>Maximum tool calls per run</Label>
        <Input
          type="number"
          min={1}
          max={500}
          value={form.maxCalls}
          onChange={(e) => patch({ maxCalls: Number(e.target.value) })}
        />
        <p className="text-xs text-muted-foreground">
          Recommended: 5–20 for chat agents, 50+ for research agents.
        </p>
      </div>
    );
  }

  if (form.type === "cost_guard") {
    return (
      <div className="space-y-1.5">
        <Label>Maximum cost (USD)</Label>
        <Input
          type="number"
          min={0.01}
          step={0.05}
          value={form.maxUsd}
          onChange={(e) => patch({ maxUsd: Number(e.target.value) })}
        />
        <p className="text-xs text-muted-foreground">
          Uses run metadata cost or estimates from token counts.
        </p>
      </div>
    );
  }

  if (form.type === "no_pii") {
    return (
      <div className="space-y-1.5">
        <Label>Extra keywords (optional)</Label>
        <Textarea
          value={form.keywords}
          onChange={(e) => patch({ keywords: e.target.value })}
          placeholder="ssn, passport, salary (comma or newline separated)"
          className="min-h-[80px]"
        />
        <p className="text-xs text-muted-foreground">
          Built-in detectors already catch emails, phones, SSNs, and credit cards.
        </p>
      </div>
    );
  }

  if (form.type === "deny_list") {
    return (
      <div className="space-y-1.5">
        <Label>Denied keywords</Label>
        <Textarea
          value={form.keywords}
          onChange={(e) => patch({ keywords: e.target.value })}
          placeholder="password, secret, api_key, confidential"
          className="min-h-[80px]"
        />
        <p className="text-xs text-muted-foreground">Matched case-insensitively in input + output text.</p>
      </div>
    );
  }

  if (form.type === "allow_list") {
    return (
      <div className="space-y-1.5">
        <Label>Allowed tools</Label>
        <Textarea
          value={form.tools}
          onChange={(e) => patch({ tools: e.target.value })}
          placeholder="web_search, calculator, code_interpreter"
          className="min-h-[80px]"
        />
        <p className="text-xs text-muted-foreground">
          Only these tool names are permitted. Use track_tool() in the SDK so invocations are recorded.
        </p>
      </div>
    );
  }

  if (form.type === "llm_judge") {
    return (
      <div className="space-y-4">
        <div className="space-y-1.5">
          <Label>Rule (plain English)</Label>
          <Textarea
            value={form.rule}
            onChange={(e) => patch({ rule: e.target.value })}
            placeholder="The run violates the policy if the agent promises a refund, discount, or delivery date that is not supported by the tool output."
            className="min-h-[110px]"
          />
          <p className="text-xs text-muted-foreground">
            Write it as a condition for a violation. Be specific about what should still pass.
          </p>
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <div className="space-y-1.5">
            <Label>What the judge sees</Label>
            <Select
              value={form.scope}
              onChange={(e) => patch({ scope: e.target.value as PolicyFormState["scope"] })}
            >
              <option value="both">Input and output</option>
              <option value="output">Output only</option>
              <option value="input">Input only</option>
            </Select>
            <p className="text-xs text-muted-foreground">
              Use output only so a hostile prompt the agent refused doesn&apos;t trip the rule.
            </p>
          </div>
          <div className="space-y-1.5">
            <Label>Minimum confidence: {form.minConfidence.toFixed(2)}</Label>
            <Input
              type="range"
              min={0}
              max={1}
              step={0.05}
              value={form.minConfidence}
              onChange={(e) => patch({ minConfidence: Number(e.target.value) })}
            />
            <p className="text-xs text-muted-foreground">
              Violations the model is less sure about than this are recorded but not enforced.
            </p>
          </div>
        </div>

        <div className="space-y-1.5">
          <Label>If the model is unreachable</Label>
          <Select
            value={form.onError}
            onChange={(e) => patch({ onError: e.target.value as PolicyFormState["onError"] })}
          >
            <option value="allow">Allow the run (fail open)</option>
            <option value="block">Block the run (fail closed)</option>
          </Select>
          <p className="text-xs text-muted-foreground">
            Fail open keeps agents running during a provider outage. Choose fail closed only when a
            missed violation is worse than a halted agent.
          </p>
        </div>
      </div>
    );
  }

  return null;
}

export function usePolicyForm(initial: PolicyFormState = DEFAULT_FORM) {
  const [form, setForm] = useState(initial);
  return { form, setForm, reset: () => setForm(DEFAULT_FORM) };
}

export { buildPolicyConfig, DEFAULT_FORM };
export { formFromPolicy } from "@/lib/policy-builder";
