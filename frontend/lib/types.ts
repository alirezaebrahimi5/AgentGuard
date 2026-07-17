export interface Agent {
  id: string;
  user_id: string;
  name: string;
  framework: string | null;
  description: string | null;
  created_at: string;
}

export interface Verdict {
  policy_id: string;
  policy_type: string;
  passed: boolean;
  severity: string;
  message: string;
  details: Record<string, unknown>;
}

export interface Run {
  id: string;
  user_id: string;
  agent_id: string;
  status: string;
  input: Record<string, unknown>;
  output: Record<string, unknown>;
  tools_used: unknown[];
  metadata: Record<string, unknown>;
  policy_passed: boolean;
  violation_count: number;
  model: string | null;
  latency_ms: number | null;
  prompt_tokens: number | null;
  completion_tokens: number | null;
  estimated_cost_usd: number | null;
  replayed_from: string | null;
  created_at: string;
}

export interface PageMeta {
  total: number;
  limit: number;
  offset: number;
  page: number;
  pages: number;
  has_next: boolean;
  has_prev: boolean;
}

export interface Page<T> extends PageMeta {
  items: T[];
}

export interface Policy {
  id: string;
  user_id: string;
  agent_id: string | null;
  name: string;
  type: string;
  enabled: boolean;
  severity: string;
  config: Record<string, unknown>;
  created_at: string;
}

export interface PolicyTemplate {
  id: string;
  category: string;
  name: string;
  type: string;
  severity: string;
  description: string;
  config: Record<string, unknown>;
}

export interface PolicyVersion {
  id: string;
  policy_id: string;
  version: number;
  name: string;
  type: string;
  severity: string;
  enabled: boolean;
  config: Record<string, unknown>;
  changed_by: string;
  created_at: string;
}

export interface FieldDiff {
  field: string;
  original: unknown;
  replayed: unknown;
}

export interface ReplayResult {
  original: Run;
  replayed: Run;
  diffs: FieldDiff[];
  verdicts: Verdict[];
}

export interface AnalyticsSummary {
  total_runs: number;
  active_agents: number;
  violations: number;
  violations_today: number;
  risk_score: number;
  total_cost_usd: number;
}

export interface TimeseriesPoint {
  date: string;
  runs: number;
  violations: number;
  cost_usd: number;
}

export interface ViolationByType {
  type: string;
  count: number;
}

export interface AgentRisk {
  agent_id: string;
  name: string;
  runs: number;
  violations: number;
  risk_score: number;
  cost_usd: number;
}

export interface NotificationChannel {
  id: string;
  name: string;
  type: string;
  target: string;
  enabled: boolean;
  min_severity: string;
  created_at: string;
}

export interface AuditLog {
  id: string;
  actor_email: string;
  action: string;
  resource_type: string;
  resource_id: string | null;
  metadata: Record<string, unknown>;
  created_at: string;
}

export interface Comment {
  id: string;
  run_id: string;
  author_email: string;
  body: string;
  created_at: string;
}

export interface Workspace {
  id: string;
  name: string;
  plan: string;
  audit_retention_days: number;
  policy_mode: "enforce" | "monitor";
  created_at: string;
}

export interface Member {
  id: string;
  user_id: string;
  role: string;
  created_at: string;
}

export interface Role {
  role: string;
  description: string;
}

export interface Plan {
  id: string;
  name: string;
  price_usd: number | null;
  monthly_runs: number | null;
  features: string[];
}

export interface Usage {
  plan: string;
  runs_used: number;
  runs_quota: number | null;
  cost_tracked_usd: number;
  stripe_enabled: boolean;
  integrations_mode?: string;
}

export interface IntegrationsStatus {
  integrations_mode: string;
  mock: boolean;
  stripe_configured: boolean;
  email_configured: boolean;
}

export interface AuthMe {
  id: string;
  email: string;
  is_active: boolean;
  created_at: string;
  api_key_hashed?: boolean;
}

export interface RotateKeyResponse {
  api_key: string;
  message: string;
}

export interface PurgeAuditResult {
  audit_logs_deleted: number;
  retention_days: number;
}

export interface CheckoutSession {
  stripe_enabled: boolean;
  checkout_url: string | null;
  mock: boolean;
  message?: string;
  plan_id: string;
  session_id?: string;
}

export interface WorkspaceInvite {
  id: string;
  workspace_id: string;
  email: string;
  role: string;
  status: string;
  invited_by: string;
  token?: string | null;
  created_at: string;
  expires_at: string;
}
