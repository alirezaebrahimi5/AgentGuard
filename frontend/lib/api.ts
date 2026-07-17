import type {
  Agent,
  AgentRisk,
  AnalyticsSummary,
  AuditLog,
  AuthMe,
  Comment,
  IntegrationsStatus,
  Member,
  NotificationChannel,
  Page,
  Plan,
  Policy,
  PolicyTemplate,
  PolicyVersion,
  PurgeAuditResult,
  ReplayResult,
  Role,
  RotateKeyResponse,
  Run,
  TimeseriesPoint,
  Usage,
  CheckoutSession,
  WorkspaceInvite,
  Verdict,
  ViolationByType,
  Workspace,
} from "./types";

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

export interface PolicyTestResult {
  passed: boolean;
  violation_count: number;
  verdicts: Verdict[];
}

export interface ListParams {
  limit?: number;
  offset?: number;
  search?: string;
  [key: string]: string | number | boolean | undefined;
}

function listQuery(params: ListParams = {}): string {
  const q = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined && v !== "") q.set(k, String(v));
  });
  const qs = q.toString();
  return qs ? `?${qs}` : "";
}

export function createApi(apiUrl: string, apiKey: string) {
  const base = apiUrl.replace(/\/$/, "");

  async function req<T>(method: string, path: string, body?: unknown): Promise<T> {
    let res: Response;
    try {
      res = await fetch(`${base}${path}`, {
        method,
        headers: {
          "Content-Type": "application/json",
          "X-API-Key": apiKey,
        },
        body: body !== undefined ? JSON.stringify(body) : undefined,
        cache: "no-store",
      });
    } catch (e) {
      throw new ApiError(0, `Cannot reach API at ${base}. Is the backend running?`);
    }
    if (!res.ok) {
      let message = res.statusText;
      try {
        const data = await res.json();
        message = data?.error?.message ?? message;
      } catch {
        /* ignore */
      }
      throw new ApiError(res.status, message);
    }
    if (res.status === 204) return undefined as T;
    return (await res.json()) as T;
  }

  return {
    base,
    // health / auth
    health: () => req<{ status: string; version: string }>("GET", "/health"),
    ready: () => req<{ status: string }>("GET", "/ready"),
    integrations: () => req<IntegrationsStatus>("GET", "/integrations"),
    me: () => req<AuthMe>("GET", "/auth/me"),
    rotateApiKey: () => req<RotateKeyResponse>("POST", "/auth/rotate-key"),

    // agents
    listAgents: (params: ListParams = {}) => req<Page<Agent>>("GET", `/agents${listQuery(params)}`),
    createAgent: (b: { name: string; framework?: string | null; description?: string | null }) =>
      req<Agent>("POST", "/agents", b),

    // runs
    listRuns: (params: ListParams = {}) => req<Page<Run>>("GET", `/runs${listQuery(params)}`),
    getRun: (id: string) => req<Run>("GET", `/runs/${id}`),
    runEvaluations: (id: string) => req<Verdict[]>("GET", `/runs/${id}/evaluations`),
    listComments: (id: string, params: ListParams = {}) =>
      req<Page<Comment>>("GET", `/runs/${id}/comments${listQuery(params)}`),
    addComment: (id: string, bodyText: string) =>
      req<Comment>("POST", `/runs/${id}/comments`, { body: bodyText }),

    // policies
    listPolicies: (params: ListParams = {}) => req<Page<Policy>>("GET", `/policies${listQuery(params)}`),
    createPolicy: (b: Record<string, unknown>) => req<Policy>("POST", "/policies", b),
    updatePolicy: (id: string, b: Record<string, unknown>) =>
      req<Policy>("PATCH", `/policies/${id}`, b),
    deletePolicy: (id: string) => req<{ detail: string }>("DELETE", `/policies/${id}`),
    testPolicies: (b: Record<string, unknown>) =>
      req<PolicyTestResult>("POST", "/policies/test", b),
    listTemplates: () => req<PolicyTemplate[]>("GET", "/policies/templates"),
    createFromTemplate: (b: { template_id: string; name?: string; agent_id?: string | null }) =>
      req<Policy>("POST", "/policies/from-template", b),
    policyVersions: (id: string) => req<PolicyVersion[]>("GET", `/policies/${id}/versions`),

    // replay
    replay: (b: { run_id: string; new_model?: string | null; modifications?: Record<string, unknown> }) =>
      req<ReplayResult>("POST", "/replay", b),

    // analytics
    analyticsSummary: () => req<AnalyticsSummary>("GET", "/analytics/summary"),
    timeseries: (days = 14) => req<TimeseriesPoint[]>("GET", `/analytics/timeseries?days=${days}`),
    violationsByType: () => req<ViolationByType[]>("GET", "/analytics/violations-by-type"),
    agentRisk: () => req<AgentRisk[]>("GET", "/analytics/agent-risk"),

    // notifications
    listChannels: (params: ListParams = {}) =>
      req<Page<NotificationChannel>>("GET", `/notifications/channels${listQuery(params)}`),
    createChannel: (b: Record<string, unknown>) =>
      req<NotificationChannel>("POST", "/notifications/channels", b),
    testChannel: (id: string) =>
      req<{ detail: string }>("POST", `/notifications/channels/${id}/test`),
    deleteChannel: (id: string) =>
      req<{ detail: string }>("DELETE", `/notifications/channels/${id}`),

    // audit
    listAudit: (params: ListParams = {}) => req<Page<AuditLog>>("GET", `/audit${listQuery(params)}`),
    auditExportUrl: () => `${base}/audit/export`,

    // workspace / team
    workspace: () => req<Workspace>("GET", "/workspace"),
    updateWorkspace: (b: {
      name?: string;
      audit_retention_days?: number;
      policy_mode?: "enforce" | "monitor";
    }) => req<Workspace>("PATCH", "/workspace", b),
    members: () => req<Member[]>("GET", "/workspace/members"),
    roles: () => req<Role[]>("GET", "/workspace/roles"),
    listInvites: () => req<WorkspaceInvite[]>("GET", "/workspace/invites"),
    createInvite: (b: { email: string; role?: string }) =>
      req<WorkspaceInvite>("POST", "/workspace/invites", b),
    acceptInvite: (token: string) =>
      req<{ status: string; role: string; workspace_id: string }>("POST", "/workspace/invites/accept", {
        token,
      }),
    purgeAudit: () => req<PurgeAuditResult>("POST", "/workspace/audit/purge"),

    // billing
    plans: () => req<Plan[]>("GET", "/billing/plans"),
    usage: () => req<Usage>("GET", "/billing/usage"),
    checkout: (planId = "pro") =>
      req<CheckoutSession>("POST", "/billing/checkout", { plan_id: planId }),

    // admin
    adminStats: () =>
      req<{
        version: string;
        user_email: string;
        agents: number;
        policies: number;
        runs: number;
        violations: number;
        audit_entries: number;
        notification_channels: number;
        risk_score: number;
        total_cost_usd: number;
        violations_today: number;
      }>("GET", "/admin/stats"),
    seedMock: (runs = 200, force = false) =>
      req<Record<string, unknown>>("POST", `/admin/seed?runs=${runs}&force=${force}`),
    clearMock: () => req<{ detail: string }>("DELETE", "/admin/seed"),
  };
}

export type Api = ReturnType<typeof createApi>;
