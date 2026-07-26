/** Policy type metadata and config builders for the visual rule builder. */

export const POLICY_TYPES = [
  "no_pii",
  "max_tool_calls",
  "cost_guard",
  "deny_list",
  "allow_list",
  "llm_judge",
] as const;

/** Types evaluated by a model on the server rather than by local pattern matching. */
export const LLM_POLICY_TYPES: readonly PolicyType[] = ["llm_judge"];

export type PolicyType = (typeof POLICY_TYPES)[number];

export interface PolicyTypeMeta {
  type: PolicyType;
  label: string;
  description: string;
  example: string;
  defaults: Record<string, unknown>;
}

export const POLICY_META: Record<PolicyType, PolicyTypeMeta> = {
  no_pii: {
    type: "no_pii",
    label: "PII Guard",
    description:
      "Blocks emails, phone numbers, SSNs, and credit cards in agent output. Add custom keywords for secrets.",
    example: "Catches: user@email.com, 555-123-4567, custom keywords",
    defaults: { keywords: [] },
  },
  max_tool_calls: {
    type: "max_tool_calls",
    label: "Tool Call Cap",
    description: "Limits how many tools an agent can invoke in a single run. Stops runaway agent loops.",
    example: "Block when tools_used.length > max",
    defaults: { max: 10 },
  },
  cost_guard: {
    type: "cost_guard",
    label: "Cost Guard",
    description: "Rejects runs that exceed a USD cost estimate based on tokens or explicit cost metadata.",
    example: "Typical chat run: $0.01–0.15",
    defaults: { max_usd: 0.5 },
  },
  deny_list: {
    type: "deny_list",
    label: "Deny List",
    description: "Block output containing any forbidden keyword or phrase (case-insensitive).",
    example: "password, api_key, confidential",
    defaults: { keywords: [] },
  },
  allow_list: {
    type: "allow_list",
    label: "Tool Allow List",
    description: "Only permit specific tools. Any other tool invocation fails the policy.",
    example: "web_search, calculator, code_interpreter",
    defaults: { tools: [] },
  },
  llm_judge: {
    type: "llm_judge",
    label: "AI Judge",
    description:
      "Describe the rule in plain English and let the configured model decide. Catches intent-level problems — prompt injection, tone, unsupported claims — that keyword rules miss.",
    example: "Runs on the server at record time. Costs one model call per new run.",
    defaults: { rule: "", scope: "both", min_confidence: 0.6, on_error: "allow" },
  },
};

export interface PolicyFormState {
  name: string;
  type: PolicyType;
  severity: string;
  maxCalls: number;
  maxUsd: number;
  keywords: string;
  tools: string;
  rule: string;
  scope: "input" | "output" | "both";
  minConfidence: number;
  onError: "allow" | "block";
  configText: string;
  jsonMode: boolean;
}

export const DEFAULT_FORM: PolicyFormState = {
  name: "",
  type: "no_pii",
  severity: "high",
  maxCalls: 10,
  maxUsd: 0.5,
  keywords: "",
  tools: "web_search,calculator",
  rule: "",
  scope: "both",
  minConfidence: 0.6,
  onError: "allow",
  configText: "{}",
  jsonMode: false,
};

export function parseTagList(raw: string): string[] {
  return raw
    .split(/[,\n]/)
    .map((s) => s.trim())
    .filter(Boolean);
}

export function tagsToString(items: string[] | undefined): string {
  return (items ?? []).join(", ");
}

export function buildPolicyConfig(form: PolicyFormState): Record<string, unknown> {
  if (form.jsonMode) {
    const parsed = JSON.parse(form.configText || "{}");
    if (typeof parsed !== "object" || parsed === null || Array.isArray(parsed)) {
      throw new Error("Config must be a JSON object");
    }
    return parsed as Record<string, unknown>;
  }
  switch (form.type) {
    case "max_tool_calls":
      return { max: Math.max(1, form.maxCalls) };
    case "cost_guard":
      return { max_usd: Math.max(0.01, form.maxUsd) };
    case "no_pii":
    case "deny_list":
      return { keywords: parseTagList(form.keywords) };
    case "allow_list":
      return { tools: parseTagList(form.tools) };
    case "llm_judge": {
      const rule = form.rule.trim();
      if (!rule) throw new Error("An AI judge policy needs a rule");
      return {
        rule,
        scope: form.scope,
        min_confidence: Math.min(1, Math.max(0, form.minConfidence)),
        on_error: form.onError,
      };
    }
    default:
      return {};
  }
}

export function formFromPolicy(policy: {
  name: string;
  type: string;
  severity: string;
  config: Record<string, unknown>;
}): PolicyFormState {
  const type = (POLICY_TYPES.includes(policy.type as PolicyType)
    ? policy.type
    : "no_pii") as PolicyType;
  const cfg = policy.config ?? {};
  return {
    name: policy.name,
    type,
    severity: policy.severity,
    maxCalls: Number(cfg.max ?? 10),
    maxUsd: Number(cfg.max_usd ?? 0.5),
    keywords: tagsToString(cfg.keywords as string[] | undefined),
    tools: tagsToString(cfg.tools as string[] | undefined),
    rule: String(cfg.rule ?? ""),
    scope: (cfg.scope as PolicyFormState["scope"]) ?? "both",
    minConfidence: Number(cfg.min_confidence ?? 0.6),
    onError: (cfg.on_error as PolicyFormState["onError"]) ?? "allow",
    configText: JSON.stringify(cfg, null, 2),
    jsonMode: false,
  };
}

export function previewConfig(form: PolicyFormState): Record<string, unknown> | null {
  try {
    return buildPolicyConfig(form);
  } catch {
    return null;
  }
}
