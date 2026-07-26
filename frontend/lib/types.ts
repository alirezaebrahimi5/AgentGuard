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
  regenerated: boolean;
  llm: {
    regenerated?: boolean;
    replay_provider?: string;
    replay_model?: string;
    prompt_tokens?: number;
    completion_tokens?: number;
    cost_usd?: number;
    latency_ms?: number;
  };
}

export interface AiStatus {
  provider: string;
  model: string;
  configured: boolean;
  key_present: boolean;
  features: { llm_judge: boolean; replay_regenerate: boolean };
  cache_entries: number;
  cache_ttl_s: number;
  rate_limit_per_min: number;
  rate_limit_available: number;
  request_usage: {
    calls: number;
    cache_hits: number;
    errors: number;
    total_tokens: number;
    cost_usd: number;
  };
}

export interface JudgePreview {
  passed: boolean;
  message: string;
  details: Record<string, unknown>;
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

/** Which gateway a purchase would go through right now. */
export type CheckoutMethod = "stripe" | "mock" | "none";

export interface Usage {
  plan: string;
  plan_name: string;
  plan_price_usd: number | null;
  runs_used: number;
  runs_quota: number | null;
  cost_tracked_usd: number;
  stripe_enabled: boolean;
  integrations_mode?: string;
  checkout_method: CheckoutMethod;
  can_upgrade: boolean;
  /** An unfinished simulated checkout the user can pick back up. */
  pending_checkout_id: string | null;
}

export interface CheckoutDetail {
  id: string;
  plan_id: string;
  plan_name: string;
  amount_usd: number;
  status: "pending" | "paid" | "cancelled";
  created_at: string;
  expires_in_s: number;
}

export interface CheckoutPaid {
  paid: boolean;
  plan: string;
  previous_plan: string;
  message: string;
}

export interface IntegrationsStatus {
  integrations_mode: string;
  mock: boolean;
  stripe_configured: boolean;
  email_configured: boolean;
  llm_provider: string;
  llm_configured: boolean;
  llm_model: string;
}

export interface SessionUser {
  id: string;
  email: string;
  full_name: string;
  is_active: boolean;
  is_superuser: boolean;
  plan: string;
  workspace_id: string | null;
  workspace_name: string | null;
  role: string | null;
  last_login_at: string | null;
}

export interface AuthConfig {
  dev_mode: boolean;
  otp_required: boolean;
  /** When true, verifying a code for an unknown address creates the account. */
  allow_signup: boolean;
}

export interface LoginCodeRequested {
  sent: boolean;
  email: string;
  expires_in_s: number;
  dev_mode: boolean;
  /** Only present while the platform is in dev mode. */
  dev_code?: string | null;
}

export interface LoginVerified {
  token: string;
  expires_at: string;
  user: SessionUser;
  /** True when this sign-in created the account, so we can open onboarding. */
  created: boolean;
}

export interface PlatformSettings {
  dev_mode: boolean;
  dev_mode_permitted: boolean;
  allow_signup: boolean;
  environment: string;
  otp_ttl_minutes: number;
  session_ttl_hours: number;
  email_configured: boolean;
  integrations_mode: string;
}

export interface PlatformStats {
  total_users: number;
  active_users: number;
  total_runs: number;
  workspaces_by_plan: Record<string, number>;
}

export interface PlatformOverview {
  settings: PlatformSettings;
  stats: PlatformStats;
  plans: Plan[];
}

/* ---------------------------------------------------------------- platform console */

/** An operator of the platform console. Signs in with a password, not an email code. */
export interface AdminUser {
  id: string;
  email: string;
  full_name: string;
  is_superuser: boolean;
  must_change_password: boolean;
  password_changed_at: string | null;
  last_login_at: string | null;
}

export interface AdminLoggedIn {
  token: string;
  expires_at: string;
  admin: AdminUser;
}

export interface AdminConfig {
  password_min_length: number;
  /** True while the console still has the shipped default password. */
  default_password_active: boolean;
  environment: string;
}

export interface AnalyticsOverview {
  total_users: number;
  active_users: number;
  new_users_7d: number;
  signed_in_7d: number;
  total_workspaces: number;
  total_agents: number;
  total_runs: number;
  runs_24h: number;
  violations: number;
  violations_24h: number;
  violation_rate: number;
  total_cost_usd: number;
}

export interface GrowthPoint {
  date: string;
  signups: number;
  runs: number;
  violations: number;
  cost_usd: number;
}

export interface PlanBreakdown {
  plan: string;
  name: string;
  price_usd: number | null;
  workspaces: number;
  /** Null for plans priced per contract. */
  mrr_usd: number | null;
}

export interface WorkspaceUsage {
  workspace_id: string;
  name: string;
  plan: string;
  runs: number;
  violations: number;
  violation_rate: number;
  cost_usd: number;
  quota: number | null;
}

export interface PlatformAnalytics {
  overview: AnalyticsOverview;
  growth: GrowthPoint[];
  plans: PlanBreakdown[];
  top_workspaces: WorkspaceUsage[];
  violations_by_type: ViolationByType[];
}

export interface PlatformUser {
  id: string;
  email: string;
  full_name: string;
  is_active: boolean;
  is_superuser: boolean;
  created_at: string;
  last_login_at: string | null;
  workspace_id: string;
  workspace_name: string;
  plan: string;
  role: string | null;
  run_count: number;
}

export interface PlatformUserCreated {
  user: PlatformUser;
  api_key: string;
}

export interface RotateKeyResponse {
  api_key: string;
  message: string;
}

export interface SdkInfo {
  version: string;
  filename: string;
  size_bytes: number;
  sha256: string;
  python_requires: string;
  built_at: number;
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
